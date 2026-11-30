"""Native importers for common office text document formats."""
from __future__ import annotations

import mimetypes
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from ..book_model import BookDocument, BookMetadata, ContentNode


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _xml_text(root: ET.Element, local: str) -> str:
    for node in root.iter():
        if _local(node.tag) == local:
            return " ".join("".join(node.itertext()).split())
    return ""


def _docx_core_metadata(archive: zipfile.ZipFile, fallback: str) -> BookMetadata:
    metadata = BookMetadata(title=fallback)
    try:
        root = ET.fromstring(archive.read("docProps/core.xml"))
    except (KeyError, ET.ParseError):
        return metadata
    metadata.title = _xml_text(root, "title") or fallback
    creator = _xml_text(root, "creator")
    if creator:
        metadata.authors = [creator]
    metadata.subjects = [_xml_text(root, "subject")] if _xml_text(root, "subject") else []
    metadata.description = _xml_text(root, "description")
    metadata.date = _xml_text(root, "created") or _xml_text(root, "modified")
    return metadata


def _docx_relationships(archive: zipfile.ZipFile) -> dict[str, tuple[str, str]]:
    try:
        root = ET.fromstring(archive.read("word/_rels/document.xml.rels"))
    except (KeyError, ET.ParseError):
        return {}
    result: dict[str, tuple[str, str]] = {}
    for relation in root.findall(f"{_REL}Relationship"):
        rid = relation.attrib.get("Id", "")
        target = relation.attrib.get("Target", "")
        target_type = relation.attrib.get("Type", "").rsplit("/", 1)[-1]
        external = relation.attrib.get("TargetMode") == "External"
        if rid and target:
            result[rid] = (target, "external" if external else target_type)
    return result


def _docx_numbering(archive: zipfile.ZipFile) -> dict[str, str]:
    try:
        root = ET.fromstring(archive.read("word/numbering.xml"))
    except (KeyError, ET.ParseError):
        return {}
    abstract_formats: dict[str, str] = {}
    for abstract in root.findall(f"{_W}abstractNum"):
        abstract_id = abstract.attrib.get(f"{_W}abstractNumId", "")
        num_fmt = abstract.find(f".//{_W}numFmt")
        if abstract_id and num_fmt is not None:
            abstract_formats[abstract_id] = num_fmt.attrib.get(f"{_W}val", "bullet")
    result: dict[str, str] = {}
    for num in root.findall(f"{_W}num"):
        num_id = num.attrib.get(f"{_W}numId", "")
        abstract = num.find(f"{_W}abstractNumId")
        if num_id and abstract is not None:
            fmt = abstract_formats.get(abstract.attrib.get(f"{_W}val", ""), "bullet")
            result[num_id] = "ol" if fmt in {"decimal", "lowerLetter", "upperLetter", "lowerRoman", "upperRoman"} else "ul"
    return result


def _docx_inline(node: ET.Element, archive: zipfile.ZipFile, relationships: dict[str, tuple[str, str]],
                 resources: dict[str, tuple[str, bytes]]) -> list[ContentNode]:
    output: list[ContentNode] = []
    for item in node:
        local = _local(item.tag)
        if local == "rPr" or local in {"proofErr", "bookmarkStart", "bookmarkEnd"}:
            continue
        if local == "r":
            children: list[ContentNode] = []
            props = item.find(f"{_W}rPr")
            for child in item:
                part = _local(child.tag)
                if part in {"rPr", "lastRenderedPageBreak"}:
                    continue
                if part == "t":
                    if child.text:
                        children.append(ContentNode("span", text=child.text))
                elif part == "tab":
                    children.append(ContentNode("span", text="\t"))
                elif part in {"br", "cr"}:
                    children.append(ContentNode("span", text="\n"))
                elif part == "drawing":
                    for blip in child.iter():
                        if _local(blip.tag) != "blip":
                            continue
                        rid = blip.attrib.get(f"{_R}embed", "")
                        target_data = relationships.get(rid)
                        if not target_data or target_data[1] != "image":
                            continue
                        target, _kind = target_data
                        if target.startswith("/"):
                            member = target.lstrip("/")
                        else:
                            member = posixpath.normpath(posixpath.join("word", target))
                        try:
                            data = archive.read(member)
                        except (KeyError, ValueError):
                            continue
                        media = mimetypes.guess_type(member)[0] or "application/octet-stream"
                        resources[member] = (media, data)
                        children.append(ContentNode("img", attributes={"src": member, "alt": ""}))
                elif part == "pict":
                    # Legacy VML images use the same relationship part as DrawingML.
                    for image in child.iter():
                        if _local(image.tag) != "imagedata":
                            continue
                        rid = image.attrib.get(f"{_R}id", "")
                        target_data = relationships.get(rid)
                        if not target_data or target_data[1] != "image":
                            continue
                        target = target_data[0]
                        member = target.lstrip("/") if target.startswith("/") else posixpath.normpath(posixpath.join("word", target))
                        try:
                            data = archive.read(member)
                        except (KeyError, ValueError):
                            continue
                        media = mimetypes.guess_type(member)[0] or "application/octet-stream"
                        resources[member] = (media, data)
                        children.append(ContentNode("img", attributes={"src": member, "alt": ""}))
            if not children:
                continue
            if props is not None:
                if props.find(f"{_W}b") is not None:
                    children = [ContentNode("strong", children=children)]
                if props.find(f"{_W}i") is not None:
                    children = [ContentNode("em", children=children)]
                if props.find(f"{_W}strike") is not None or props.find(f"{_W}dstrike") is not None:
                    children = [ContentNode("del", children=children)]
                if props.find(f"{_W}vertAlign") is not None:
                    align = props.find(f"{_W}vertAlign").attrib.get(f"{_W}val", "")
                    children = [ContentNode("sup" if align == "superscript" else "sub", children=children)]
            output.extend(children)
        elif local == "hyperlink":
            rid = item.attrib.get(f"{_R}id", "")
            target = relationships.get(rid, ("", ""))[0]
            children = _docx_inline(item, archive, relationships, resources)
            if target.startswith("http://") or target.startswith("https://") or target.startswith("mailto:"):
                output.append(ContentNode("a", attributes={"href": target}, children=children))
            else:
                output.extend(children)
        elif local in {"smartTag", "sdt", "customXml", "ins", "del"}:
            output.extend(_docx_inline(item, archive, relationships, resources))
    return output


