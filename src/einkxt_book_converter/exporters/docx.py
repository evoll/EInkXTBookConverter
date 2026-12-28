"""Native Microsoft Word DOCX exporter."""
from __future__ import annotations

import mimetypes
import posixpath
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from ..book_model import BookDocument, ContentNode


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
DC_NS = "http://purl.org/dc/elements/1.1/"
CP_NS = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
DCTERMS_NS = "http://purl.org/dc/terms/"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"
CUSTOM_NS = "http://schemas.openxmlformats.org/officeDocument/2006/custom-properties"
VT_NS = "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"

for prefix, namespace in (
    ("w", W_NS), ("r", R_NS), ("rel", REL_NS), ("ct", CT_NS),
    ("dc", DC_NS), ("cp", CP_NS), ("dcterms", DCTERMS_NS),
    ("xsi", XSI_NS), ("wp", WP_NS), ("a", A_NS), ("pic", PIC_NS),
):
    ET.register_namespace(prefix, namespace)


def _q(namespace: str, local: str) -> str:
    return f"{{{namespace}}}{local}"


def _safe_extension(media_type: str, source: str) -> str:
    extension = mimetypes.guess_extension(media_type.split(";", 1)[0].strip()) or Path(source).suffix
    extension = extension.lower() if extension else ".bin"
    return extension if re.fullmatch(r"\.[a-z0-9]{1,10}", extension) else ".bin"


def _bookmark_name(value: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_]", "_", value).strip("_")
    if not name or not name[0].isalpha():
        name = "B_" + name
    return name[:40]


def _collect_bookmarks(book: BookDocument) -> dict[str, str]:
    result: dict[str, str] = {}
    used: set[str] = set()
    for node in book.walk():
        original = node.attributes.get("id", "")
        if not original or original in result:
            continue
        base = _bookmark_name(original)
        name = base
        suffix = 2
        while name in used:
            ending = f"_{suffix}"
            name = base[:40 - len(ending)] + ending
            suffix += 1
        used.add(name)
        result[original] = name
    return result


def _text_run(parent: ET.Element, text: str, formatting: dict[str, object]) -> None:
    if not text:
        return
    run = ET.SubElement(parent, _q(W_NS, "r"))
    properties: list[tuple[str, dict[str, str] | None]] = []
    if formatting.get("code"):
        properties.append(("rStyle", {"val": "Code"}))
    if formatting.get("bold"):
        properties.append(("b", None))
    if formatting.get("italic"):
        properties.append(("i", None))
    if formatting.get("strike"):
        properties.append(("strike", None))
    if formatting.get("underline"):
        properties.append(("u", {"val": "single"}))
    vertical = formatting.get("vertical")
    if vertical in {"superscript", "subscript"}:
        properties.append(("vertAlign", {"val": str(vertical)}))
    if properties:
        rpr = ET.SubElement(run, _q(W_NS, "rPr"))
        for local, attributes in properties:
            element = ET.SubElement(rpr, _q(W_NS, local))
            if attributes:
                element.attrib.update({_q(W_NS, key): value for key, value in attributes.items()})
    value = text.replace("\r\n", "\n").replace("\r", "\n")
    pieces = re.split(r"([\t\n])", value)
    for piece in pieces:
        if not piece:
            continue
        if piece == "\t":
            ET.SubElement(run, _q(W_NS, "tab"))
        elif piece == "\n":
            ET.SubElement(run, _q(W_NS, "br"))
        else:
            text_element = ET.SubElement(run, _q(W_NS, "t"))
            if piece[:1].isspace() or piece[-1:].isspace() or "  " in piece:
                text_element.set(_q("http://www.w3.org/XML/1998/namespace", "space"), "preserve")
            text_element.text = piece


def _bookmark(parent: ET.Element, original: str, names: dict[str, str], start: bool,
              ids: dict[str, int]) -> None:
    name = names.get(original)
    if not name:
        return
    if name not in ids:
        ids[name] = len(ids) + 1
    tag = "bookmarkStart" if start else "bookmarkEnd"
    attrs = {_q(W_NS, "id"): str(ids[name])}
    if start:
        attrs[_q(W_NS, "name")] = name
    ET.SubElement(parent, _q(W_NS, tag), attrs)


def _package_xml(root: ET.Element, prefix: str) -> bytes:
    # Office package readers may require the package namespace to be the default.
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    name = prefix.encode("ascii")
    return data.replace(b"<" + name + b":", b"<").replace(b"</" + name + b":", b"</").replace(
        b"xmlns:" + name + b"=", b"xmlns=")


def _docx_relationships_xml(relationships: list[dict[str, str]]) -> bytes:
    root = ET.Element(_q(REL_NS, "Relationships"))
    for item in relationships:
        attrs = {"Id": item["id"], "Type": item["type"], "Target": item["target"]}
        if item.get("external"):
            attrs["TargetMode"] = "External"
        ET.SubElement(root, _q(REL_NS, "Relationship"), attrs)
    return _package_xml(root, "rel")


