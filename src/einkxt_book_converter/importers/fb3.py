"""Native FictionBook 3 package importer (OPC ZIP container)."""
from __future__ import annotations

import mimetypes
import posixpath
import zipfile
from io import BytesIO
from pathlib import PurePosixPath
from urllib.parse import unquote

import xml.etree.ElementTree as ET

from ..book_model import BookDocument, BookMetadata, ContentNode
from ..xml_nodes import local_name, validate_xml_depth

FB3_BODY_NS = "http://www.fictionbook.org/FictionBook3/body"
FB3_DESC_NS = "http://www.fictionbook.org/FictionBook3/description"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
MAX_MEMBERS = 10000
MAX_TOTAL = 512 * 1024 * 1024
MAX_MEMBER = 128 * 1024 * 1024


class FB3ImportError(ValueError):
    pass


def _validate(archive: zipfile.ZipFile):
    infos = archive.infolist()
    if not infos or len(infos) > MAX_MEMBERS:
        raise FB3ImportError("FB3 package has no entries or exceeds the member-count limit.")
    seen: set[str] = set()
    total = 0
    for info in infos:
        name = info.filename
        parts = name.rstrip("/").split("/")
        if (not name or name.startswith("/") or "\\" in name or "\x00" in name
                or any(p in {"", ".", ".."} for p in parts)):
            raise FB3ImportError("FB3 package contains an unsafe ZIP path.")
        key = name.rstrip("/").casefold()
        if key in seen:
            raise FB3ImportError("FB3 package contains duplicate/colliding paths.")
        seen.add(key)
        if info.flag_bits & 1:
            raise FB3ImportError("Encrypted FB3 members are unsupported.")
        if info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
            raise FB3ImportError("FB3 package uses an unsupported compression method.")
        if info.file_size > MAX_MEMBER:
            raise FB3ImportError("FB3 package member exceeds the 128 MiB limit.")
        total += info.file_size
        if total > MAX_TOTAL:
            raise FB3ImportError("FB3 package exceeds the 512 MiB expanded-size limit.")
        if info.file_size and (not info.compress_size or info.file_size / info.compress_size > 1000):
            raise FB3ImportError("FB3 package member exceeds the expansion-ratio limit.")
        mode = (info.external_attr >> 16) & 0xFFFF
        if mode and (mode & 0o170000) == 0o120000:
            raise FB3ImportError("Symbolic links are not allowed in FB3 packages.")
    return infos


def _safe_target(target: str) -> str:
    target = unquote(target.strip())
    if "\\" in target or "\x00" in target:
        raise FB3ImportError("Unsafe FB3 relationship target.")
    target = target.lstrip("/")
    normalized = posixpath.normpath(target)
    if normalized in {"", ".", ".."} or normalized.startswith("../") or normalized.startswith("/"):
        raise FB3ImportError("FB3 relationship escapes package root.")
    return normalized

def _resolve_target(target: str, source_part: str) -> str:
    """Resolve an OPC relationship target relative to its source part."""
    decoded = unquote(target.strip())
    if not decoded or "\\" in decoded or "\x00" in decoded:
        raise FB3ImportError("Unsafe FB3 relationship target.")
    if decoded.startswith("/"):
        return _safe_target(decoded)
    return _safe_target(posixpath.join(posixpath.dirname(source_part), decoded))


def _source_part_from_relationships(rels_path: str) -> str:
    parent, name = posixpath.split(rels_path)
    if posixpath.basename(parent) != "_rels" or not name.endswith(".rels"):
        raise FB3ImportError("Invalid FB3 relationships part path.")
    return posixpath.join(posixpath.dirname(parent), name[:-5])


def _relationships_for_part(part: str) -> str:
    directory, name = posixpath.split(part)
    return posixpath.join(directory, "_rels", name + ".rels")


def _parse(data: bytes, label: str) -> ET.Element:
    try:
        root = ET.fromstring(data)
        validate_xml_depth(root)
        return root
    except ET.ParseError as exc:
        raise FB3ImportError(f"Invalid FB3 XML in {label}: {exc}") from exc
    except ValueError as exc:
        raise FB3ImportError(f"Invalid FB3 XML in {label}: {exc}") from exc


