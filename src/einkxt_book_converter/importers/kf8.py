"""Native, bounded KF8/AZW3 XHTML reconstruction.

This implementation follows the published/reverse-engineered PalmDB, INDX,
FDST and skeleton/fragment structures. It does not remove DRM or process KFX.
"""
from __future__ import annotations

import re
import struct
from pathlib import Path

from ..book_model import BookDocument, BookMetadata, ContentNode
from .huffcdic import HuffCdic, HuffCdicError
from .mobi import MobiImportError, _Markup, _image_type, _palm_doc, _text_record_payload


MAX_KF8_FILE_SIZE = 512 * 1024 * 1024
MAX_KF8_TEXT_SIZE = 256 * 1024 * 1024
MAX_INDEX_RECORDS = 100_000
MAX_INDEX_ENTRIES = 100_000
MAX_CNCX_PHRASES = 100_000
MAX_RECONSTRUCTION_WORK = 512 * 1024 * 1024
MAX_FRAGMENTS_PER_SECTION = 4096



_POSITION_LINK = re.compile(rb"kindle:pos:fid:([0-9A-V]{1,8}):off:([0-9A-V]{1,10})", re.IGNORECASE)
_TAG = re.compile(rb"""<[a-zA-Z](?:[^>"']|"[^"]*"|'[^']*')*>""")
_ID = re.compile(rb"""\sid\s*=\s*(?:"([^"]+)"|'([^']+)'|([^\s>]+))""", re.IGNORECASE)


def _position_key(value: str):
    try:
        match = _POSITION_LINK.fullmatch(value.encode("ascii"))
    except UnicodeEncodeError:
        return None
    if match:
        return tuple(int(part, 32) for part in match.groups())
    return None


def _link_anchors(payload: bytes, offsets, codec: str):
    """Resolve position references to their nearest preceding element ID."""
    from html import unescape

    targets = sorted({offset for offset in offsets if 0 <= offset <= len(payload)})
    result = {}
    if not targets:
        return result
    cursor = 0
    anchor = ""
    for match in _TAG.finditer(payload):
        while cursor < len(targets) and targets[cursor] < match.start():
            result[targets[cursor]] = anchor
            cursor += 1
        identifier = _ID.search(match.group())
        if identifier:
            anchor = unescape(next(value for value in identifier.groups() if value is not None)
                              .decode(codec, "replace"))
        while cursor < len(targets) and targets[cursor] <= match.end():
            # A zero offset denotes the fragment start, not its first anchor.
            result[targets[cursor]] = anchor if targets[cursor] else ""
            cursor += 1
        if cursor == len(targets):
            break
    while cursor < len(targets):
        result[targets[cursor]] = anchor if targets[cursor] else ""
        cursor += 1
    return result