def _docx_paragraph(node: ET.Element, archive: zipfile.ZipFile,
                    relationships: dict[str, tuple[str, str]],
                    resources: dict[str, tuple[str, bytes]]) -> tuple[ContentNode, str | None, int]:
    props = node.find(f"{_W}pPr")
    style = ""
    num_id: str | None = None
    level = 0
    if props is not None:
        style_node = props.find(f"{_W}pStyle")
        if style_node is not None:
            style = style_node.attrib.get(f"{_W}val", "")
        num_props = props.find(f"{_W}numPr")
        if num_props is not None:
            num_node = num_props.find(f"{_W}numId")
            level_node = num_props.find(f"{_W}ilvl")
            if num_node is not None:
                num_id = num_node.attrib.get(f"{_W}val")
            if level_node is not None:
                try:
                    level = int(level_node.attrib.get(f"{_W}val", "0"))
                except ValueError:
                    level = 0
    heading = re.search(r"(?:heading|заголовок)[ _-]*([1-6])", style, re.IGNORECASE)
    tag = f"h{heading.group(1)}" if heading else ("h1" if style.casefold() == "title" else "p")
    content = _docx_inline(node, archive, relationships, resources)
    paragraph = ContentNode(tag, children=content)
    return paragraph, num_id, level


def _docx_table(node: ET.Element, archive: zipfile.ZipFile,
                relationships: dict[str, tuple[str, str]],
                resources: dict[str, tuple[str, bytes]]) -> ContentNode:
    table = ContentNode("table")
    for row in node.findall(f"{_W}tr"):
        row_node = ContentNode("tr")
        for cell in row.findall(f"{_W}tc"):
            cell_node = ContentNode("td")
            for paragraph in cell.findall(f"{_W}p"):
                parsed, _num, _level = _docx_paragraph(paragraph, archive, relationships, resources)
                cell_node.children.append(parsed)
            row_node.children.append(cell_node)
        table.children.append(row_node)
    return table


def import_docx(path: Path) -> BookDocument:
    """Import DOCX paragraphs, basic run formatting, tables and embedded images."""
    source = Path(path)
    try:
        archive = zipfile.ZipFile(source)
    except (OSError, zipfile.BadZipFile) as exc:
        raise ValueError(f"Invalid DOCX package: {exc}") from exc
    with archive:
        try:
            document = ET.fromstring(archive.read("word/document.xml"))
        except (KeyError, ET.ParseError) as exc:
            raise ValueError(f"DOCX document.xml is missing or invalid: {exc}") from exc
        relationships = _docx_relationships(archive)
        numbering = _docx_numbering(archive)
        resources: dict[str, tuple[str, bytes]] = {}
        body = document.find(f".//{_W}body")
        if body is None:
            raise ValueError("DOCX document has no main body.")
        blocks: list[ContentNode] = []
        active_list: ContentNode | None = None
        active_num_id: str | None = None
        for item in body:
            local = _local(item.tag)
            if local == "p":
                paragraph, num_id, level = _docx_paragraph(item, archive, relationships, resources)
                if num_id:
                    list_tag = numbering.get(num_id, "ul")
                    if active_list is None or active_num_id != num_id:
                        active_list = ContentNode(list_tag)
                        blocks.append(active_list)
                        active_num_id = num_id
                    paragraph.tag = "li"
                    if level:
                        paragraph.attributes["data-list-level"] = str(level)
                    active_list.children.append(paragraph)
                else:
                    active_list = None
                    active_num_id = None
                    blocks.append(paragraph)
            elif local == "tbl":
                active_list = None
                active_num_id = None
                blocks.append(_docx_table(item, archive, relationships, resources))
        metadata = _docx_core_metadata(archive, source.stem)
    book = BookDocument(metadata=metadata, bodies=[ContentNode("body", children=blocks)] if blocks else [],
                        resources=resources, source_format="docx")
    return book