def _render_image(parent: ET.Element, node: ContentNode, images: dict[str, tuple[str, bytes, str]],
                  image_relationships: dict[str, str], diagnostics: list[str], image_counter: list[int]) -> None:
    source = node.attributes.get("src", node.attributes.get("href", ""))
    resource = images.get(source)
    if resource is None:
        try:
            normalized = unquote(urlsplit(source).path)
        except ValueError:
            normalized = ""
        resource = images.get(normalized) or images.get(posixpath.basename(normalized))
    if resource is None:
        alt = node.attributes.get("alt", "").strip()
        _text_run(parent, f"[Image: {alt}]" if alt else "[Image]", {})
        diagnostics.append("DOCX export could not resolve an embedded image; inserted an alt-text placeholder.")
        return
    _media, _payload, package_path = resource
    rid = image_relationships.get(package_path)
    if not rid:
        _text_run(parent, "[Image]", {})
        diagnostics.append("DOCX export could not resolve an image relationship; inserted a placeholder.")
        return
    image_counter[0] += 1
    name = Path(package_path).name
    alt = node.attributes.get("alt", "")
    run = ET.SubElement(parent, _q(W_NS, "r"))
    drawing = ET.SubElement(run, _q(W_NS, "drawing"))
    inline = ET.SubElement(drawing, _q(WP_NS, "inline"), {
        "distT": "0", "distB": "0", "distL": "0", "distR": "0",
    })
    extent = {"cx": "914400", "cy": "914400"}
    ET.SubElement(inline, _q(WP_NS, "extent"), extent)
    ET.SubElement(inline, _q(WP_NS, "effectExtent"), {
        "l": "0", "t": "0", "r": "0", "b": "0",
    })
    ET.SubElement(inline, _q(WP_NS, "docPr"), {
        "id": str(image_counter[0]), "name": name, "descr": alt,
    })
    frame = ET.SubElement(inline, _q(WP_NS, "cNvGraphicFramePr"))
    ET.SubElement(frame, _q(A_NS, "graphicFrameLocks"), {"noChangeAspect": "1"})
    graphic = ET.SubElement(inline, _q(A_NS, "graphic"))
    graphic_data = ET.SubElement(graphic, _q(A_NS, "graphicData"), {
        "uri": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    })
    picture = ET.SubElement(graphic_data, _q(PIC_NS, "pic"))
    nonvisual = ET.SubElement(picture, _q(PIC_NS, "nvPicPr"))
    ET.SubElement(nonvisual, _q(PIC_NS, "cNvPr"), {"id": "0", "name": name, "descr": alt})
    ET.SubElement(nonvisual, _q(PIC_NS, "cNvPicPr"))
    fill = ET.SubElement(picture, _q(PIC_NS, "blipFill"))
    ET.SubElement(fill, _q(A_NS, "blip"), {_q(R_NS, "embed"): rid})
    stretch = ET.SubElement(fill, _q(A_NS, "stretch"))
    ET.SubElement(stretch, _q(A_NS, "fillRect"))
    shape = ET.SubElement(picture, _q(PIC_NS, "spPr"))
    transform = ET.SubElement(shape, _q(A_NS, "xfrm"))
    ET.SubElement(transform, _q(A_NS, "off"), {"x": "0", "y": "0"})
    ET.SubElement(transform, _q(A_NS, "ext"), extent)
    geometry = ET.SubElement(shape, _q(A_NS, "prstGeom"), {"prst": "rect"})
    ET.SubElement(geometry, _q(A_NS, "avLst"))


def _render_inline(node: ContentNode, parent: ET.Element, formatting: dict[str, object],
                   images: dict[str, tuple[str, bytes, str]], image_relationships: dict[str, str],
                   relationships: list[dict[str, str]], relationship_ids: dict[tuple[str, str], str],
                   bookmark_names: dict[str, str], bookmark_ids: dict[str, int],
                   diagnostics: list[str], image_counter: list[int],
                   note_ids: dict[str, tuple[str, int]] | None = None) -> None:
    if node.text:
        _text_run(parent, node.text, formatting)
    for child in node.children:
        tag = child.tag.rsplit("}", 1)[-1].lower()
        child_formatting = dict(formatting)
        if tag in {"strong", "b"}:
            child_formatting["bold"] = True
        elif tag in {"em", "i", "emphasis"}:
            child_formatting["italic"] = True
        elif tag in {"del", "s", "strike"}:
            child_formatting["strike"] = True
        elif tag == "u":
            child_formatting["underline"] = True
        elif tag == "code":
            child_formatting["code"] = True
        elif tag == "sup":
            child_formatting["vertical"] = "superscript"
        elif tag == "sub":
            child_formatting["vertical"] = "subscript"

        anchor_id = child.attributes.get("id", "")
        if anchor_id:
            _bookmark(parent, anchor_id, bookmark_names, True, bookmark_ids)

        if tag == "br":
            run = ET.SubElement(parent, _q(W_NS, "r"))
            ET.SubElement(run, _q(W_NS, "br"))
        elif tag in {"img", "image"}:
            _render_image(parent, child, images, image_relationships, diagnostics, image_counter)
        elif tag == "a":
            href = child.attributes.get("href", "")
            note_kind = child.attributes.get("epub:type", "")
            if note_kind == "noteref" or child.attributes.get("role") == "doc-noteref":
                target_id = href[1:] if href.startswith("#") else ""
                note_kind, note_number = (note_ids or {}).get(target_id, ("", 0))
                note_tag = "footnoteReference" if note_kind == "footnote" else "endnoteReference"
                if note_number:
                    run = ET.SubElement(parent, _q(W_NS, "r"))
                    properties = ET.SubElement(run, _q(W_NS, "rPr"))
                    ET.SubElement(properties, _q(W_NS, "vertAlign"), {_q(W_NS, "val"): "superscript"})
                    ET.SubElement(run, _q(W_NS, note_tag), {_q(W_NS, "id"): str(note_number)})
                    if anchor_id:
                        _bookmark(parent, anchor_id, bookmark_names, False, bookmark_ids)
                    if child.tail:
                        _text_run(parent, child.tail, formatting)
                    continue
                diagnostics.append("DOCX export kept a note reference as text because its note target was missing.")
                _text_run(parent, child.text or "[Note unavailable]", child_formatting)
                if anchor_id:
                    _bookmark(parent, anchor_id, bookmark_names, False, bookmark_ids)
                if child.tail:
                    _text_run(parent, child.tail, formatting)
                continue
            try:
                parsed = urlsplit(href)
                _ = parsed.port
            except ValueError:
                parsed = urlsplit("")
            link_parent = parent
            link_attrs: dict[str, str] = {}
            if href.startswith("#") and len(href) > 1:
                link_attrs[_q(W_NS, "anchor")] = bookmark_names.get(href[1:], _bookmark_name(href[1:]))
            elif (
                parsed.scheme.lower() in {"http", "https", "mailto"}
                and not parsed.username and not parsed.password
                and (parsed.scheme.lower() == "mailto" or bool(parsed.hostname))
                and not any(ord(character) < 32 or ord(character) == 127 for character in href)
                and "\\" not in href
                and not re.search(r"%(?![0-9A-Fa-f]{2})", href)
            ):
                key = ("hyperlink", href)
                rid = relationship_ids.get(key)
                if rid is None:
                    rid = f"rId{len(relationships) + 1}"
                    relationship_ids[key] = rid
                    relationships.append({
                        "id": rid,
                        "type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
                        "target": href,
                        "external": "1",
                    })
                link_attrs[_q(R_NS, "id")] = rid
            else:
                if href:
                    diagnostics.append(f"Unsupported DOCX hyperlink target was kept as text: {href!r}.")
            if link_attrs:
                link_parent = ET.SubElement(parent, _q(W_NS, "hyperlink"), link_attrs)
            _render_inline(child, link_parent, child_formatting, images, image_relationships,
                           relationships, relationship_ids, bookmark_names, bookmark_ids,
                           diagnostics, image_counter, note_ids)
        else:
            _render_inline(child, parent, child_formatting, images, image_relationships,
                           relationships, relationship_ids, bookmark_names, bookmark_ids,
                           diagnostics, image_counter, note_ids)
        if anchor_id:
            _bookmark(parent, anchor_id, bookmark_names, False, bookmark_ids)
        if child.tail:
            _text_run(parent, child.tail, formatting)


