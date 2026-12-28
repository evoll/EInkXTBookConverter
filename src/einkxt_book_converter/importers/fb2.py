from __future__ import annotations
import xml.etree.ElementTree as ET
import base64
from pathlib import Path
from ..book_model import BookDocument, ContentNode, BookMetadata
from ..xml_nodes import from_element, local_name, validate_xml_depth

class FB2ImportError(ValueError):
    pass

MAX_FB2_FILE_SIZE = 256 * 1024 * 1024
MAX_FB2_BINARY_SIZE = 128 * 1024 * 1024


class _BoundedFB2Reader:
    def __init__(self, stream):
        self.stream = stream
        self.remaining = MAX_FB2_FILE_SIZE

    def read(self, size=-1):
        limit = self.remaining + 1
        data = self.stream.read(limit if size < 0 else min(size, limit))
        self.remaining -= len(data)
        if self.remaining < 0:
            raise FB2ImportError("FB2 file exceeds the 256 MiB input safety limit.")
        return data


def restore_fb2_lists(node, footnote_id_remap):
    node.children = [restore_fb2_lists(child, footnote_id_remap) for child in node.children]
    identifier = node.attributes.get("id", "")
    if identifier.startswith("einkxt_footnote_label_") or identifier.startswith("einkxt_footnote_id_"):
        try:
            if identifier.startswith("einkxt_footnote_label_"):
                label = bytes.fromhex(identifier[len("einkxt_footnote_label_"):]).decode("utf-8")
                node.attributes["data-markdown-footnote-label"] = label
            else:
                original_id = bytes.fromhex(identifier[len("einkxt_footnote_id_"):]).decode("utf-8")
                node.attributes["id"] = original_id
                footnote_id_remap[identifier] = original_id
            node.tag = "aside"
            node.attributes["epub:type"] = "footnote"
            node.attributes["{http://www.idpf.org/2007/ops}type"] = "footnote"
            node.attributes["role"] = "doc-footnote"
            content_children = []
            for child in node.children:
                if child.attributes.get("id", "").startswith("einkxt_list_content_"):
                    content_children.extend(child.children)
                else:
                    content_children.append(child)
            node.children = content_children
            return node
        except (ValueError, UnicodeDecodeError):
            pass
    if identifier.startswith("einkxt_list_div_"):
        node.tag = "div"
        node.children = [
            grandchild
            for child in node.children
            for grandchild in (child.children if child.attributes.get("id", "").startswith("einkxt_list_content_") else [child])
        ]
        return node
    if identifier.startswith("einkxt_list_quote_"):
        restored_quote = ContentNode("blockquote")
        for child in node.children:
            child_id = child.attributes.get("id", "")
            if child_id.startswith("einkxt_list_content_"):
                restored_quote.children.extend(child.children)
            else:
                restored_quote.children.append(child)
        return restored_quote
    if identifier.startswith("einkxt_list_ul_") or identifier.startswith("einkxt_list_ol_"):
        list_tag = "ol" if identifier.startswith("einkxt_list_ol_") else "ul"
        restored_list = ContentNode(list_tag)
        if list_tag == "ol":
            parts = identifier.split("_")
            if len(parts) > 5 and parts[3] == "start" and parts[4].isdigit():
                restored_list.attributes["start"] = parts[4]
        for item_section in node.children:
            item_id = item_section.attributes.get("id", "")
            if not item_id.startswith("einkxt_list_item_"):
                continue
            restored_item = ContentNode("li")
            if item_id.startswith("einkxt_list_item_source_"):
                import json
                try:
                    payload = item_id[len("einkxt_list_item_source_"):].rsplit("_", 1)[0]
                    attributes = json.loads(bytes.fromhex(payload).decode("utf-8"))
                    allowed = {"id", "role", "data-task", "epub:type", "{http://www.idpf.org/2007/ops}type"}
                    if isinstance(attributes, dict) and isinstance(attributes.get("id"), str):
                        restored_item.attributes.update({k: v for k, v in attributes.items()
                                                         if k in allowed and isinstance(v, str)})
                        footnote_id_remap[item_id] = attributes["id"]
                except (ValueError, UnicodeDecodeError, TypeError):
                    pass
            if item_id.startswith("einkxt_list_item_checked_"):
                restored_item.attributes["data-task"] = "checked"
            elif item_id.startswith("einkxt_list_item_unchecked_"):
                restored_item.attributes["data-task"] = "unchecked"
            for child in item_section.children:
                child_id = child.attributes.get("id", "")
                if child_id.startswith("einkxt_list_content_"):
                    for paragraph in child.children:
                        if local_name(paragraph.tag) != "p":
                            restored_item.children.append(paragraph)
                            continue
                        style = paragraph.attributes.get("style", "")
                        if style.startswith("einkxt-list-item:"):
                            parts = style.split(":")
                            task_state = parts[-1] if parts[-1] in {"checked", "unchecked"} else None
                            if task_state:
                                task_prefix = "[x] " if task_state == "checked" else "[ ] "
                                if (paragraph.text or "").startswith(task_prefix):
                                    paragraph.text = paragraph.text[len(task_prefix):]
                            if len(parts) > 1 and parts[1] == "ul":
                                prefix = "• "
                            elif len(parts) > 2 and parts[1] == "ol":
                                prefix = parts[2] + ". "
                            else:
                                prefix = ""
                            if prefix and (paragraph.text or "").startswith(prefix):
                                paragraph.text = paragraph.text[len(prefix):]
                            paragraph.attributes.pop("style", None)
                        restored_item.children.append(paragraph)
                else:
                    restored_item.children.append(child)
            restored_list.children.append(restored_item)
        return restored_list
    if (local_name(node.tag) == "section"
            and not identifier.startswith("einkxt_list_item_")
            and any(child.attributes.get("id", "").startswith("einkxt_list_content_") for child in node.children)):
        node.children = [
            grandchild
            for child in node.children
            for grandchild in (child.children if child.attributes.get("id", "").startswith("einkxt_list_content_") else [child])
        ]
    return node



