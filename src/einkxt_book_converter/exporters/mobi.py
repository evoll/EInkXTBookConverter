"""Native unencrypted MOBI6 writer with bounded PalmDB records."""
from __future__ import annotations

import html
import re
import struct
from pathlib import Path

from ..book_model import BookDocument, ContentNode
from ..xml_nodes import local_name

MAX_OUTPUT_SIZE = 512 * 1024 * 1024
TEXT_RECORD_SIZE = 4096
MAX_RECORDS = 65535
SUPPORTED_IMAGES = {"image/jpeg", "image/png", "image/gif", "image/bmp", "image/webp"}
VOID_TAGS = {"br", "hr", "img", "meta", "link", "input", "source"}


def _image_media(data: bytes) -> str | None:
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data.startswith(b"BM"):
        return "image/bmp"
    if len(data) >= 12 and data[0:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _safe_attr(name: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z_:][A-Za-z0-9_.:-]*", name)) and not name.lower().startswith("on")


def _serialize(node: ContentNode, resource_indexes: dict[str, int]) -> str:
    tag = local_name(node.tag).lower()
    if tag in {"html", "head", "body"}:
        pieces = [html.escape(node.text or "", quote=False)]
        for child in node.children:
            pieces.append(_serialize(child, resource_indexes))
            if child.tail:
                pieces.append(html.escape(child.tail, quote=False))
        return "".join(pieces)
    tag = {
        "image": "img", "emphasis": "em", "strikethrough": "del",
        "empty-line": "br", "poem": "blockquote", "stanza": "div",
        "v": "p", "text-author": "p",
    }.get(tag, tag)
    if not re.fullmatch(r"[a-z][a-z0-9._-]*", tag):
        tag = "span"
    attrs = dict(node.attributes)
    if tag == "img":
        src = attrs.pop("src", attrs.pop("href", ""))
        resource_index = resource_indexes.get(src)
        if resource_index is not None:
            attrs["recindex"] = str(resource_index)
            attrs.pop("src", None)
        elif src:
            attrs["src"] = src
    chunks = ["<", tag]
    for key, value in attrs.items():
        if not _safe_attr(key) or value is None:
            continue
        chunks.extend((" ", key, '="', html.escape(str(value), quote=True), '"'))
    if tag in VOID_TAGS:
        chunks.append(" />")
        return "".join(chunks)
    chunks.append(">")
    if node.text:
        chunks.append(html.escape(node.text, quote=False))
    for child in node.children:
        chunks.append(_serialize(child, resource_indexes))
        if child.tail:
            chunks.append(html.escape(child.tail, quote=False))
    chunks.extend(("</", tag, ">"))
    return "".join(chunks)


def _exth(records: list[tuple[int, bytes]]) -> bytes:
    payload = b"".join(struct.pack(">II", kind, len(value) + 8) + value for kind, value in records)
    return b"EXTH" + struct.pack(">II", 12 + len(payload), len(records)) + payload


def export_mobi(book: BookDocument, path: Path) -> None:
    """Write a valid, unencrypted MOBI6/PalmDOC book.

    KF8/AZW3 output is deliberately not claimed by this writer.
    """
    path = Path(path)
    title = (book.metadata.title or path.stem or "Untitled").strip()
    title_bytes = title.encode("utf-8")
    if len(title_bytes) > 65535:
        raise ValueError("MOBI title exceeds 65535 UTF-8 bytes.")

    image_records: list[tuple[str, str, bytes]] = []
    for name, (media, data) in book.resources.items():
        if media not in SUPPORTED_IMAGES or _image_media(data) != media:
            continue
        image_records.append((name, media, data))
    cover_name = None
    cover_data = book.cover_bytes
    cover_media = _image_media(cover_data) if cover_data else None
    if cover_data and cover_media in SUPPORTED_IMAGES:
        cover_name = "images/einkxt-cover"
        if not any(item[0] == cover_name for item in image_records):
            image_records.insert(0, (cover_name, cover_media, cover_data))

    # Image recindex values depend on the number of text records, while
    # their decimal width affects text length. Iterate to a stable split.
    text_count = 1
    resource_index = {}
    text = b""
    text_parts = [b""]
    for _ in range(8):
        image_start = 1 + text_count
        resource_index = {
            name: 1 + index
            for index, (name, _media, _data) in enumerate(image_records)
        }
        body_markup = "".join(_serialize(body, resource_index) for body in book.bodies) or "<p></p>"
        body_markup = "<html><head><meta charset=\"utf-8\" /></head><body>" + body_markup + "</body></html>"
        text = body_markup.encode("utf-8")
        if len(text) > MAX_OUTPUT_SIZE:
            raise ValueError("MOBI text exceeds the 512 MiB output safety limit.")
        new_count = max(1, (len(text) + TEXT_RECORD_SIZE - 1) // TEXT_RECORD_SIZE)
        if new_count == text_count:
            break
        text_count = new_count
    else:
        raise ValueError("MOBI text record layout did not converge.")
    text_parts = [text[i:i + TEXT_RECORD_SIZE] for i in range(0, len(text), TEXT_RECORD_SIZE)] or [b""]
    image_start = 1 + len(text_parts)
    # One final render validates the exact record indices and resulting split.
    resource_index = {
        name: 1 + index
        for index, (name, _media, _data) in enumerate(image_records)
    }
    body_markup = "".join(_serialize(body, resource_index) for body in book.bodies) or "<p></p>"
    text = ("<html><head><meta charset=\"utf-8\" /></head><body>" + body_markup + "</body></html>").encode("utf-8")
    if len(text) > MAX_OUTPUT_SIZE:
        raise ValueError("MOBI text exceeds the 512 MiB output safety limit.")
    final_count = max(1, (len(text) + TEXT_RECORD_SIZE - 1) // TEXT_RECORD_SIZE)
    if final_count != len(text_parts):
        raise ValueError("MOBI text record layout changed after index assignment.")
    text_parts = [text[i:i + TEXT_RECORD_SIZE] for i in range(0, len(text), TEXT_RECORD_SIZE)] or [b""]
    if image_start + len(image_records) > MAX_RECORDS:
        raise ValueError("MOBI PalmDB exceeds the 65535-record limit.")
    # All records after the text must be image resources understood by MOBI6.
    image_records = [(name, media, data) for name, media, data in image_records if _image_media(data) == media]
    if len(text_parts) + len(image_records) + 1 > MAX_RECORDS:
        raise ValueError("MOBI PalmDB exceeds the 65535-record limit.")

    exth_records = []
    for kind, values in (
        (100, book.metadata.authors),
        (101, [book.metadata.publisher] if book.metadata.publisher else []),
        (103, [book.metadata.description] if book.metadata.description else []),
        (104, book.metadata.identifiers),
        (105, book.metadata.subjects),
        (106, [book.metadata.date] if book.metadata.date else []),
        (503, [title]),
        (524, [book.metadata.language] if book.metadata.language else []),
    ):
        for value in values:
            if value:
                exth_records.append((kind, str(value).encode("utf-8")))
    cover_offset = None
    if cover_name:
        cover_offset = next((i for i, item in enumerate(image_records) if item[0] == cover_name), None)
        if cover_offset is not None:
            exth_records.append((201, struct.pack(">I", cover_offset)))

    palm = bytearray(16)
    struct.pack_into(">H", palm, 0, 1)  # uncompressed PalmDOC
    struct.pack_into(">I", palm, 4, len(text))
    struct.pack_into(">H", palm, 8, len(text_parts))
    struct.pack_into(">H", palm, 10, TEXT_RECORD_SIZE)
    struct.pack_into(">H", palm, 12, 0)  # unencrypted

    mobi = bytearray(232)
    mobi[0:4] = b"MOBI"
    struct.pack_into(">I", mobi, 4, len(mobi))
    struct.pack_into(">I", mobi, 8, 2)  # MOBI book
    struct.pack_into(">I", mobi, 12, 65001)  # UTF-8
    struct.pack_into(">I", mobi, 16, 1)  # unique ID
    struct.pack_into(">I", mobi, 20, 6)  # MOBI6
    struct.pack_into(">II", mobi, 0x18, 0xFFFFFFFF, 0xFFFFFFFF)  # No dictionary indices.
    struct.pack_into(">I", mobi, 0x40, image_start)  # First non-text record.
    struct.pack_into(">I", mobi, 0x5C, image_start if image_records else 0xFFFFFFFF)
    struct.pack_into(">I", mobi, 0x70, 0x40 if exth_records else 0)
    struct.pack_into(">I", mobi, 0xE4, 0xFFFFFFFF)  # No NCX index is written.
    exth = _exth(exth_records) if exth_records else b""
    title_offset = len(palm) + len(mobi) + len(exth)
    struct.pack_into(">II", mobi, 0x44, title_offset, len(title_bytes))
    rec0 = bytes(palm + mobi) + exth + title_bytes

    records = [rec0, *text_parts, *(data for _name, _media, data in image_records)]
    if len(records) > MAX_RECORDS:
        raise ValueError("MOBI PalmDB exceeds the 65535-record limit.")
    header = bytearray(78)
    header[:32] = title.encode("utf-8", "replace")[:31].ljust(32, b"\0")
    header[60:68] = b"BOOKMOBI"
    struct.pack_into(">I", header, 68, 1)  # unique ID seed
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray()
    offset = 78 + len(records) * 8
    for index, record in enumerate(records):
        if offset > 0xFFFFFFFF or len(record) > MAX_OUTPUT_SIZE:
            raise ValueError("MOBI PalmDB record offset exceeds supported bounds.")
        table.extend(struct.pack(">I", offset) + bytes([0]) + index.to_bytes(3, "big"))
        offset += len(record)
    total_size = offset
    if total_size > MAX_OUTPUT_SIZE:
        raise ValueError("MOBI output exceeds the 512 MiB safety limit.")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(header) + bytes(table) + b"".join(records))
