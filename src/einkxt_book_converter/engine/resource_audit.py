"""Conservative audit and repair of EPUB package/resource references."""
from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass, field
from urllib.parse import unquote, urlsplit

from ..book_model import BookDocument, ContentNode

_URL_RE = re.compile(r"url\(\s*(?:['\"])?([^'\")]+)(?:['\"])?\s*\)", re.I)
_IMPORT_RE = re.compile(r"@import\s+(?:url\(\s*)?['\"]?([^'\"\s);]+)", re.I)
_EXTERNAL = {"http", "https", "data", "mailto", "tel", "ftp", "blob", "javascript"}
_RESOURCE_ATTRS = {"src", "poster", "data"}


@dataclass
class ResourceAudit:
    checked: int = 0
    css_checked: int = 0
    content_checked: int = 0
    missing: list[str] = field(default_factory=list)
    repairs: list[str] = field(default_factory=list)
    missing_content_references: list[str] = field(default_factory=list)
    missing_css_references: list[str] = field(default_factory=list)
    missing_manifest_resources: list[str] = field(default_factory=list)


def _normalize(base: str, target: str) -> str | None:
    """Resolve a package-relative URL from the directory of *base*."""
    target = target.strip()
    if not target or target.startswith("#"):
        return None
    try:
        parsed = urlsplit(target)
    except ValueError:
        return None
    if parsed.scheme.lower() in _EXTERNAL or parsed.netloc:
        return None
    path = unquote(parsed.path)
    if not path:
        return None
    normalized = posixpath.normpath(posixpath.join(posixpath.dirname(base), path))
    return normalized


def _resource_target(target: str) -> bool:
    target = target.strip()
    if not target or target.startswith("#"):
        return False
    try:
        parsed = urlsplit(target)
    except ValueError:
        return True  # Report malformed URLs as unresolved references.
    return not (parsed.scheme.lower() in _EXTERNAL or parsed.netloc) and bool(parsed.path)


def _css_refs(css: str) -> list[str]:
    refs = [m.group(1).strip() for m in _URL_RE.finditer(css)]
    refs.extend(m.group(1).strip() for m in _IMPORT_RE.finditer(css))
    # Stable de-duplication avoids counting @import url(...) twice.
    return list(dict.fromkeys(refs))


def _spine_files(book: BookDocument) -> list[str]:
    files = book.properties.get("epub_spine_files", [])
    return [str(x) for x in files] if isinstance(files, list) else []


def _srcset_urls(value: str) -> list[tuple[str, int, int]]:
    """Return srcset URL tokens with their original character spans.

    URL tokens are consumed up to whitespace, so commas inside data URLs
    remain part of the URL; commas after a URL token terminate candidates.
    """
    result: list[tuple[str, int, int]] = []
    index = 0
    while index < len(value):
        while index < len(value) and (value[index].isspace() or value[index] == ","):
            index += 1
        start = index
        while index < len(value) and not value[index].isspace():
            index += 1
        raw = value[start:index]
        url = raw.rstrip(",")
        if url:
            result.append((url, start, start + len(url)))
        if raw.endswith(","):
            continue
        while index < len(value) and value[index] != ",":
            index += 1
        if index < len(value):
            index += 1
    return result


def _rewrite_srcset_reference(value: str, old: str, new: str) -> tuple[str, int]:
    spans = [(start, end) for url, start, end in _srcset_urls(value) if url == old]
    for start, end in reversed(spans):
        value = value[:start] + new + value[end:]
    return value, len(spans)

def _content_resource_refs(book: BookDocument):
    """Yield body index, location, attribute, URL and source document href."""
    files = _spine_files(book)
    for body_index, body in enumerate(book.bodies):
        source_doc = files[body_index] if body_index < len(files) else ""
        stack: list[tuple[ContentNode, str]] = [(body, f"body[{body_index}]")]
        while stack:
            node, location = stack.pop()
            for key, value in node.attributes.items():
                attr = key.rsplit("}", 1)[-1].split(":")[-1].lower()
                if attr in _RESOURCE_ATTRS or attr == "href":
                    if _resource_target(value):
                        # href on an anchor/link is a package resource only when it
                        # has a path; cross-document XHTML links are checked too.
                        yield body_index, location, key, value, source_doc
                elif attr == "style":
                    for target in _css_refs(value):
                        if _resource_target(target):
                            yield body_index, location + "/@style", "style", target, source_doc
                elif attr == "srcset":
                    for target, _start, _end in _srcset_urls(value):
                        if _resource_target(target):
                            yield body_index, location + "/@srcset", "srcset", target, source_doc
            for child_index, child in reversed(list(enumerate(node.children))):
                tag = child.tag.rsplit("}", 1)[-1]
                stack.append((child, f"{location}/{tag}[{child_index}]"))


