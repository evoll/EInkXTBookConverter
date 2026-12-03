from __future__ import annotations

import zipfile
from pathlib import Path

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.conversion.dispatcher import convert_file
from einkxt_book_converter.exporters.odt import export_odt
from einkxt_book_converter.importers.fb2 import import_fb2
from einkxt_book_converter.importers.office import import_odt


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
            title="ODT fixture — Привет",
            authors=["Author One", "Author Two"],
            subjects=["Conversion", "Unicode"],
            description="Native ODT export fixture.",
            language="en",
            publisher="EInkXT",
            identifiers=["urn:isbn:9780000000000"],
            series="Test series",
            series_index="2",
        ),
        bodies=[ContentNode("body", children=[
            ContentNode("h1", text="ODT heading"),
            ContentNode("p", children=[
                ContentNode("strong", text="Bold", tail=" "),
                ContentNode("em", text="italic", tail=" "),
                ContentNode("a", text="External link", attributes={"href": "https://example.com"}),
            ]),
            ContentNode("p", children=[
                ContentNode("a", text="Jump to bookmark", attributes={"href": "#odt-target"}),
            ]),
            ContentNode("p", children=[
                ContentNode("span", text="Bookmark target", attributes={"id": "odt-target"}),
            ]),
            ContentNode("ol", attributes={"start": "3"}, children=[
                ContentNode("li", text="Third item"),
                ContentNode("li", text="Fourth item"),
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
        resources={"media/pixel.png": ("image/png", b"\x89PNG\r\n\x1a\nODT-image-fixture")},
    )


def test_native_odt_export_preserves_metadata_structure_links_bookmarks_and_images(tmp_path: Path):
    book = _fixture_book()
    destination = tmp_path / "book.odt"

    export_odt(book, destination)

    with zipfile.ZipFile(destination) as archive:
        assert archive.namelist()[0] == "mimetype"
        assert archive.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
        content = archive.read("content.xml").decode("utf-8")
        metadata = archive.read("meta.xml").decode("utf-8")
        manifest = archive.read("META-INF/manifest.xml").decode("utf-8")
        assert "Pictures/image-1.png" in archive.namelist()
        assert "ODT-image-fixture" in archive.read("Pictures/image-1.png").decode("latin-1")
    assert 'xlink:href="https://example.com"' in content
    assert 'xlink:href="#odt-target"' in content
    assert 'text:name="odt-target"' in content
    assert "text:list" in content and "table:table-row" in content
    assert "draw:image" in content and "Pictures/image-1.png" in manifest
    assert "ODT fixture" in metadata and "Author One" in metadata

    imported = import_odt(destination)
    text = _all_text(imported)
    assert imported.metadata.title == "ODT fixture — Привет"
    assert imported.metadata.authors == ["Author One", "Author Two"]
    assert imported.metadata.subjects == ["Conversion", "Unicode"]
    assert imported.metadata.publisher == "EInkXT"
    assert imported.metadata.language == "en"
    assert imported.metadata.identifiers == ["urn:isbn:9780000000000"]
    assert imported.metadata.series == "Test series"
    assert imported.metadata.series_index == "2"
    assert "ODT heading" in text
    assert "Bold" in text and "italic" in text
    assert any(node.tag == "strong" for node in imported.walk())
    assert any(node.tag == "em" for node in imported.walk())
    assert "Third item" in text and "Fourth item" in text
    assert any(node.tag == "ol" for node in imported.walk())
    assert "Cell one" in text and "Cell two" in text
    assert any(node.tag == "a" and node.attributes.get("href") == "#odt-target" for node in imported.walk())
    assert any(node.attributes.get("id") == "odt-target" for node in imported.walk())
    assert any(media == "image/png" for media, _ in imported.resources.values())


def test_native_dispatcher_converts_txt_to_odt_and_back(tmp_path: Path):
    source = tmp_path / "source.txt"
    odt = tmp_path / "converted.odt"
    fb2 = tmp_path / "converted.fb2"
    source.write_text("First paragraph.\n\nSecond paragraph — Привет.", encoding="utf-8")

    convert_file(source, odt, clean=False, backend="native")
    converted = import_odt(odt)
    assert "First paragraph." in _all_text(converted)
    assert "Second paragraph" in _all_text(converted)
    assert "Привет" in _all_text(converted)

    convert_file(odt, fb2, clean=False, backend="native")
    assert import_fb2(fb2).bodies



def test_native_odt_export_preserves_tab_and_line_break_controls(tmp_path: Path):
    destination = tmp_path / "controls.odt"
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("p", text="Before", children=[
            ContentNode("span", text="\t", tail="After"),
            ContentNode("br", tail="Next line"),
        ]),
    ])])

    export_odt(book, destination)

    with zipfile.ZipFile(destination) as archive:
        content = archive.read("content.xml")
    root = __import__("xml.etree.ElementTree", fromlist=["ElementTree"]).fromstring(content)
    ns = {"text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0"}
    paragraph = root.find(".//text:p", ns)
    assert paragraph is not None
    assert paragraph.find("text:tab", ns) is not None
    assert paragraph.find("text:line-break", ns) is not None

    imported = import_odt(destination)
    paragraph = next(node for node in imported.walk() if node.tag == "p")
    assert paragraph.text == "Before"
    assert [child.tag for child in paragraph.children] == ["span", "br"]
    assert paragraph.children[0].text == "\t"
    assert paragraph.children[0].tail == "After"
    assert paragraph.children[1].tail == "Next line"