def _paragraph(parent: ET.Element, node: ContentNode, *, style: str = "",
               num_id: int | None = None, level: int = 0,
               images: dict[str, tuple[str, bytes, str]],
               image_relationships: dict[str, str],
               relationships: list[dict[str, str]], relationship_ids: dict[tuple[str, str], str],
               bookmark_names: dict[str, str], bookmark_ids: dict[str, int],
               diagnostics: list[str], image_counter: list[int],
               note_ids: dict[str, tuple[str, int]] | None = None,
               list_numbers: list | None = None) -> ET.Element:
    paragraph = ET.SubElement(parent, _q(W_NS, "p"))
    properties = None
    if style or num_id is not None:
        properties = ET.SubElement(paragraph, _q(W_NS, "pPr"))
    if style and properties is not None:
        ET.SubElement(properties, _q(W_NS, "pStyle"), {_q(W_NS, "val"): style})
    if num_id is not None and properties is not None:
        numbering = ET.SubElement(properties, _q(W_NS, "numPr"))
        ET.SubElement(numbering, _q(W_NS, "ilvl"), {_q(W_NS, "val"): str(max(0, min(8, level)))})
        ET.SubElement(numbering, _q(W_NS, "numId"), {_q(W_NS, "val"): str(num_id)})
    anchor_id = node.attributes.get("id", "")
    if anchor_id:
        _bookmark(paragraph, anchor_id, bookmark_names, True, bookmark_ids)
    _render_inline(node, paragraph, {}, images, image_relationships, relationships,
                   relationship_ids, bookmark_names, bookmark_ids, diagnostics, image_counter, note_ids)
    if anchor_id:
        _bookmark(paragraph, anchor_id, bookmark_names, False, bookmark_ids)
    return paragraph


