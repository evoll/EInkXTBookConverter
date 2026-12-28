from __future__ import annotations
import xml.etree.ElementTree as ET
import base64
import re
from pathlib import Path
from ..book_model import BookDocument
from ..xml_nodes import to_element, local_name

FB_NS = "http://www.gribuser.ru/xml/fictionbook/2.0"
ET.register_namespace("", FB_NS)
ET.register_namespace("epub", "http://www.idpf.org/2007/ops")

def export_fb2(book: BookDocument, path: Path) -> None:
    from ..engine.scoped_links import prepare_single_document_links
    # Linked EPUB note documents may be outside the spine. Materialize
    # referenced notes on an export copy before flattening document links.
    if book.source_format == 'epub':
        from copy import deepcopy
        from ..engine.external_notes import materialize_external_epub_notes, semantic_tokens
        if any(semantic_tokens(node) & {'noteref', 'doc-noteref', 'footnote', 'endnote',
                                        'doc-footnote', 'doc-endnote'} for node in book.walk()):
            book = deepcopy(book)
            materialize_external_epub_notes(book)
            for node in book.walk():
                # Preserve existing EPUB structures and multi-token types.
                if '{http://www.idpf.org/2007/ops}type' in node.attributes or 'epub:type' in node.attributes:
                    continue
                kinds = semantic_tokens(node)
                if kinds & {'doc-footnote', 'doc-endnote'}:
                    node.tag = 'aside'
                    node.attributes['{http://www.idpf.org/2007/ops}type'] = (
                        'endnote' if kinds & {'endnote', 'doc-endnote'} else 'footnote')
                elif kinds & {'doc-noteref'}:
                    node.attributes['{http://www.idpf.org/2007/ops}type'] = 'noteref'
                elif kinds & {'doc-backlink'}:
                    node.attributes['{http://www.idpf.org/2007/ops}type'] = 'backlink'
    book = prepare_single_document_links(book)
    root = ET.Element(f"{{{FB_NS}}}FictionBook", book.properties.get("root_attributes", {}))
    auxiliary_nodes = book.properties.get("auxiliary_nodes", [])
    for auxiliary in auxiliary_nodes:
        if local_name(auxiliary.tag) == "stylesheet":
            stylesheet = ET.Element(f"{{{FB_NS}}}stylesheet", auxiliary.attributes)
            stylesheet.text, stylesheet.tail = auxiliary.text, auxiliary.tail
            root.append(stylesheet)
    if book.source_metadata_tree is not None:
        root.append(to_element(book.source_metadata_tree))
    else:
        import uuid
        from datetime import datetime, timezone

        description = ET.SubElement(root, f"{{{FB_NS}}}description")
        generated_markers = []
        title_info = ET.SubElement(description, f"{{{FB_NS}}}title-info")
        # FB2 requires at least one genre, author and language. Subjects are
        # kept in keywords; a match=0 "unrecognised" genre is a schema-valid sentinel.
        ET.SubElement(title_info, f"{{{FB_NS}}}genre", {"match": "0"}).text = "unrecognised"
        if book.metadata.authors:
            for author in book.metadata.authors:
                author_el = ET.SubElement(title_info, f"{{{FB_NS}}}author")
                ET.SubElement(author_el, f"{{{FB_NS}}}nickname").text = author
        else:
            author_el = ET.SubElement(title_info, f"{{{FB_NS}}}author")
            ET.SubElement(author_el, f"{{{FB_NS}}}nickname").text = "Unknown"
            generated_markers.append(("einkxt:generated-author-placeholder", "1"))
        ET.SubElement(title_info, f"{{{FB_NS}}}book-title").text = book.metadata.title or path.stem
        if book.metadata.description:
            annotation = ET.SubElement(title_info, f"{{{FB_NS}}}annotation")
            ET.SubElement(annotation, f"{{{FB_NS}}}p").text = book.metadata.description
        if book.metadata.subjects:
            ET.SubElement(title_info, f"{{{FB_NS}}}keywords").text = ", ".join(book.metadata.subjects)
        if book.metadata.date:
            date_attrs = {"value": book.metadata.date} if re.fullmatch(r"\d{4}-\d{2}-\d{2}", book.metadata.date) else {}
            date_el = ET.SubElement(title_info, f"{{{FB_NS}}}date", date_attrs)
            date_el.text = book.metadata.date
        ET.SubElement(title_info, f"{{{FB_NS}}}lang").text = book.metadata.language or "en"
        if not book.metadata.language:
            generated_markers.append(("einkxt:generated-language-default", "en"))
        if book.metadata.series:
            ET.SubElement(title_info, f"{{{FB_NS}}}sequence", {"name": book.metadata.series, "number": book.metadata.series_index})
        document_info = ET.SubElement(description, f"{{{FB_NS}}}document-info")
        document_authors = book.metadata.authors or ["EInkXT Book Converter"]
        for author in document_authors:
            author_el = ET.SubElement(document_info, f"{{{FB_NS}}}author")
            ET.SubElement(author_el, f"{{{FB_NS}}}nickname").text = author
        ET.SubElement(document_info, f"{{{FB_NS}}}program-used").text = "EInkXT Book Converter"
        created = datetime.now(timezone.utc).date().isoformat()
        ET.SubElement(document_info, f"{{{FB_NS}}}date", {"value": created}).text = created
        primary_id = next((value for value in book.metadata.identifiers if value and not any(ch.isspace() for ch in value)), None)
        if primary_id is None:
            primary_id = str(uuid.uuid4())
            generated_markers.append(("einkxt:generated-document-id", primary_id))
        ET.SubElement(document_info, f"{{{FB_NS}}}id").text = primary_id
        ET.SubElement(document_info, f"{{{FB_NS}}}version").text = "1.0"
        if book.metadata.title or book.metadata.publisher or book.metadata.identifiers:
            publish_info = ET.SubElement(description, f"{{{FB_NS}}}publish-info")
            if book.metadata.title:
                ET.SubElement(publish_info, f"{{{FB_NS}}}book-name").text = book.metadata.title
            if book.metadata.publisher:
                ET.SubElement(publish_info, f"{{{FB_NS}}}publisher").text = book.metadata.publisher
            isbn = next((value for value in book.metadata.identifiers if "isbn" in value.lower()), None)
            if isbn:
                ET.SubElement(publish_info, f"{{{FB_NS}}}isbn").text = isbn
        if book.metadata.rights:
            ET.SubElement(description, f"{{{FB_NS}}}custom-info", {"info-type": "rights"}).text = book.metadata.rights
        for info_type, marker_value in generated_markers:
            ET.SubElement(description, f"{{{FB_NS}}}custom-info", {"info-type": info_type}).text = marker_value
    resource_ids = {}
    for index, (key, (media, payload)) in enumerate(book.resources.items(), 1):
        if not media.startswith("image/"):
            continue  # FB2 binary resources are intended for embedded media, not CSS/fonts.
        resource_id = key if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", key) else f"einkxt-resource-{index}"
        resource_ids[key] = resource_id
    footnote_target_ids = {}
    footnote_section_ids = {}
    for node in book.walk():
        label = node.attributes.get("data-markdown-footnote-label", "")
        epub_type = node.attributes.get("epub:type", node.attributes.get("{http://www.idpf.org/2007/ops}type", ""))
        is_footnote = bool(label) or (local_name(node.tag) == "aside" and epub_type in {"footnote", "endnote"})
        if is_footnote:
            original_id = node.attributes.get("id", "")
            if label:
                section_id = "einkxt_footnote_label_" + label.encode("utf-8").hex()
            else:
                section_id = "einkxt_footnote_id_" + original_id.encode("utf-8").hex()
            footnote_section_ids[id(node)] = section_id
            if original_id:
                footnote_target_ids[original_id] = section_id
    footnote_ref_counter = 0
    for node in book.walk():
        if node.attributes.get("data-markdown-footnote-ref") and not node.attributes.get("id"):
            footnote_ref_counter += 1
            node.attributes["id"] = f"einkxt_fnref_{footnote_ref_counter}"
    used_fb2_ids = {
        value for node in book.walk() for key, value in node.attributes.items()
        if key == "id" and value
    }
    fb2_list_id_counter = 0

    def next_fb2_list_id(prefix):
        nonlocal fb2_list_id_counter
        while True:
            fb2_list_id_counter += 1
            candidate = f"einkxt_list_{prefix}_{fb2_list_id_counter}"
            if candidate not in used_fb2_ids:
                used_fb2_ids.add(candidate)
                return candidate

    # HTML list items may be link targets, including EPUB endnotes. Encode
    # their identity in the generated section ID so it survives FB2/FB3.
    import json
    list_item_ids = {}
    for node in book.walk():
        if local_name(node.tag) != "li" or not node.attributes.get("id"):
            continue
        attributes = {key: value for key, value in node.attributes.items()
                      if key in {"id", "role", "data-task", "epub:type",
                                 "{http://www.idpf.org/2007/ops}type"}}
        payload = json.dumps(attributes, ensure_ascii=False, sort_keys=True).encode().hex()
        generated = next_fb2_list_id("item_source_" + payload)
        list_item_ids[id(node)] = generated
        footnote_target_ids[node.attributes["id"]] = generated

    def is_fb2_inline_tag(tag_name):
        return tag_name in {"strong", "emphasis", "style", "a", "strikethrough",
                            "sub", "sup", "code", "image"}

    def fb2_list_paragraph(node, prefix, marker):
        valid_attrs = {key: value for key, value in node.attributes.items()
                       if key in {"id", "style", "{http://www.w3.org/XML/1998/namespace}lang"}}
        paragraph = ET.Element(f"{{{FB_NS}}}p", valid_attrs)
        paragraph.set("style", marker)
        paragraph.text = prefix + (node.text or "")
        previous = None
        for child in node.children:
            if local_name(child.tag) == "input" and child.attributes.get("type", "").lower() == "checkbox":
                tail = child.tail or ""
                if previous is None:
                    paragraph.text = (paragraph.text or "") + tail
                else:
                    previous.tail = (previous.tail or "") + tail
                continue
            mapped = fb2_node(child)
            paragraph.append(mapped)
            previous = mapped
        paragraph.tail = node.tail
        return paragraph

    def fb2_list_node(node):
        list_tag = local_name(node.tag)
        try:
            start_number = max(1, int(node.attributes.get("start", "1")))
        except (TypeError, ValueError):
            start_number = 1
        list_prefix = f"ol_start_{start_number}" if list_tag == "ol" and start_number > 1 else list_tag
        list_section = ET.Element(f"{{{FB_NS}}}section", {"id": next_fb2_list_id(list_prefix)})
        for item_index, item in enumerate(node.children, 1):
            if local_name(item.tag) != "li":
                continue
            task_state = item.attributes.get("data-task")
            item_prefix = "item_" + task_state if task_state in {"checked", "unchecked"} else "item"
            item_section = ET.SubElement(list_section, f"{{{FB_NS}}}section", {"id": list_item_ids.get(id(item)) or next_fb2_list_id(item_prefix)})
            number = start_number + item_index - 1
            if list_tag == "ol":
                list_marker, list_prefix_text = f"einkxt-list-item:ol:{number}", f"{number}. "
            else:
                list_marker, list_prefix_text = "einkxt-list-item:ul", "• "
            task_prefix = "[x] " if task_state == "checked" else "[ ] " if task_state == "unchecked" else ""
            first_content = True

            if item.text and item.text.strip():
                content = ET.SubElement(item_section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
                marker = list_marker + (":" + task_state if task_state else "")
                paragraph = ET.SubElement(content, f"{{{FB_NS}}}p", {"style": marker})
                paragraph.text = task_prefix + list_prefix_text + item.text
                first_content = False

            for child in item.children:
                child_tag = local_name(child.tag)
                if child_tag in {"ul", "ol"}:
                    item_section.append(fb2_list_node(child))
                    continue
                if child_tag == "input" and child.attributes.get("type", "").lower() == "checkbox":
                    if child.tail and child.tail.strip():
                        content = ET.SubElement(item_section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
                        marker = list_marker + (":" + task_state if task_state else "") if first_content else "einkxt-list-continuation"
                        prefix = (task_prefix + list_prefix_text) if first_content else ""
                        paragraph = ET.SubElement(content, f"{{{FB_NS}}}p", {"style": marker})
                        paragraph.text = prefix + child.tail
                        first_content = False
                    continue
                content = ET.SubElement(item_section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
                if child_tag == "p":
                    if first_content:
                        marker = list_marker + (":" + task_state if task_state else "")
                        prefix = task_prefix + list_prefix_text
                        content.append(fb2_list_paragraph(child, prefix, marker))
                        first_content = False
                    else:
                        paragraph = fb2_node(child)
                        paragraph.set("style", "einkxt-list-continuation")
                        content.append(paragraph)
                else:
                    mapped = fb2_node(child)
                    if is_fb2_inline_tag(local_name(mapped.tag)):
                        marker = list_marker + (":" + task_state if task_state else "") if first_content else "einkxt-list-continuation"
                        prefix = (task_prefix + list_prefix_text) if first_content else ""
                        paragraph = ET.SubElement(content, f"{{{FB_NS}}}p", {"style": marker})
                        paragraph.text = prefix
                        paragraph.append(mapped)
                        first_content = False
                    else:
                        content.append(mapped)
        if len(list_section) == 0:
            item_section = ET.SubElement(list_section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("item")})
            content_section = ET.SubElement(item_section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
            ET.SubElement(content_section, f"{{{FB_NS}}}p")
        return list_section

    def fb2_blockquote_node(node):
        quote_section = ET.Element(
            f"{{{FB_NS}}}section",
            {"id": next_fb2_list_id("quote")},
        )
        alert_type = node.attributes.get("data-gfm-alert", "").upper()
        if alert_type in {"NOTE", "TIP", "IMPORTANT", "WARNING", "CAUTION"}:
            marker_section = ET.SubElement(
                quote_section, f"{{{FB_NS}}}section",
                {"id": next_fb2_list_id("content")},
            )
            marker = ET.SubElement(marker_section, f"{{{FB_NS}}}p")
            marker.text = f"[!{alert_type}]"
        for child in node.children:
            mapped = fb2_node(child)
            if local_name(mapped.tag) == "section":
                quote_section.append(mapped)
            else:
                content_section = ET.SubElement(
                    quote_section, f"{{{FB_NS}}}section",
                    {"id": next_fb2_list_id("content")},
                )
                if is_fb2_inline_tag(local_name(mapped.tag)):
                    paragraph = ET.SubElement(content_section, f"{{{FB_NS}}}p")
                    paragraph.append(mapped)
                else:
                    content_section.append(mapped)
        if len(quote_section) == 0:
            content_section = ET.SubElement(
                quote_section, f"{{{FB_NS}}}section",
                {"id": next_fb2_list_id("content")},
            )
            ET.SubElement(content_section, f"{{{FB_NS}}}p")
        return quote_section

    def fb2_footnote_node(node):
        label = node.attributes.get("data-markdown-footnote-label", "")
        section_id = footnote_section_ids.get(id(node))
        if not section_id:
            original_id = node.attributes.get("id", "")
            section_id = "einkxt_footnote_id_" + original_id.encode("utf-8").hex()
        section = ET.Element(f"{{{FB_NS}}}section", {"id": section_id})
        if node.text and node.text.strip():
            content = ET.SubElement(section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
            ET.SubElement(content, f"{{{FB_NS}}}p").text = node.text
        for child in node.children:
            mapped = fb2_node(child)
            if local_name(mapped.tag) == "section":
                section.append(mapped)
            else:
                content = ET.SubElement(section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
                if local_name(mapped.tag) in {"p", "cite", "poem", "subtitle", "title", "image", "empty-line", "table"}:
                    content.append(mapped)
                elif is_fb2_inline_tag(local_name(mapped.tag)):
                    paragraph = ET.SubElement(content, f"{{{FB_NS}}}p")
                    paragraph.append(mapped)
                else:
                    content.append(mapped)
        if len(section) == 0:
            content = ET.SubElement(section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
            ET.SubElement(content, f"{{{FB_NS}}}p")
        return section

    def fb2_div_node(node):
        div_section = ET.Element(f"{{{FB_NS}}}section", {"id": next_fb2_list_id("div")})
        if node.text and node.text.strip():
            content = ET.SubElement(div_section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
            ET.SubElement(content, f"{{{FB_NS}}}p").text = node.text
        for child in node.children:
            mapped = fb2_node(child)
            if local_name(mapped.tag) == "section":
                div_section.append(mapped)
            else:
                content = ET.SubElement(div_section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
                if is_fb2_inline_tag(local_name(mapped.tag)):
                    paragraph = ET.SubElement(content, f"{{{FB_NS}}}p")
                    paragraph.append(mapped)
                else:
                    content.append(mapped)
        if len(div_section) == 0:
            content = ET.SubElement(div_section, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
            ET.SubElement(content, f"{{{FB_NS}}}p")
        return div_section

    def fb2_node(node):
        # EPUB XHTML semantics map back to FB2's namespace. Unsupported XHTML
        # attributes are retained where FB2 permits them; element semantics remain.
        tag = local_name(node.tag)
        source_tag = node.attributes.get("data-einkxt-fb2-tag")
        if source_tag in {"title", "subtitle"}:
            restored = ET.Element(f"{{{FB_NS}}}{source_tag}", {k:v for k,v in node.attributes.items() if k not in {"data-einkxt-fb2-tag", "class"}})
            for child in node.children:
                restored.append(fb2_node(child))
            restored.text, restored.tail = node.text, node.tail
            return restored
        if source_tag == "empty-line":
            # Preserve mixed content stored in the XML tail after this empty node.
            empty_line = ET.Element(f"{{{FB_NS}}}empty-line")
            empty_line.tail = node.tail
            return empty_line
        if source_tag:
            tag = source_tag
        if tag == "hr":
            return ET.Element(f"{{{FB_NS}}}p", {"style": "einkxt:hr"})
        if tag == "br":
            br_el = ET.Element(f"{{{FB_NS}}}style", {"name": "einkxt:br"})
            br_el.tail = node.tail
            return br_el
        if tag == "pre":
            pre_attrs = {key: value for key, value in node.attributes.items() if key in {"id", "style", "{http://www.w3.org/XML/1998/namespace}lang"}}
            pre_el = ET.Element(f"{{{FB_NS}}}p", pre_attrs)
            pre_el.set("style", "einkxt:pre")
            pre_el.text, pre_el.tail = node.text, node.tail
            for child in node.children:
                pre_el.append(fb2_node(child))
            return pre_el
        if tag == "div":
            return fb2_div_node(node)
        if tag == "aside" and (
                node.attributes.get("data-markdown-footnote-label")
                or node.attributes.get("epub:type", node.attributes.get("{http://www.idpf.org/2007/ops}type", "")) in {"footnote", "endnote"}
        ):
            return fb2_footnote_node(node)
        if tag in {"ul", "ol"}:
            return fb2_list_node(node)
        if tag == "blockquote":
            return fb2_blockquote_node(node)
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            # FB2 has no native HTML heading element. Preserve explicit
            # Markdown heading attributes on its structural <title> so they
            # survive this format's round-trip instead of silently vanishing.
            heading_attrs = {
                key: value for key, value in node.attributes.items()
                if key == "id" or key == "class" or key.startswith("data-")
            }
            title_el = ET.Element(f"{{{FB_NS}}}title", heading_attrs)
            paragraph = ET.SubElement(title_el, f"{{{FB_NS}}}p")
            paragraph.text = node.text
            title_el.tail = node.tail
            for child in node.children:
                paragraph.append(fb2_node(child))
            return title_el
        if tag == "img":
            tag = "image"
        elif tag == "em":
            tag = "emphasis"
        elif tag == "del":
            tag = "strikethrough"
        elif tag == "span":
            tag = "style"
        attrs = {k:v for k,v in node.attributes.items()
                 if k not in {"data-einkxt-fb2-tag", "class", "data-gfm-alert",
                              "epub:type", "role", "rel", "data-markdown-footnote-ref",
                              "data-footnote-backref"}}
        if tag == "style" and local_name(node.tag) == "span":
            attrs["name"] = "einkxt:span"
        if tag == "a":
            href = node.attributes.get("href", node.attributes.get("{http://www.w3.org/1999/xlink}href", ""))
            footnote_label = node.attributes.get("data-markdown-footnote-ref", "")
            epub_type = node.attributes.get("epub:type", node.attributes.get("{http://www.idpf.org/2007/ops}type", ""))
            backlink = epub_type == "backlink" or node.attributes.get("rel") == "backlink" or "data-footnote-backref" in node.attributes
            original_anchor_id = node.attributes.get("id", "")
            title_hex = node.attributes.get("title", "").encode("utf-8").hex()
            anchor_hex = original_anchor_id.encode("utf-8").hex()
            if footnote_label or epub_type == "noteref":
                label_hex = footnote_label.encode("utf-8").hex()
                attrs = {"type": f"einkxt-nref_{label_hex}_{anchor_hex}_{title_hex}"}
            elif backlink:
                attrs = {"type": f"einkxt-bk_{anchor_hex}_{title_hex}"}
            elif original_anchor_id or title_hex:
                attrs = {"type": f"einkxt-link_{anchor_hex}_{title_hex}"}
            else:
                attrs = {"type": node.attributes["type"]} if node.attributes.get("type") else {}
            if href:
                if href.startswith("#") and href[1:] in footnote_target_ids:
                    href = "#" + footnote_target_ids[href[1:]]
                elif href.startswith("#") and href[1:] in resource_ids:
                    href = "#" + resource_ids[href[1:]]
                elif href in resource_ids:
                    href = "#" + resource_ids[href]
                attrs["{http://www.w3.org/1999/xlink}href"] = href
            anchor_el = ET.Element(f"{{{FB_NS}}}a", attrs)
            anchor_el.text, anchor_el.tail = node.text, node.tail
            for child in node.children:
                anchor_el.append(fb2_node(child))
            return anchor_el
        if "src" in attrs and "href" not in attrs:
            attrs["href"] = attrs.pop("src")
        if tag == "image" and "href" in attrs:
            attrs["{http://www.w3.org/1999/xlink}href"] = attrs.pop("href")
        for attr in ("href", "src", "{http://www.w3.org/1999/xlink}href"):
            value = attrs.get(attr, "")
            if value.startswith("#") and value[1:] in resource_ids:
                attrs[attr] = "#" + resource_ids[value[1:]]
            elif value in resource_ids:
                attrs[attr] = "#" + resource_ids[value]
        if tag == "section":
            section_el = ET.Element(f"{{{FB_NS}}}section", attrs)
            mapped_children = [fb2_node(child) for child in node.children]
            if any(local_name(child.tag) == "section" for child in mapped_children):
                for source_child, mapped in zip(node.children, mapped_children):
                    mapped_tag = local_name(mapped.tag)
                    if mapped_tag == "section" or mapped_tag in {"title", "epigraph"}:
                        section_el.append(mapped)
                    else:
                        content = ET.SubElement(section_el, f"{{{FB_NS}}}section", {"id": next_fb2_list_id("content")})
                        if is_fb2_inline_tag(mapped_tag):
                            paragraph = ET.SubElement(content, f"{{{FB_NS}}}p")
                            # The mapped inline node already owns its text and tail.
                            paragraph.append(mapped)
                        else:
                            content.append(mapped)
            else:
                for mapped in mapped_children:
                    section_el.append(mapped)
            section_el.text, section_el.tail = node.text, node.tail
            return section_el
        if tag == "table":
            table_el = ET.Element(f"{{{FB_NS}}}table", attrs)
            for child in node.children:
                child_tag = local_name(child.tag)
                if child_tag in {"thead", "tbody"}:
                    for row in child.children:
                        table_el.append(fb2_node(row))
                else:
                    table_el.append(fb2_node(child))
            table_el.text, table_el.tail = node.text, node.tail
            return table_el
        if tag == "body":
            body_el = ET.Element(f"{{{FB_NS}}}body", attrs)
            if node.text and node.text.strip():
                text_section = ET.SubElement(body_el, f"{{{FB_NS}}}section")
                ET.SubElement(text_section, f"{{{FB_NS}}}p").text = node.text
            elif node.text:
                body_el.text = node.text
            for child in node.children:
                mapped = fb2_node(child)
                mapped_tag = local_name(mapped.tag)
                if mapped_tag in {"section", "image", "title", "epigraph"}:
                    body_el.append(mapped)
                else:
                    wrapper = ET.SubElement(body_el, f"{{{FB_NS}}}section")
                    if is_fb2_inline_tag(mapped_tag):
                        paragraph = ET.SubElement(wrapper, f"{{{FB_NS}}}p")
                        paragraph.append(mapped)
                    else:
                        wrapper.append(mapped)
            body_el.tail = node.tail
            return body_el
        el = ET.Element(f"{{{FB_NS}}}{tag}", attrs)
        el.text, el.tail = node.text, node.tail
        alert_type = node.attributes.get('data-gfm-alert', '').upper() if local_name(node.tag) == 'blockquote' else ''
        if alert_type in {'NOTE', 'TIP', 'IMPORTANT', 'WARNING', 'CAUTION'}:
            # FB2 has no native GFM-alert element. Preserve its marker as text
            # inside the blockquote so a later Markdown import can recover it.
            marker = ET.SubElement(el, f"{{{FB_NS}}}p")
            marker.text = f'[!{alert_type}]'
        for child in node.children:
            el.append(fb2_node(child))
        return el
    for body in book.bodies:
        root.append(fb2_node(body))
    for auxiliary in auxiliary_nodes:
        if local_name(auxiliary.tag) != "stylesheet":
            book.diagnostics.append(
                f"Unsupported FB2 root-level node omitted during export: {local_name(auxiliary.tag)}")
    for index, (key, (media, payload)) in enumerate(book.resources.items(), 1):
        if key not in resource_ids:
            continue
        binary = ET.SubElement(root, f"{{{FB_NS}}}binary", {"id":resource_ids[key], "content-type":media})
        binary.text = base64.b64encode(payload).decode("ascii")
    tree = ET.ElementTree(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    tree.write(path, encoding="utf-8", xml_declaration=True)