def audit_epub_resources(book: BookDocument) -> ResourceAudit:
    """Audit CSS and XHTML/body resource URLs against EPUB package resources.

    ``BookDocument.resources`` uses paths relative to the source OPF directory.
    EPUB spine files are also considered valid targets (they are stored as
    content bodies, not as binary resources). The audit is read-only.
    """
    result = ResourceAudit()
    resources = set(book.resources)
    spine_paths = set(_spine_files(book))

    # Manifest diagnostics are recorded by the importer when an OPF item is
    # absent from the archive. Keep these separate from discovered CSS/body refs.
    result.missing_manifest_resources = sorted({
        d.partition(": ")[2] for d in book.diagnostics
        if d.startswith("Missing manifest resource: ")
    })

    for href, (media, data) in book.resources.items():
        if media != "text/css":
            continue
        try:
            css = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            result.missing_css_references.append(
                f"CSS is not UTF-8 and was not scanned: {href}")
            continue
        for target in _css_refs(css):
            result.checked += 1
            result.css_checked += 1
            try:
                urlsplit(target)
            except ValueError:
                issue = f"{href} -> {target} (malformed URL)"
                result.missing_css_references.append(issue)
                result.missing.append(issue)
                continue
            normalized = _normalize(href, target)
            if normalized is None:
                continue
            if normalized not in resources and normalized not in spine_paths:
                issue = f"{href} -> {target} (resolved: {normalized})"
                result.missing_css_references.append(issue)
                result.missing.append(issue)

    for body_index, location, attr, target, source_doc in _content_resource_refs(book):
        result.checked += 1
        result.content_checked += 1
        try:
            parsed = urlsplit(target)
        except ValueError:
            issue = f"{location} @{attr} -> {target} (malformed URL)"
            result.missing_content_references.append(issue)
            result.missing.append(issue)
            continue
        path = unquote(parsed.path)
        # Importers may normalize image URLs to an OPF-relative manifest href.
        if path in resources or path in spine_paths:
            continue
        resolved = _normalize(source_doc, target) if source_doc else posixpath.normpath(path)
        if resolved in resources or resolved in spine_paths:
            continue
        issue = (f"{location} @{attr} -> {target} "
                 f"(resolved: {resolved or path})")
        result.missing_content_references.append(issue)
        result.missing.append(issue)

    result.missing = sorted(set(result.missing))
    result.missing_css_references = sorted(set(result.missing_css_references))
    result.missing_content_references = sorted(set(result.missing_content_references))
    result.missing_manifest_resources = sorted(set(result.missing_manifest_resources))
    result.repairs = sorted(set(result.repairs))
    return result


@dataclass(frozen=True)
class ResourceRepairSuggestion:
    """A conservative, user-reviewable replacement for a missing package path."""
    source: str
    target: str
    replacement: str | None
    candidates: tuple[str, ...] = ()
    reason: str = ""
    body_index: int | None = None
    attribute: str | None = None


def _basename_candidates(available: set[str]) -> dict[str, list[str]]:
    by_basename: dict[str, list[str]] = {}
    for path in sorted(available):
        by_basename.setdefault(posixpath.basename(path).casefold(), []).append(path)
    return by_basename


def _suggest(source: str, target: str, normalized: str, by_basename: dict[str, list[str]],
             body_index: int | None = None, attribute: str | None = None) -> ResourceRepairSuggestion:
    candidates = tuple(by_basename.get(posixpath.basename(normalized).casefold(), ()))
    if len(candidates) == 1:
        return ResourceRepairSuggestion(source, target, candidates[0], candidates,
                                       "unique matching filename", body_index, attribute)
    if candidates:
        return ResourceRepairSuggestion(source, target, None, candidates,
                                       "ambiguous filename; choose a candidate manually", body_index, attribute)
    return ResourceRepairSuggestion(source, target, None, (), "no matching filename found",
                                   body_index, attribute)


