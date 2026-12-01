"""Apply explicit content-preservation choices before native export."""
from __future__ import annotations

import re
from ..book_model import BookDocument, ContentNode


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1].lower()


def _role(node: ContentNode) -> str:
    return " ".join(
        value for key, value in node.attributes.items()
        if _local(key) in {"type", "role", "rel"}
    ).lower()


def _is_font(href: str, media: str) -> bool:
    media = (media or "").lower().split(";", 1)[0].strip()
    suffix = href.lower().split("?", 1)[0].split("#", 1)[0]
    return (
        media.startswith("font/")
        or media in {
            "application/font-woff", "application/font-woff2",
            "application/vnd.ms-opentype", "application/vnd.ms-fontobject",
            "application/font-sfnt", "application/x-font-ttf",
            "application/x-font-truetype", "application/x-font-opentype",
        }
        or suffix.endswith((".ttf", ".otf", ".woff", ".woff2", ".eot", ".pfa", ".pfb"))
    )


def _strip_font_faces(css: bytes) -> bytes:
    text = css.decode("utf-8", errors="replace")
    text = re.sub(r"@font-face\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", "", text, flags=re.I)
    return text.encode("utf-8")


def _remove_note_nodes(nodes: list[ContentNode], note_ids: set[str]) -> list[ContentNode]:
    kept = []
    for node in nodes:
        ident = next((value for key, value in node.attributes.items() if _local(key) == "id"), "")
        role = _role(node)
        if ident in note_ids or any(token in role for token in ("footnote", "endnote")):
            continue
        node.children = _remove_note_nodes(node.children, note_ids)
        kept.append(node)
    return kept


def apply_preservation_options(book: BookDocument, options) -> BookDocument:
    """Apply non-destructive defaults and explicit removal policies to a book."""
    if not getattr(options, "preserve_metadata", True):
        # Title and language remain as the minimum useful publication identity.
        book.metadata.authors = []
        book.metadata.identifiers = []
        book.metadata.subjects = []
        book.metadata.description = ""
        book.metadata.publisher = ""
        book.metadata.date = ""
        book.metadata.series = ""
        book.metadata.series_index = ""
        book.source_metadata_tree = None
        for key in (
            "epub_metadata_xml", "epub_metadata_attributes",
            "epub_package_attributes", "epub_uid", "epub_guide_entries",
        ):
            book.properties.pop(key, None)

    if not getattr(options, "preserve_cover", True):
        book.cover_bytes = None
        book.cover_media_type = None
        manifest = book.properties.get("epub_manifest")
        if isinstance(manifest, list):
            for item in manifest:
                properties = [p for p in str(item.get("properties") or "").split() if p != "cover-image"]
                item["properties"] = " ".join(properties)
        metadata = book.properties.get("epub_metadata_xml")
        if isinstance(metadata, ContentNode):
            def strip_cover_meta(node: ContentNode) -> None:
                node.children = [
                    child for child in node.children
                    if not (_local(child.tag) == "meta" and child.attributes.get("name", "").lower() == "cover")
                ]
                for child in node.children:
                    strip_cover_meta(child)
            strip_cover_meta(metadata)

    if not getattr(options, "preserve_styles", True):
        book.resources = {
            href: (media, data) for href, (media, data) in book.resources.items()
            if (media or "").lower().split(";", 1)[0].strip() != "text/css"
            and not href.lower().split("?", 1)[0].endswith(".css")
        }
        for node in book.walk():
            node.attributes = {
                key: value for key, value in node.attributes.items()
                if _local(key) != "style"
            }
            node.children = [child for child in node.children if _local(child.tag) != "style"]

    if not getattr(options, "embed_fonts", False):
        filtered = {}
        for href, (media, data) in book.resources.items():
            if _is_font(href, media):
                continue
            if (media or "").lower().split(";", 1)[0].strip() == "text/css":
                data = _strip_font_faces(data)
            filtered[href] = (media, data)
        book.resources = filtered

    if not getattr(options, "preserve_footnotes", True):
        from .footnote_semantics import inspect_footnotes
        report = inspect_footnotes(book)
        for body in book.bodies:
            body.children = _remove_note_nodes(body.children, report.note_ids)
        for node in book.walk():
            role = _role(node)
            href_key = next((key for key in node.attributes if _local(key) == "href"), None)
            href = node.attributes.get(href_key, "") if href_key else ""
            targets_removed_note = href.startswith("#") and href[1:] in report.note_ids
            if "noteref" in role or "doc-noteref" in role or "backlink" in role or targets_removed_note:
                if _local(node.tag) == "a":
                    node.tag = "span"
                node.attributes = {
                    key: value for key, value in node.attributes.items()
                    if _local(key) not in {"href", "id", "type", "role", "rel"}
                }

    if not getattr(options, "preserve_internal_links", True):
        protected_note_ids = set()
        if getattr(options, "preserve_footnotes", True):
            from .footnote_semantics import inspect_footnotes
            protected_note_ids = inspect_footnotes(book).note_ids
        for node in book.walk():
            if _local(node.tag) != "a":
                continue
            role = _role(node)
            if getattr(options, "preserve_footnotes", True) and (
                "noteref" in role or "doc-noteref" in role or "backlink" in role
            ):
                continue
            href_key = next((key for key in node.attributes if _local(key) == "href"), None)
            if href_key is None:
                continue
            href = node.attributes[href_key].strip()
            resource_path = href.split("#", 1)[0].split("?", 1)[0].lstrip("./")
            if resource_path in book.resources:
                continue
            extension = resource_path.rsplit(".", 1)[-1].lower() if "." in resource_path else ""
            if extension and extension not in {"xhtml", "html", "htm"}:
                continue
            if href.startswith("#") and href[1:] in protected_note_ids:
                continue
            if not href or href.startswith("#") or not re.match(
                r"^(?:[a-z][a-z0-9+.-]*:|//)", href, flags=re.I
            ):
                node.attributes.pop(href_key, None)

    return book