def _text(element: ET.Element | None) -> str:
    return "".join(element.itertext()).strip() if element is not None else ""


def _child(parent: ET.Element | None, name: str):
    if parent is None:
        return None
    return next((e for e in parent.iter() if local_name(e.tag) == name), None)


def _relationship_map(archive: zipfile.ZipFile, infos, suffix: str) -> dict[str, str]:
    candidates = [i.filename for i in infos if i.filename.lower().endswith(suffix.lower())]
    if not candidates:
        return {}
    # Prefer the canonical FB3 package path; tolerate a single root-level relation part.
    path = next((p for p in candidates if p.lower() == "fb3/_rels/body.xml.rels"), candidates[0])
    root = _parse(archive.read(path), path)
    result = {}
    for rel in root:
        if local_name(rel.tag) != "Relationship":
            continue
        rel_type = rel.attrib.get("Type", "")
        if "image" not in rel_type.lower():
            continue
        rel_id, target = rel.attrib.get("Id"), rel.attrib.get("Target")
        if rel_id and target:
            result[rel_id] = _safe_target(target)
    return result


def _find_part(infos, part: str) -> str:
    names = [i.filename for i in infos if not i.is_dir()]
    wanted = part.lower()
    found = [name for name in names if name.lower().endswith(wanted)]
    if not found:
        raise FB3ImportError(f"FB3 package is missing {part}.")
    canonical = [name for name in found if name.lower() == wanted]
    if len(canonical) == 1:
        return canonical[0]
    if len(found) != 1:
        raise FB3ImportError(f"FB3 package has ambiguous {part} parts.")
    return found[0]


def _relationship_part(infos, suffix: str) -> str | None:
    candidates = [i.filename for i in infos if i.filename.lower().endswith(suffix.lower())]
    if len(candidates) > 1:
        raise FB3ImportError(f"FB3 package has ambiguous relationship parts: {suffix}.")
    return candidates[0] if candidates else None


def _read_relationships(archive: zipfile.ZipFile, path: str):
    root = _parse(archive.read(path), path)
    if local_name(root.tag) != "Relationships":
        raise FB3ImportError(f"Invalid FB3 relationships root in {path}.")
    seen_ids: set[str] = set()
    for rel in root:
        if local_name(rel.tag) != "Relationship":
            continue
        rel_id = rel.attrib.get("Id", "")
        if not rel_id or rel_id in seen_ids:
            raise FB3ImportError(f"FB3 relationship IDs are missing or duplicated in {path}.")
        seen_ids.add(rel_id)
        if not rel.attrib.get("Type") or not rel.attrib.get("Target"):
            raise FB3ImportError(f"FB3 relationship is missing Type or Target in {path}.")
        target_mode = rel.attrib.get("TargetMode", "Internal").lower()
        if target_mode not in {"internal", "external"}:
            raise FB3ImportError(f"FB3 relationship has an invalid TargetMode in {path}.")
    return root


def _package_media_types(archive: zipfile.ZipFile, names: set[str]):
    overrides, defaults = {}, {}
    if "[Content_Types].xml" not in names:
        return overrides, defaults
    root = _parse(archive.read("[Content_Types].xml"), "[Content_Types].xml")
    if local_name(root.tag) != "Types":
        raise FB3ImportError("Invalid FB3 content types root.")
    for element in root:
        kind = local_name(element.tag)
        media = element.attrib.get("ContentType", "").strip().lower()
        if kind == "Override" and element.attrib.get("PartName") and media:
            overrides[_safe_target(element.attrib["PartName"])] = media
        elif kind == "Default" and element.attrib.get("Extension") and media:
            defaults[element.attrib["Extension"].lower()] = media
    return overrides, defaults