def suggest_resource_repairs(book: BookDocument) -> list[ResourceRepairSuggestion]:
    """Suggest basename matches for missing CSS and content resource references.

    Suggestions are not applied. Each suggestion retains the source location
    and original URL so the caller can present and obtain explicit approval.
    """
    available = set(book.resources) | set(_spine_files(book))
    by_basename = _basename_candidates(available)
    suggestions: list[ResourceRepairSuggestion] = []

    for href, (media, data) in book.resources.items():
        if media != "text/css":
            continue
        try:
            css = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            continue
        for target in _css_refs(css):
            normalized = _normalize(href, target)
            if normalized is not None and normalized not in available:
                suggestions.append(_suggest(href, target, normalized, by_basename))

    for body_index, location, attr, target, source_doc in _content_resource_refs(book):
        try:
            path = unquote(urlsplit(target).path)
        except ValueError:
            continue
        if path in available:
            continue
        normalized = _normalize(source_doc, target) if source_doc else posixpath.normpath(path)
        if normalized is not None and normalized not in available:
            suggestions.append(_suggest(location + f"/@{attr}", target, normalized, by_basename,
                                        body_index, attr))

    unique = {(s.source, s.target): s for s in suggestions}
    return [unique[key] for key in sorted(unique)]


def _rewrite_css_reference(css: str, old: str, new: str) -> tuple[str, int]:
    """Rewrite exact CSS url()/@import tokens while preserving their quoting."""
    count = 0

    def replace_url(match: re.Match[str]) -> str:
        nonlocal count
        if match.group("target").strip() != old:
            return match.group(0)
        count += 1
        quote = match.group("quote")
        return f"url({quote}{new}{quote})"

    css = re.sub(
        r"url\(\s*(?P<quote>['\"]?)(?P<target>[^'\")]+)(?P=quote)\s*\)",
        replace_url, css, flags=re.IGNORECASE,
    )

    def replace_import(match: re.Match[str]) -> str:
        nonlocal count
        if match.group("target") != old:
            return match.group(0)
        count += 1
        quote = match.group("quote")
        return match.group("prefix") + quote + new + quote

    css = re.sub(
        r"(?P<prefix>@import\s+)(?P<quote>['\"]?)(?P<target>[^'\"\s;)]+)(?P=quote)",
        replace_import, css, flags=re.IGNORECASE,
    )
    return css, count

def apply_css_resource_repairs(book: BookDocument, approved: dict[tuple[str, str], str]) -> int:
    """Apply explicitly approved CSS resource replacements only."""
    count = 0
    available = set(book.resources)
    suggestions = {
        (item.source, item.target): item
        for item in suggest_resource_repairs(book)
        if item.body_index is None
    }
    grouped: dict[str, dict[str, str]] = {}
    for (source, target), replacement in approved.items():
        if source not in book.resources or book.resources[source][0] != "text/css":
            raise ValueError(f"Not a CSS package resource: {source}")
        suggestion = suggestions.get((source, target))
        if suggestion is None:
            raise ValueError(f"CSS reference is not currently audited as missing: {source} -> {target}")
        if replacement not in suggestion.candidates:
            raise ValueError(f"Replacement is not an audited candidate for {source} -> {target}: {replacement}")
        if replacement not in available:
            raise ValueError(f"Replacement resource does not exist: {replacement}")
        grouped.setdefault(source, {})[target] = replacement

    for source, mapping in grouped.items():
        media, raw = book.resources[source]
        text = raw.decode("utf-8-sig")
        for old, replacement in mapping.items():
            parsed = urlsplit(old)
            rel = posixpath.relpath(replacement, posixpath.dirname(source) or ".")
            new_url = rel + (f"?{parsed.query}" if parsed.query else "") + (f"#{parsed.fragment}" if parsed.fragment else "")
            text, replaced = _rewrite_css_reference(text, old, new_url)
            count += replaced
        book.resources[source] = (media, text.encode("utf-8"))
    if count:
        book.diagnostics.append(f"Applied {count} approved CSS resource repair(s).")
    return count


