"""Native OpenDocument Text exporter."""
from __future__ import annotations

import mimetypes
import posixpath
import re
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

from ..book_model import BookDocument, ContentNode


OFFICE_NS = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
TEXT_NS = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
STYLE_NS = "urn:oasis:names:tc:opendocument:xmlns:style:1.0"
FO_NS = "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
XLINK_NS = "http://www.w3.org/1999/xlink"
DRAW_NS = "urn:oasis:names:tc:opendocument:xmlns:drawing:1.0"
TABLE_NS = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
META_NS = "urn:oasis:names:tc:opendocument:xmlns:meta:1.0"
DC_NS = "http://purl.org/dc/elements/1.1/"
MIMETYPE = "application/vnd.oasis.opendocument.text"

for prefix, namespace in (
    ("office", OFFICE_NS), ("text", TEXT_NS), ("style", STYLE_NS),
    ("fo", FO_NS), ("xlink", XLINK_NS), ("draw", DRAW_NS),
    ("table", TABLE_NS), ("meta", META_NS), ("dc", DC_NS),
):
    ET.register_namespace(prefix, namespace)


def _q(namespace: str, local: str) -> str:
    return f"{{{namespace}}}{local}"


def _append_text(parent: ET.Element, value: str | None) -> None:
    if not value:
        return
    if len(parent):
        last = parent[-1]
        last.tail = (last.tail or "") + value
    else:
        parent.text = (parent.text or "") + value


def _safe_image_extension(media_type: str, source_name: str) -> str:
    extension = mimetypes.guess_extension(media_type.split(";", 1)[0].strip()) or Path(source_name).suffix
    extension = extension.lower() if extension else ".bin"
    if not re.fullmatch(r"\.[a-z0-9]{1,10}", extension):
        return ".bin"
    return extension


def _render_children(node: ContentNode, parent: ET.Element, images: dict[str, str],
                     diagnostics: list[str]) -> None:
    _append_text(parent, node.text)
    for child in node.children:
        _render_node(child, parent, images, diagnostics)
        _append_text(parent, child.tail)


def _bookmark(parent: ET.Element, name: str, start: bool) -> None:
    if not name:
        return
    tag = "bookmark-start" if start else "bookmark-end"
    ET.SubElement(parent, _q(TEXT_NS, tag), {_q(TEXT_NS, "name"): name})


def _render_list_item(node: ContentNode, parent: ET.Element, images: dict[str, str],
                      diagnostics: list[str], start: str = "") -> None:
    value = node.attributes.get("value", "") or start
    attrs = {_q(TEXT_NS, "start-value"): value} if value.isdecimal() and len(value) < 10 and int(value) > 0 else {}
    override = {"1": "NumberedList", "a": "NumberedListLowerAlpha", "A": "NumberedListUpperAlpha",
                "i": "NumberedListLowerRoman", "I": "NumberedListUpperRoman", "bullet": "BulletList"}.get(
                    node.attributes.get("data-odt-list-format", ""))
    if override:
        attrs[_q(TEXT_NS, "style-override")] = override
    header = node.attributes.get("data-odt-list-header") == "true"
    item = ET.SubElement(parent, _q(TEXT_NS, "list-header" if header else "list-item"), {} if header else attrs)
    paragraph = None

    def append_text(text):
        nonlocal paragraph
        if not text or (paragraph is None and not text.strip()):
            return
        if paragraph is None:
            paragraph = ET.SubElement(item, _q(TEXT_NS, "p"))
        _append_text(paragraph, text)

    append_text(node.text)
    for child in node.children:
        tag = child.tag.rsplit("}", 1)[-1].lower()
        if tag in {"p", "ul", "ol", "table", "blockquote", "pre"} or re.fullmatch(r"h[1-6]", tag):
            paragraph = None
            _render_node(child, item, images, diagnostics)
        else:
            if paragraph is None:
                paragraph = ET.SubElement(item, _q(TEXT_NS, "p"))
            _render_node(child, paragraph, images, diagnostics)
        append_text(child.tail)
    if not len(item):
        ET.SubElement(item, _q(TEXT_NS, "p"))


