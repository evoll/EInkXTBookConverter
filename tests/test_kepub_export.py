from pathlib import Path
import zipfile

import pytest
import xml.etree.ElementTree as ET

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.epub import (
    _inject_kepub_spans,
    _write_xhtml,
    export_epub,
)

XHTML = "{http://www.w3.org/1999/xhtml}"


def _sample():
    return BookDocument(
        metadata=BookMetadata(title="Kobo Conversion", language="en"),
        bodies=[
            ContentNode("body", children=[
                ContentNode("h1", text="Chapter"),
                ContentNode("p", children=[
                    ContentNode("span", text="First sentence. "),
                    ContentNode("em", text="Second sentence!"),
                ]),
                ContentNode("p", text="A long sentence " + ("continued " * 90) + "ending."),
            ]),
            ContentNode("body", children=[ContentNode("p", text="Second chapter.")]),
        ],
    )


def test_kepub_export_injects_reading_location_spans_and_keeps_text(tmp_path):
    path = tmp_path / "sample.kepub.epub"
    book = _sample()
    export_epub(book, path)
    with zipfile.ZipFile(path) as archive:
        opf = ET.fromstring(archive.read("OEBPS/content.opf"))
        assert opf.attrib["version"] == "3.0"
        chapters = sorted(name for name in archive.namelist()
                         if name.startswith("OEBPS/text/chapter-") and name.endswith(".xhtml"))
        assert len(chapters) == 2
        all_ids = []
        all_text = []
        chapter_body_text = []
        for chapter in chapters:
            root = ET.fromstring(archive.read(chapter))
            spans = [element for element in root.iter(XHTML + "span")
                     if "koboSpan" in element.attrib.get("class", "").split()]
            assert spans
            all_ids.extend(element.attrib["id"] for element in spans)
            all_text.append("".join(root.itertext()))
            body = next(element for element in root.iter() if element.tag == XHTML + "body")
            chapter_body_text.append("".join(body.itertext()))
            assert all(len(element.text or "") <= 500 for element in spans)
        assert all_ids[0] == "kobo.1.1"
        assert any(value.startswith("kobo.2.") for value in all_ids)
        assert len(all_ids) == len(set(all_ids))
        joined = "".join(all_text)
        assert "First sentence. " in joined
        assert "Second sentence!" in joined
        assert "ending." in joined
        from einkxt_book_converter.engine.native import _body_text_signature
        assert chapter_body_text == _body_text_signature(book)


def test_regular_epub_does_not_add_kobo_spans(tmp_path):
    path = tmp_path / "ordinary.epub"
    export_epub(_sample(), path)
    with zipfile.ZipFile(path) as archive:
        chapter = archive.read("OEBPS/text/chapter-0001.xhtml")
    assert b"koboSpan" not in chapter


def test_kepub_does_not_double_wrap_existing_kobo_spans(tmp_path):
    book = BookDocument(
        metadata=BookMetadata(title="Existing spans"),
        bodies=[ContentNode("body", children=[
            ContentNode("p", children=[
                ContentNode("span", text="Already wrapped", attributes={
                    "class": "koboSpan", "id": "kobo.1.1",
                }),
                ContentNode("span", text="New text"),
            ]),
        ])],
    )
    path = tmp_path / "existing.kepub.epub"
    export_epub(book, path)
    with zipfile.ZipFile(path) as archive:
        chapter = ET.fromstring(archive.read("OEBPS/text/chapter-0001.xhtml"))
    spans = [element for element in chapter.iter(XHTML + "span")
             if "koboSpan" in element.attrib.get("class", "").split()]
    assert len(spans) == 2
    assert spans[0].attrib["id"] == "kobo.1.1"
    assert spans[1].attrib["id"] != "kobo.1.1"



