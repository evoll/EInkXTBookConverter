"""Resolve document-scoped links in EPUB spines and prepare single-document exports."""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from dataclasses import dataclass, field, replace
import posixpath
from urllib.parse import unquote, urlsplit

from ..book_model import BookDocument, ContentNode


def _walk(node: ContentNode):
    yield node
    for child in node.children:
        yield from _walk(child)


def _paths(book: BookDocument) -> list[str]:
    paths = book.properties.get("epub_spine_files", [])
    if len(paths) != len(book.bodies):
        return [""] * len(book.bodies)
    return [posixpath.normpath(unquote(urlsplit(p).path)) for p in paths]


def _href(node: ContentNode) -> tuple[str, str] | None:
    if node.tag.rsplit("}", 1)[-1].split(":")[-1].lower() != "a":
        return None
    for key, value in node.attributes.items():
        if key.rsplit("}", 1)[-1].split(":")[-1].lower() == "href":
            return key, value
    return None


@dataclass
class ScopedLinkReport:
    internal: int = 0
    resolved: int = 0
    missing: list[str] = field(default_factory=list)
    ambiguous: list[str] = field(default_factory=list)
    duplicate_ids: int = 0


def audit_scoped_links(book: BookDocument) -> ScopedLinkReport:
    """Check links against their source document before falling back to unique global IDs."""
    paths = _paths(book)
    path_indices = {path: i for i, path in enumerate(paths) if path}
    ids = [Counter(n.attributes["id"] for n in _walk(body) if n.attributes.get("id"))
           for body in book.bodies]
    global_ids = sum(ids, Counter())
    report = ScopedLinkReport(duplicate_ids=sum(v - 1 for counts in ids for v in counts.values() if v > 1))
    for index, body in enumerate(book.bodies):
        for node in _walk(body):
            link = _href(node)
            if not link:
                continue
            value = link[1]
            try:
                parsed = urlsplit(value)
            except ValueError:
                report.missing.append(value)
                continue
            if parsed.scheme or parsed.netloc or value.startswith("//") or not value:
                continue
            fragment = unquote(parsed.fragment)
            if not fragment and not parsed.path:
                continue
            report.internal += 1
            if parsed.path:
                path = posixpath.normpath(posixpath.join(posixpath.dirname(paths[index]), unquote(parsed.path)))
                target_index = path_indices.get(path)
                count = (ids[target_index][fragment] if fragment else 1) if target_index is not None else 0
            elif ids[index][fragment]:
                count = ids[index][fragment]
            else:
                count = 0 if paths[index] else global_ids[fragment]
            if count == 1:
                report.resolved += 1
            elif count > 1:
                report.ambiguous.append(value)
            else:
                report.missing.append(value)
    return report


def prepare_single_document_links(book: BookDocument) -> BookDocument:
    """Copy an EPUB spine before flattening and rewrite only confirmed spine fragment links.

    EPUB IDs are document-scoped. The first occurrence keeps its ID and later
    occurrences receive collision-free IDs. Non-spine links remain untouched.
    """
    paths = _paths(book)
    if not any(paths):
        return book
    result = replace(book, bodies=deepcopy(book.bodies), diagnostics=list(book.diagnostics))
    path_indices = {path: i for i, path in enumerate(paths) if path}
    reserved = {n.attributes["id"] for n in result.walk() if n.attributes.get("id")}
    mapped: list[dict[str, str]] = []
    used: set[str] = set()
    for index, body in enumerate(result.bodies):
        local: dict[str, str] = {}
        for node in _walk(body):
            ident = node.attributes.get("id")
            if not ident:
                continue
            if ident in local:
                # Duplicate IDs within a single source document are ambiguous.
                continue
            new = ident
            if ident in used:
                suffix = 1
                while f"einkxt-spine-{index + 1}-{suffix}" in reserved:
                    suffix += 1
                new = f"einkxt-spine-{index + 1}-{suffix}"
                reserved.add(new)
                node.attributes["id"] = new
            local[ident] = new
            used.add(new)
        mapped.append(local)
    starts: dict[int, str] = {}
    for index, body in enumerate(result.bodies):
        for node in _walk(body):
            link = _href(node)
            if not link:
                continue
            key, value = link
            try:
                parsed = urlsplit(value)
            except ValueError:
                continue
            if parsed.scheme or parsed.netloc:
                continue
            target_index = index
            if parsed.path:
                path = posixpath.normpath(posixpath.join(posixpath.dirname(paths[index]), unquote(parsed.path)))
                target_index = path_indices.get(path)
            if target_index is None:
                continue
            if not parsed.fragment:
                if not parsed.path:
                    continue
                if target_index not in starts:
                    candidate = f"einkxt-spine-start-{target_index + 1}"
                    while candidate in reserved:
                        candidate += "-x"
                    reserved.add(candidate)
                    starts[target_index] = candidate
                    result.bodies[target_index].children.insert(0, ContentNode("p", attributes={"id": candidate}))
                node.attributes[key] = "#" + starts[target_index]
                continue
            target = mapped[target_index].get(unquote(parsed.fragment))
            if target:
                node.attributes[key] = "#" + target
    return result
