"""Conservative active-content filtering for Markdown-derived HTML nodes.

The native parser intentionally retains ordinary raw HTML, but conversion into
EPUB/FB2 must not carry executable URL schemes or event-handler attributes.
This module is a sanitizer for the semantic tree, not a general-purpose HTML
browser sanitizer.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

from ..book_model import BookDocument, ContentNode

_ALLOWED_SCHEMES = {"http", "https", "mailto", "tel", "ftp"}
_URL_ATTRIBUTES = {
    "href", "src", "xlink:href", "poster", "data", "action", "formaction",
    "cite", "background", "longdesc", "manifest",
}
_RASTER_DATA_MIME = {"image/png", "image/jpeg", "image/gif", "image/webp", "image/avif", "image/bmp"}
_CONTROL_OR_SPACE = re.compile(r"[\x00-\x20\x7f]+")
_ACTIVE_ELEMENTS = {
    "script", "iframe", "frame", "frameset", "object", "embed", "applet",
    "portal", "foreignobject", "style",
}
_ACTIVE_INLINE_RE = re.compile(
    r"(?is)<\s*(script|iframe|frame|frameset|object|embed|applet|portal|foreignobject|style)\b[^>]*>.*?(?:<\s*/\s*\1\s*>|$)"
)
_UNSAFE_STYLE = re.compile(
    r"(?:expression\s*\(|@import\b|-moz-binding\s*:|behavior\s*:|"
    r"url\s*\(\s*['\"]?\s*(?:javascript|vbscript|data|blob|file|filesystem):)",
    re.IGNORECASE,
)


def _scheme(value: str) -> str:
    """Detect a scheme after removing ASCII controls browsers ignore in URLs."""
    normalized = _CONTROL_OR_SPACE.sub("", value).strip()
    match = re.match(r"^([A-Za-z][A-Za-z0-9+.-]*):", normalized)
    return match.group(1).lower() if match else ""


def _safe_url(value: str, *, tag: str, attr: str) -> bool:
    cleaned = value.strip()
    scheme = _scheme(cleaned)
    if not scheme:
        return True  # relative paths, fragments, and protocol-relative URLs
    if scheme in _ALLOWED_SCHEMES:
        return True
    if scheme == "data" and tag == "img" and attr == "src":
        match = re.match(r"(?is)^data:([^;,]+)(?:;[^,]*)?,", cleaned)
        return bool(match and match.group(1).lower() in _RASTER_DATA_MIME)
    return False


def is_unsafe_link_target(value: str) -> bool:
    """Return true for a URL scheme not allowed in Markdown destinations."""
    scheme = _scheme(value)
    if not scheme or scheme in _ALLOWED_SCHEMES:
        return False
    if scheme == "data":
        match = re.match(r"(?is)^data:([^;,]+)(?:;[^,]*)?,", value.strip())
        return not (match and match.group(1).lower() in _RASTER_DATA_MIME)
    return True


def sanitize_markdown_tree(book: BookDocument) -> int:
    """Remove active HTML attributes and unsafe URLs; append user-visible diagnostics.

    Returns the number of removed attributes. Content text and ordinary safe
    links are retained. The routine is idempotent.
    """
    removed = 0
    reported: set[tuple[str, str, str]] = set()

    def report(tag: str, name: str, reason: str) -> None:
        key = (tag, name, reason)
        if key not in reported:
            reported.add(key)
            book.diagnostics.append(
                f"Markdown HTML sanitizer removed {name!r} from <{tag}> ({reason})."
            )

    def remove_active_subtrees(parent: ContentNode) -> None:
        nonlocal removed
        retained: list[ContentNode] = []
        for child in parent.children:
            tag = child.tag.rsplit("}", 1)[-1].lower()
            if tag in _ACTIVE_ELEMENTS:
                removed += 1
                report(tag, "element", "active HTML element and its contents")
                # Preserve only text following the removed element, not its
                # potentially executable or misleading descendant content.
                if child.tail:
                    if retained:
                        retained[-1].tail = (retained[-1].tail or "") + child.tail
                    else:
                        parent.text = (parent.text or "") + child.tail
                continue
            remove_active_subtrees(child)
            retained.append(child)
        parent.children = retained

    for body in book.bodies:
        remove_active_subtrees(body)
    for node in book.walk():
        tag = node.tag.rsplit("}", 1)[-1].lower()
        for field_name in ("text", "tail"):
            raw = getattr(node, field_name)
            if raw and _ACTIVE_INLINE_RE.search(raw):
                def replace_active(match):
                    nonlocal removed
                    removed += 1
                    active_tag = match.group(1).lower()
                    report(active_tag, "element", "active HTML element and its contents")
                    return ""
                setattr(node, field_name, _ACTIVE_INLINE_RE.sub(replace_active, raw))
        for original_name in list(node.attributes):
            name = original_name.rsplit("}", 1)[-1].lower()
            value = str(node.attributes[original_name])
            reason = ""
            if name.startswith("on") and len(name) > 2 and name[2].isalpha():
                reason = "event-handler attribute"
            elif name in {"srcdoc", "srcset", "ping", "action", "formaction"}:
                reason = "active or multi-URL HTML attribute"
            elif name == "style" and _UNSAFE_STYLE.search(value):
                reason = "unsafe inline CSS"
            elif name in _URL_ATTRIBUTES and not _safe_url(value, tag=tag, attr=name):
                reason = "unsafe URL scheme"
            elif tag == "meta" and name == "http-equiv" and value.strip().lower() == "refresh":
                reason = "meta refresh"
            elif tag == "base" and name == "href":
                reason = "base URL changes document resource resolution"
            if not reason:
                continue
            del node.attributes[original_name]
            removed += 1
            report(tag, name, reason)
    return removed