def _render_table(node: ContentNode, parent: ET.Element, context: dict[str, object]) -> None:
    table = ET.SubElement(parent, _q(W_NS, "tbl"))
    properties = ET.SubElement(table, _q(W_NS, "tblPr"))
    ET.SubElement(properties, _q(W_NS, "tblW"), {_q(W_NS, "w"): "0", _q(W_NS, "type"): "auto"})
    borders = ET.SubElement(properties, _q(W_NS, "tblBorders"))
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        ET.SubElement(borders, _q(W_NS, side), {
            _q(W_NS, "val"): "single", _q(W_NS, "sz"): "4",
            _q(W_NS, "space"): "0", _q(W_NS, "color"): "auto",
        })
    active: dict[int, tuple[int, int]] = {}
    rows = []
    for child in node.children:
        tag = child.tag.rsplit("}", 1)[-1].lower()
        if tag in {"thead", "tbody", "tfoot"}:
            rows.extend(child.children)
        else:
            rows.append(child)
    for row_node in rows:
        if row_node.tag.rsplit("}", 1)[-1].lower() != "tr":
            continue
        row = ET.SubElement(table, _q(W_NS, "tr"))
        following: dict[int, tuple[int, int]] = {}
        column = 0

        def append_continuations() -> None:
            nonlocal column
            while column in active:
                width, remaining = active[column]
                cell = ET.SubElement(row, _q(W_NS, "tc"))
                props = ET.SubElement(cell, _q(W_NS, "tcPr"))
                if width > 1:
                    ET.SubElement(props, _q(W_NS, "gridSpan"), {_q(W_NS, "val"): str(width)})
                ET.SubElement(props, _q(W_NS, "vMerge"))
                ET.SubElement(cell, _q(W_NS, "p"))
                if remaining > 1:
                    following[column] = (width, remaining - 1)
                column += width

        for cell_node in row_node.children:
            if cell_node.tag.rsplit("}", 1)[-1].lower() not in {"td", "th"}:
                continue
            append_continuations()
            cell = ET.SubElement(row, _q(W_NS, "tc"))
            def dimension(name: str) -> int:
                try:
                    return max(1, min(4096, int(cell_node.attributes.get(name, "1"))))
                except ValueError:
                    return 1
            width, height = dimension("colspan"), dimension("rowspan")
            if width > 1 or height > 1:
                props = ET.SubElement(cell, _q(W_NS, "tcPr"))
                if width > 1:
                    ET.SubElement(props, _q(W_NS, "gridSpan"), {_q(W_NS, "val"): str(width)})
                if height > 1:
                    ET.SubElement(props, _q(W_NS, "vMerge"), {_q(W_NS, "val"): "restart"})
                    following[column] = (width, height - 1)
            inline = ContentNode("p", text=cell_node.text)
            def flush_inline() -> None:
                nonlocal inline
                if inline.text or inline.children:
                    _paragraph(cell, inline, **context)
                inline = ContentNode("p")
            for block in cell_node.children:
                tag = block.tag.rsplit("}", 1)[-1].lower()
                if tag in {"p", "h1", "h2", "h3", "h4", "h5", "h6", "table", "ul", "ol"}:
                    flush_inline()
                    if tag in {"table", "ul", "ol"}:
                        _render_block(block, cell, context)
                    else:
                        _paragraph(cell, block, style=f"Heading{tag[1:]}" if tag != "p" else "", **context)
                    inline.text = block.tail
                else:
                    inline.children.append(block)
            flush_inline()
            if not list(cell) or list(cell)[-1].tag != _q(W_NS, "p"):
                ET.SubElement(cell, _q(W_NS, "p"))
            column += width
        append_continuations()
        active = following


def _render_list_item(node: ContentNode, parent: ET.Element, context: dict[str, object],
                      num_id: int, level: int) -> None:
    """Keep block order within a list item and number only its first paragraph."""
    numbered = False
    suppress_marker = (node.attributes.get("style") == "list-style-type: none"
                       or node.attributes.get("data-odt-list-header") == "true")
    inline = ContentNode("p", text=node.text)

    def paragraph(block: ContentNode) -> None:
        nonlocal numbered
        if not numbered and node.attributes.get("id") and not block.attributes.get("id"):
            block = ContentNode(block.tag, text=block.text,
                                attributes={**block.attributes, "id": node.attributes["id"]},
                                children=list(block.children))
        tag = block.tag.rsplit("}", 1)[-1].lower()
        style = (f"Heading{tag[1:]}" if re.fullmatch(r"h[1-6]", tag)
                 else {"blockquote": "Quote", "pre": "CodeBlock"}.get(tag, ""))
        if not numbered and not suppress_marker:
            _paragraph(parent, block, style=style, num_id=num_id, level=level, **context)
        else:
            result = _paragraph(parent, block, style=style, **context)
            if numbered:
                props = result.find(_q(W_NS, "pPr"))
                if props is None:
                    props = ET.Element(_q(W_NS, "pPr"))
                    result.insert(0, props)
                ET.SubElement(props, _q(W_NS, "ind"), {_q(W_NS, "left"): str(720 * (level + 1))})
        numbered = True

    def flush() -> None:
        nonlocal inline
        if (inline.text and inline.text.strip()) or inline.children:
            paragraph(inline)
        inline = ContentNode("p")

    for child in node.children:
        tag = child.tag.rsplit("}", 1)[-1].lower()
        if tag in {"ul", "ol", "table", "p", "blockquote", "pre"} or re.fullmatch(r"h[1-6]", tag):
            flush()
            if tag in {"ul", "ol", "table"}:
                if not numbered:
                    paragraph(ContentNode("p"))
                _render_block(child, parent, context, num_id, level + 1)
            else:
                paragraph(child)
            inline.text = child.tail
        else:
            copy = ContentNode(child.tag, text=child.text, attributes=dict(child.attributes),
                               children=list(child.children))
            inline.children.append(copy)
            if child.tail:
                copy.tail = child.tail
    flush()
    if not numbered:
        paragraph(ContentNode("p"))