def _render_table_cell(node: ContentNode, parent: ET.Element, images: dict[str, str],
                       diagnostics: list[str]) -> None:
    cell = ET.SubElement(parent, _q(TABLE_NS, "table-cell"))
    has_paragraph = any(child.tag.rsplit("}", 1)[-1].lower() in {"p", "h1", "h2", "h3", "h4", "h5", "h6", "ul", "ol", "table"} for child in node.children)
    if has_paragraph:
        _render_children(node, cell, images, diagnostics)
    else:
        paragraph = ET.SubElement(cell, _q(TEXT_NS, "p"))
        _append_text(paragraph, node.text)
        for child in node.children:
            _render_node(child, paragraph, images, diagnostics)
            _append_text(paragraph, child.tail)


def _render_node(node: ContentNode, parent: ET.Element, images: dict[str, str],
                 diagnostics: list[str]) -> None:
    tag = node.tag.rsplit("}", 1)[-1].lower()
    attributes = node.attributes
    anchor_id = attributes.get("id", "")

    if tag == "odt-note":
        kind = attributes["kind"]
        note = ET.SubElement(parent, _q(TEXT_NS, "note"), {
            _q(TEXT_NS, "id"): anchor_id, _q(TEXT_NS, "note-class"): kind})
        citation_attrs = {}
        if attributes.get("custom-label"):
            citation_attrs[_q(TEXT_NS, "label")] = attributes["custom-label"]
        ET.SubElement(note, _q(TEXT_NS, "note-citation"), citation_attrs).text = attributes["label"]
        body = ET.SubElement(note, _q(TEXT_NS, "note-body"))
        # ODF note bodies contain blocks. HTML/FB2 notes may contain bare
        # text and inline elements, so collect those into paragraphs.
        paragraph = None

        def append_inline_text(text):
            nonlocal paragraph
            if not text or (paragraph is None and not text.strip()):
                return
            if paragraph is None:
                paragraph = ET.SubElement(body, _q(TEXT_NS, "p"))
            _append_text(paragraph, text)

        append_inline_text(node.text)
        block_tags = {"p", "title", "subtitle", "empty-line", "v", "text-author", "date",
                      "blockquote", "pre", "aside", "footnote", "ul", "ol", "table",
                      "body", "section", "div", "article", "poem", "stanza"}
        for child in node.children:
            child_tag = child.tag.rsplit("}", 1)[-1].lower()
            if child_tag in block_tags or re.fullmatch(r"h[1-6]", child_tag):
                paragraph = None
                _render_node(child, body, images, diagnostics)
            else:
                if paragraph is None:
                    paragraph = ET.SubElement(body, _q(TEXT_NS, "p"))
                _render_node(child, paragraph, images, diagnostics)
            append_inline_text(child.tail)
        if not len(body):
            ET.SubElement(body, _q(TEXT_NS, "p"))
        return
    if tag == "odt-note-ref":
        ref = ET.SubElement(parent, _q(TEXT_NS, "note-ref"), {
            _q(TEXT_NS, "ref-name"): attributes["target"], _q(TEXT_NS, "reference-format"): "text",
            _q(TEXT_NS, "note-class"): attributes["kind"]})
        ref.text = attributes["label"]
        return

    if tag in {"body", "section", "div", "article", "html", "poem", "stanza"}:
        if anchor_id:
            _bookmark(parent, anchor_id, True)
        _render_children(node, parent, images, diagnostics)
        if anchor_id:
            _bookmark(parent, anchor_id, False)
        return
    if tag in {"bookmark", "bookmark-start"}:
        _bookmark(parent, anchor_id or attributes.get("name", ""), True)
        _append_text(parent, node.text)
        return
    if tag == "bookmark-end":
        _bookmark(parent, anchor_id or attributes.get("name", ""), False)
        return
    if tag in {"p", "title", "subtitle", "empty-line", "v", "text-author", "date", "blockquote", "pre", "aside", "footnote"}:
        paragraph_attrs: dict[str, str] = {}
        if tag == "blockquote":
            paragraph_attrs[_q(TEXT_NS, "style-name")] = "Quote"
        elif tag in {"pre"}:
            paragraph_attrs[_q(TEXT_NS, "style-name")] = "CodeBlock"
        elif tag in {"aside", "footnote"}:
            paragraph_attrs[_q(TEXT_NS, "style-name")] = "Footnote"
        paragraph = ET.SubElement(parent, _q(TEXT_NS, "p"), paragraph_attrs)
        if anchor_id:
            _bookmark(paragraph, anchor_id, True)
        _render_children(node, paragraph, images, diagnostics)
        if anchor_id:
            _bookmark(paragraph, anchor_id, False)
        return
    if re.fullmatch(r"h[1-6]", tag):
        level = tag[1]
        heading = ET.SubElement(parent, _q(TEXT_NS, "h"), {
            _q(TEXT_NS, "outline-level"): level,
            _q(TEXT_NS, "style-name"): f"Heading{level}",
        })
        if anchor_id:
            _bookmark(heading, anchor_id, True)
        _render_children(node, heading, images, diagnostics)
        if anchor_id:
            _bookmark(heading, anchor_id, False)
        return
    if tag in {"ul", "ol"}:
        formats = {"1": "NumberedList", "a": "NumberedListLowerAlpha", "A": "NumberedListUpperAlpha",
                   "i": "NumberedListLowerRoman", "I": "NumberedListUpperRoman"}
        style = formats.get(attributes.get("type", "1"), "NumberedList") if tag == "ol" else "BulletList"
        list_element = ET.SubElement(parent, _q(TEXT_NS, "list"), {
            _q(TEXT_NS, "style-name"): style,
        })
        first_item = True
        for child in node.children:
            if child.tag.rsplit("}", 1)[-1].lower() == "li":
                _render_list_item(child, list_element, images, diagnostics,
                                  attributes.get("start", "") if first_item and tag == "ol" else "")
                if child.attributes.get("data-odt-list-header") != "true":
                    first_item = False
            else:
                _render_node(child, list_element, images, diagnostics)
            _append_text(list_element, child.tail)
        return
    if tag == "li":
        _render_list_item(node, parent, images, diagnostics)
        return
    if tag in {"thead", "tbody"}:
        _render_children(node, parent, images, diagnostics)
        return
    if tag == "tr":
        row = ET.SubElement(parent, _q(TABLE_NS, "table-row"))
        _append_text(row, node.text)
        for child in node.children:
            if child.tag.rsplit("}", 1)[-1].lower() in {"td", "th"}:
                _render_table_cell(child, row, images, diagnostics)
            else:
                _render_node(child, row, images, diagnostics)
            _append_text(row, child.tail)
        return
    if tag == "table":
        table = ET.SubElement(parent, _q(TABLE_NS, "table"), {
            _q(TABLE_NS, "name"): f"Table{len(parent) + 1}",
        })
        _append_text(table, node.text)
        for child in node.children:
            _render_node(child, table, images, diagnostics)
            _append_text(table, child.tail)
        return
    if tag == "tr":
        row = ET.SubElement(parent, _q(TABLE_NS, "table-row"))
        for child in node.children:
            if child.tag.rsplit("}", 1)[-1].lower() in {"td", "th"}:
                _render_table_cell(child, row, images, diagnostics)
            else:
                _render_node(child, row, images, diagnostics)
        return
    if tag in {"td", "th"}:
        _render_table_cell(node, parent, images, diagnostics)
        return
    if tag in {"img", "image"}:
        source = attributes.get("src", attributes.get("href", ""))
        resource = images.get(source)
        if resource is None:
            try:
                resource = images.get(unquote(urlsplit(source).path))
            except ValueError:
                pass
        if resource:
            frame = ET.SubElement(parent, _q(DRAW_NS, "frame"), {
                _q(DRAW_NS, "style-name"): "Graphics",
                _q(DRAW_NS, "name"): f"Image{len(parent) + 1}",
                _q(TEXT_NS, "anchor-type"): "as-char",
            })
            ET.SubElement(frame, _q(DRAW_NS, "image"), {
                _q(XLINK_NS, "href"): resource,
                _q(XLINK_NS, "type"): "simple",
                _q(XLINK_NS, "show"): "embed",
                _q(XLINK_NS, "actuate"): "onLoad",
            })
        else:
            alt = attributes.get("alt", "").strip()
            _append_text(parent, f"[Image: {alt}]" if alt else "[Image]")
            diagnostics.append("ODT export could not resolve an embedded image; inserted an alt-text placeholder.")
        return
    if tag == "span" and node.text == "\t" and not node.children:
        if anchor_id:
            _bookmark(parent, anchor_id, True)
        ET.SubElement(parent, _q(TEXT_NS, "tab"))
        if anchor_id:
            _bookmark(parent, anchor_id, False)
        return
    if tag in {"strong", "b", "em", "i", "emphasis", "del", "s", "code", "sup", "sub"}:
        style = {
            "strong": "Strong", "b": "Strong", "em": "Emphasis", "i": "Emphasis",
            "emphasis": "Emphasis", "del": "Strike", "s": "Strike", "code": "Code",
            "sup": "Superscript", "sub": "Subscript",
        }[tag]
        span = ET.SubElement(parent, _q(TEXT_NS, "span"), {_q(TEXT_NS, "style-name"): style})
        if anchor_id:
            _bookmark(parent, anchor_id, True)
        _render_children(node, span, images, diagnostics)
        if anchor_id:
            _bookmark(parent, anchor_id, False)
        return
    if tag == "a":
        href = attributes.get("href", "")
        link = ET.SubElement(parent, _q(TEXT_NS, "a"), {_q(XLINK_NS, "href"): href} if href else {})
        if anchor_id:
            _bookmark(parent, anchor_id, True)
        _render_children(node, link, images, diagnostics)
        if anchor_id:
            _bookmark(parent, anchor_id, False)
        return
    if tag == "br":
        ET.SubElement(parent, _q(TEXT_NS, "line-break"))
        return
    if tag == "hr":
        paragraph = ET.SubElement(parent, _q(TEXT_NS, "p"))
        _append_text(paragraph, "—")
        return
    if tag == "input" and attributes.get("type", "").lower() == "checkbox":
        checked = attributes.get("checked", "").lower() in {"1", "true", "checked"}
        _append_text(parent, "☒ " if checked else "☐ ")
        return
    if anchor_id:
        _bookmark(parent, anchor_id, True)
    _render_children(node, parent, images, diagnostics)
    if anchor_id:
        _bookmark(parent, anchor_id, False)


