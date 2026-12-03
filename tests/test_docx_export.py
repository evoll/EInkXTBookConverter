from __future__ import annotations

import base64
import zipfile
from pathlib import Path

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.conversion.dispatcher import convert_file
from einkxt_book_converter.exporters.docx import export_docx
from einkxt_book_converter.importers.office import import_docx


def _all_text(book: BookDocument) -> str:
    def collect(node: ContentNode) -> str:
        value = node.text or ""
        for child in node.children:
            value += collect(child) + (child.tail or "")
        return value
    return "".join(collect(body) for body in book.bodies)


def _fixture_book() -> BookDocument:
    return BookDocument(
        metadata=BookMetadata(
            title="DOCX fixture — Привет",
            authors=["DOCX Author", "Second DOCX Author"],
            subjects=["Office", "Conversion"],
            identifiers=["urn:isbn:9780000000000", "urn:uuid:docx-fixture"],
            series="DOCX Series",
            series_index="3",
            description="Native DOCX export fixture.",
            language="en",
            publisher="EInkXT Publishing",
            date="2026-12-03",
        ),
        bodies=[ContentNode("body", children=[
            ContentNode("h1", text="DOCX heading"),
            ContentNode("p", text="Before ", children=[
                ContentNode("strong", text="bold", tail=" and "),
                ContentNode("em", text="italic", tail=" "),
                ContentNode("del", text="removed", tail=" "),
                ContentNode("sup", text="2", tail=" "),
                ContentNode("sub", text="3", tail=" "),
                ContentNode("code", text="code", tail="."),
            ]),
            ContentNode("p", text="Before tab", children=[
                ContentNode("span", text="\t", tail="after tab"),
                ContentNode("br", tail="next line"),
            ]),
            ContentNode("p", children=[
                ContentNode("a", text="External link", attributes={"href": "https://example.com"}),
            ]),
            ContentNode("p", children=[
                ContentNode("a", text="Internal link", attributes={"href": "#docx-target"}),
            ]),
            ContentNode("p", children=[
                ContentNode("span", text="Bookmark target", attributes={"id": "docx-target"}),
            ]),
            ContentNode("ul", children=[
                ContentNode("li", text="Bullet one", children=[
                    ContentNode("ul", children=[ContentNode("li", text="Nested bullet")]),
                ]),
                ContentNode("li", text="Bullet two"),
            ]),
            ContentNode("ol", children=[
                ContentNode("li", text="Number one"),
                ContentNode("li", text="Number two"),
            ]),
            ContentNode("table", children=[
                ContentNode("tr", children=[
                    ContentNode("td", children=[ContentNode("p", text="Cell one")]),
                    ContentNode("td", children=[ContentNode("p", text="Cell two")]),
                ]),
            ]),
            ContentNode("p", children=[
                ContentNode("img", attributes={"src": "media/pixel.png", "alt": "Tiny image"}),
            ]),
        ])],
        resources={"media/pixel.png": ("image/png", base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAASsJTYQAAAAASUVORK5CYII="))},
    )


def test_native_docx_export_preserves_metadata_semantics_links_lists_tables_and_images(tmp_path: Path):
    destination = tmp_path / "book.docx"
    book = _fixture_book()

    export_docx(book, destination)

    with zipfile.ZipFile(destination) as archive:
        assert archive.testzip() is None
        names = set(archive.namelist())
        assert {
            "[Content_Types].xml", "_rels/.rels", "word/document.xml",
            "word/styles.xml", "word/numbering.xml", "word/_rels/document.xml.rels",
            "docProps/core.xml", "docProps/custom.xml", "word/media/image-1.png",
        } <= names
        document = archive.read("word/document.xml").decode("utf-8")
        relationships = archive.read("word/_rels/document.xml.rels").decode("utf-8")
        core = archive.read("docProps/core.xml").decode("utf-8")
        assert "https://example.com" in relationships
        assert 'w:anchor="docx_target"' in document
        assert 'Target="media/image-1.png"' in relationships
        assert "DOCX fixture" in core and "DOCX Author" in core
        assert "drawing" in document and "image-1.png" in document

    imported = import_docx(destination)
    text = _all_text(imported)
    assert imported.metadata.title == "DOCX fixture — Привет"
    assert imported.metadata.authors == ["DOCX Author", "Second DOCX Author"]
    assert imported.metadata.subjects == ["Office", "Conversion"]
    assert imported.metadata.identifiers == ["urn:isbn:9780000000000", "urn:uuid:docx-fixture"]
    assert imported.metadata.publisher == "EInkXT Publishing"
    assert imported.metadata.series == "DOCX Series"
    assert imported.metadata.series_index == "3"
    assert imported.metadata.description == "Native DOCX export fixture."
    assert imported.metadata.language == "en"
    assert imported.metadata.date == "2026-12-03"
    assert "DOCX heading" in text
    assert "bold" in text and "italic" in text and "removed" in text
    assert any(node.tag == "strong" for node in imported.walk())
    assert any(node.tag == "em" for node in imported.walk())
    assert any(node.tag == "del" for node in imported.walk())
    assert any(node.tag == "sup" for node in imported.walk())
    assert any(node.tag == "sub" for node in imported.walk())
    assert any(node.tag == "br" for node in imported.walk())
    assert any(node.text == "\t" for node in imported.walk())
    assert any(node.tag == "a" and node.attributes.get("href") == "https://example.com" for node in imported.walk())
    assert any(node.tag == "a" and node.attributes.get("href") == "#docx_target" for node in imported.walk())
    assert any(node.attributes.get("id") == "docx_target" for node in imported.walk())
    assert any(node.tag == "ul" for node in imported.walk())
    assert any(node.tag == "ol" for node in imported.walk())
    assert "Nested bullet" in text and "Number two" in text
    assert "Cell one" in text and "Cell two" in text
    assert any(media == "image/png" for media, _ in imported.resources.values())
    assert any(node.tag == "img" and node.attributes.get("alt") == "Tiny image" for node in imported.walk())


def test_native_docx_export_embeds_and_restores_cover_image(tmp_path: Path):
    cover = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR4nGNgYAAAAAMAASsJTYQAAAAASUVORK5CYII="
    )
    book = BookDocument(
        metadata=BookMetadata(title="Cover fixture"),
        bodies=[ContentNode("body", children=[ContentNode("p", text="Chapter text.")])],
        cover_bytes=cover,
        cover_media_type="image/png",
    )
    destination = tmp_path / "cover.docx"

    export_docx(book, destination)

    with zipfile.ZipFile(destination) as archive:
        media = [name for name in archive.namelist() if name.startswith("word/media/")]
        assert len(media) == 1
        assert archive.read(media[0]) == cover
        relationships = archive.read("word/_rels/document.xml.rels").decode("utf-8")
        document = archive.read("word/document.xml").decode("utf-8")
        assert 'Target="media/image-1.png"' in relationships
        assert document.count("<w:drawing>") == 1

    restored = import_docx(destination)
    assert restored.cover_bytes == cover
    assert restored.cover_media_type == "image/png"
    assert not any(node.tag == "img" and node.attributes.get("alt") == "Cover" for node in restored.walk())

    # Re-exporting the imported book must not duplicate the cover media part.
    second = tmp_path / "cover-roundtrip.docx"
    export_docx(restored, second)
    with zipfile.ZipFile(second) as archive:
        media = [name for name in archive.namelist() if name.startswith("word/media/")]
        document = archive.read("word/document.xml").decode("utf-8")
        assert len(media) == 1
        assert archive.read(media[0]) == cover
        assert document.count("<w:drawing>") == 1


def test_native_dispatcher_converts_txt_to_docx_and_back(tmp_path: Path):
    source = tmp_path / "source.txt"
    docx = tmp_path / "converted.docx"
    source.write_text("First paragraph.\\n\\nSecond paragraph — Привет.", encoding="utf-8")

    convert_file(source, docx, clean=False, backend="native")
    converted = import_docx(docx)
    assert "First paragraph." in _all_text(converted)
    assert "Second paragraph" in _all_text(converted)
    assert "Привет" in _all_text(converted)
