"""Native standalone KF8/AZW3 writer for basic XHTML books."""
from __future__ import annotations

import posixpath
import re
import struct
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit

from ..book_model import BookDocument
from ..xml_nodes import local_name
from .epub import _write_xhtml, XHTML_NS


MAX_KF8_OUTPUT = 256 * 1024 * 1024
MAX_INDEX_ENTRY_RECORD = 60_000
IMAGE_TYPES = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif",
               "image/bmp": "bmp", "image/webp": "webp"}


def _varlen(value: int) -> bytes:
    if value < 0 or value >= 1 << 28:
        raise ValueError("KF8 variable-length integer is out of range.")
    parts = [value & 0x7F]
    value >>= 7
    while value:
        parts.append(value & 0x7F)
        value >>= 7
    parts.reverse()
    parts[-1] |= 0x80
    return bytes(parts)


def _base32(value: int, width: int = 4) -> str:
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUV"
    if value < 0:
        raise ValueError("KF8 embed index must be non-negative.")
    result = ""
    while value:
        result = alphabet[value & 31] + result
        value >>= 5
    return (result or "0").rjust(width, "0")


def _make_index(tag_rows, entries, *, cnc_count=1, label_tag=None):
    """Build a bounded INDX/TAGX index and its optional CNCX label record."""
    if len(entries) > 2000:
        raise ValueError("KF8 output index is limited to 2,000 entries per index.")
    tagx = b"TAGX" + struct.pack(">II", 12 + 4 * len(tag_rows), 1)
    tagx += b"".join(bytes(row) for row in tag_rows)
    header_size = 192
    first = bytearray(header_size)
    first[:4] = b"INDX"
    struct.pack_into(">I", first, 4, header_size)
    struct.pack_into(">I", first, 24, 1)
    struct.pack_into(">I", first, 52, cnc_count)

    cnc_records = []
    cnc_data = bytearray()
    cnc_offsets = {}
    if cnc_count:
        for entry_index, (_name, _tag_values, label) in enumerate(entries):
            encoded = str(label).encode("utf-8")
            phrase = _varlen(len(encoded)) + encoded
            if len(phrase) > 0xFFFF:
                raise ValueError("KF8 CNCX phrase exceeds its record limit.")
            if len(cnc_data) + len(phrase) > 0xFFFF:
                cnc_records.append(bytes(cnc_data))
                cnc_data.clear()
            cnc_offsets[entry_index] = len(cnc_records) * 0x10000 + len(cnc_data)
            cnc_data.extend(phrase)
        cnc_records.append(bytes(cnc_data))
    struct.pack_into(">I", first, 52, len(cnc_records))
    first_record = bytes(first) + tagx

    entry_payload = bytearray()
    entry_offsets = []
    for entry_index, (name, tag_values, _label) in enumerate(entries):
        name_bytes = str(name).encode("ascii")
        if len(name_bytes) > 255:
            raise ValueError("KF8 index entry name is too long.")
        entry_offsets.append(header_size + len(entry_payload))
        control = 0
        value_bytes = bytearray()
        for tag, values_per_entry, mask, end_flags in tag_rows:
            if end_flags & 1 or mask == 0:
                continue
            values = list(tag_values.get(tag, []))
            if not values:
                continue
            if tag == label_tag:
                values = [cnc_offsets[int(value)] for value in values]
            if len(values) % values_per_entry:
                raise ValueError(f"KF8 tag {tag} has an invalid value count.")
            groups = len(values) // values_per_entry
            if groups != 1 or mask.bit_count() != 1:
                raise ValueError("KF8 writer supports one group per TAGX field.")
            control |= mask
            for value in values:
                value_bytes.extend(_varlen(int(value)))
        entry_payload.extend(bytes([len(name_bytes)]) + name_bytes + bytes([control]) + value_bytes)

    if len(entry_payload) + header_size > MAX_INDEX_ENTRY_RECORD:
        raise ValueError("KF8 index exceeds the supported single-record size.")
    entry_record = bytearray(header_size + len(entry_payload) + 4 + 2 * len(entries))
    entry_record[:4] = b"INDX"
    struct.pack_into(">I", entry_record, 4, header_size)
    idxt_offset = header_size + len(entry_payload)
    struct.pack_into(">I", entry_record, 20, idxt_offset)
    struct.pack_into(">I", entry_record, 24, len(entries))
    entry_record[header_size:header_size + len(entry_payload)] = entry_payload
    entry_record[idxt_offset:idxt_offset + 4] = b"IDXT"
    for i, offset in enumerate(entry_offsets):
        if offset > 0xFFFF:
            raise ValueError("KF8 IDXT entry offset exceeds 16-bit limit.")
        struct.pack_into(">H", entry_record, idxt_offset + 4 + i * 2, offset)
    return first_record, bytes(entry_record), cnc_records, cnc_offsets