def normalize_fictionbook_node(node):
    xlink_href = "{http://www.w3.org/1999/xlink}href"
    # Store link/image destinations as the model's format-neutral href.
    # The FB2 exporter restores the required XLink namespace on output.
    if xlink_href in node.attributes:
        node.attributes.setdefault("href", node.attributes[xlink_href])
        del node.attributes[xlink_href]
    # FB2 <cite> is the format's block-quotation construct; normalize it
    # to the model's blockquote semantic node for Markdown round trips.
    if local_name(node.tag) == "cite":
        node.tag = "blockquote"
    if local_name(node.tag) == "style" and node.attributes.get("name") == "einkxt:span":
        node.tag = "span"
        node.attributes.pop("name", None)
    if local_name(node.tag) == "p" and node.attributes.get("style") == "einkxt:hr":
        node.tag = "hr"
        node.attributes.pop("style", None)
    if local_name(node.tag) == "p" and node.attributes.get("style") == "einkxt:pre":
        node.tag = "pre"
        node.attributes.pop("style", None)
    if local_name(node.tag) == "style" and node.attributes.get("name") == "einkxt:br":
        node.tag = "br"
        node.attributes.pop("name", None)
    if local_name(node.tag) == "a":
        marker = node.attributes.get("type", "")
        if marker == "note" and node.attributes.get("href", "").startswith("#"):
            node.attributes["epub:type"] = "noteref"
            node.attributes["role"] = "doc-noteref"
            node.attributes.pop("type", None)
        elif marker == "back" and node.attributes.get("href", "").startswith("#"):
            node.attributes["epub:type"] = "backlink"
            node.attributes["role"] = "doc-backlink"
            node.attributes["rel"] = "backlink"
            node.attributes.pop("type", None)
        elif marker.startswith("einkxt-nref_"):
            parts = marker.split("_", 3)
            if len(parts) == 4:
                try:
                    label = bytes.fromhex(parts[1]).decode("utf-8")
                    anchor_id = bytes.fromhex(parts[2]).decode("utf-8")
                    title = bytes.fromhex(parts[3]).decode("utf-8")
                    if label:
                        node.attributes["data-markdown-footnote-ref"] = label
                    node.attributes["epub:type"] = "noteref"
                    node.attributes["{http://www.idpf.org/2007/ops}type"] = "noteref"
                    if anchor_id:
                        node.attributes["id"] = anchor_id
                    if title:
                        node.attributes["title"] = title
                except (ValueError, UnicodeDecodeError):
                    pass
            node.attributes.pop("type", None)
        elif marker.startswith("einkxt-bk_"):
            parts = marker.split("_", 2)
            if len(parts) == 3:
                try:
                    anchor_id = bytes.fromhex(parts[1]).decode("utf-8")
                    title = bytes.fromhex(parts[2]).decode("utf-8")
                    if anchor_id:
                        node.attributes["id"] = anchor_id
                    if title:
                        node.attributes["title"] = title
                    node.attributes["epub:type"] = "backlink"
                    node.attributes["{http://www.idpf.org/2007/ops}type"] = "backlink"
                    node.attributes["rel"] = "backlink"
                except (ValueError, UnicodeDecodeError):
                    pass
            node.attributes.pop("type", None)
        elif marker.startswith("einkxt-link_"):
            parts = marker.split("_", 2)
            if len(parts) == 3:
                try:
                    anchor_id = bytes.fromhex(parts[1]).decode("utf-8")
                    title = bytes.fromhex(parts[2]).decode("utf-8")
                    if anchor_id:
                        node.attributes["id"] = anchor_id
                    if title:
                        node.attributes["title"] = title
                except (ValueError, UnicodeDecodeError):
                    pass
            node.attributes.pop("type", None)
    for child in node.children:
        normalize_fictionbook_node(child)