def _load_package(payload: bytes, source_format: str, _depth: int = 0) -> BookDocument:
    if _depth >= 3:
        raise FB3ImportError("FB3 nested package depth exceeds the limit.")
    try:
        archive = zipfile.ZipFile(BytesIO(payload))
    except (OSError, zipfile.BadZipFile) as exc:
        raise FB3ImportError(f"Invalid FB3 ZIP container: {exc}") from exc
    with archive:
        infos = _validate(archive)
        names = {i.filename for i in infos}
        # A .fb3.zip is commonly a ZIP wrapper around one .fb3 package.
        if "_rels/.rels" not in names and "fb3/body.xml" not in names and not any(n.endswith("/fb3/body.xml") for n in names):
            nested = [i for i in infos if not i.is_dir() and i.filename.lower().endswith(".fb3")]
            if len(nested) == 1:
                nested_bytes = archive.read(nested[0])
                return _load_package(nested_bytes, "fb3.zip", _depth + 1)
        description_path = None
        if "_rels/.rels" in names:
            for rel in _read_relationships(archive, "_rels/.rels"):
                if (local_name(rel.tag) == "Relationship"
                        and rel.attrib.get("Type", "").rstrip("/").rsplit("/", 1)[-1].lower() == "book"
                        and rel.attrib.get("TargetMode", "").lower() != "external"):
                    if description_path is not None:
                        raise FB3ImportError("FB3 package has ambiguous Book relationships.")
                    description_path = _resolve_target(rel.attrib.get("Target", ""), "")
                    if description_path not in names:
                        raise FB3ImportError(f"FB3 description relationship target is missing: {description_path}.")
        description_path = description_path or _find_part(infos, "fb3/description.xml")
        description_root = _parse(archive.read(description_path), description_path)
        body_path = None

        # Resolve OPC relationship targets relative to their source parts.
        rels_path = _relationship_part(infos, _relationships_for_part(description_path))
        if rels_path:
            rel_root = _read_relationships(archive, rels_path)
            source_part = _source_part_from_relationships(rels_path)
            for rel in rel_root:
                if (local_name(rel.tag) == "Relationship"
                        and rel.attrib.get("Type", "").rstrip("/").rsplit("/", 1)[-1].lower() == "body"
                        and rel.attrib.get("TargetMode", "").lower() != "external"):
                    if body_path is not None:
                        raise FB3ImportError("FB3 package has ambiguous body relationships.")
                    body_path = _resolve_target(rel.attrib.get("Target", ""), source_part)
                    if body_path not in names:
                        raise FB3ImportError(f"FB3 body relationship target is missing: {body_path}.")
        body_path = body_path or _find_part(infos, "fb3/body.xml")
        body_root = _parse(archive.read(body_path), body_path)
        if local_name(body_root.tag) != "fb3-body" or local_name(description_root.tag) != "fb3-description":
            raise FB3ImportError("FB3 body/description root element is invalid.")

        image_relations = {}
        rels_path = _relationship_part(infos, _relationships_for_part(body_path))
        if rels_path:
            rel_root = _read_relationships(archive, rels_path)
            source_part = _source_part_from_relationships(rels_path)
            for rel in rel_root:
                if (local_name(rel.tag) == "Relationship"
                        and "image" in rel.attrib.get("Type", "").lower()
                        and rel.attrib.get("TargetMode", "").lower() != "external"):
                    rid, target = rel.attrib.get("Id"), rel.attrib.get("Target")
                    if rid and target:
                        resolved_target = _resolve_target(target, source_part)
                        if resolved_target not in names:
                            raise FB3ImportError(f"FB3 image relationship target is missing: {resolved_target}.")
                        image_relations[rid] = resolved_target

        title_node = _child(description_root, "title")
        title = _text(_child(title_node, "main")) or _text(title_node)
        metadata = BookMetadata(title=title, language=_text(_child(description_root, "lang")))
        relations = _child(description_root, "fb3-relations")
        if relations is not None:
            for subject in relations:
                if local_name(subject.tag) != "subject" or subject.attrib.get("link") != "author":
                    continue
                parts = [_text(_child(subject, key)) for key in ("first-name", "middle-name", "last-name")]
                author = " ".join(p for p in parts if p).strip() or _text(_child(_child(subject, "title"), "main"))
                if author:
                    metadata.authors.append(author)
        classification = _child(description_root, "fb3-classification")
        if classification is not None:
            metadata.subjects.extend(_text(e) for e in classification if local_name(e.tag) == "subject" and _text(e))
        annotation = _child(description_root, "annotation")
        metadata.description = " ".join(" ".join(_text(p).split()) for p in (annotation if annotation is not None else ()) if local_name(p.tag) == "p")
        written = _child(description_root, "written")
        metadata.date = _text(_child(written, "date"))
        metadata.publisher = _text(_child(_child(description_root, "paper-publish-info"), "title"))
        document_info = _child(description_root, "document-info")
        document_id = document_info.attrib.get("id", "") if document_info is not None else ""
        if not document_id and document_info is not None:
            document_id = _text(_child(document_info, "id"))
        if document_id:
            metadata.identifiers.append(document_id)
        doc = BookDocument(metadata=metadata, source_format=source_format)
        doc.properties["fb3_package_parts"] = [i.filename for i in infos]
        media_overrides, media_defaults = _package_media_types(archive, names)

        def media_for(target):
            extension = posixpath.splitext(target)[1].lstrip(".").lower()
            return (media_overrides.get(target) or media_defaults.get(extension)
                    or mimetypes.guess_type(target)[0] or "application/octet-stream")

        cover_ids = {
            element.attrib.get("id", "")
            for element in description_root.iter()
            if (local_name(element.tag) == "object" and element.attrib.get("link", "").lower() == "cover"
                and element.attrib.get("id"))
        }
        # Retain all declared image resources, including cover art and
        # alternate-resolution images that the body does not reference.
        for relation_id, target in image_relations.items():
            if target not in names:
                continue
            if target not in doc.resources:
                doc.resources[target] = (media_for(target), archive.read(target))
            media, data = doc.resources[target]
            if relation_id in cover_ids and not doc.cover_bytes:
                doc.cover_bytes, doc.cover_media_type = data, media
        if not doc.cover_bytes and not cover_ids:
            for target, (media, data) in doc.resources.items():
                if posixpath.basename(target).lower() in {"cover.jpg", "cover.jpeg", "cover.png"}:
                    doc.cover_bytes, doc.cover_media_type = data, media
                    break

        def clone(element: ET.Element) -> ContentNode:
            tag = local_name(element.tag)
            attrs = {local_name(k): v for k, v in element.attrib.items()}
            if tag in {"img", "image"}:
                source = attrs.get("src") or attrs.get("href") or attrs.get("id") or ""
                relation_key = source[1:] if source.startswith("#") else source
                target = image_relations.get(relation_key, source)
                if target:
                    attrs["src"] = target
                    if target in names and target not in doc.resources:
                        payload_data = archive.read(target)
                        media = media_for(target)
                        doc.resources[target] = (media, payload_data)
            return ContentNode(tag=tag, text=element.text, tail=element.tail, attributes=attrs,
                              children=[clone(child) for child in list(element)])

        body = ContentNode(tag="body", attributes={local_name(k): v for k, v in body_root.attrib.items()},
                           text=body_root.text, tail=body_root.tail,
                           children=[clone(child) for child in list(body_root)])
        from .fb2 import normalize_fictionbook_node, promote_fictionbook_notes, restore_fb2_lists
        normalize_fictionbook_node(body)
        restore_ids = {}
        doc.bodies.append(restore_fb2_lists(body, restore_ids))
        promote_fictionbook_notes(doc)
        if restore_ids:
            for node in doc.walk():
                href = node.attributes.get("href", "")
                if href.startswith("#") and href[1:] in restore_ids:
                    node.attributes["href"] = "#" + restore_ids[href[1:]]
        return doc


def import_fb3(path) -> BookDocument:
    """Import FB3 or FB3.zip. Never extract archive paths to the filesystem."""
    from pathlib import Path

    path = Path(path)
    try:
        source_size = path.stat().st_size
    except OSError as exc:
        raise FB3ImportError("Cannot read FB3 source file.") from exc
    if source_size > MAX_TOTAL:
        raise FB3ImportError("FB3 input exceeds the 512 MiB limit.")
    try:
        with path.open("rb") as source:
            payload = source.read(MAX_TOTAL + 1)
    except OSError as exc:
        raise FB3ImportError("Cannot read FB3 source file.") from exc
    if len(payload) > MAX_TOTAL:
        raise FB3ImportError("FB3 input exceeds the 512 MiB limit.")
    return _load_package(payload, "fb3")