def _automatic_styles(root: ET.Element) -> None:
    automatic = ET.SubElement(root, _q(OFFICE_NS, "automatic-styles"))
    styles = {
        "Strong": {_q(FO_NS, "font-weight"): "bold"},
        "Emphasis": {_q(FO_NS, "font-style"): "italic"},
        "Strike": {_q(FO_NS, "text-line-through-style"): "solid"},
        "Code": {_q(STYLE_NS, "font-name"): "Courier New"},
        "Superscript": {_q(STYLE_NS, "text-position"): "super 58%"},
        "Subscript": {_q(STYLE_NS, "text-position"): "sub 58%"},
    }
    for name, properties in styles.items():
        style = ET.SubElement(automatic, _q(STYLE_NS, "style"), {
            _q(STYLE_NS, "name"): name, _q(STYLE_NS, "family"): "text",
        })
        ET.SubElement(style, _q(STYLE_NS, "text-properties"), properties)
    for name, properties in (
        ("Quote", {_q(FO_NS, "margin-left"): "0.5in", _q(FO_NS, "margin-right"): "0.25in"}),
        ("Footnote", {_q(FO_NS, "font-size"): "9pt", _q(FO_NS, "font-style"): "italic"}),
        ("CodeBlock", {_q(STYLE_NS, "font-name"): "Courier New"}),
    ):
        style = ET.SubElement(automatic, _q(STYLE_NS, "style"), {
            _q(STYLE_NS, "name"): name, _q(STYLE_NS, "family"): "paragraph",
        })
        ET.SubElement(style, _q(STYLE_NS, "paragraph-properties"), {})
        ET.SubElement(style, _q(STYLE_NS, "text-properties"), properties)
    for level in range(1, 7):
        heading = ET.SubElement(automatic, _q(STYLE_NS, "style"), {
            _q(STYLE_NS, "name"): f"Heading{level}", _q(STYLE_NS, "family"): "paragraph",
        })
        ET.SubElement(heading, _q(STYLE_NS, "paragraph-properties"), {
            _q(FO_NS, "keep-with-next"): "always",
        })
        ET.SubElement(heading, _q(STYLE_NS, "text-properties"), {
            _q(FO_NS, "font-weight"): "bold",
            _q(FO_NS, "font-size"): f"{max(12, 20 - level)}pt",
        })
    for name, number_format in (("BulletList", ""), ("NumberedList", "1"),
                                ("NumberedListLowerAlpha", "a"), ("NumberedListUpperAlpha", "A"),
                                ("NumberedListLowerRoman", "i"), ("NumberedListUpperRoman", "I")):
        list_style = ET.SubElement(automatic, _q(TEXT_NS, "list-style"), {_q(STYLE_NS, "name"): name})
        for level in range(1, 11):
            if not number_format:
                ET.SubElement(list_style, _q(TEXT_NS, "list-level-style-bullet"), {
                    _q(TEXT_NS, "level"): str(level), _q(TEXT_NS, "bullet-char"): "•",
                })
            else:
                ET.SubElement(list_style, _q(TEXT_NS, "list-level-style-number"), {
                    _q(TEXT_NS, "level"): str(level), _q(STYLE_NS, "num-format"): number_format,
                    _q(STYLE_NS, "num-suffix"): ".",
                })