def _render_block(node: ContentNode, parent: ET.Element, context: dict[str, object],
                  list_num_id: int | None = None, list_level: int = 0) -> None:
    tag = node.tag.rsplit("}", 1)[-1].lower()
    note_kind = node.attributes.get("epub:type", "")
    if note_kind in {"footnote", "endnote"} or node.attributes.get("role") in {"doc-footnote", "doc-endnote"}:
        return
    if tag in {"body", "section", "div", "article", "html", "poem", "stanza", "thead", "tbody"}:
        if node.text and node.text.strip():
            _paragraph(parent, ContentNode("p", text=node.text), **context)
        for child in node.children:
            child_tag = child.tag.rsplit("}", 1)[-1].lower()
            if child_tag in {"ul", "ol"}:
                _render_block(child, parent, context)
            elif child_tag == "li":
                _paragraph(parent, child, num_id=list_num_id or 1, level=list_level, **context)
            else:
                _render_block(child, parent, context)
            if child.tail and child.tail.strip():
                _paragraph(parent, ContentNode("p", text=child.tail), **context)
        return
    if tag in {"p", "title", "subtitle", "empty-line", "v", "text-author", "date",
               "blockquote", "pre", "aside", "footnote"}:
        style = {
            "title": "Title", "subtitle": "Subtitle", "blockquote": "Quote",
            "pre": "CodeBlock", "aside": "Footnote", "footnote": "Footnote",
        }.get(tag, "")
        _paragraph(parent, node, style=style, **context)
        return
    if tag.startswith("h") and len(tag) == 2 and tag[1] in "123456":
        _paragraph(parent, node, style=f"Heading{tag[1]}", **context)
        return
    if tag in {"ul", "ol"}:
        formats = {"1": 1, "a": 2, "A": 3, "i": 4, "I": 5}
        abstract_id = formats.get(node.attributes.get("type", "1"), 1) if tag == "ol" else 0
        level = min(8, list_level)
        def positive(value: str, fallback: int) -> int:
            return int(value) if value.isascii() and value.isdecimal() and len(value) < 10 and int(value) > 0 else fallback
        current = positive(node.attributes.get("start", ""), 1)
        numbers = context.get("list_numbers")
        def allocate(start: int, selected: int) -> int:
            if numbers is None:
                return 1 if selected == 0 else 2
            numbers.append((selected, level, start))
            return len(numbers) + 2
        active_format = abstract_id
        num_id = allocate(current, active_format)
        for child in node.children:
            if child.tag.rsplit("}", 1)[-1].lower() == "li":
                explicit = positive(child.attributes.get("value", ""), current)
                item_format = {"1": 1, "a": 2, "A": 3, "i": 4, "I": 5, "bullet": 0}.get(
                    child.attributes.get("data-odt-list-format", ""), abstract_id)
                if explicit != current or item_format != active_format:
                    current = explicit
                    active_format = item_format
                    num_id = allocate(current, active_format)
                _render_list_item(child, parent, context, num_id, level)
                if child.attributes.get("data-odt-list-header") != "true":
                    current += 1
            else:
                _render_block(child, parent, context)
        return
    if tag == "li":
        _paragraph(parent, node, num_id=list_num_id or 1, level=list_level, **context)
        return
    if tag == "table":
        _render_table(node, parent, context)
        return
    if tag in {"img", "image"}:
        wrapper = ContentNode("p", children=[node])
        _paragraph(parent, wrapper, **context)
        return
    if tag == "hr":
        _paragraph(parent, ContentNode("p", text="—"), **context)
        return
    if node.text or node.children:
        _paragraph(parent, node, **context)