def promote_fictionbook_notes(doc):
    # Standard FictionBook note links target sections in a notes body.
    # Promote only referenced sections, keeping ordinary section IDs intact.
    note_targets = {
        node.attributes["href"][1:]
        for node in doc.walk()
        if node.tag.rsplit("}", 1)[-1] == "a"
        and node.attributes.get("role") == "doc-noteref"
        and node.attributes.get("href", "").startswith("#")
    }
    for node in doc.walk():
        tag = node.tag.rsplit("}", 1)[-1]
        if tag in {"section", "p"} and node.attributes.get("id") in note_targets:
            if tag == "p":
                paragraph = ContentNode("p", text=node.text, children=node.children)
                node.text, node.children = None, [paragraph]
            node.tag = "aside"
            node.attributes["epub:type"] = "footnote"
            node.attributes["role"] = "doc-footnote"


def import_fb2(path: Path) -> BookDocument:
    path = Path(path)
    try:
        file_size = path.stat().st_size
    except OSError as exc:
        raise FB2ImportError(f"Cannot stat FB2: {exc}") from exc
    if file_size > MAX_FB2_FILE_SIZE:
        raise FB2ImportError("FB2 file exceeds the 256 MiB input safety limit.")
    try:
        with path.open("rb") as stream:
            root = ET.parse(_BoundedFB2Reader(stream)).getroot()
    except (ET.ParseError, OSError) as exc:
        raise FB2ImportError(f"Invalid or unreadable FB2: {exc}") from exc
    return _fb2_from_root(root)


def import_fb2_bytes(payload: bytes) -> BookDocument:
    """Import an already bounded FB2 payload without a temporary file."""
    if len(payload) > MAX_FB2_FILE_SIZE:
        raise FB2ImportError("FB2 file exceeds the 256 MiB input safety limit.")
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise FB2ImportError(f"Invalid or unreadable FB2: {exc}") from exc
    return _fb2_from_root(root)


