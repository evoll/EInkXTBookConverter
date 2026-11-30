from pathlib import Path
import zipfile

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.kf8 import export_kf8
from einkxt_book_converter.importers.kf8 import import_kf8
from einkxt_book_converter.engine.native import can_convert_native


def test_native_kf8_export_roundtrip_metadata_toc_cover_and_image(tmp_path):
    image = bytes([0x89]) + b"PNG\r\n\x1a\n" + b"TEST_IMAGE"
    body = ContentNode("body", children=[
        ContentNode("h1", text="Chapter One"),
        ContentNode("p", text="KF8 output text"),
        ContentNode("img", attributes={"src": "images/cover.png"}),
    ])
    book = BookDocument(
        metadata=BookMetadata(title="Writer Test", authors=["Test Author"], language="en",
                              identifiers=["urn:test:kf8"], publisher="Test Publisher"),
        bodies=[body],
        resources={"images/cover.png": ("image/png", image)},
        cover_bytes=image,
        cover_media_type="image/png",
    )
    output = tmp_path / "roundtrip.azw3"
    export_kf8(book, output)
    imported = import_kf8(output)
    assert imported.metadata.title == "Writer Test"
    assert imported.metadata.authors == ["Test Author"]
    assert imported.metadata.identifiers == ["urn:test:kf8"]
    assert imported.cover_bytes == image
    assert imported.cover_media_type == "image/png"
    assert any(node.tag == "h1" and node.text == "Chapter One" for node in imported.walk())
    assert any(node.tag == "p" and node.text == "KF8 output text" for node in imported.walk())
    image_node = next(node for node in imported.walk() if node.tag == "img")
    assert imported.resources[image_node.attributes["src"]][1] == image
    assert imported.properties["native_toc_entries"][0]["label"] == "Chapter One"


def test_native_conversion_can_write_azw3_and_azw8(tmp_path):
    source = tmp_path / "book.epub"
    destination3 = tmp_path / "book.azw3"
    destination8 = tmp_path / "book.azw8"
    source.write_bytes(b"placeholder")
    assert can_convert_native(source, destination3)
    assert can_convert_native(source, destination8)