def _styles_xml() -> bytes:
    root = ET.Element(_q(W_NS, "styles"))
    defaults = ET.SubElement(root, _q(W_NS, "docDefaults"))
    run_default = ET.SubElement(defaults, _q(W_NS, "rPrDefault"))
    run_props = ET.SubElement(run_default, _q(W_NS, "rPr"))
    ET.SubElement(run_props, _q(W_NS, "rFonts"), {
        _q(W_NS, "ascii"): "Times New Roman", _q(W_NS, "hAnsi"): "Times New Roman",
    })
    ET.SubElement(run_props, _q(W_NS, "sz"), {_q(W_NS, "val"): "22"})
    normal = ET.SubElement(root, _q(W_NS, "style"), {
        _q(W_NS, "type"): "paragraph", _q(W_NS, "default"): "1", _q(W_NS, "styleId"): "Normal",
    })
    ET.SubElement(normal, _q(W_NS, "name"), {_q(W_NS, "val"): "Normal"})
    for level in range(1, 7):
        style = ET.SubElement(root, _q(W_NS, "style"), {
            _q(W_NS, "type"): "paragraph", _q(W_NS, "styleId"): f"Heading{level}",
        })
        ET.SubElement(style, _q(W_NS, "name"), {_q(W_NS, "val"): f"heading {level}"})
        ET.SubElement(style, _q(W_NS, "basedOn"), {_q(W_NS, "val"): "Normal"})
        ppr = ET.SubElement(style, _q(W_NS, "pPr"))
        ET.SubElement(ppr, _q(W_NS, "keepNext"))
        rpr = ET.SubElement(style, _q(W_NS, "rPr"))
        ET.SubElement(rpr, _q(W_NS, "b"))
        ET.SubElement(rpr, _q(W_NS, "sz"), {_q(W_NS, "val"): str(max(24, 36 - level * 2))})
    for name, label in (("Title", "Title"), ("Subtitle", "Subtitle"), ("Quote", "Quote"),
                        ("CodeBlock", "Code Block"), ("Footnote", "Footnote")):
        style = ET.SubElement(root, _q(W_NS, "style"), {
            _q(W_NS, "type"): "paragraph", _q(W_NS, "styleId"): name,
        })
        ET.SubElement(style, _q(W_NS, "name"), {_q(W_NS, "val"): label})
        ET.SubElement(style, _q(W_NS, "basedOn"), {_q(W_NS, "val"): "Normal"})
    code = ET.SubElement(root, _q(W_NS, "style"), {
        _q(W_NS, "type"): "character", _q(W_NS, "styleId"): "Code",
    })
    ET.SubElement(code, _q(W_NS, "name"), {_q(W_NS, "val"): "Code"})
    code_props = ET.SubElement(code, _q(W_NS, "rPr"))
    ET.SubElement(code_props, _q(W_NS, "rFonts"), {
        _q(W_NS, "ascii"): "Courier New", _q(W_NS, "hAnsi"): "Courier New",
    })
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _numbering_xml(instances: list[tuple[int, int, int]] | None = None) -> bytes:
    root = ET.Element(_q(W_NS, "numbering"))
    bullet_chars = ("•", "◦", "▪", "▫", "●", "○", "■", "□", "‣")
    formats = ("bullet", "decimal", "lowerLetter", "upperLetter", "lowerRoman", "upperRoman")
    for abstract_id, fmt in enumerate(formats):
        abstract = ET.SubElement(root, _q(W_NS, "abstractNum"), {_q(W_NS, "abstractNumId"): str(abstract_id)})
        ET.SubElement(abstract, _q(W_NS, "multiLevelType"), {_q(W_NS, "val"): "multilevel"})
        for level_index in range(9):
            level = ET.SubElement(abstract, _q(W_NS, "lvl"), {_q(W_NS, "ilvl"): str(level_index)})
            ET.SubElement(level, _q(W_NS, "start"), {_q(W_NS, "val"): "1"})
            ET.SubElement(level, _q(W_NS, "numFmt"), {_q(W_NS, "val"): fmt})
            level_text = bullet_chars[level_index] if fmt == "bullet" else f"%{level_index + 1}."
            ET.SubElement(level, _q(W_NS, "lvlText"), {_q(W_NS, "val"): level_text})
            ET.SubElement(level, _q(W_NS, "lvlJc"), {_q(W_NS, "val"): "left"})
            ppr = ET.SubElement(level, _q(W_NS, "pPr"))
            tabs = ET.SubElement(ppr, _q(W_NS, "tabs"))
            position = 720 * (level_index + 1)
            ET.SubElement(tabs, _q(W_NS, "tab"), {_q(W_NS, "val"): "num", _q(W_NS, "pos"): str(position)})
            ET.SubElement(ppr, _q(W_NS, "ind"), {_q(W_NS, "left"): str(position), _q(W_NS, "hanging"): "360"})
    for num_id, abstract_id, level, start in [
        (1, 0, 0, 1), (2, 1, 0, 1),
        *((index + 3, abstract_id, level, start)
          for index, (abstract_id, level, start) in enumerate(instances or [])),
    ]:
        num = ET.SubElement(root, _q(W_NS, "num"), {_q(W_NS, "numId"): str(num_id)})
        ET.SubElement(num, _q(W_NS, "abstractNumId"), {_q(W_NS, "val"): str(abstract_id)})
        if start != 1:
            override = ET.SubElement(num, _q(W_NS, "lvlOverride"), {_q(W_NS, "ilvl"): str(level)})
            ET.SubElement(override, _q(W_NS, "startOverride"), {_q(W_NS, "val"): str(start)})
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _core_properties(book: BookDocument) -> bytes:
    root = ET.Element(_q(CP_NS, "coreProperties"))
    if book.metadata.title:
        ET.SubElement(root, _q(DC_NS, "title")).text = book.metadata.title
    if book.metadata.authors:
        ET.SubElement(root, _q(DC_NS, "creator")).text = "; ".join(book.metadata.authors)
    if book.metadata.subjects:
        ET.SubElement(root, _q(DC_NS, "subject")).text = "; ".join(book.metadata.subjects)
    if book.metadata.identifiers:
        ET.SubElement(root, _q(DC_NS, "identifier")).text = "; ".join(book.metadata.identifiers)
    if book.metadata.description:
        ET.SubElement(root, _q(DC_NS, "description")).text = book.metadata.description
    if book.metadata.publisher:
        ET.SubElement(root, _q(CP_NS, "keywords")).text = book.metadata.publisher
    if book.metadata.language:
        ET.SubElement(root, _q(DC_NS, "language")).text = book.metadata.language
    if book.metadata.date:
        ET.SubElement(root, _q(DCTERMS_NS, "created"), {_q(XSI_NS, "type"): "dcterms:W3CDTF"}).text = book.metadata.date
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _custom_properties(book: BookDocument) -> bytes:
    root = ET.Element(_q(CUSTOM_NS, "Properties"))
    values = (
        ("Publisher", book.metadata.publisher),
        ("Rights", book.metadata.rights),
        ("Series", book.metadata.series),
        ("SeriesIndex", book.metadata.series_index),
    )
    property_id = 2
    for name, value in values:
        if not value:
            continue
        prop = ET.SubElement(root, _q(CUSTOM_NS, "property"), {
            "fmtid": "{D5CDD505-2E9C-101B-9397-08002B2CF9AE}",
            "pid": str(property_id),
            "name": f"EInkXT.{name}",
        })
        ET.SubElement(prop, _q(VT_NS, "lpwstr")).text = value
        property_id += 1
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _content_types(image_payloads: dict[str, tuple[str, bytes]], note_kinds: set[str] | None = None) -> bytes:
    root = ET.Element(_q(CT_NS, "Types"))
    ET.SubElement(root, _q(CT_NS, "Default"), {"Extension": "rels", "ContentType": "application/vnd.openxmlformats-package.relationships+xml"})
    ET.SubElement(root, _q(CT_NS, "Default"), {"Extension": "xml", "ContentType": "application/xml"})
    extensions: dict[str, str] = {}
    for path, (media, _payload) in image_payloads.items():
        extensions[Path(path).suffix.lstrip(".").lower()] = media
    for extension, media in extensions.items():
        ET.SubElement(root, _q(CT_NS, "Default"), {"Extension": extension, "ContentType": media})
    for path, media in (
        ("word/document.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"),
        ("word/styles.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"),
        ("word/numbering.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"),
        ("docProps/core.xml", "application/vnd.openxmlformats-package.core-properties+xml"),
        ("docProps/app.xml", "application/vnd.openxmlformats-officedocument.extended-properties+xml"),
        ("docProps/custom.xml", "application/vnd.openxmlformats-officedocument.custom-properties+xml"),
    ):
        ET.SubElement(root, _q(CT_NS, "Override"), {"PartName": "/" + path, "ContentType": media})
    for kind in sorted(note_kinds or set()):
        filename = "footnotes" if kind == "footnote" else "endnotes"
        ET.SubElement(root, _q(CT_NS, "Override"), {
            "PartName": f"/word/{filename}.xml",
            "ContentType": f"application/vnd.openxmlformats-officedocument.wordprocessingml.{filename}+xml",
        })
    return _package_xml(root, "ct")