def _u16(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 2 > len(data):
        raise MobiImportError("Truncated KF8 16-bit field.")
    return struct.unpack_from(">H", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise MobiImportError("Truncated KF8 32-bit field.")
    return struct.unpack_from(">I", data, offset)[0]


def _varlen(data: bytes, offset: int) -> tuple[int, int]:
    value = 0
    for length in range(1, 5):
        at = offset + length - 1
        if at >= len(data):
            raise MobiImportError("Truncated KF8 variable-length integer.")
        byte = data[at]
        value = (value << 7) | (byte & 0x7F)
        if byte & 0x80:
            return value, length
    raise MobiImportError("KF8 variable-length integer exceeds four bytes.")


def _read_pdb(path: Path) -> list[bytes]:
    path = Path(path)
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise MobiImportError(f"Cannot stat AZW3: {exc}") from exc
    if size > MAX_KF8_FILE_SIZE:
        raise MobiImportError("AZW3 file exceeds the 512 MiB input safety limit.")
    try:
        with path.open("rb") as source:
            raw = source.read(MAX_KF8_FILE_SIZE + 1)
    except OSError as exc:
        raise MobiImportError(f"Cannot read AZW3: {exc}") from exc
    if len(raw) > MAX_KF8_FILE_SIZE:
        raise MobiImportError("AZW3 file exceeds the 512 MiB input safety limit.")
    if len(raw) < 86 or raw[60:68] not in (b"BOOKMOBI", b"TEXtREAd"):
        raise MobiImportError("AZW3 is not a recognized PalmDB/Mobipocket container.")
    count = _u16(raw, 76)
    table_end = 78 + count * 8
    if count < 2 or table_end > len(raw):
        raise MobiImportError("Invalid AZW3 Palm record table.")
    offsets = [_u32(raw, 78 + i * 8) for i in range(count)] + [len(raw)]
    if any(a < table_end or a >= b or b > len(raw) for a, b in zip(offsets, offsets[1:])):
        raise MobiImportError("Invalid AZW3 Palm record offsets.")
    return [raw[offsets[i]:offsets[i + 1]] for i in range(count)]


class _BodyMarkup(_Markup):
    """Read XHTML body content without importing head metadata as prose."""
    def __init__(self, resources):
        super().__init__(resources)
        self.in_body = False
        self.found_body = False

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "body":
            self.in_body = True
            self.found_body = True
        elif self.in_body:
            super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag.lower() == "body":
            self.in_body = False
        elif self.in_body:
            super().handle_endtag(tag)

    def handle_data(self, data):
        if self.in_body:
            super().handle_data(data)


def _parse_index(records: list[bytes], first_index: int):
    if first_index < 0 or first_index >= len(records):
        raise MobiImportError("KF8 index record index is out of range.")
    first = records[first_index]
    if len(first) < 56 or first[:4] != b"INDX":
        raise MobiImportError("Missing or malformed KF8 INDX header.")
    tagx_offset = _u32(first, 4)
    entry_record_count = _u32(first, 24)
    cnc_count = _u32(first, 52)
    if entry_record_count > MAX_INDEX_RECORDS or cnc_count > MAX_INDEX_RECORDS:
        raise MobiImportError("KF8 index declares too many records.")
    if first_index + 1 + entry_record_count + cnc_count > len(records):
        raise MobiImportError("KF8 index record range exceeds PalmDB records.")
    if tagx_offset + 12 > len(first):
        raise MobiImportError("KF8 TAGX offset is outside its INDX record.")
    tagx = first[tagx_offset:]
    if tagx[:4] != b"TAGX":
        raise MobiImportError("KF8 index has no TAGX table.")
    tagx_length = _u32(tagx, 4)
    control_count = _u32(tagx, 8)
    if tagx_length < 12 or tagx_length > len(tagx) or (tagx_length - 12) % 4:
        raise MobiImportError("Malformed KF8 TAGX length.")
    tags = [tuple(tagx[12 + i:16 + i]) for i in range(0, tagx_length - 12, 4)]
    if control_count > 32:
        raise MobiImportError("KF8 TAGX control-byte count exceeds the limit.")

    cncx = {}
    phrase_offset = 0
    for i in range(cnc_count):
        record = records[first_index + 1 + entry_record_count + i]
        pos = 0
        while pos < len(record):
            # CNCX records may be padded to a four-byte boundary.
            if len(record) - pos <= 3 and not any(record[pos:]):
                break
            entry_offset = pos
            length, consumed = _varlen(record, pos)
            pos += consumed
            if length > len(record) - pos:
                raise MobiImportError("KF8 CNCX phrase exceeds its record.")
            try:
                cncx[phrase_offset + entry_offset] = record[pos:pos + length].decode("utf-8", "replace")
            except UnicodeDecodeError:
                cncx[phrase_offset + entry_offset] = record[pos:pos + length].decode("cp1252", "replace")
            pos += length
            if len(cncx) > MAX_CNCX_PHRASES:
                raise MobiImportError("KF8 CNCX contains too many phrases.")
        phrase_offset += 0x10000

    entries = []
    for i in range(entry_record_count):
        record = records[first_index + 1 + i]
        if len(record) < 56 or record[:4] != b"INDX":
            raise MobiImportError("Malformed KF8 INDX entry record.")
        idxt = _u32(record, 20)
        count = _u32(record, 24)
        if count > MAX_INDEX_ENTRIES or idxt + 4 + 2 * count > len(record):
            raise MobiImportError("KF8 IDXT entry table exceeds its record.")
        for j in range(count):
            offset = _u16(record, idxt + 4 + 2 * j)
            if offset >= len(record):
                raise MobiImportError("KF8 index entry offset is out of range.")
            name_length = record[offset]
            if offset + 1 + name_length > len(record):
                raise MobiImportError("KF8 index entry name is truncated.")
            name = record[offset + 1:offset + 1 + name_length].decode("ascii", "replace")
            start = offset + 1 + name_length
            if start + control_count > len(record):
                raise MobiImportError("KF8 index entry control bytes are truncated.")
            pos = start + control_count
            control_index = 0
            tag_map = {}
            for tag, values_per_entry, mask, end_flags in tags:
                if end_flags & 1:
                    control_index += 1
                    continue
                if mask == 0:
                    continue
                control_at = start + control_index
                if control_at >= len(record):
                    raise MobiImportError("KF8 index control-byte reference is out of range.")
                value = record[control_at] & mask
                value_count = None
                value_bytes = None
                if value == mask:
                    if mask.bit_count() > 1:
                        value_bytes, consumed = _varlen(record, pos)
                        pos += consumed
                    else:
                        value_count = 1
                else:
                    shift = (mask & -mask).bit_length() - 1
                    value_count = value >> shift
                values = []
                if value_count is not None:
                    if value_count * values_per_entry > MAX_INDEX_ENTRIES:
                        raise MobiImportError("KF8 index tag has too many values.")
                    for _ in range(value_count * values_per_entry):
                        item, consumed = _varlen(record, pos)
                        pos += consumed
                        values.append(item)
                else:
                    consumed_bytes = 0
                    while consumed_bytes < value_bytes:
                        item, consumed = _varlen(record, pos)
                        pos += consumed
                        consumed_bytes += consumed
                        values.append(item)
                        if consumed_bytes > value_bytes:
                            raise MobiImportError("KF8 index tag value spans its byte budget.")
                tag_map.setdefault(tag, []).extend(values)
            entries.append({"name": name, "tags": tag_map, "cncx": cncx})
            if len(entries) > MAX_INDEX_ENTRIES:
                raise MobiImportError("KF8 index contains too many entries.")
    return entries, cncx


def _decode_text(records: list[bytes], rec0: bytes, compression: int, text_len: int,
                 text_count: int) -> bytes:
    if text_len > MAX_KF8_TEXT_SIZE:
        raise MobiImportError("AZW3 text exceeds the 256 MiB safety limit.")
    if text_count < 1 or 1 + text_count > len(records):
        raise MobiImportError("AZW3 text record count exceeds the PalmDB record table.")
    huff = None
    if compression == 17480:
        if len(rec0) < 120 or _u32(rec0, 20) < 0x68:
            raise MobiImportError("AZW3 MOBI header is too short for HUFF/CDIC indices.")
        huff_index, huff_count = struct.unpack_from(">II", rec0, 112)
        if huff_index == 0xFFFFFFFF or huff_count < 2 or huff_index + huff_count > len(records):
            raise MobiImportError("Invalid AZW3 HUFF/CDIC record indices.")
        try:
            huff = HuffCdic(records[huff_index], records[huff_index + 1:huff_index + huff_count])
        except HuffCdicError as exc:
            raise MobiImportError(f"Invalid AZW3 HUFF/CDIC data: {exc}") from exc
    output = bytearray()
    for record in records[1:1 + text_count]:
        remaining = text_len - len(output)
        if remaining <= 0:
            break
        record = _text_record_payload(record, rec0)
        if compression == 1:
            part = record[:remaining]
        elif compression == 2:
            part = _palm_doc(record, max_output=remaining)
        elif compression == 17480 and huff is not None:
            try:
                part = huff.decode(record, remaining)
            except HuffCdicError as exc:
                raise MobiImportError(f"Cannot decode AZW3 HUFF/CDIC text: {exc}") from exc
        else:
            raise MobiImportError(f"Unsupported AZW3 text compression: {compression}.")
        output.extend(part)
    if len(output) != text_len:
        raise MobiImportError(f'Declared AZW3 text length is {text_len} bytes, but only {len(output)} bytes were decoded.')
    return bytes(output)


def _is_kf8_record0(record: bytes) -> bool:
    return (
        len(record) >= 40
        and record[16:20] == b"MOBI"
        and (_u32(record, 36) >= 8 or _u32(record, 24) == 248)
    )


def _find_kf8_combo_record(records: list[bytes], old_rec0: bytes) -> int | None:
    """Return the KF8 record-0 index for a MOBI6/KF8 hybrid PalmDB."""
    boundary_hint = None
    if len(old_rec0) >= 132 and old_rec0[16:20] == b"MOBI":
        mobi_length = _u32(old_rec0, 20)
        exth_start = 16 + mobi_length
        if _u32(old_rec0, 128) & 0x40 and exth_start + 12 <= len(old_rec0):
            if old_rec0[exth_start:exth_start + 4] == b"EXTH":
                exth_length = _u32(old_rec0, exth_start + 4)
                exth_count = _u32(old_rec0, exth_start + 8)
                end = exth_start + exth_length
                pos = exth_start + 12
                if 12 <= exth_length <= len(old_rec0) - exth_start:
                    for _ in range(min(exth_count, 4096)):
                        if pos + 8 > end:
                            break
                        kind, length = struct.unpack_from(">II", old_rec0, pos)
                        if length < 8 or pos + length > end:
                            break
                        if kind == 121 and length >= 12:
                            boundary_hint = _u32(old_rec0, pos + 8)
                            break
                        pos += length

    candidates = []
    if boundary_hint is not None:
        candidates.append(boundary_hint)
    candidates.extend(i for i, record in enumerate(records) if i != boundary_hint and record[:8] == b"BOUNDARY")
    for boundary in candidates:
        if boundary < 0 or boundary + 1 >= len(records):
            continue
        if records[boundary][:8] != b"BOUNDARY":
            continue
        if _is_kf8_record0(records[boundary + 1]):
            return boundary + 1
    return None


def import_kf8(path: Path) -> BookDocument:
    path = Path(path)
    return _import_kf8_records(path, _read_pdb(path))


def _import_kf8_records(path: Path, records: list[bytes]) -> BookDocument:
    """Import a previously validated PalmDB record snapshot without re-reading it."""
    rec0 = records[0]
    shared_resources = []
    if len(rec0) < 40 or rec0[16:20] != b"MOBI":
        raise MobiImportError("AZW3 record 0 has no MOBI header.")
    mobi_length = _u32(rec0, 20)
    if mobi_length < 24 or 16 + mobi_length > len(rec0):
        raise MobiImportError("AZW3 MOBI header length is invalid.")
    mobi_type = _u32(rec0, 24)
    encoding = _u32(rec0, 28)
    version = _u32(rec0, 36)
    if version < 8 and mobi_type != 248:
        kf8_record0 = _find_kf8_combo_record(records, rec0)
        if kf8_record0 is None:
            raise MobiImportError("Input is MOBI6, not a standalone or combo KF8/AZW3 book.")
        # KF8 index fields are relative to the KF8 record-0 segment. Slicing
        # at its record-0 preserves those indices without rebasing.
        legacy_start = _u32(rec0, 108) if len(rec0) >= 112 else 0xFFFFFFFF
        if 1 + _u16(rec0, 8) <= legacy_start < kf8_record0 - 1:
            shared_resources = records[legacy_start:kf8_record0 - 1]
        records = records[kf8_record0:]
        rec0 = records[0]
        if len(rec0) < 40 or rec0[16:20] != b"MOBI":
            raise MobiImportError("Combo file's KF8 record 0 is malformed.")
        mobi_length = _u32(rec0, 20)
        if mobi_length < 24 or 16 + mobi_length > len(rec0):
            raise MobiImportError("Combo file's KF8 MOBI header length is invalid.")
        mobi_type = _u32(rec0, 24)
        encoding = _u32(rec0, 28)
        version = _u32(rec0, 36)
    if version < 8 and mobi_type != 248:
        raise MobiImportError("Input is not a KF8/AZW3 book.")
    codec = {65001: "utf-8", 1252: "cp1252"}.get(encoding)
    if codec is None:
        raise MobiImportError(f"Unsupported AZW3 text encoding: {encoding}.")
    compression = _u16(rec0, 0)
    text_len = _u32(rec0, 4)
    text_count = _u16(rec0, 8)
    encryption = _u16(rec0, 12)
    if encryption:
        raise MobiImportError("Encrypted AZW3 is not supported (DRM).")
    raw_flow = _decode_text(records, rec0, compression, text_len, text_count)

    fdst_index = _u32(rec0, 192) if 196 <= 16 + mobi_length else 0xFFFFFFFF
    skel_index = _u32(rec0, 252) if 256 <= 16 + mobi_length else 0xFFFFFFFF
    frag_index = _u32(rec0, 248) if 252 <= 16 + mobi_length else 0xFFFFFFFF
    if fdst_index >= len(records) or skel_index >= len(records) or frag_index >= len(records):
        raise MobiImportError("AZW3 FDST/SKEL/FRAG record index is out of range.")
    fdst = records[fdst_index]
    if len(fdst) < 12 or fdst[:4] != b"FDST":
        raise MobiImportError("AZW3 FDST record is missing or malformed.")
    flow_count = _u32(fdst, 8)
    if flow_count < 1 or flow_count > 1024 or 12 + flow_count * 8 > len(fdst):
        raise MobiImportError("AZW3 FDST table is invalid.")
    flows = [struct.unpack_from(">II", fdst, 12 + i * 8) for i in range(flow_count)]
    flow0_start, flow0_end = flows[0]
    if flow0_start > flow0_end or flow0_end > len(raw_flow):
        raise MobiImportError("AZW3 primary FDST flow is outside decompressed text.")

    skeletons, _ = _parse_index(records, skel_index)
    fragments, frag_cncx = _parse_index(records, frag_index)
    fragment_section_by_fid = {}
    for fid, fragment in enumerate(fragments):
        ftags = fragment["tags"]
        section = (ftags.get(3) or [None])[0]
        if fid is not None and section is not None:
            fragment_section_by_fid[fid] = section
    link_offsets = {}
    link_count = 0
    for match in re.finditer(rb"""\shref\s*=\s*["'](kindle:pos:fid:[0-9A-V]{1,8}:off:[0-9A-V]{1,10})["']""",
                             raw_flow, re.IGNORECASE):
        fid, position = _position_key(match.group(1).decode("ascii"))
        if fid in fragment_section_by_fid:
            offsets = link_offsets.setdefault(fid, set())
            if position not in offsets:
                link_count += 1
                if link_count > MAX_INDEX_ENTRIES:
                    raise MobiImportError("KF8 internal link target limit exceeded.")
                offsets.add(position)
    link_destinations = {}
    native_toc = []
    heading_targets = {}
    resolved_anchors = set()
    ncx_index = _u32(rec0, 244) if 248 <= 16 + mobi_length else 0xFFFFFFFF
    if ncx_index not in (0, 0xFFFFFFFF) and ncx_index < len(records) and records[ncx_index][:4] == b"INDX":
        ncx_entries, ncx_pool = _parse_index(records, ncx_index)
        for entry_index, entry in enumerate(ncx_entries):
            tags = entry["tags"]
            label_values = tags.get(3) or []
            label = ncx_pool.get(label_values[0], "") if label_values else ""
            heading_level = (tags.get(4) or [0])[0]
            position = tags.get(6) or []
            fid = position[0] if position else None
            body_index = fragment_section_by_fid.get(fid, 0)
            native_toc.append({"index": entry_index, "label": label,
                               "level": max(1, min(int(heading_level) + 1, 6)),
                               "body_index": int(body_index), "anchor": f"kf8-toc-{entry_index}",
                               "parent": (tags.get(21) or [None])[0]})
            if len(position) >= 2 and fid in fragment_section_by_fid:
                heading_targets.setdefault(fid, {}).setdefault(position[1], []).append(
                    native_toc[-1])
    metadata = BookMetadata(title=path.stem)
    title_offset, title_length = struct.unpack_from(">II", rec0, 100) if len(rec0) >= 108 else (0, 0)
    if title_length and title_offset + title_length <= len(rec0):
        metadata.title = rec0[title_offset:title_offset + title_length].decode(codec, "replace").strip("\x00 ")
    exth_start = 16 + mobi_length
    cover_offset = None
    if len(rec0) >= 132 and _u32(rec0, 128) & 0x40 and rec0[exth_start:exth_start + 4] == b"EXTH":
        total = _u32(rec0, exth_start + 4)
        count = _u32(rec0, exth_start + 8)
        pos = exth_start + 12
        if 12 <= total <= len(rec0) - exth_start:
            for _ in range(min(count, 1024)):
                if pos + 8 > exth_start + total:
                    break
                kind, length = struct.unpack_from(">II", rec0, pos)
                if length < 8 or pos + length > exth_start + total:
                    break
                raw_value = rec0[pos + 8:pos + length]
                value = raw_value.decode(codec, "replace").strip("\x00 ")
                if kind == 201 and len(raw_value) == 4:
                    cover_offset = int.from_bytes(raw_value, "big")
                elif kind == 100 and value:
                    metadata.authors.extend(a.strip() for a in value.split(";") if a.strip())
                elif kind == 101 and value and not metadata.publisher:
                    metadata.publisher = value
                elif kind == 103 and value and not metadata.description:
                    metadata.description = value
                elif kind == 104 and value:
                    metadata.identifiers.append(value)
                elif kind == 105 and value:
                    metadata.subjects.append(value)
                elif kind == 106 and value:
                    metadata.date = value
                elif kind == 503 and value:
                    metadata.title = value
                elif kind == 524 and value:
                    metadata.language = value
                pos += length

    doc = BookDocument(metadata=metadata, source_format="azw3")
    resource_start = _u32(rec0, 108) if len(rec0) >= 112 else 0xFFFFFFFF
    record_map = {}
    if resource_start != 0xFFFFFFFF and resource_start < len(records):
        for ri in range(resource_start, len(records)):
            data = records[ri]
            media = _image_type(data)
            if not media:
                continue
            ext = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif",
                   "image/bmp": "bmp", "image/webp": "webp"}[media]
            name = f"images/kf8-resource-{ri}.{ext}"
            doc.resources[name] = (media, data)
            record_map[ri] = name
            record_map[str(ri - resource_start + 1)] = name

    # Some combo files store all raster records before the KF8 boundary.
    # Retain modern resources when present and fill missing relative slots
    # from the validated legacy resource range without decoding legacy prose.
    for index, data in enumerate(shared_resources, start=1):
        key = str(index)
        if key in record_map:
            continue
        media = _image_type(data)
        if not media:
            continue
        ext = {"image/jpeg": "jpg", "image/png": "png", "image/gif": "gif",
               "image/bmp": "bmp", "image/webp": "webp"}[media]
        name = f"images/kf8-shared-{index}.{ext}"
        doc.resources[name] = (media, data)
        record_map[key] = name
    if cover_offset is not None:
        cover_name = record_map.get(str(cover_offset + 1))
        if cover_name and cover_name in doc.resources:
            doc.cover_media_type, doc.cover_bytes = doc.resources[cover_name]

    flow_resources = {}
    for flow_index, (flow_start, flow_end) in enumerate(flows[1:], start=1):
        if flow_start > flow_end or flow_end > len(raw_flow):
            raise MobiImportError("AZW3 auxiliary FDST flow is outside decompressed text.")
        flow_name = f"resources/kf8-flow-{flow_index}.bin"
        doc.resources[flow_name] = ("application/octet-stream", raw_flow[flow_start:flow_end])
        flow_resources[flow_index] = flow_name

    frag_cursor = 0
    reconstruction_work = 0
    for skeleton in skeletons:
        tags = skeleton["tags"]
        num_frag = (tags.get(1) or [0])[0]
        offset_values = tags.get(6) or []
        if len(offset_values) < 2:
            raise MobiImportError("AZW3 skeleton entry has no offset/length pair.")
        offset, length = offset_values[:2]
        if num_frag > len(fragments) - frag_cursor or num_frag > MAX_FRAGMENTS_PER_SECTION:
            raise MobiImportError("AZW3 skeleton references more fragments than the index contains.")
        first_fid = frag_cursor
        selected = fragments[frag_cursor:frag_cursor + num_frag]
        frag_cursor += num_frag
        if offset < flow0_start or offset + length > flow0_end:
            raise MobiImportError("AZW3 skeleton is outside primary FDST flow.")
        reconstruction_work += length
        if reconstruction_work > MAX_RECONSTRUCTION_WORK:
            raise MobiImportError("KF8 reconstruction exceeds safety limit.")
        skeleton_bytes = bytearray(raw_flow[offset:offset + length])
        # Keep reconstruction byte coordinates independent of synthetic navigation IDs.
        edits = []
        for fid, fragment in enumerate(selected, start=first_fid):
            ftags = fragment["tags"]
            pair = ftags.get(6) or []
            if len(pair) < 2:
                raise MobiImportError("AZW3 fragment entry has no offset/length pair.")
            frag_offset, frag_length = pair[:2]
            try:
                insert_offset = int(fragment["name"])
            except ValueError as exc:
                raise MobiImportError("Invalid KF8 fragment insertion offset.") from exc
            insert_at = insert_offset - offset
            source_at = offset + length + frag_offset
            if (insert_at < 0 or insert_at > len(skeleton_bytes)
                    or source_at < flow0_start or source_at + frag_length > flow0_end):
                raise MobiImportError("AZW3 fragment coordinates are outside primary FDST flow.")
            reconstruction_work += len(skeleton_bytes) + frag_length + 16 * len(edits)
            if reconstruction_work > MAX_RECONSTRUCTION_WORK:
                raise MobiImportError("KF8 reconstruction exceeds safety limit.")
            edits = [(position + frag_length if position >= insert_at else position, data)
                     for position, data in edits]
            payload = raw_flow[source_at:source_at + frag_length]
            targets = heading_targets.get(fid, {})
            if fid in link_offsets:
                for position, anchor in _link_anchors(payload, link_offsets[fid], codec).items():
                    link_destinations[(fid, position)] = (len(doc.bodies), anchor)
            if targets:
                # Resolve targets at element boundaries without changing content.
                from html import unescape
                for match in _TAG.finditer(payload):
                    items = targets.get(match.end(), [])
                    if not items:
                        continue
                    tag = match.group()
                    existing = _ID.search(tag)
                    if existing:
                        anchor = unescape(next(v for v in existing.groups() if v is not None)
                                          .decode(codec, "replace"))
                    elif re.match(rb"<h[1-6]\b", tag, re.IGNORECASE):
                        anchor = items[0]["anchor"]
                        position = insert_at + match.end() - (2 if tag.endswith(b"/>") else 1)
                        edits.append((position, f' id="{anchor}"'.encode("ascii")))
                    else:
                        continue
                    for item in items:
                        item["anchor"] = anchor
                        resolved_anchors.add(item["index"])
            skeleton_bytes[insert_at:insert_at] = payload
        if edits:
            parts = []
            previous = 0
            for position, data in sorted(edits):
                parts.extend((skeleton_bytes[previous:position], data))
                previous = position
            parts.append(skeleton_bytes[previous:])
            skeleton_bytes = b"".join(parts)
        markup = skeleton_bytes.decode(codec, "replace")
        parser = _BodyMarkup(record_map)
        parser.feed(markup)
        parser.close()
        if not parser.found_body:
            raise MobiImportError("AZW3 XHTML section has no body.")
        doc.bodies.append(parser.root)

    # Resolve embedded resource URIs after parsing; embeds are 1-based.
    from urllib.parse import parse_qs, urlsplit
    for node in doc.walk():
        for attr, value in list(node.attributes.items()):
            if value.startswith("kindle:embed:"):
                token = value.split(":", 2)[2].split("?", 1)[0]
                try:
                    embed_index = int(token, 32)
                except ValueError:
                    continue
                target = record_map.get(str(embed_index))
                if target:
                    node.attributes[attr] = target
            elif value.startswith("kindle:flow:"):
                parsed = urlsplit(value)
                token = parsed.path.rsplit(":", 1)[-1]
                try:
                    flow_index = int(token, 32)
                except ValueError:
                    continue
                target = flow_resources.get(flow_index)
                if target:
                    mime = parse_qs(parsed.query).get("mime", ["application/octet-stream"])[0]
                    if target in doc.resources:
                        doc.resources[target] = (mime, doc.resources[target][1])
                    node.attributes[attr] = target
    if not doc.bodies:
        raise MobiImportError("AZW3 skeleton/fragment indices produced no readable XHTML sections.")

    if link_destinations:
        from urllib.parse import quote
        spine = [f"kf8-section-{index + 1:04d}.xhtml" for index in range(len(doc.bodies))]
        resolved_links = 0
        for node in doc.walk():
            key = _position_key(node.attributes.get("href", ""))
            destination = link_destinations.get(key)
            if destination is None:
                continue
            body_index, anchor = destination
            node.attributes["href"] = spine[body_index] + ("#" + quote(anchor, safe="") if anchor else "")
            resolved_links += 1
        if resolved_links:
            doc.properties["epub_spine_files"] = spine
    if native_toc:
        for item in native_toc:
            body_index = item["body_index"]
            if item["index"] not in resolved_anchors and 0 <= body_index < len(doc.bodies):
                doc.bodies[body_index].children.insert(
                    0, ContentNode("span", attributes={"id": item["anchor"]}))
        doc.properties["native_toc_entries"] = native_toc
    doc.properties["kf8_file_version"] = version
    doc.properties["kf8_flow_count"] = flow_count
    doc.diagnostics.append(
        "Native KF8/AZW3 import reconstructed primary XHTML skeleton/fragment sections. "
        "KFX, DRM, embedded fonts, and full Kindle navigation/resource preservation are not supported."
    )
    return doc