def _position_uri(body_index: int, offset: int) -> str:
    return f"kindle:pos:fid:{_base32(body_index)}:off:{_base32(offset, 10)}"


def _prepare_internal_links(bodies, spine):
    """Replace resolvable local links with fixed-width placeholders."""
    ids_by_body = [{element.get("id") for element in body.iter() if element.get("id")}
                   for body in bodies]
    id_owners = {}
    for body_index, identifiers in enumerate(ids_by_body):
        for identifier in identifiers:
            id_owners.setdefault(identifier, []).append(body_index)
    source_paths = [posixpath.normpath(unquote(href.split("#", 1)[0].split("?", 1)[0]))
                    for href in spine]
    path_owners = {href: index for index, href in enumerate(source_paths) if index < len(bodies)}
    existing_hrefs = {element.get("href") for body in bodies for element in body.iter()
                      if element.get("href")}
    placeholders = {}
    width = len(_position_uri(0, 0))
    serial = 0
    for body_index, body in enumerate(bodies):
        for element in body.iter():
            if local_name(element.tag) != "a":
                continue
            href = element.get("href", "")
            try:
                parsed = urlsplit(href)
            except ValueError:
                continue
            if not href or parsed.scheme or parsed.netloc or parsed.query:
                continue
            anchor = unquote(parsed.fragment)
            target = body_index
            if parsed.path:
                if body_index >= len(source_paths):
                    continue
                path = posixpath.normpath(posixpath.join(
                    posixpath.dirname(source_paths[body_index]), unquote(parsed.path)))
                target = path_owners.get(path)
                if target is None:
                    continue
            elif not anchor:
                continue
            elif anchor not in ids_by_body[body_index]:
                owners = id_owners.get(anchor, [])
                if len(owners) != 1:
                    continue
                target = owners[0]
            if anchor and anchor not in ids_by_body[target]:
                continue
            while True:
                serial += 1
                placeholder = "einkxt:link:" + str(serial).zfill(width - len("einkxt:link:"))
                if placeholder not in existing_hrefs:
                    break
            placeholders[placeholder.encode("ascii")] = (target, anchor)
            element.set("href", placeholder)
    return placeholders

def _valid_image(media: str, data: bytes) -> bool:
    if media == "image/jpeg":
        return data.startswith(b"\xff\xd8\xff")
    if media == "image/png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if media == "image/gif":
        return data.startswith((b"GIF87a", b"GIF89a"))
    if media == "image/bmp":
        return data.startswith(b"BM")
    if media == "image/webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    return False