def _odt_metadata(archive: zipfile.ZipFile, fallback: str) -> BookMetadata:
    metadata = BookMetadata(title=fallback)
    try:
        root = ET.fromstring(archive.read("meta.xml"))
    except (KeyError, ET.ParseError):
        return metadata
    metadata.title = _xml_text(root, "title") or fallback
    creator = _xml_text(root, "creator")
    if creator:
        metadata.authors = [creator]
    subject = _xml_text(root, "subject")
    metadata.subjects = [subject] if subject else []
    metadata.description = _xml_text(root, "description")
    metadata.date = _xml_text(root, "date")
    return metadata


def _odt_node(element: ET.Element, archive: zipfile.ZipFile,
              resources: dict[str, tuple[str, bytes]]) -> ContentNode | None:
    local = _local(element.tag)
    mapping = {
        "p": "p", "h": "h1", "list": "ul", "list-item": "li",
        "table": "table", "table-row": "tr", "table-cell": "td",
        "span": "span", "a": "a", "section": "section",
        "line-break": "br", "tab": "span", "s": "span",
        "note": "aside", "note-body": "div", "bookmark": "span",
        "frame": "div",
    }
    if local in {"document-content", "body", "text"}:
        tag = "body" if local == "text" else "div"
    elif local == "image":
        target = element.attrib.get("{http://www.w3.org/1999/xlink}href", "")
        if target and not target.startswith(("http:", "https:", "data:")):
            member = posixpath.normpath(target)
            try:
                data = archive.read(member)
                media = mimetypes.guess_type(member)[0] or "application/octet-stream"
                resources[member] = (media, data)
                return ContentNode("img", attributes={"src": member, "alt": ""})
            except (KeyError, ValueError):
                return None
        return None
    else:
        tag = mapping.get(local)
        if tag is None:
            return None

    attributes: dict[str, str] = {}
    if local == "h":
        level = element.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:text:1.0}outline-level", "1")
        try:
            tag = f"h{max(1, min(6, int(level)))}"
        except ValueError:
            tag = "h1"
    elif local == "a":
        href = element.attrib.get("{http://www.w3.org/1999/xlink}href", "")
        if href:
            attributes["href"] = href
    elif local == "s":
        count = element.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:text:1.0}c", "1")
        try:
            attributes_text = " " * max(1, min(1000, int(count)))
        except ValueError:
            attributes_text = " "
        return ContentNode("span", text=attributes_text)
    elif local == "bookmark":
        name = element.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:text:1.0}name")
        if name:
            attributes["id"] = name
    node = ContentNode(tag, text=element.text, attributes=attributes)
    for child in element:
        converted = _odt_node(child, archive, resources)
        if converted is not None:
            converted.tail = child.tail
            node.children.append(converted)
        elif child.tail:
            if node.children:
                node.children[-1].tail = (node.children[-1].tail or "") + child.tail
            else:
                node.text = (node.text or "") + child.tail
    return node


def import_odt(path: Path) -> BookDocument:
    """Import ODT body blocks, headings, lists, tables, links and Pictures resources."""
    source = Path(path)
    try:
        archive = zipfile.ZipFile(source)
    except (OSError, zipfile.BadZipFile) as exc:
        raise ValueError(f"Invalid ODT package: {exc}") from exc
    with archive:
        try:
            root = ET.fromstring(archive.read("content.xml"))
        except (KeyError, ET.ParseError) as exc:
            raise ValueError(f"ODT content.xml is missing or invalid: {exc}") from exc
        metadata = _odt_metadata(archive, source.stem)
        resources: dict[str, tuple[str, bytes]] = {}
        text_body = next((node for node in root.iter() if _local(node.tag) == "text"), None)
        if text_body is None:
            raise ValueError("ODT document has no office:text body.")
        body = ContentNode("body")
        for child in text_body:
            parsed = _odt_node(child, archive, resources)
            if parsed is not None:
                body.children.append(parsed)
        book = BookDocument(metadata=metadata, bodies=[body] if body.children else [],
                            resources=resources, source_format="odt")
    return book


def import_rtf(path: Path) -> BookDocument:
    """Import RTF text, including escaped Unicode and Windows legacy code pages."""
    from striprtf.striprtf import rtf_to_text

    source = Path(path)
    raw = source.read_bytes().decode("latin-1")
    code_page = re.search(r"\\ansicpg(\d+)", raw[:4096], re.IGNORECASE)
    encoding = "cp1252"
    if code_page:
        candidate = f"cp{code_page.group(1)}"
        try:
            "".encode(candidate)
            encoding = candidate
        except LookupError:
            pass
    text = rtf_to_text(raw, encoding=encoding, errors="replace")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    paragraphs = [part.strip() for part in re.split(r"\n(?:[ \t]*\n)+", text) if part.strip()]
    if not paragraphs:
        paragraphs = [line.strip() for line in text.split("\n") if line.strip()]
    book = BookDocument(metadata=BookMetadata(title=source.stem), source_format="rtf")
    book.bodies = [ContentNode("body", children=[ContentNode("p", text=item) for item in paragraphs])] if paragraphs else []
    return book
