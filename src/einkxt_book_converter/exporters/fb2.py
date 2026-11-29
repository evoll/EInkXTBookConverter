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
        for info_type, marker_value in generated_markers:
            ET.SubElement(description, f"{{{FB_NS}}}custom-info", {"info-type": info_type}).text = marker_value
    resource_ids = {}
    for index, (key, (media, payload)) in enumerate(book.resources.items(), 1):
        if not media.startswith("image/"):
            continue  # FB2 binary resources are intended for embedded media, not CSS/fonts.
        resource_id = key if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", key) else f"einkxt-resource-{index}"
        resource_ids[key] = resource_id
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
            paragraph.tail = node.tail
            for child in node.children:
                paragraph.append(fb2_node(child))
            return title_el
        if tag == "img":
            tag = "image"
        elif tag == "em":
            tag = "emphasis"
        elif tag == "del":
            tag = "strikethrough"
        elif tag == "blockquote":
            tag = "cite"
        attrs = {('{http://www.idpf.org/2007/ops}type' if k == 'epub:type' else k):v for k,v in node.attributes.items() if k not in {"data-einkxt-fb2-tag", "class", "data-gfm-alert"}}
        if "src" in attrs and "href" not in attrs:
            attrs["href"] = attrs.pop("src")
        # FB2 requires XLink-qualified href on <image> and <a>. XHTML uses
        # unqualified href/src, so restore the FB2 namespace during export.
        if tag in {"image", "a"} and "href" in attrs:
            attrs["{http://www.w3.org/1999/xlink}href"] = attrs.pop("href")
        for attr in ("href", "src", "{http://www.w3.org/1999/xlink}href"):
            value = attrs.get(attr, "")
            if value.startswith("#") and value[1:] in resource_ids:
                attrs[attr] = "#" + resource_ids[value[1:]]
            elif value in resource_ids:
                attrs[attr] = "#" + resource_ids[value]
        if tag == "body":
            body_el = ET.Element(f"{{{FB_NS}}}body", attrs)
            direct_body_tags = {"image", "title", "epigraph", "section"}
            needs_section = bool(node.text and node.text.strip()) or any(
                local_name(child.tag) not in direct_body_tags for child in node.children
            )
            if needs_section:
                section = ET.SubElement(body_el, f"{{{FB_NS}}}section")
                if node.text and node.text.strip():
                    ET.SubElement(section, f"{{{FB_NS}}}p").text = node.text
                for child in node.children:
                    section.append(fb2_node(child))
            else:
                body_el.text = node.text
                for child in node.children:
                    body_el.append(fb2_node(child))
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
