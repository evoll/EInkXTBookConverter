from pathlib import Path
import zipfile

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.mobi import export_mobi
from einkxt_book_converter.importers.mobi import import_mobi


def test_mobi6_uses_relative_image_indices_for_multiple_text_records(tmp_path):
    images = {
        "images/a.png": ("image/png", b"\x89PNG\r\n\x1a\nfirst"),
        "images/b.gif": ("image/gif", b"GIF89asecond"),
    }
    book = BookDocument(metadata=BookMetadata(title="Images"), resources=images,
        bodies=[ContentNode("body", children=[
            ContentNode("p", text="x" * 9000),
            ContentNode("img", attributes={"src": "images/a.png"}),
            ContentNode("img", attributes={"src": "images/b.gif"}),
        ])])
    output = tmp_path / "images.mobi"
    export_mobi(book, output)
    raw = output.read_bytes()
    header = int.from_bytes(raw[78:82], "big")
    assert int.from_bytes(raw[header + 8:header + 10], "big") > 1
    records = int.from_bytes(raw[76:78], "big")
    text = b"".join(raw[int.from_bytes(raw[78+i*8:82+i*8], "big"):
                        int.from_bytes(raw[86+i*8:90+i*8], "big")]
                    for i in range(1, records - 2))
    assert b'recindex="1"' in text and b'recindex="2"' in text
    imported = import_mobi(output)
    nodes = [node for node in imported.walk() if node.tag == "img"]
    assert [imported.resources[node.attributes["src"]] for node in nodes] == list(images.values())


def test_native_mobi_export_roundtrips_text_metadata_and_cover(tmp_path):
    image = b"\x89PNG\r\n\x1a\n" + b"synthetic-image-data"
    book = BookDocument(
        metadata=BookMetadata(
            title="Round-trip Book",
            authors=["Author One", "Author Two"],
            language="ru",
            identifiers=["urn:test:mobi-export"],
            subjects=["Fiction"],
            publisher="EInkXT",
            date="2026",
        ),
        bodies=[ContentNode("body", children=[
            ContentNode("h1", text="Chapter 1"),
            ContentNode("p", text="MOBI native export works."),
            ContentNode("img", attributes={"src": "images/picture.png", "alt": "Test"}),
        ])],
        resources={"images/picture.png": ("image/png", image)},
        cover_bytes=image,
        cover_media_type="image/png",
    )
    output = tmp_path / "roundtrip.mobi"
    export_mobi(book, output)
    imported = import_mobi(output)
    assert imported.metadata.title == "Round-trip Book"
    assert imported.metadata.authors == ["Author One", "Author Two"]
    assert imported.metadata.language == "ru"
    assert imported.metadata.identifiers == ["urn:test:mobi-export"]
    assert any(node.text == "MOBI native export works." for node in imported.walk())
    image_node = next(node for node in imported.walk() if node.tag == "img")
    assert image_node.attributes["src"] in imported.resources
    assert imported.cover_bytes == image
    assert imported.cover_media_type == "image/png"
    raw = output.read_bytes()
    record0_offset = int.from_bytes(raw[78:82], "big")
    first_image_record = int.from_bytes(raw[record0_offset + 0x6C:record0_offset + 0x70], "big")
    assert first_image_record != 0xFFFFFFFF


def test_native_mobi_export_has_palmdb_and_mobi6_headers(tmp_path):
    book = BookDocument(metadata=BookMetadata(title="Minimal"), bodies=[ContentNode("body", text="text")])
    output = tmp_path / "minimal.mobi"
    export_mobi(book, output)
    raw = output.read_bytes()
    record0_offset = int.from_bytes(raw[78:82], "big")
    title_offset = int.from_bytes(raw[record0_offset + 0x54:record0_offset + 0x58], "big")
    title_length = int.from_bytes(raw[record0_offset + 0x58:record0_offset + 0x5C], "big")
    assert raw[record0_offset + title_offset:record0_offset + title_offset + title_length] == b"Minimal"
    assert int.from_bytes(raw[record0_offset + 0x80:record0_offset + 0x84], "big") & 0x40
    assert int.from_bytes(raw[record0_offset + 0x6C:record0_offset + 0x70], "big") == 0xFFFFFFFF  # no image resources
    assert raw[60:68] == b"BOOKMOBI"
    rec0 = int.from_bytes(raw[78:82], "big")
    assert raw[rec0 + 16:rec0 + 20] == b"MOBI"
    assert int.from_bytes(raw[rec0 + 36:rec0 + 40], "big") == 6

def test_native_conversion_pipeline_writes_and_reimports_mobi6(tmp_path):
    from einkxt_book_converter.engine.native import convert_native, can_convert_native
    source = tmp_path / "source.txt"
    destination = tmp_path / "converted.mobi"
    source.write_text("Chapter One\n\nNative MOBI pipeline text", encoding="utf-8")
    assert can_convert_native(source, destination)
    convert_native(source, destination, clean=False)
    assert destination.is_file()
    imported = import_mobi(destination)
    assert any(node.text and "Native MOBI pipeline text" in node.text for node in imported.walk())
