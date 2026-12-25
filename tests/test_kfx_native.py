from pathlib import Path
import pytest

pytest.importorskip("ebook_rs")

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.kfx import export_kfx
from einkxt_book_converter.importers.kfx import import_kfx, import_azw8


def _sample_book():
    return BookDocument(
        metadata=BookMetadata(title="KFX Round Trip", authors=["EInkXT Test"], language="en"),
        bodies=[
            ContentNode("body", children=[
                ContentNode("h1", text="Chapter One"),
                ContentNode("p", text="KFX native bridge content."),
            ]),
            ContentNode("body", children=[
                ContentNode("h1", text="Chapter Two"),
                ContentNode("p", text="Second chapter survives."),
            ]),
        ],
    )


def test_native_kfx_export_import_roundtrip(tmp_path):
    source = _sample_book()
    path = tmp_path / "roundtrip.kfx"
    export_kfx(source, path)
    assert path.read_bytes().startswith(b"CONT")
    imported = import_kfx(path)
    assert imported.source_format == "kfx"
    assert imported.metadata.title == "KFX Round Trip"
    assert any(node.text and "KFX native bridge content." in node.text for node in imported.walk())
    assert any(node.text and "Second chapter survives." in node.text for node in imported.walk())


def test_kfx_does_not_insert_xhtml_head_title_into_body(tmp_path):
    from einkxt_book_converter.engine.native import _normalized_text_signature
    source = BookDocument(metadata=BookMetadata(title="MetadataOnly", language="ru"),
        bodies=[ContentNode("body", children=[ContentNode("p", text="Настоящий текст.")])])
    path = tmp_path / "book.kfx"
    export_kfx(source, path)
    restored = import_kfx(path)
    assert restored.metadata.title == "MetadataOnly"
    assert "MetadataOnly" not in _normalized_text_signature(restored)
    assert "Настоящий текст." in _normalized_text_signature(restored)


def test_native_kfx_rejects_truncated_output(tmp_path, monkeypatch):
    from einkxt_book_converter.engine.native import convert_native
    source = tmp_path / "source.txt"
    destination = tmp_path / "book.kfx"
    source.write_text("One two three four five six seven eight nine ten.", encoding="utf-8")
    monkeypatch.setattr("einkxt_book_converter.engine.native.export_kfx",
                        lambda book, path: path.write_bytes(b"CONT"))
    monkeypatch.setattr("einkxt_book_converter.engine.native.import_kfx",
                        lambda path: BookDocument(bodies=[ContentNode("body", text="One two.")]))
    with pytest.raises(RuntimeError, match="KFX export failed text validation"):
        convert_native(source, destination, clean=False)
    assert not destination.exists()


def test_kfx_normalizes_any_generated_xhtml_prefix(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.exporters.kfx import _normalize_xhtml_prefixes
    source, destination = tmp_path / "source.epub", tmp_path / "normalized.epub"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("chapter.xhtml", '<ns0:html xmlns:ns0="http://www.w3.org/1999/xhtml">'
            '<ns0:head><ns0:title>Title</ns0:title></ns0:head><ns0:body><ns0:p>Body</ns0:p>'
            '</ns0:body></ns0:html>')
        archive.writestr("styles/book.css", "p { color: black }")
    _normalize_xhtml_prefixes(source, destination)
    with zipfile.ZipFile(destination) as archive:
        xml = archive.read("chapter.xhtml")
        assert b"<html " in xml and b"<head>" in xml
        assert ET.fromstring(xml).tag == "{http://www.w3.org/1999/xhtml}html"
        assert archive.read("styles/book.css") == b"p { color: black }"


def test_azw8_magic_routes_kfx_container(tmp_path):
    path = tmp_path / "book.azw8"
    export_kfx(_sample_book(), path)
    imported = import_azw8(path)
    assert imported.source_format == "kfx"


def test_kfx_import_rejects_non_kfx_container(tmp_path):
    path = tmp_path / "not-kfx.kfx"
    path.write_bytes(b"not a KFX file")
    with pytest.raises(ValueError, match="CONT signature"):
        import_kfx(path)
