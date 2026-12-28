"""Minimal OPC-compatible FictionBook 3 package exporter."""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import mimetypes
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from io import BytesIO

from ..exporters.fb2 import export_fb2
from ..xml_nodes import local_name

FB2_NS = "http://www.gribuser.ru/xml/fictionbook/2.0"
FB3_BODY_NS = "http://www.fictionbook.org/FictionBook3/body"
FB3_DESC_NS = "http://www.fictionbook.org/FictionBook3/description"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CONTENT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
XHTML_LINK = "{http://www.w3.org/1999/xlink}href"
IMAGE_REL = "http://www.fictionbook.org/FictionBook3/relationships/image"


def _q(namespace: str, name: str) -> str:
    return f"{{{namespace}}}{name}"


def _serialize(root: ET.Element) -> bytes:
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _make_fb3(book) -> bytes:
    with tempfile.TemporaryDirectory(prefix="einkxt-fb3-export-") as directory:
        fb2_path = Path(directory) / "intermediate.fb2"
        export_fb2(book, fb2_path)
        root = ET.parse(fb2_path).getroot()
    description = next((e for e in root if local_name(e.tag) == "description"), None)
    source_bodies = [e for e in root if local_name(e.tag) == "body"]
    title_info = next((e for e in description if local_name(e.tag) == "title-info"), None) if description is not None else None
    document_info = next((e for e in description if local_name(e.tag) == "document-info"), None) if description is not None else None

    desc = ET.Element(_q(FB3_DESC_NS, "fb3-description"), {"version": "1.0"})
    title = ET.SubElement(desc, _q(FB3_DESC_NS, "title"))
    main_title = ET.SubElement(title, _q(FB3_DESC_NS, "main"))
    main_title.text = book.metadata.title or ""
    if title_info is not None:
        subtitle = next((e for e in title_info if local_name(e.tag) == "annotation"), None)
        if subtitle is not None:
            annotation = ET.SubElement(desc, _q(FB3_DESC_NS, "annotation"))
            def copy_description_node(element):
                copied = ET.Element(_q(FB3_DESC_NS, local_name(element.tag)),
                                   {local_name(k): v for k, v in element.attrib.items()})
                copied.text, copied.tail = element.text, element.tail
                for child in list(element):
                    copied.append(copy_description_node(child))
                return copied
            for p in subtitle:
                if local_name(p.tag) == "p":
                    annotation.append(copy_description_node(p))
    relations = ET.SubElement(desc, _q(FB3_DESC_NS, "fb3-relations"))
    for index, author in enumerate(book.metadata.authors):
        subject = ET.SubElement(relations, _q(FB3_DESC_NS, "subject"), {"id": f"einkxt-author-{index+1}", "link": "author"})
        author_title = ET.SubElement(subject, _q(FB3_DESC_NS, "title"))
        ET.SubElement(author_title, _q(FB3_DESC_NS, "main")).text = author
        ET.SubElement(subject, _q(FB3_DESC_NS, "last-name")).text = author
    classification = ET.SubElement(desc, _q(FB3_DESC_NS, "fb3-classification"))
    ET.SubElement(classification, _q(FB3_DESC_NS, "class"), {"contents": "standalone"}).text = "novel"
    for subject in book.metadata.subjects:
        ET.SubElement(classification, _q(FB3_DESC_NS, "subject")).text = subject
    ET.SubElement(desc, _q(FB3_DESC_NS, "lang")).text = book.metadata.language or "und"
    if book.metadata.date:
        written = ET.SubElement(desc, _q(FB3_DESC_NS, "written"))
        date = ET.SubElement(written, _q(FB3_DESC_NS, "date"), {"value": book.metadata.date[:10]})
        date.text = book.metadata.date
    if book.metadata.publisher:
        publish_info = ET.SubElement(desc, _q(FB3_DESC_NS, "paper-publish-info"))
        ET.SubElement(publish_info, _q(FB3_DESC_NS, "title")).text = book.metadata.publisher
    if book.metadata.rights:
        ET.SubElement(desc, _q(FB3_DESC_NS, "rights")).text = book.metadata.rights
    document = ET.SubElement(desc, _q(FB3_DESC_NS, "document-info"))
    created_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    ET.SubElement(document, _q(FB3_DESC_NS, "created")).text = created_at
    source_id = ""
    if document_info is not None:
        id_node = next((e for e in document_info if local_name(e.tag) == "id"), None)
        if id_node is not None and id_node.text:
            source_id = id_node.text.strip()
    if source_id or book.metadata.identifiers:
        document.set("id", source_id or book.metadata.identifiers[0])

    body = ET.Element(_q(FB3_BODY_NS, "fb3-body"))
    image_entries: list[tuple[str, bytes, str]] = []
    image_relations: list[tuple[str, str]] = []
    binaries = {e.attrib.get("id"): e for e in root if local_name(e.tag) == "binary"}
    image_counter = 0
    import hashlib
    image_ids = {}

    def add_image(data: bytes, media: str) -> str:
        nonlocal image_counter
        key = (media, hashlib.sha256(data).digest())
        if key in image_ids:
            return image_ids[key]
        image_counter += 1
        ext = {"image/jpeg": ".jpg", "image/png": ".png"}.get(media) or mimetypes.guess_extension(media) or ".bin"
        is_cover = bool(book.cover_bytes and data == book.cover_bytes)
        target = "fb3/img/cover" + ext if is_cover else f"fb3/img/image_{image_counter}{ext}"
        rel_id = f"image_{image_counter}"
        image_entries.append((target, data, media))
        image_relations.append((rel_id, target))
        image_ids[key] = rel_id
        return rel_id

    def convert_element(element: ET.Element) -> ET.Element:
        nonlocal image_counter
        tag = local_name(element.tag)
        attrs = {local_name(k): v for k, v in element.attrib.items()}
        if tag == "image":
            href = element.attrib.get(XHTML_LINK, "")
            binary_id = href[1:] if href.startswith("#") else href
            binary = binaries.get(binary_id)
            if binary is not None and binary.text:
                try:
                    data = base64.b64decode("".join(binary.text.split()), validate=True)
                except (ValueError, base64.binascii.Error):
                    data = b""
                if data:
                    media = binary.attrib.get("content-type", "application/octet-stream")
                    rel_id = add_image(data, media)
                    attrs = {"src": rel_id}
                    tag = "img"
        result = ET.Element(_q(FB3_BODY_NS, tag), attrs)
        result.text, result.tail = element.text, element.tail
        for child in list(element):
            result.append(convert_element(child))
        return result

    if len(source_bodies) == 1:
        source_body = source_bodies[0]
        body.text, body.tail = source_body.text, source_body.tail
        for child in list(source_body):
            body.append(convert_element(child))
    elif source_bodies:
        # FB3 has one body part. Preserve every FB2/EPUB body in reading order.
        for source_body in source_bodies:
            section = ET.SubElement(body, _q(FB3_BODY_NS, "section"))
            section.text, section.tail = source_body.text, source_body.tail
            for child in list(source_body):
                section.append(convert_element(child))

    # Preserve unreferenced images as package resources too, including covers
    # and alternate-resolution artwork from EPUB.
    for binary in binaries.values():
        if binary.text:
            try:
                data = base64.b64decode("".join(binary.text.split()), validate=True)
            except (ValueError, base64.binascii.Error):
                continue
            if data:
                add_image(data, binary.attrib.get("content-type", "application/octet-stream"))
    if book.cover_bytes and book.cover_media_type:
        cover_relation = add_image(book.cover_bytes, book.cover_media_type)
        ET.SubElement(relations, _q(FB3_DESC_NS, "object"), {"id": cover_relation, "link": "cover"})

    content_types = ET.Element(_q(CONTENT_NS, "Types"))
    for ext, media in (("rels", "application/vnd.openxmlformats-package.relationships+xml"),
                        ("xml", "application/xml")):
        ET.SubElement(content_types, _q(CONTENT_NS, "Default"), {"Extension": ext, "ContentType": media})
    for target, _data, media in image_entries:
        ext = target.rsplit(".", 1)[-1]
        if not any(e.attrib.get("Extension") == ext for e in content_types):
            ET.SubElement(content_types, _q(CONTENT_NS, "Default"), {"Extension": ext, "ContentType": media})
    ET.SubElement(content_types, _q(CONTENT_NS, "Override"), {"PartName": "/fb3/description.xml", "ContentType": "application/fb3-description+xml"})
    ET.SubElement(content_types, _q(CONTENT_NS, "Override"), {"PartName": "/fb3/body.xml", "ContentType": "application/fb3-body+xml"})

    root_rels = ET.Element(_q(PKG_REL_NS, "Relationships"))
    ET.SubElement(root_rels, _q(PKG_REL_NS, "Relationship"), {"Id": "rId1", "Type": "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "Target": "meta/core.xml"})
    ET.SubElement(root_rels, _q(PKG_REL_NS, "Relationship"), {"Id": "rId2", "Type": "http://www.fictionbook.org/FictionBook3/relationships/Book", "Target": "fb3/description.xml"})
    desc_rels = ET.Element(_q(PKG_REL_NS, "Relationships"))
    ET.SubElement(desc_rels, _q(PKG_REL_NS, "Relationship"), {"Id": "rId1", "Type": "http://www.fictionbook.org/FictionBook3/relationships/body", "Target": "body.xml"})
    body_rels = ET.Element(_q(PKG_REL_NS, "Relationships"))
    for rel_id, target in image_relations:
        ET.SubElement(body_rels, _q(PKG_REL_NS, "Relationship"), {"Id": rel_id, "Type": IMAGE_REL, "Target": "/" + target})

    core = ET.Element("{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}coreProperties")
    ET.SubElement(core, "{http://purl.org/dc/elements/1.1/}title").text = book.metadata.title or ""
    ET.SubElement(core, "{http://purl.org/dc/elements/1.1/}creator").text = ", ".join(book.metadata.authors)

    output = BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.writestr("[Content_Types].xml", _serialize(content_types))
        archive.writestr("_rels/.rels", _serialize(root_rels))
        archive.writestr("fb3/description.xml", _serialize(desc))
        archive.writestr("fb3/body.xml", _serialize(body))
        archive.writestr("fb3/_rels/description.xml.rels", _serialize(desc_rels))
        archive.writestr("fb3/_rels/body.xml.rels", _serialize(body_rels))
        archive.writestr("meta/core.xml", _serialize(core))
        for target, data, _media in image_entries:
            archive.writestr(target, data)
    return output.getvalue()


def export_fb3(book, path: Path, *, wrapped_zip: bool = False) -> None:
    payload = _make_fb3(book)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if wrapped_zip:
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            archive.writestr(path.name[:-4], payload)
    else:
        path.write_bytes(payload)