def _word_notes_xml(kind: str, notes: list[ContentNode], context: dict[str, object]) -> bytes:
    root = ET.Element(_q(W_NS, f"{kind}s"))
    for marker_type, marker_id, marker_name in (
        ("separator", -1, "separator"), ("continuationSeparator", 0, "continuationSeparator"),
    ):
        note = ET.SubElement(root, _q(W_NS, kind), {
            _q(W_NS, "type"): marker_type, _q(W_NS, "id"): str(marker_id),
        })
        paragraph = ET.SubElement(note, _q(W_NS, "p"))
        run = ET.SubElement(paragraph, _q(W_NS, "r"))
        ET.SubElement(run, _q(W_NS, marker_name))
    for number, source in enumerate(notes, 1):
        note = ET.SubElement(root, _q(W_NS, kind), {_q(W_NS, "id"): str(number)})
        if source.text:
            _paragraph(note, ContentNode("p", text=source.text), **context)
        for child in source.children:
            _render_block(child, note, context)
        if not len(note):
            ET.SubElement(note, _q(W_NS, "p"))
        first_paragraph = note.find(_q(W_NS, "p"))
        if first_paragraph is not None:
            marker_run = ET.Element(_q(W_NS, "r"))
            ET.SubElement(marker_run, _q(W_NS, f"{kind}Ref"))
            insertion_index = 1 if first_paragraph.find(_q(W_NS, "pPr")) is not None else 0
            first_paragraph.insert(insertion_index, marker_run)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _root_relationships() -> bytes:
    root = ET.Element(_q(REL_NS, "Relationships"))
    for rid, target, kind in (
        ("rId1", "word/document.xml", "officeDocument"),
        ("rId2", "docProps/core.xml", "core-properties"),
        ("rId3", "docProps/app.xml", "extended-properties"),
        ("rId4", "docProps/custom.xml", "custom-properties"),
    ):
        ET.SubElement(root, _q(REL_NS, "Relationship"), {
            "Id": rid,
            "Type": ("http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties"
                     if kind == "core-properties" else
                     f"http://schemas.openxmlformats.org/officeDocument/2006/relationships/{kind}"),
            "Target": target,
        })
    return _package_xml(root, "rel")