def _metadata_xml(book: BookDocument) -> bytes:
    root = ET.Element(_q(OFFICE_NS, "document-meta"), {_q(OFFICE_NS, "version"): "1.3"})
    meta = ET.SubElement(root, _q(OFFICE_NS, "meta"))
    if book.metadata.title:
        ET.SubElement(meta, _q(DC_NS, "title")).text = book.metadata.title
    for author in book.metadata.authors:
        ET.SubElement(meta, _q(DC_NS, "creator")).text = author
    if book.metadata.publisher:
        ET.SubElement(meta, _q(DC_NS, "publisher")).text = book.metadata.publisher
    if book.metadata.description:
        ET.SubElement(meta, _q(DC_NS, "description")).text = book.metadata.description
    if book.metadata.language:
        ET.SubElement(meta, _q(DC_NS, "language")).text = book.metadata.language
    if book.metadata.date:
        ET.SubElement(meta, _q(DC_NS, "date")).text = book.metadata.date
    for identifier in book.metadata.identifiers:
        ET.SubElement(meta, _q(DC_NS, "identifier")).text = identifier
    for subject in book.metadata.subjects:
        ET.SubElement(meta, _q(DC_NS, "subject")).text = subject
        ET.SubElement(meta, _q(META_NS, "keyword")).text = subject
    if book.metadata.rights:
        ET.SubElement(meta, _q(META_NS, "user-defined"), {_q(META_NS, "name"): "rights"}).text = book.metadata.rights
    if book.metadata.series:
        ET.SubElement(meta, _q(META_NS, "user-defined"), {_q(META_NS, "name"): "series"}).text = book.metadata.series
    if book.metadata.series_index:
        ET.SubElement(meta, _q(META_NS, "user-defined"), {_q(META_NS, "name"): "series-index"}).text = book.metadata.series_index
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _styles_xml() -> bytes:
    root = ET.Element(_q(OFFICE_NS, "document-styles"), {_q(OFFICE_NS, "version"): "1.3"})
    styles = ET.SubElement(root, _q(OFFICE_NS, "styles"))
    default = ET.SubElement(styles, _q(STYLE_NS, "default-style"), {_q(STYLE_NS, "family"): "paragraph"})
    ET.SubElement(default, _q(STYLE_NS, "paragraph-properties"), {
        _q(FO_NS, "orphans"): "2", _q(FO_NS, "widows"): "2",
    })
    ET.SubElement(default, _q(STYLE_NS, "text-properties"), {_q(FO_NS, "font-size"): "11pt"})
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _manifest_xml(images: dict[str, tuple[str, bytes]]) -> bytes:
    manifest_ns = "urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"
    ET.register_namespace("manifest", manifest_ns)
    root = ET.Element(_q(manifest_ns, "manifest"), {_q(manifest_ns, "version"): "1.3"})
    entries = [
        ("/", MIMETYPE),
        ("content.xml", "text/xml"),
        ("meta.xml", "text/xml"),
        ("styles.xml", "text/xml"),
    ]
    entries.extend((name, media) for name, (media, _) in images.items())
    for name, media in entries:
        ET.SubElement(root, _q(manifest_ns, "file-entry"), {
            _q(manifest_ns, "full-path"): name,
            _q(manifest_ns, "media-type"): media,
        })
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _prepare_odt_notes(book: BookDocument) -> BookDocument:
    from copy import deepcopy
    from ..engine.external_notes import materialize_external_epub_notes, semantic_tokens
    from ..engine.scoped_links import prepare_single_document_links

    if not any(semantic_tokens(n) & {"noteref", "doc-noteref", "footnote", "endnote",
                                     "doc-footnote", "doc-endnote"} for n in book.walk()):
        return book
    book = deepcopy(book)
    materialize_external_epub_notes(book)
    book = prepare_single_document_links(book)
    targets = {}
    for node in book.walk():
        kinds = semantic_tokens(node)
        if node.attributes.get("id") and kinds & {"footnote", "endnote", "doc-footnote", "doc-endnote"}:
            targets[node.attributes["id"]] = node
    emitted = {}
    counters = {"footnote": 0, "endnote": 0}

    def strip_backlinks(node):
        kept = []
        for child in node.children:
            if child.tag.rsplit("}", 1)[-1].lower() == "a" and semantic_tokens(child) & {"backlink", "doc-backlink"}:
                if child.tail:
                    if kept:
                        kept[-1].tail = (kept[-1].tail or "") + child.tail
                    else:
                        node.text = (node.text or "") + child.tail
            else:
                strip_backlinks(child)
                kept.append(child)
        node.children = kept

    def rewrite(parent):
        children = []
        for child in parent.children:
            ident = child.attributes.get("id", "")
            if ident in targets and targets[ident] is child:
                # The note is emitted at its first reference, where ODF requires it.
                if child.tail:
                    if children:
                        children[-1].tail = (children[-1].tail or "") + child.tail
                    else:
                        parent.text = (parent.text or "") + child.tail
                continue
            kinds = semantic_tokens(child)
            href = child.attributes.get("href", "")
            target = unquote(href[1:]) if href.startswith("#") else ""
            if child.tag.rsplit("}", 1)[-1].lower() == "a" and kinds & {"noteref", "doc-noteref"} and target in targets:
                if target not in emitted:
                    source = targets[target]
                    kind = "endnote" if semantic_tokens(source) & {"endnote", "doc-endnote"} else "footnote"
                    counters[kind] += 1
                    label = (source.attributes.get("data-odt-custom-label")
                             or source.attributes.get("data-odt-note-label") or str(counters[kind]))
                    note_id = f"einkxt-{kind}-{counters[kind]}"
                    emitted[target] = note_id, label
                    note = deepcopy(source)
                    strip_backlinks(note)
                    note.tag = "odt-note"
                    note.attributes = {"id": note_id, "kind": kind, "label": label,
                                       "custom-label": source.attributes.get("data-odt-custom-label", "")}
                    note.tail = child.tail
                else:
                    note_id, label = emitted[target]
                    note = ContentNode("odt-note-ref", attributes={
                        "target": note_id, "label": label,
                        "kind": "endnote" if semantic_tokens(targets[target]) & {"endnote", "doc-endnote"} else "footnote",
                    }, tail=child.tail)
                children.append(note)
            else:
                if kinds & {"footnote", "endnote", "doc-footnote", "doc-endnote"}:
                    # An unreferenced note remains readable as ordinary blocks.
                    child.tag = "div"
                rewrite(child)
                children.append(child)
        parent.children = children

    # Keep unreferenced notes readable as ordinary blocks.
    referenced = {unquote(n.attributes.get("href", "")[1:]) for n in book.walk()
                  if n.attributes.get("href", "").startswith("#") and semantic_tokens(n) & {"noteref", "doc-noteref"}}
    targets = {key: value for key, value in targets.items() if key in referenced}
    for body in book.bodies:
        rewrite(body)
    return book