def _fb2_from_root(root: ET.Element) -> BookDocument:
    try:
        validate_xml_depth(root)
    except ValueError as exc:
        raise FB2ImportError(str(exc)) from exc
    if local_name(root.tag) != "FictionBook":
        raise FB2ImportError("The XML root is not FictionBook.")
    doc = BookDocument(source_format="fb2")
    doc.properties["root_attributes"] = dict(root.attrib)
    doc.properties["auxiliary_nodes"] = [from_element(e) for e in root if local_name(e.tag) not in {"description", "body", "binary"}]
    binary_ids = set()
    for binary in root:
        if local_name(binary.tag) != "binary":
            continue
        binary_id = binary.attrib.get("id")
        media = binary.attrib.get("content-type", "application/octet-stream")
        if binary_id:
            if binary_id in binary_ids:
                raise FB2ImportError(f"Duplicate FB2 binary resource ID: {binary_id!r}.")
            binary_ids.add(binary_id)
        if binary_id and binary.text:
            try:
                encoded = "".join(binary.text.split())
                if len(encoded) > ((MAX_FB2_BINARY_SIZE + 2) // 3) * 4:
                    raise FB2ImportError(f"FB2 binary resource {binary_id!r} exceeds the 128 MiB decoded safety limit.")
                payload = base64.b64decode(encoded, validate=True)
                if len(payload) > MAX_FB2_BINARY_SIZE:
                    raise FB2ImportError(f"FB2 binary resource {binary_id!r} exceeds the 128 MiB decoded safety limit.")
                doc.resources[binary_id] = (media, payload)
                if binary_id.lower() in {"cover", "cover-image"}:
                    doc.cover_bytes, doc.cover_media_type = payload, media
            except FB2ImportError:
                raise
            except (ValueError, base64.binascii.Error):
                raise FB2ImportError(f"Could not decode FB2 binary resource: {binary_id}")
    description = next((e for e in root if local_name(e.tag) == "description"), None)
    if description is not None:
        title_info = next((e for e in description if local_name(e.tag) == "title-info"), None)
        if title_info is not None:
            for el in title_info.iter():
                name = local_name(el.tag)
                value = ''.join(el.itertext()).strip()
                if name == "book-title" and not doc.metadata.title: doc.metadata.title = value
                elif name == "author":
                    parts = [next((c.text or '' for c in el if local_name(c.tag)==part), '') for part in ("first-name", "middle-name", "last-name")]
                    author = ' '.join(p.strip() for p in parts if p.strip())
                    if not author:
                        author = next((c.text or '' for c in el if local_name(c.tag) == "nickname"), "").strip()
                    if author and author not in doc.metadata.authors: doc.metadata.authors.append(author)
                elif name == "lang" and not doc.metadata.language: doc.metadata.language = value
                elif name == "sequence":
                    doc.metadata.series = el.attrib.get("name", "")
                    doc.metadata.series_index = el.attrib.get("number", "")
                elif name == "genre" and el.attrib.get("match") != "0" and value and value not in doc.metadata.subjects: doc.metadata.subjects.append(value)
                elif name == "annotation" and not doc.metadata.description: doc.metadata.description = value
                elif name == "date" and not doc.metadata.date:
                    doc.metadata.date = el.attrib.get("value", value)
                elif name == "keywords" and value:
                    for keyword in (part.strip() for part in value.split(",")):
                        if keyword and keyword not in doc.metadata.subjects:
                            doc.metadata.subjects.append(keyword)
        publish_info = next((e for e in description if local_name(e.tag) == "publish-info"), None)
        if publish_info is not None:
            for el in publish_info.iter():
                name = local_name(el.tag)
                value = ''.join(el.itertext()).strip()
                if name == "publisher" and value and not doc.metadata.publisher:
                    doc.metadata.publisher = value
                elif name == "isbn" and value and value not in doc.metadata.identifiers:
                    doc.metadata.identifiers.append(value)
        document_info = next((e for e in description if local_name(e.tag) == "document-info"), None)
        if document_info is not None:
            identifier = next((el for el in document_info if local_name(el.tag) == "id"), None)
            if identifier is not None:
                value = ''.join(identifier.itertext()).strip()
                if value and value not in doc.metadata.identifiers:
                    # FB2 document-info/id is the primary document identifier;
                    # place it before publication ISBN values in the model.
                    doc.metadata.identifiers.insert(0, value)
        custom_values = {
            el.attrib.get("info-type", ""): ''.join(el.itertext()).strip()
            for el in description if local_name(el.tag) == "custom-info"
        }
        doc.metadata.rights = custom_values.get("rights", "")
        if custom_values.get("einkxt:generated-author-placeholder") == "1":
            doc.metadata.authors = [author for author in doc.metadata.authors if author != "Unknown"]
        if custom_values.get("einkxt:generated-language-default") == doc.metadata.language:
            doc.metadata.language = ""
        generated_id = custom_values.get("einkxt:generated-document-id")
        if generated_id and generated_id in doc.metadata.identifiers:
            doc.metadata.identifiers.remove(generated_id)
        doc.source_metadata_tree = from_element(description)
    footnote_id_remap = {}


    for body in root:
        if local_name(body.tag) == "body":
            imported_body = from_element(body)
            normalize_fictionbook_node(imported_body)
            imported_body = restore_fb2_lists(imported_body, footnote_id_remap)
            doc.bodies.append(imported_body)
    promote_fictionbook_notes(doc)
    if footnote_id_remap:
        for node in doc.walk():
            href = node.attributes.get("href", "")
            if href.startswith("#") and href[1:] in footnote_id_remap:
                node.attributes["href"] = "#" + footnote_id_remap[href[1:]]
    # Recover GFM alert markers that native FB2 export preserves as the first
    # paragraph of a blockquote. FB2 has no native alert construct, so the
    # marker is the interoperable round-trip representation.
    import re
    alert_marker = re.compile(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\](?:\s+|$)", re.IGNORECASE)
    def promote_fb2_alerts(node):
        if local_name(node.tag) == "blockquote" and node.children:
            first = node.children[0]
            if local_name(first.tag) == "p":
                value = first.text or ""
                match = alert_marker.match(value)
                if match:
                    node.attributes["data-gfm-alert"] = match.group(1).lower()
                    first.text = value[match.end():] or None
                    if not first.text and not first.children:
                        node.children.pop(0)
        for child in list(node.children):
            promote_fb2_alerts(child)
    for body in doc.bodies:
        promote_fb2_alerts(body)
    if not doc.bodies:
        doc.diagnostics.append("FB2 contains no <body> element.")
    return doc