def _app_properties() -> bytes:
    namespace = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
    root = ET.Element(f"{{{namespace}}}Properties")
    ET.SubElement(root, f"{{{namespace}}}Application").text = "EInkXT Book Converter"
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def export_docx(book: BookDocument, path: Path) -> None:
    """Write a DOCX package with supported semantic text, structure, and resources."""
    original_book = book
    original_diagnostic_count = len(book.diagnostics)
    if book.source_format == 'epub':
        from copy import deepcopy
        from ..engine.external_notes import materialize_external_epub_notes, semantic_tokens
        from ..engine.scoped_links import prepare_single_document_links
        if any(semantic_tokens(node) & {'noteref', 'doc-noteref', 'footnote', 'endnote',
                                        'doc-footnote', 'doc-endnote'} for node in book.walk()):
            book = deepcopy(book)
            materialize_external_epub_notes(book)

            def strip_note_backlinks(node):
                kept = []
                for child in node.children:
                    if child.tag.rsplit('}', 1)[-1].lower() == 'a' and semantic_tokens(child) & {'backlink', 'doc-backlink'}:
                        if child.tail:
                            if kept:
                                kept[-1].tail = (kept[-1].tail or '') + child.tail
                            else:
                                node.text = (node.text or '') + child.tail
                    else:
                        strip_note_backlinks(child)
                        kept.append(child)
                node.children = kept

            for node in book.walk():
                kinds = semantic_tokens(node)
                if kinds & {'footnote', 'endnote', 'doc-footnote', 'doc-endnote'}:
                    # Word manages return navigation through native note parts.
                    strip_note_backlinks(node)
                if kinds & {'footnote', 'doc-footnote'}:
                    node.attributes['epub:type'] = 'footnote'
                elif kinds & {'endnote', 'doc-endnote'}:
                    node.attributes['epub:type'] = 'endnote'
                elif kinds & {'noteref', 'doc-noteref'}:
                    node.attributes['epub:type'] = 'noteref'
            book = prepare_single_document_links(book)
    image_payloads: dict[str, tuple[str, bytes]] = {}
    images: dict[str, tuple[str, bytes, str]] = {}
    image_relationships: dict[str, str] = {}
    relationships: list[dict[str, str]] = [
        {"id": "rId1", "type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles", "target": "styles.xml"},
        {"id": "rId2", "type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering", "target": "numbering.xml"},
    ]
    relationship_ids: dict[tuple[str, str], str] = {}
    notes_by_kind = {"footnote": [], "endnote": []}
    note_ids: dict[str, tuple[str, int]] = {}
    for node in book.walk():
        kind = node.attributes.get("epub:type", "")
        if kind not in notes_by_kind:
            role = node.attributes.get("role", "")
            kind = "footnote" if role == "doc-footnote" else "endnote" if role == "doc-endnote" else ""
        if kind not in notes_by_kind:
            continue
        notes_by_kind[kind].append(node)
        if node.attributes.get("id"):
            note_ids[node.attributes["id"]] = (kind, len(notes_by_kind[kind]))
    next_rid = 3
    image_sources = list(book.resources.items())
    if book.cover_bytes:
        image_sources.append(("cover", (book.cover_media_type or "image/jpeg", book.cover_bytes)))
    image_records: dict[tuple[str, bytes], tuple[str, bytes, str]] = {}
    for key, (media, payload) in image_sources:
        if not media.startswith("image/"):
            continue
        signature = (media, payload)
        record = image_records.get(signature)
        if record is None:
            extension = _safe_extension(media, key)
            package_path = f"word/media/image-{len(image_payloads) + 1}{extension}"
            image_payloads[package_path] = (media, payload)
            record = (media, payload, package_path)
            image_records[signature] = record
            rid = f"rId{next_rid}"
            next_rid += 1
            image_relationships[package_path] = rid
            relationships.append({
                "id": rid,
                "type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image",
                "target": package_path.removeprefix("word/"),
            })
        images[key] = record
        try:
            images[unquote(urlsplit(key).path)] = record
        except ValueError:
            pass
        images[posixpath.basename(key)] = record

    document = ET.Element(_q(W_NS, "document"))
    body = ET.SubElement(document, _q(W_NS, "body"))
    diagnostics: list[str] = []
    bookmark_names = _collect_bookmarks(book)
    bookmark_ids: dict[str, int] = {}
    image_counter = [0]
    context = {
        "images": images,
        "image_relationships": image_relationships,
        "relationships": relationships,
        "relationship_ids": relationship_ids,
        "bookmark_names": bookmark_names,
        "bookmark_ids": bookmark_ids,
        "diagnostics": diagnostics,
        "image_counter": image_counter,
        "note_ids": note_ids,
        "list_numbers": [],
    }
    if book.cover_bytes:
        cover_node = ContentNode("p", children=[ContentNode("img", attributes={"src": "cover", "alt": "Cover"})])
        _render_block(cover_node, body, context)
    for source_body in book.bodies:
        _render_block(source_body, body, context)
    sect = ET.SubElement(body, _q(W_NS, "sectPr"))
    ET.SubElement(sect, _q(W_NS, "pgSz"), {_q(W_NS, "w"): "11906", _q(W_NS, "h"): "16838"})
    ET.SubElement(sect, _q(W_NS, "pgMar"), {
        _q(W_NS, "top"): "1440", _q(W_NS, "right"): "1440",
        _q(W_NS, "bottom"): "1440", _q(W_NS, "left"): "1440",
        _q(W_NS, "header"): "720", _q(W_NS, "footer"): "720", _q(W_NS, "gutter"): "0",
    })

    note_kinds = {kind for kind, entries in notes_by_kind.items() if entries}
    # Render note parts before serializing relationships: notes can contain
    # images and hyperlinks that add relationship IDs.
    note_parts = {kind: _word_notes_xml(kind, notes_by_kind[kind], context) for kind in sorted(note_kinds)}
    for kind in sorted(note_kinds):
        rid = f"rId{len(relationships) + 1}"
        filename = "footnotes" if kind == "footnote" else "endnotes"
        relationships.append({
            "id": rid,
            "type": f"http://schemas.openxmlformats.org/officeDocument/2006/relationships/{filename}",
            "target": f"{filename}.xml",
        })

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.writestr("[Content_Types].xml", _content_types(image_payloads, note_kinds))
        archive.writestr("_rels/.rels", _root_relationships())
        archive.writestr("word/document.xml", ET.tostring(document, encoding="utf-8", xml_declaration=True))
        archive.writestr("word/styles.xml", _styles_xml())
        archive.writestr("word/numbering.xml", _numbering_xml(context["list_numbers"]))
        archive.writestr("word/_rels/document.xml.rels", _docx_relationships_xml(relationships))
        for kind in note_kinds:
            filename = "footnotes" if kind == "footnote" else "endnotes"
            archive.writestr(f"word/{filename}.xml", note_parts[kind])
            note_relationships = [rel for rel in relationships
                                  if rel['type'].rsplit('/', 1)[-1] in {'image', 'hyperlink'}]
            if note_relationships:
                archive.writestr(f"word/_rels/{filename}.xml.rels", _docx_relationships_xml(note_relationships))
        archive.writestr("docProps/core.xml", _core_properties(book))
        archive.writestr("docProps/app.xml", _app_properties())
        archive.writestr("docProps/custom.xml", _custom_properties(book))
        for package_path, (_media, payload) in image_payloads.items():
            archive.writestr(package_path, payload)
    if book is not original_book:
        original_book.diagnostics.extend(book.diagnostics[original_diagnostic_count:])
    original_book.diagnostics.extend(diagnostics)