def export_kf8(book: BookDocument, path: Path) -> None:
    """Write a bounded native standalone KF8/AZW3 book with per-body skeletons."""
    path = Path(path)
    if not book.bodies:
        raise ValueError("Cannot export an empty book to KF8/AZW3.")

    resources = []
    resource_map = {}
    for href, (media, data) in book.resources.items():
        if media not in IMAGE_TYPES:
            continue
        if not _valid_image(media, data):
            raise ValueError(f"KF8 image resource {href!r} has an invalid {media} signature.")
        embed_index = len(resources) + 1
        uri = f"kindle:embed:{_base32(embed_index)}?mime={media}"
        resource_map[href] = uri
        resources.append((href, media, data, embed_index))

    if book.cover_bytes:
        cover_media = book.cover_media_type or next(
            (media for _href, media, data, _index in resources if data == book.cover_bytes), None)
        if cover_media not in IMAGE_TYPES or not _valid_image(cover_media, book.cover_bytes):
            raise ValueError("KF8 cover must be a recognized, valid image resource.")
        if not any(data == book.cover_bytes for _href, _media, data, _index in resources):
            href = "images/einkxt-cover"
            embed_index = len(resources) + 1
            resource_map[href] = f"kindle:embed:{_base32(embed_index)}?mime={cover_media}"
            resources.append((href, cover_media, book.cover_bytes, embed_index))

    # Do not silently drop local non-image resources referenced by content.
    for node in book.walk():
        for attr in ("src", "href"):
            value = node.attributes.get(attr, "")
            try:
                local_path = urlsplit(value).path
            except ValueError:
                continue
            if local_path in book.resources and local_path not in resource_map:
                raise ValueError(
                    f"KF8 native writer cannot yet package referenced non-image resource {local_path!r}.")

    title = book.metadata.title or path.stem or "Untitled"
    escaped_title = (title.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
    skeleton = (f'<html xmlns="{XHTML_NS}" xmlns:epub="http://www.idpf.org/2007/ops">'
                f'<head><title>{escaped_title}</title></head><body></body></html>').encode("utf-8")
    insert_at = skeleton.index(b"</body>")

    # Each source body gets its own skeleton/fragment pair so the importer
    # and native conversion validation preserve the spine/body count.
    body_fragments = []
    body_elements = []
    headings_by_body = []
    heading_targets = []
    anchor_targets = {}
    preserve_toc = not book.properties.get("rebuild_toc", False) and (
        book.properties.get("epub_toc_entries") or book.properties.get("native_toc_entries"))
    for body_index, body in enumerate(book.bodies):
        single = BookDocument(
            metadata=book.metadata,
            bodies=[body],
            resources=book.resources,
            cover_bytes=book.cover_bytes,
            cover_media_type=book.cover_media_type,
            source_format=book.source_format,
            source_metadata_tree=book.source_metadata_tree,
            diagnostics=book.diagnostics,
            properties=book.properties,
        )
        xhtml = _write_xhtml(single, "3.0", resource_map, stylesheet_href="")
        root = ET.fromstring(xhtml)
        body_element = next((element for element in root.iter()
                             if local_name(element.tag) == "body"), None)
        if body_element is None:
            raise ValueError("XHTML serialization did not produce a body.")
        used_ids = {element.get("id") for element in body_element.iter() if element.get("id")}
        headings = []
        for element in body_element.iter():
            if not isinstance(element.tag, str):
                continue
            tag = local_name(element.tag).lower()
            if tag not in {"h1", "h2", "h3", "h4", "h5", "h6"}:
                continue
            label = "".join(element.itertext()).strip()
            if not label:
                headings.append(None)
                continue
            if not element.get("id"):
                number = len(headings) + 1
                anchor = f"einkxt-kf8-heading-{number}"
                while anchor in used_ids:
                    number += 1
                    anchor = f"einkxt-kf8-heading-{number}"
                element.set("id", anchor)
                used_ids.add(anchor)
            headings.append((label, int(tag[1]) - 1))
        body_elements.append(body_element)
        headings_by_body.append(headings)

    placeholders = _prepare_internal_links(body_elements, book.properties.get("epub_spine_files", []))
    for body_index, (body_element, headings) in enumerate(zip(body_elements, headings_by_body)):
        pieces = []
        if body_element.text:
            from html import escape
            pieces.append("<p>" + escape(body_element.text) + "</p>")
        for child in body_element:
            # KF8 accepts unprefixed XHTML elements in the surrounding
            # skeleton. Keep namespaced attributes (especially epub:type)
            # intact so ElementTree emits their namespace declarations.
            for element in child.iter():
                if isinstance(element.tag, str) and element.tag.startswith("{" + XHTML_NS + "}"):
                    element.tag = local_name(element.tag)
            serialized = ET.tostring(child, encoding="unicode")
            pieces.append(serialized)
        fragment = "".join(pieces).encode("utf-8") or b"<p></p>"
        body_fragments.append(fragment)
        if preserve_toc or placeholders:
            from html import unescape
            for tag in re.finditer(rb"""<[a-zA-Z](?:[^>"']|"[^"]*"|'[^']*')*>""", fragment):
                identifier = re.search(rb'\sid="([^"]+)"', tag.group(), re.IGNORECASE)
                if identifier:
                    anchor = unescape(identifier.group(1).decode("utf-8"))
                    anchor_targets.setdefault((body_index, anchor), tag.end())
        positions = list(re.finditer(rb"<h[1-6]\b[^>]*>", fragment, re.IGNORECASE))
        # Match serialized byte positions, including empty headings in the alignment.
        if len(positions) != len(headings):
            raise ValueError("Cannot locate KF8 headings in serialized XHTML.")
        heading_targets.extend((item[0], item[1], body_index, match.end())
                               for item, match in zip(headings, positions) if item)

    if placeholders:
        def resolve_link(match):
            target = placeholders.get(match.group(1))
            if target is None:
                return match.group()
            body_index, anchor = target
            offset = anchor_targets.get((body_index, anchor)) if anchor else 0
            if offset is None:
                raise ValueError("Cannot locate KF8 internal link target in serialized XHTML.")
            return b' href="' + _position_uri(body_index, offset).encode("ascii") + b'"'

        # Both values have the same encoded length, keeping NCX and fragment
        # offsets valid even when links precede their own destination.
        def replace_anchor(match):
            return re.sub(rb' href="(einkxt:link:[0-9]+)"', resolve_link, match.group())

        body_fragments = [re.sub(rb"""<a\b(?:[^<>"']|"[^"]*"|'[^']*')*>""",
                                 replace_anchor, fragment, flags=re.IGNORECASE)
                          for fragment in body_fragments]

    raw_flow_parts = []
    skeleton_entries = []
    fragment_entries = []
    cursor = 0
    for body_index, fragment in enumerate(body_fragments):
        skeleton_offset = cursor
        raw_flow_parts.extend((skeleton, fragment))
        skeleton_entries.append((
            str(body_index),
            {1: [1], 6: [skeleton_offset, len(skeleton)]},
            "",
        ))
        fragment_entries.append((
            str(skeleton_offset + insert_at),
            {2: [body_index], 3: [body_index], 4: [body_index],
             6: [0, len(fragment)]},
            f"kindle:pos:fid:{_base32(body_index)}:off:0000000000",
        ))
        cursor += len(skeleton) + len(fragment)
    raw_flow = b"".join(raw_flow_parts)
    if len(raw_flow) > MAX_KF8_OUTPUT:
        raise ValueError("KF8 output text exceeds the 256 MiB safety limit.")

    fdst = bytearray(12 + 8)
    fdst[:4] = b"FDST"
    struct.pack_into(">I", fdst, 4, len(fdst))
    struct.pack_into(">I", fdst, 8, 1)
    struct.pack_into(">II", fdst, 12, 0, len(raw_flow))

    skel_rows = [(1, 1, 1, 0), (6, 2, 2, 0), (0, 0, 0, 1)]
    skel_first, skel_entry, _skel_cncx, _ = _make_index(
        skel_rows, skeleton_entries, cnc_count=0)
    frag_rows = [(2, 1, 1, 0), (3, 1, 2, 0), (4, 1, 4, 0),
                 (6, 2, 8, 0), (0, 0, 0, 1)]
    frag_first, frag_entry, frag_cncx, _ = _make_index(
        frag_rows, fragment_entries, label_tag=2)

    heading_items = heading_targets[:2000]
    if preserve_toc:
        preserved = []
        native = book.properties.get("native_toc_entries") or []
        source = book.properties.get("epub_toc_entries") or []
        spine = book.properties.get("epub_spine_files") or []
        base = book.properties.get("epub_dir", "")
        spine_by_path = {
            posixpath.normpath(posixpath.join(base, unquote(href.split("#", 1)[0].split("?", 1)[0]))): i
            for i, href in enumerate(spine)
        }
        for item in (source if source and spine else native):
            if source and spine:
                href, _, anchor = item.get("href", "").partition("#")
                body_index = spine_by_path.get(posixpath.normpath(posixpath.join(base, unquote(href))))
                anchor = unquote(anchor)
            else:
                body_index = item.get("body_index")
                anchor = item.get("anchor", "")
            label = str(item.get("label") or "").strip()
            if not isinstance(body_index, int) or not 0 <= body_index < len(body_fragments) or not label:
                continue
            position = anchor_targets.get((body_index, anchor)) if anchor else 0
            if position is None:
                continue
            level = max(0, min(5, int(item.get("level", 1)) - 1))
            preserved.append((label, level, body_index, position))
            if len(preserved) >= 2000:
                break
        if preserved:
            heading_items = preserved
    if not heading_items:
        heading_items = [(book.metadata.title or "Contents", 0, 0, 0)]
    ncx_rows = [(3, 1, 1, 0), (4, 1, 2, 0), (6, 2, 4, 0),
                (21, 1, 8, 0), (22, 1, 16, 0), (23, 1, 32, 0), (0, 0, 0, 1)]
    ncx_entries = []
    for index, (label, level, body_index, position) in enumerate(heading_items):
        target_body = max(0, min(int(body_index), len(book.bodies) - 1))
        ncx_entries.append((
            str(index),
            {3: [index], 4: [level], 6: [target_body, position]},
            label,
        ))
    # NCX levels must start at zero and cannot skip a parent level.
    stack = []
    for index, (_name, values, _label) in enumerate(ncx_entries):
        level = min(max(0, values[4][0]), len(stack))
        values[4] = [level]
        del stack[level:]
        if stack:
            parent = stack[-1]
            values[21] = [parent]
            parent_values = ncx_entries[parent][1]
            parent_values.setdefault(22, [index])
            parent_values[23] = [index]
        stack.append(index)
    ncx_first, ncx_entry, cnc_data, _ = _make_index(
        ncx_rows, ncx_entries, label_tag=3)

    text_parts = [raw_flow[i:i + 4096] for i in range(0, len(raw_flow), 4096)] or [b""]
    if len(text_parts) > 0xFFFF:
        raise ValueError("KF8 text requires more than 65535 PalmDOC records.")
    fdst_index = 1 + len(text_parts)
    skel_index = fdst_index + 1
    frag_index = fdst_index + 3
    ncx_index = fdst_index + 5 + len(frag_cncx)
    resource_start = ncx_index + 2 + len(cnc_data)

    records = [None, *text_parts, bytes(fdst), skel_first, skel_entry,
               frag_first, frag_entry, *frag_cncx, ncx_first, ncx_entry, *cnc_data]
    for _href, _media, data, _embed in resources:
        records.append(data)

    exth_entries = []
    def add_exth(kind: int, value: bytes):
        exth_entries.append(struct.pack(">II", kind, 8 + len(value)) + value)
    for author in book.metadata.authors:
        add_exth(100, author.encode("utf-8"))
    if book.metadata.publisher:
        add_exth(101, book.metadata.publisher.encode("utf-8"))
    if book.metadata.description:
        add_exth(103, book.metadata.description.encode("utf-8"))
    for identifier in book.metadata.identifiers:
        add_exth(104, identifier.encode("utf-8"))
    for subject in book.metadata.subjects:
        add_exth(105, subject.encode("utf-8"))
    if book.metadata.date:
        add_exth(106, book.metadata.date.encode("utf-8"))
    if book.cover_bytes:
        cover_index = next((i for i, item in enumerate(resources)
                            if item[2] == book.cover_bytes), None)
        if cover_index is not None:
            add_exth(201, struct.pack(">I", cover_index))
    add_exth(503, title.encode("utf-8"))
    if book.metadata.language:
        add_exth(524, book.metadata.language.encode("utf-8"))
    exth_body = b"".join(exth_entries)
    exth = b"EXTH" + struct.pack(">II", 12 + len(exth_body), len(exth_entries)) + exth_body
    title_bytes = title.encode("utf-8")
    title_offset = 16 + 248 + len(exth)
    rec0 = bytearray(16 + 248)
    struct.pack_into(">H", rec0, 0, 1)
    struct.pack_into(">I", rec0, 4, len(raw_flow))
    struct.pack_into(">H", rec0, 8, len(text_parts))
    struct.pack_into(">H", rec0, 10, 4096)
    struct.pack_into(">H", rec0, 12, 0)
    rec0[16:20] = b"MOBI"
    struct.pack_into(">I", rec0, 20, 248)
    struct.pack_into(">I", rec0, 24, 248)
    struct.pack_into(">I", rec0, 28, 65001)
    struct.pack_into(">I", rec0, 36, 8)
    struct.pack_into(">I", rec0, 84, title_offset)
    struct.pack_into(">I", rec0, 88, len(title_bytes))
    struct.pack_into(">I", rec0, 108, resource_start)
    struct.pack_into(">I", rec0, 128, 0x40)
    struct.pack_into(">I", rec0, 192, fdst_index)
    struct.pack_into(">I", rec0, 244, ncx_index)
    struct.pack_into(">I", rec0, 248, frag_index)
    struct.pack_into(">I", rec0, 252, skel_index)
    struct.pack_into(">I", rec0, 260, 0xFFFFFFFF)
    rec0.extend(exth)
    rec0.extend(title_bytes)
    records[0] = bytes(rec0)

    if len(records) > 0xFFFF:
        raise ValueError("KF8 PalmDB exceeds the 65535-record limit.")
    header = bytearray(78)
    header[:32] = title.encode("utf-8")[:31].ljust(32, b"\x00")
    header[60:64] = b"BOOK"
    header[64:68] = b"MOBI"
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray()
    offset = 78 + len(records) * 8
    for index, record in enumerate(records):
        table.extend(struct.pack(">I", offset) + bytes([0]) + index.to_bytes(3, "big"))
        offset += len(record)
    output = bytes(header) + bytes(table) + b"".join(records)
    if len(output) > MAX_KF8_OUTPUT:
        raise ValueError("KF8 output exceeds the 256 MiB safety limit.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(output)