def apply_content_resource_repairs(book: BookDocument, approved: dict[tuple[int, str, str], str]) -> int:
    """Apply explicit repairs to content-node resource attributes.

    Keys are (body index, exact attribute key, original URL). The replacement
    must identify an existing package resource or spine document. URL query and
    fragment are retained, and paths are written relative to the body's source
    XHTML when that provenance is available.
    """
    if not approved:
        return 0
    available = set(book.resources) | set(_spine_files(book))
    files = _spine_files(book)
    suggestions = {
        (item.body_index, item.attribute, item.target): item
        for item in suggest_resource_repairs(book)
        if item.body_index is not None
    }
    for (body_index, attr_key, old), replacement in approved.items():
        if not 0 <= body_index < len(book.bodies):
            raise ValueError(f"Invalid body index: {body_index}")
        if not old:
            raise ValueError("Original resource URL cannot be empty")
        attr_name = attr_key.rsplit("}", 1)[-1].split(":")[-1].lower()
        suggestion = suggestions.get((body_index, attr_name, old))
        if suggestion is None:
            raise ValueError(f"Content reference is not currently audited as missing: body[{body_index}] @{attr_key} -> {old}")
        if replacement not in suggestion.candidates:
            raise ValueError(f"Replacement is not an audited candidate for body[{body_index}] @{attr_key} -> {old}: {replacement}")
        if replacement not in available:
            raise ValueError(f"Replacement package resource does not exist: {replacement}")

    count = 0
    for body_index, body in enumerate(book.bodies):
        source_doc = files[body_index] if body_index < len(files) else ""
        stack = [body]
        while stack:
            node = stack.pop()
            for (approved_body, attr_key, old), replacement in approved.items():
                if approved_body != body_index:
                    continue
                parsed = urlsplit(old)
                base = posixpath.dirname(source_doc) if source_doc else "."
                rel = posixpath.relpath(replacement, base or ".")
                new_value = rel + (f"?{parsed.query}" if parsed.query else "") + (f"#{parsed.fragment}" if parsed.fragment else "")
                current_value = node.attributes.get(attr_key)
                if attr_key.rsplit("}", 1)[-1].split(":")[-1].lower() == "style":
                    if current_value is None:
                        continue
                    rewritten, replaced = _rewrite_css_reference(current_value, old, new_value)
                    if replaced:
                        node.attributes[attr_key] = rewritten
                        count += replaced
                elif attr_key.rsplit("}", 1)[-1].split(":")[-1].lower() == "srcset":
                    if current_value is None:
                        continue
                    rewritten, replaced = _rewrite_srcset_reference(current_value, old, new_value)
                    if replaced:
                        node.attributes[attr_key] = rewritten
                        count += replaced
                elif current_value == old:
                    node.attributes[attr_key] = new_value
                    count += 1
            stack.extend(reversed(node.children))
    if count:
        book.diagnostics.append(f"Applied {count} approved content resource repair(s).")
    return count


def audit_epub_file(path):
    """Import an EPUB and return its read-only resource audit and repair proposals.

    This is the shared entry point used by interactive front ends so the
    desktop and other Python clients present the same engine report.
    Returns ``(book, audit, suggestions)``; no repair is applied.
    """
    from pathlib import Path
    from ..importers.epub import import_epub

    book = import_epub(Path(path))
    report = audit_epub_resources(book)
    suggestions = suggest_resource_repairs(book)
    return book, report, suggestions



@dataclass
class ResourceUsageReport:
    """Read-only transitive resource reachability and conservative prune preview."""
    referenced_resources: list[str] = field(default_factory=list)
    unreferenced_resources: list[str] = field(default_factory=list)
    protected_resources: dict[str, str] = field(default_factory=dict)
    prune_candidates: list[str] = field(default_factory=list)
    reference_graph: dict[str, list[str]] = field(default_factory=dict)


def _resolve_available_resource(base: str, target: str, available: set[str]) -> str | None:
    """Resolve a local URL to an existing package resource, preferring exact package hrefs."""
    try:
        parsed = urlsplit(target)
    except ValueError:
        return None
    if parsed.scheme.lower() in _EXTERNAL or parsed.netloc or not parsed.path:
        return None
    path = unquote(parsed.path)
    if path in available:
        return path
    normalized = _normalize(base, target) if base else posixpath.normpath(path)
    return normalized if normalized in available else None


def _metadata_resource_paths(value, available: set[str]) -> set[str]:
    """Collect exact resource hrefs stored in importer metadata/properties."""
    found: set[str] = set()
    if isinstance(value, str):
        if value in available:
            found.add(value)
        else:
            try:
                path = unquote(urlsplit(value).path)
            except ValueError:
                return found
            if path in available:
                found.add(path)
    elif isinstance(value, dict):
        for key, item in value.items():
            # The OPF manifest enumerates every package item, while resource_usage is
            # a cached analysis result. Neither is a semantic reference; treating
            # either as one would disable unused-resource analysis.
            if isinstance(key, str) and key.casefold() in {"epub_manifest", "resource_usage"}:
                continue
            found.update(_metadata_resource_paths(key, available))
            found.update(_metadata_resource_paths(item, available))
    elif isinstance(value, (list, tuple, set)):
        for item in value:
            found.update(_metadata_resource_paths(item, available))
    return found