def test_kepub_span_injection_preserves_mixed_content_and_skips_code_regions():
    book = BookDocument(
        metadata=BookMetadata(title="Mixed content"),
        bodies=[ContentNode("body", children=[
            ContentNode("p", text="Before ", children=[
                ContentNode("em", text="emphasized", tail=" after. "),
                ContentNode("span", text="Existing non-Kobo span", tail=" end."),
            ]),
            ContentNode("pre", text="literal  whitespace\nline two"),
            ContentNode("p", children=[ContentNode("code", text="x = 1", tail=" ordinary text")]),
            ContentNode("script", text="const untouched = true;"),
            ContentNode("style", text=".untouched { display: block; }"),
        ])],
    )
    root = ET.fromstring(_write_xhtml(book, "3.0"))
    body = next(element for element in root.iter() if element.tag == XHTML + "body")
    before = "".join(body.itertext())

    _inject_kepub_spans(root, 1)

    body = next(element for element in root.iter() if element.tag == XHTML + "body")
    assert "".join(body.itertext()) == before
    protected = {"pre", "code", "script", "style"}
    for element in body.iter():
        if element.tag.split("}")[-1].lower() in protected:
            assert not any(
                "koboSpan" in descendant.attrib.get("class", "").split()
                for descendant in element.iter()
            )
    assert any(
        "koboSpan" in element.attrib.get("class", "").split()
        for element in body.iter(XHTML + "span")
    )



def test_kepub_suffix_forces_epub3_and_rejects_epub2(tmp_path):
    for filename in ("suffix.kepub", "suffix.KEPUB", "suffix.kepub.epub"):
        path = tmp_path / filename
        export_epub(_sample(), path)
        with zipfile.ZipFile(path) as archive:
            opf = ET.fromstring(archive.read("OEBPS/content.opf"))
            assert opf.attrib["version"] == "3.0"
            chapter = ET.fromstring(archive.read("OEBPS/text/chapter-0001.xhtml"))
        assert any(
            "koboSpan" in element.attrib.get("class", "").split()
            for element in chapter.iter(XHTML + "span")
        )

    with pytest.raises(ValueError, match="requires EPUB 3.0"):
        export_epub(_sample(), tmp_path / "invalid.kepub", version="2.0")


def test_native_conversion_rejects_kepub_with_missing_chapter_after_reparse(tmp_path, monkeypatch):
    from einkxt_book_converter.engine import native

    source = tmp_path / "source.fb2"
    source.write_text("fixture", encoding="utf-8")
    destination = tmp_path / "broken.kepub.epub"
    original = _sample()
    truncated = BookDocument(metadata=original.metadata, bodies=[original.bodies[0]])

    monkeypatch.setattr(native, "import_fb2", lambda path: original)
    monkeypatch.setattr(native, "export_epub", lambda book, path, version=None, compression="standard": path.write_bytes(b"epub"))
    monkeypatch.setattr(native, "import_epub", lambda path: truncated)

    with pytest.raises(RuntimeError, match="body count changed"):
        native.convert_native(source, destination, clean=False)
    assert not destination.exists()


@pytest.mark.parametrize("filename", ["converted.kepub.epub", "converted.kepub"])
def test_native_pipeline_creates_valid_kepub_epub_container(tmp_path, monkeypatch, filename):
    from einkxt_book_converter.engine import native

    source = tmp_path / "source.fb2"
    source.write_text("fixture", encoding="utf-8")
    destination = tmp_path / filename
    book = _sample()
    monkeypatch.setattr(native, "import_fb2", lambda path: book)

    native.convert_native(source, destination, clean=False)

    assert destination.is_file()
    imported = native.import_epub(destination)
    assert len(imported.bodies) == len(book.bodies)
    with zipfile.ZipFile(destination) as archive:
        opf = ET.fromstring(archive.read("OEBPS/content.opf"))
        assert opf.attrib["version"] == "3.0"
        assert any(b"koboSpan" in archive.read(name) for name in archive.namelist()
                   if name.endswith(".xhtml"))


def test_native_epub_export_rejects_text_loss_even_when_body_count_matches(tmp_path, monkeypatch):
    from einkxt_book_converter.engine import native

    source = tmp_path / "source.fb2"
    source.write_text("fixture", encoding="utf-8")
    destination = tmp_path / "lossy.epub"
    original = _sample()
    altered = _sample()
    altered.bodies[0].children[0].text = "Chapter text lost"

    monkeypatch.setattr(native, "import_fb2", lambda path: original)
    monkeypatch.setattr(native, "export_epub", lambda book, path, version=None, compression="standard": path.write_bytes(b"epub"))
    monkeypatch.setattr(native, "import_epub", lambda path: altered)

    with pytest.raises(RuntimeError, match="body text changed"):
        native.convert_native(source, destination, clean=False)
    assert not destination.exists()
