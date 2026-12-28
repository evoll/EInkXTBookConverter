from __future__ import annotations

import re
from pathlib import Path

from ..book_model import BookDocument, ContentNode
from ..xml_nodes import local_name


EPUB_SUFFIXES = {".epub", ".epub2", ".epub3", ".kepub"}
FB2_SUFFIXES = {".fb2"}
FB3_SUFFIXES = {".fb3"}
KINDLE_SUFFIXES = {".mobi", ".azw", ".azw3", ".azw8"}
LIST_FIELDS = {"authors", "identifiers", "subjects"}
DC_FIELDS = {
    "title": "title", "authors": "creator", "language": "language",
    "identifiers": "identifier", "subjects": "subject", "description": "description",
    "publisher": "publisher", "date": "date", "rights": "rights",
}
SERIES_FIELDS = {"series", "series_index"}
EDITABLE_FIELDS = DC_FIELDS.keys() | SERIES_FIELDS
_DC_NAMESPACE = "{http://purl.org/dc/elements/1.1/}"
_INVALID_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _edit_text(value: object, limit: int) -> str:
    if not isinstance(value, str) or len(value) > limit or _INVALID_XML.search(value):
        raise ValueError(f"Metadata values must be valid XML text of up to {limit} characters.")
    return value.strip()


def validate_metadata_overrides(values: object) -> dict[str, str | list[str]]:
    if not isinstance(values, dict) or values.keys() - EDITABLE_FIELDS:
        raise ValueError("Invalid metadata override fields.")
    fields = {}
    for field, value in values.items():
        if field in LIST_FIELDS:
            if not isinstance(value, list) or len(value) > 100:
                raise ValueError(f"Metadata field {field} must contain at most 100 text entries.")
            fields[field] = [text for item in value if (text := _edit_text(item, 2048))]
        else:
            fields[field] = _edit_text(value, 20000 if field == "description" else 2048)
    if index := fields.get("series_index"):
        if not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?", index):
            raise ValueError("The series index must be a number.")
    return fields


def supports_metadata_overrides(destination: Path, backend: str) -> bool:
    name = destination.name.lower()
    return backend != "calibre" and (
        destination.suffix.lower() in EPUB_SUFFIXES
        or destination.suffix.lower() in FB2_SUFFIXES
        or name.endswith(".fb2.zip")
        or destination.suffix.lower() in FB3_SUFFIXES
        or name.endswith(".fb3.zip")
        or destination.suffix.lower() in KINDLE_SUFFIXES
    )


def unsupported_metadata_override_fields(destination: Path, fields: set[str]) -> set[str]:
    name = destination.name.lower()
    suffix = destination.suffix.lower()
    is_fb3 = suffix in FB3_SUFFIXES or name.endswith(".fb3.zip")
    is_kindle = suffix in KINDLE_SUFFIXES
    return (fields & (SERIES_FIELDS | {"rights"}) if is_kindle else
            fields & SERIES_FIELDS if is_fb3 else set())


def _series_nodes(metadata: ContentNode) -> tuple[list[ContentNode], dict[str, str]]:
    meta = [node for node in metadata.children if local_name(node.tag) == "meta"]
    series_ids = {
        node.attributes.get("refines", "")[1:]
        for node in meta
        if node.attributes.get("property") == "collection-type"
        and (node.text or "").strip().lower() == "series"
        and node.attributes.get("refines", "").startswith("#")
    }
    positions = {
        node.attributes.get("refines", "")[1:]: (node.text or "").strip()
        for node in meta
        if node.attributes.get("property") == "group-position"
        and node.attributes.get("refines", "").startswith("#")
    }
    return [
        node for node in meta
        if node.attributes.get("property") == "belongs-to-collection"
        and node.attributes.get("id") in series_ids
    ], positions


def read_epub_series(metadata: ContentNode) -> tuple[str, str]:
    collections, positions = _series_nodes(metadata)
    for collection in collections:
        if name := (collection.text or "").strip():
            return name, positions.get(collection.attributes["id"], "")
    legacy = {
        node.attributes.get("name"): node.attributes.get("content", "").strip()
        for node in metadata.children if local_name(node.tag) == "meta"
    }
    return legacy.get("calibre:series", ""), legacy.get("calibre:series_index", "")


def _remove_epub_metadata(metadata: ContentNode, overrides: dict) -> None:
    edited_nodes = {_DC_NAMESPACE + DC_FIELDS[field] for field in overrides.keys() & DC_FIELDS.keys()}
    removed = {id(node) for node in metadata.children if node.tag in edited_nodes}
    if overrides.keys() & SERIES_FIELDS:
        collections, _positions = _series_nodes(metadata)
        removed.update(id(node) for node in collections)
        removed.update(
            id(node) for node in metadata.children
            if local_name(node.tag) == "meta"
            and node.attributes.get("name") in {"calibre:series", "calibre:series_index"}
        )
    pending = [
        "#" + node.attributes["id"]
        for node in metadata.children if id(node) in removed and node.attributes.get("id")
    ]
    # EPUB metadata refinements may themselves carry IDs and be refined.
    refinements: dict[str, list[ContentNode]] = {}
    for node in metadata.children:
        if target := node.attributes.get("refines"):
            refinements.setdefault(target, []).append(node)
    while pending:
        for node in refinements.get(pending.pop(), ()):
            if id(node) not in removed:
                removed.add(id(node))
                if uid := node.attributes.get("id"):
                    pending.append("#" + uid)
    metadata.children = [node for node in metadata.children if id(node) not in removed]


def apply_metadata_overrides(book: BookDocument, overrides: dict[str, str | list[str]]) -> None:
    for field, value in overrides.items():
        setattr(book.metadata, field, value.copy() if isinstance(value, list) else value)
    if "title" in overrides:
        book.properties.pop("title_inferred_from_filename", None)
    if overrides.get("series_index") and not book.metadata.series:
        raise ValueError("A series index requires a series name.")
    if "series" in overrides and not book.metadata.series:
        book.metadata.series_index = ""
    if "title" in overrides and not book.metadata.title:
        book.metadata.title = "Untitled"
    if "language" in overrides and not book.metadata.language:
        book.metadata.language = "und"
    if metadata := book.properties.get("epub_metadata_xml"):
        _remove_epub_metadata(metadata, overrides)
    # FB2 export otherwise reuses its lossless source <description> subtree,
    # which would silently discard edits held in the normalized metadata model.
    if book.source_format.lower().startswith("fb2"):
        book.source_metadata_tree = None