def analyze_resource_usage(book: BookDocument) -> ResourceUsageReport:
    """Build a transitive resource graph and safe prune preview without mutation.

    Content references seed reachability; CSS imports and url() references are
    followed transitively. Unreferenced package entries are not removed.
    """
    available = set(book.resources)
    graph: dict[str, set[str]] = {path: set() for path in available}
    roots: set[str] = set()

    for _body_index, _location, _attr, target, source_doc in _content_resource_refs(book):
        resolved = _resolve_available_resource(source_doc, target, available)
        if resolved is not None:
            roots.add(resolved)

    roots.update(_metadata_resource_paths(book.properties, available))
    if book.cover_bytes:
        roots.update(path for path, (_, data) in book.resources.items()
                     if data == book.cover_bytes)

    css_queue = [path for path in sorted(roots)
                 if book.resources[path][0].split(";", 1)[0].strip().lower() == "text/css"]
    visited_css: set[str] = set()
    while css_queue:
        css_path = css_queue.pop(0)
        if css_path in visited_css:
            continue
        visited_css.add(css_path)
        _media, raw = book.resources[css_path]
        try:
            css_text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            # Keep the unreadable stylesheet reachable; its dependencies cannot
            # be safely inferred from undecodable content.
            roots.add(css_path)
            continue
        for target in _css_refs(css_text):
            resolved = _resolve_available_resource(css_path, target, available)
            if resolved is None:
                continue
            graph[css_path].add(resolved)
            roots.add(resolved)
            if book.resources[resolved][0].split(";", 1)[0].strip().lower() == "text/css":
                css_queue.append(resolved)

    metadata_refs = _metadata_resource_paths(book.properties, available)
    protected: dict[str, str] = {}
    for path, (media, data) in book.resources.items():
        media_type = media.split(";", 1)[0].strip().lower()
        basename = posixpath.basename(path).casefold()
        if path in metadata_refs:
            protected[path] = "referenced by package metadata"
        elif book.cover_bytes and data == book.cover_bytes:
            protected[path] = "matches the imported cover payload"
        elif media_type in {"application/xhtml+xml", "application/x-dtbncx+xml", "text/html"}:
            protected[path] = "package navigation/content document"
        elif "font" in media_type or media_type in {"application/vnd.ms-opentype", "application/font-sfnt"}:
            protected[path] = "font resource retained conservatively"
        elif media_type in {"application/octet-stream", "application/zip"} or not media_type:
            protected[path] = "unknown/binary resource retained conservatively"
        elif "cover" in basename and media_type.startswith("image/"):
            protected[path] = "cover-named image retained conservatively"

    referenced = roots | set(protected)
    unreferenced = available - referenced
    candidates = unreferenced - set(protected)
    return ResourceUsageReport(
        referenced_resources=sorted(referenced),
        unreferenced_resources=sorted(unreferenced),
        protected_resources=dict(sorted(protected.items())),
        prune_candidates=sorted(candidates),
        reference_graph={path: sorted(targets) for path, targets in sorted(graph.items())},
    )


def apply_resource_pruning(book: BookDocument, approved_paths: list[str] | tuple[str, ...]) -> list[str]:
    """Remove only explicitly approved current prune candidates; never prune implicitly."""
    if not approved_paths:
        return []
    if len(set(approved_paths)) != len(approved_paths):
        raise ValueError("Duplicate resource paths in pruning approval")
    report = analyze_resource_usage(book)
    allowed = set(report.prune_candidates)
    invalid = sorted(set(approved_paths) - allowed)
    if invalid:
        raise ValueError("Resource is referenced, protected, or absent: " + ", ".join(invalid))
    for path in approved_paths:
        book.resources.pop(path)
    removed = sorted(approved_paths)
    manifest = book.properties.get("epub_manifest")
    if isinstance(manifest, list):
        removed_set = set(removed)
        def removed_href(item):
            if not isinstance(item, dict):
                return False
            try:
                return unquote(urlsplit(str(item.get("href", ""))).path) in removed_set
            except ValueError:
                return False
        book.properties["epub_manifest"] = [
            item for item in manifest if not removed_href(item)
        ]
    book.diagnostics.append(f"Removed {len(removed)} explicitly approved unused resource(s).")
    if "resource_usage" in book.properties:
        refreshed = analyze_resource_usage(book)
        book.properties["resource_usage"] = {
            "referenced_resources": refreshed.referenced_resources,
            "unreferenced_resources": refreshed.unreferenced_resources,
            "protected_resources": refreshed.protected_resources,
            "prune_candidates": refreshed.prune_candidates,
            "reference_graph": refreshed.reference_graph,
        }
    return removed
