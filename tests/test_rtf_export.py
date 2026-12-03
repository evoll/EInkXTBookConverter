from __future__ import annotations

from pathlib import Path

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.conversion.dispatcher import convert_file
from einkxt_book_converter.exporters.rtf import export_rtf
from einkxt_book_converter.importers.office import import_rtf


def _all_text(book: BookDocument) -> str:
    def collect(node: ContentNode) -> str:
        value = node.text or ""
        for child in node.children:
            value += collect(child) + (child.tail or "")
        return value
    return "".join(collect(body) for body in book.bodies)


def test_rtf_export_preserves_unicode_metadata_formatting_and_hyperlinks(tmp_path: Path):
    book = BookDocument(
        metadata=BookMetadata(
            title="RTF fixture — Привет",
            authors=["Author One", "Author Two"],
            subjects=["Conversion", "Unicode"],
            description="Native RTF export fixture.",
        ),
        bodies=[ContentNode("body", children=[
            ContentNode("h1", text="RTF heading"),
            ContentNode("p", children=[
                ContentNode("strong", text="Bold", tail=" "),
                ContentNode("em", text="italic", tail=" "),
                ContentNode("span", text="Привет"),
                ContentNode("a", text="Link", attributes={"href": "https://example.com/path?q=1"}),
                ContentNode("a", text="Email", attributes={"href": "mailto:reader@example.com"}),
                ContentNode("a", text="Anchor", attributes={"href": "#local-target"}),
                ContentNode("a", text="FTP", attributes={"href": "ftp://example.com/book"}),
                ContentNode("a", text="File", attributes={"href": "file:///etc/passwd"}),
                ContentNode("a", text="Network path", attributes={"href": "//evil.example/path"}),
                ContentNode("a", text="Credentials", attributes={"href": "https://user:pass@example.com/private"}),
                ContentNode("a", text="Malformed", attributes={"href": "https://example.com/%ZZ"}),
            ]),
            ContentNode("ol", attributes={"start": "3"}, children=[
                ContentNode("li", text="Third item"),
                ContentNode("li", text="Fourth item"),
            ]),
        ])],
    )
    destination = tmp_path / "book.rtf"

    export_rtf(book, destination)
    serialized = destination.read_text(encoding="ascii")

    assert serialized.startswith(r"{\rtf1")
    assert r"\b " in serialized
    assert r"\i " in serialized
    assert "HYPERLINK" in serialized
    assert r"\u" in serialized

    imported = import_rtf(destination)
    text = _all_text(imported)
    assert imported.metadata.title == "RTF fixture — Привет"
    assert imported.metadata.authors == ["Author One", "Author Two"]
    assert imported.metadata.subjects == ["Conversion", "Unicode"]
    assert "RTF heading" in text
    assert "Bold" in text and "italic" in text
    assert "Привет" in text and "Link" in text
    assert 'HYPERLINK "https://example.com/path?q=1"' in serialized
    assert 'HYPERLINK "mailto:reader@example.com"' in serialized
    assert 'HYPERLINK \\l "local-target"' in serialized
    assert "ftp://" not in serialized and "file:///" not in serialized
    assert "//evil.example" not in serialized and "user:pass@" not in serialized
    assert "%ZZ" not in serialized
    assert "Third item" in text and "Fourth item" in text
    assert r"3.\tab " in serialized and r"4.\tab " in serialized


def test_rtf_blank_paragraphs_survive_native_export_roundtrip(tmp_path: Path):
    source = tmp_path / "spaced.rtf"
    exported = tmp_path / "spaced-roundtrip.rtf"
    source.write_text(
        r"{\\rtf1\\ansi First paragraph.\\par\\par Third paragraph.}",
        encoding="latin-1",
    )

    imported = import_rtf(source)
    source_paragraphs = [node.text for node in imported.walk() if node.tag == "p"]
    export_rtf(imported, exported)
    restored = import_rtf(exported)
    restored_paragraphs = [node.text for node in restored.walk() if node.tag == "p"]

    assert source_paragraphs == ["First paragraph.", "", "Third paragraph."]
    assert restored_paragraphs == source_paragraphs


def test_native_dispatcher_converts_txt_to_rtf_and_back(tmp_path: Path):
    source = tmp_path / "source.txt"
    rtf = tmp_path / "converted.rtf"
    fb2 = tmp_path / "converted.fb2"
    source.write_text("First paragraph.\n\nSecond paragraph — Привет.", encoding="utf-8")

    convert_file(source, rtf, clean=False, backend="native")
    converted = import_rtf(rtf)
    assert "First paragraph." in _all_text(converted)
    assert "Second paragraph" in _all_text(converted)
    assert "Привет" in _all_text(converted)

    convert_file(rtf, fb2, clean=False, backend="native")
    assert fb2.is_file()