def export_odt(book: BookDocument, path: Path) -> None:
    """Write an ODT package with metadata, semantic blocks, links, bookmarks and images."""
    book = _prepare_odt_notes(book)
    image_payloads: dict[str, tuple[str, bytes]] = {}
    image_map: dict[str, str] = {}
    for index, (key, (media_type, payload)) in enumerate(book.resources.items(), 1):
        if not media_type.startswith("image/"):
            continue
        extension = _safe_image_extension(media_type, key)
        filename = f"Pictures/image-{index}{extension}"
        image_payloads[filename] = (media_type, payload)
        image_map[key] = filename
        try:
            image_map[unquote(urlsplit(key).path)] = filename
        except ValueError:
            pass
        image_map[posixpath.basename(key)] = filename
    if book.cover_bytes:
        media_type = book.cover_media_type or "image/jpeg"
        extension = _safe_image_extension(media_type, "cover")
        filename = f"Pictures/cover{extension}"
        image_payloads[filename] = (media_type, book.cover_bytes)
        image_map["cover"] = filename

    content_root = ET.Element(_q(OFFICE_NS, "document-content"), {
        _q(OFFICE_NS, "version"): "1.3",
    })
    _automatic_styles(content_root)
    body = ET.SubElement(content_root, _q(OFFICE_NS, "body"))
    text_body = ET.SubElement(body, _q(OFFICE_NS, "text"))
    diagnostics: list[str] = []
    for source_body in book.bodies:
        _render_children(source_body, text_body, image_map, diagnostics)

    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("mimetype", MIMETYPE, compress_type=zipfile.ZIP_STORED)
        archive.writestr("content.xml", ET.tostring(content_root, encoding="utf-8", xml_declaration=True))
        archive.writestr("meta.xml", _metadata_xml(book))
        archive.writestr("styles.xml", _styles_xml())
        archive.writestr("META-INF/manifest.xml", _manifest_xml(image_payloads))
        for filename, (_, payload) in image_payloads.items():
            archive.writestr(filename, payload, compress_type=zipfile.ZIP_DEFLATED)
    book.diagnostics.extend(diagnostics)
