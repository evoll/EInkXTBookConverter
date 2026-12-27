from types import SimpleNamespace

def test_searchable_pdf_option_requires_pdf_ocr():
    import pytest
    from einkxt_book_converter.conversion_options import ConversionOptions
    with pytest.raises(ValueError, match="requires PDF OCR"):
        ConversionOptions(pdf_searchable_overlay=True, pdf_ocr_mode="off").validate()

from pathlib import Path
import json

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from einkxt_book_converter.conversion.dispatcher import convert_file
from einkxt_book_converter.engine.native import can_convert_native, convert_native
from einkxt_book_converter.importers.pdf import import_pdf
from einkxt_book_converter.conversion_options import ConversionOptions
from pypdf import PdfReader


def test_pdf_export_keeps_table_cells_and_mixed_inline_text(tmp_path):
    source = tmp_path / "table.html"
    output = tmp_path / "table.pdf"
    source.write_text(
        "<html><body><p>Introduction paragraph.</p>"
        "<table><tr><th>HeaderAlpha</th><th>HeaderBeta</th></tr>"
        "<tr><td>CellOne <em>Emphasis</em> TailOne</td>"
        "<td><p>CellTwo</p><p>SecondParagraph</p></td></tr></table>"
        "<p>Closing paragraph.</p></body></html>", encoding="utf-8"
    )
    convert_native(source, output, clean=False)
    extracted = " ".join(page.extract_text() or "" for page in PdfReader(str(output)).pages)
    words = ["Introduction", "HeaderAlpha", "HeaderBeta", "CellOne", "Emphasis",
             "TailOne", "CellTwo", "SecondParagraph", "Closing"]
    assert all(word in extracted for word in words)
    assert [extracted.index(word) for word in words] == sorted(extracted.index(word) for word in words)


def _make_text_pdf(path: Path, text: str = "A selectable-text PDF paragraph.") -> None:
    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setTitle("PDF Test Book")
    pdf.setAuthor("EInkXT Test")
    pdf.drawString(72, 760, text)
    pdf.save()


def test_pdf_import_extracts_metadata_and_selectable_text(tmp_path):
    source = tmp_path / "input.pdf"
    _make_text_pdf(source)

    book = import_pdf(source)

    assert book.source_format == "pdf"
    assert book.metadata.title == "PDF Test Book"
    assert book.metadata.authors == ["EInkXT Test"]
    assert "selectable-text PDF paragraph" in book.bodies[0].children[0].text
    assert book.properties["pdf_page_count"] == 1
    assert any("selectable text only" in item for item in book.diagnostics)


def test_native_pdf_to_txt_and_txt_to_pdf_roundtrip(tmp_path):
    source = tmp_path / "input.pdf"
    text_output = tmp_path / "output.txt"
    pdf_output = tmp_path / "reflowed.pdf"
    _make_text_pdf(source, "PDF text survives native conversion.")

    assert can_convert_native(source, text_output)
    assert can_convert_native(text_output, pdf_output)
    convert_file(source, text_output, backend="native")
    convert_file(text_output, pdf_output, backend="native")

    assert "PDF text survives native conversion." in text_output.read_text(encoding="utf-8")
    converted = import_pdf(pdf_output)
    extracted = " ".join(node.text or "" for node in converted.walk())
    assert "PDF text survives native conversion." in extracted
    assert pdf_output.stat().st_size > 0


def test_native_pdf_export_validates_text_output(tmp_path):
    source = tmp_path / "source.txt"
    destination = tmp_path / "book.pdf"
    source.write_text("First paragraph.\n\nSecond paragraph.", encoding="utf-8")

    convert_native(source, destination, clean=False)

    book = import_pdf(destination)
    assert len(book.bodies[0].children) >= 1
    assert destination.read_bytes().startswith(b"%PDF-")


def test_pdf_does_not_insert_filename_as_body_title(tmp_path):
    source = tmp_path / "filename-only.txt"
    destination = tmp_path / "book.pdf"
    source.write_text("Actual book text.", encoding="utf-8")
    convert_native(source, destination, clean=False)
    reader = PdfReader(str(destination))
    assert reader.metadata.title == "filename-only"
    assert "filename-only" not in " ".join(page.extract_text() or "" for page in reader.pages)


def test_markdown_filename_is_not_added_to_pdf_body(tmp_path):
    source = tmp_path / "markdown-name.md"
    destination = tmp_path / "book.pdf"
    source.write_text("# Actual heading\n\nActual body.\n", encoding="utf-8")
    convert_native(source, destination, clean=False)
    reader = PdfReader(str(destination))
    assert reader.metadata.title == "markdown-name"
    text = " ".join(page.extract_text() or "" for page in reader.pages)
    assert "Actual heading" in text
    assert "markdown-name" not in text


def test_explicit_title_edit_clears_filename_inference(tmp_path):
    from einkxt_book_converter.engine.metadata_edit import apply_metadata_overrides
    from einkxt_book_converter.exporters.pdf import export_pdf
    from einkxt_book_converter.importers.text import import_txt
    source = tmp_path / "source.txt"
    source.write_text("Body text.", encoding="utf-8")
    book = import_txt(source)
    apply_metadata_overrides(book, {"title": "Explicit title"})
    assert not book.properties.get("title_inferred_from_filename")
    destination = tmp_path / "book.pdf"
    export_pdf(book, destination)
    assert "Explicit title" in " ".join(page.extract_text() or "" for page in PdfReader(str(destination)).pages)


def test_pdf_export_rejects_text_loss(tmp_path, monkeypatch):
    source = tmp_path / "source.txt"
    destination = tmp_path / "broken.pdf"
    source.write_text("Required source text must survive.", encoding="utf-8")

    def write_truncated_pdf(_book, path, page_size="A4"):
        _make_text_pdf(path, "Different content.")

    monkeypatch.setattr("einkxt_book_converter.engine.native.export_pdf", write_truncated_pdf)
    try:
        convert_native(source, destination, clean=False)
    except RuntimeError as exc:
        assert "text validation" in str(exc)
    else:
        raise AssertionError("PDF text loss must be rejected")
    assert not destination.exists()


def test_cli_analyze_handles_pdf_input(tmp_path, monkeypatch, capsys):
    source = tmp_path / "analyze.pdf"
    _make_text_pdf(source, "CLI PDF analysis content.")
    monkeypatch.setattr("sys.argv", ["einkxt-book-converter", str(source), "--analyze"])

    from einkxt_book_converter.cli import main
    assert main() == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["format"] == "pdf"
    assert payload["metadata"]["title"] == "PDF Test Book"


def test_pdf_export_embeds_unicode_text(tmp_path):
    source = tmp_path / "russian.txt"
    destination = tmp_path / "russian.pdf"
    phrase = "Привет, мир! Электронная книга."
    source.write_text(phrase, encoding="utf-8")

    convert_file(source, destination, backend="native")
    extracted = " ".join(page.extract_text() or "" for page in __import__("pypdf").PdfReader(str(destination)).pages)

    assert phrase in extracted


def test_pdf_export_respects_selected_page_size(tmp_path):
    source = tmp_path / "page-size.txt"
    output = tmp_path / "page-size-a5.pdf"
    source.write_text("PDF page size option is applied.", encoding="utf-8")
    options = ConversionOptions(pdf_page_size="A5")
    convert_file(source, output, backend="native", options=options)
    page = PdfReader(str(output)).pages[0]
    assert round(float(page.mediabox.width)) == 420
    assert round(float(page.mediabox.height)) == 595

def test_searchable_pdf_keeps_page_geometry_and_adds_hidden_text(tmp_path, monkeypatch):
    from types import ModuleType, SimpleNamespace

    source = tmp_path / "scan.pdf"
    output = tmp_path / "searchable.pdf"
    _make_text_pdf(source, "")

    class RenderedPage:
        def get_size(self):
            return (612, 792)

        def render(self, **_kwargs):
            return SimpleNamespace(to_pil=lambda: SimpleNamespace(close=lambda: None), get_posconv=lambda _page: SimpleNamespace(to_page=lambda x, y: (x, 792 - y)), close=lambda: None)

        def close(self):
            pass

    class FakePdfiumDocument:
        def __init__(self, _path):
            self.page = RenderedPage()

        def __getitem__(self, _index):
            return self.page

        def close(self):
            pass

    pdfium = ModuleType("pypdfium2")
    pdfium.PdfDocument = FakePdfiumDocument
    tesseract = ModuleType("pytesseract")
    tesseract.Output = SimpleNamespace(DICT="dict")
    tesseract.image_to_data = lambda *_args, **_kwargs: {
        "text": ["Searchable"], "left": [72], "top": [30], "width": [80],
        "height": [12], "conf": ["95"],
    }
    monkeypatch.setitem(__import__("sys").modules, "pypdfium2", pdfium)
    monkeypatch.setitem(__import__("sys").modules, "pytesseract", tesseract)

    options = ConversionOptions(pdf_searchable_overlay=True, pdf_ocr_mode="all")
    convert_file(source, output, backend="native", options=options)

    original_page = PdfReader(str(source)).pages[0]
    searchable_page = PdfReader(str(output)).pages[0]
    assert searchable_page.extract_text().strip() == "Searchable"
    assert float(searchable_page.mediabox.width) == float(original_page.mediabox.width)
    assert float(searchable_page.mediabox.height) == float(original_page.mediabox.height)


def test_native_pdf_embeds_raster_in_mixed_paragraph_and_keeps_text(tmp_path):
    from io import BytesIO
    from PIL import Image
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf

    data = BytesIO()
    Image.new("RGB", (40, 20), "red").save(data, format="PNG")
    image = ContentNode("img", attributes={"src": "picture.png", "alt": "Red picture"}, tail="After image.")
    book = BookDocument(bodies=[ContentNode("body", children=[ContentNode("p", text="Before image.", children=[image])])],
                        resources={"picture.png": ("image/png", data.getvalue())})
    destination = tmp_path / "picture.pdf"
    export_pdf(book, destination)
    reader = PdfReader(destination)
    assert sum(len(page.images) for page in reader.pages) == 1
    text = " ".join(page.extract_text() for page in reader.pages)
    assert text.index("Before image.") < text.index("Red picture") < text.index("After image.")


def test_native_pdf_image_fallback_does_not_open_external_url(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf
    image = ContentNode("img", attributes={"src": "https://example.invalid/image.png", "alt": "Unavailable picture"})
    book = BookDocument(bodies=[ContentNode("body", children=[ContentNode("p", children=[image])])])
    output = tmp_path / "fallback.pdf"
    export_pdf(book, output)
    assert "Unavailable picture" in PdfReader(output).pages[0].extract_text()
    assert any("could not render" in message for message in book.diagnostics)


def test_native_pdf_raster_budget_preserves_alt_fallback(tmp_path, monkeypatch):
    from io import BytesIO
    from PIL import Image
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters import pdf
    payload = BytesIO()
    Image.new("RGB", (80, 40), "blue").save(payload, format="PNG")
    image = ContentNode("img", attributes={"src": "picture.png", "alt": "Budget-limited picture"})
    book = BookDocument(bodies=[ContentNode("body", children=[image])],
                        resources={"picture.png": ("image/png", payload.getvalue())})
    monkeypatch.setattr(pdf, "MAX_PDF_RASTER_OUTPUT_BYTES", 1)
    destination = tmp_path / "budget.pdf"
    pdf.export_pdf(book, destination)
    reader = PdfReader(destination)
    assert not reader.pages[0].images
    assert "Budget-limited picture" in reader.pages[0].extract_text()


def test_native_pdf_real_grid_for_simple_and_horizontally_merged_cells(tmp_path):
    from pypdf.generic import ContentStream
    source = tmp_path / "table.html"
    output = tmp_path / "table.pdf"
    source.write_text("<html><body><p>Table before.</p><table><tr><th>Header one</th><th>Header two</th></tr>"
                      "<tr><td>First value</td><td>Second value</td></tr></table>"
                      "<table><tr><td colspan='2'>Merged value</td></tr><tr><td>Third value</td><td>Fourth value</td></tr></table>"
                      "<p>Table after.</p></body></html>", encoding="utf-8")
    convert_native(source, output, clean=False)
    reader = PdfReader(output)
    page = reader.pages[0]
    text = page.extract_text()
    assert all(value in text for value in ("Header one", "Header two", "First value", "Second value", "Merged value", "Third value", "Fourth value"))
    assert "First value | Second value" not in text
    assert "Third value | Fourth value" not in text
    assert sum(op == b"l" for _, op in ContentStream(page.get_contents(), reader).operations) >= 4


def test_native_pdf_table_header_repeats_and_rows_fit_small_pages(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf
    heading = ContentNode("tr", children=[ContentNode("th", text="Column alpha"), ContentNode("th", text="Column beta")])
    rows = [heading] + [ContentNode("tr", children=[ContentNode("td", text=f"Cell {i:03d} alpha"),
                                                     ContentNode("td", text=f"Cell {i:03d} beta with several words")]) for i in range(40)]
    book = BookDocument(bodies=[ContentNode("body", children=[ContentNode("table", children=rows)])])
    destination = tmp_path / "long.pdf"
    export_pdf(book, destination, page_size="A6")
    reader = PdfReader(destination)
    pages = [page.extract_text() for page in reader.pages]
    assert len(pages) > 1
    assert all("Column alpha" in page and "Column beta" in page for page in pages)
    all_text = " ".join(pages)
    assert all(f"Cell {i:03d} alpha" in all_text for i in range(40))


def test_native_pdf_vertical_merge_renders_each_cell_once_and_invalid_grid_falls_back(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf
    def cell(text, **attrs):
        return ContentNode("td", text=text, attributes=attrs)
    table = ContentNode("table", children=[
        ContentNode("tr", children=[cell("Vertical merged value", rowspan="2"), cell("Upper right")]),
        ContentNode("tr", children=[cell("Lower right")]),
        ContentNode("tr", children=[cell("Last left"), cell("Last right")]),
    ])
    invalid = ContentNode("table", children=[
        ContentNode("tr", children=[cell("Invalid span", rowspan="999"), cell("Preserved value")]),
        ContentNode("tr", children=[cell("Fallback next"), cell("Fallback end")]),
    ])
    book = BookDocument(bodies=[ContentNode("body", children=[table, invalid])])
    destination = tmp_path / "spans.pdf"
    export_pdf(book, destination)
    text = " ".join(page.extract_text() for page in PdfReader(destination).pages)
    for phrase in ("Vertical merged value", "Upper right", "Lower right", "Last left", "Last right"):
        assert text.count(phrase) == 1
    assert "Last left | Last right" not in text
    assert "Invalid span | Preserved value" in text
    assert "Fallback next | Fallback end" in text


def test_native_pdf_vertical_merge_too_tall_uses_text_fallback(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf
    rows = [ContentNode("tr", children=[ContentNode("td", text="Tall merge", attributes={"rowspan": "40"}),
                                                      ContentNode("td", text="First row")])]
    rows += [ContentNode("tr", children=[ContentNode("td", text=f"Cell {i:03d}")]) for i in range(1, 40)]
    book = BookDocument(bodies=[ContentNode("body", children=[ContentNode("table", children=rows)])])
    destination = tmp_path / "tall.pdf"
    export_pdf(book, destination, page_size="A6")
    text = " ".join(page.extract_text() for page in PdfReader(destination).pages)
    assert "Tall merge | First row" in text
    assert all(f"Cell {i:03d}" in text for i in range(1, 40))


def _pdf_uri_links(reader):
    return [str(action["/URI"]) for page in reader.pages
            for annotation in page.get("/Annots", [])
            if (action := annotation.get_object().get("/A")) and action.get("/S") == "/URI"]


def test_native_pdf_preserves_external_links_in_text_and_table(tmp_path):
    source = tmp_path / "links.html"
    output = tmp_path / "links.pdf"
    source.write_text(
        '<html><body><p>Before <a href="https://example.org/a?x=1&amp;y=2">Link <em>nested</em></a> after.'
        '<br/>Separate line &lt;literal&gt;.</p>'
        '<table><tr><td><a href="https://example.org/путь">Table link</a></td>'
        '<td><a href="mailto:test@example.org">Contact</a></td></tr></table></body></html>', encoding="utf-8")
    convert_native(source, output, clean=False)
    reader = PdfReader(str(output))
    assert set(_pdf_uri_links(reader)) == {
        "https://example.org/a?x=1&y=2",
        "https://example.org/%D0%BF%D1%83%D1%82%D1%8C",
        "mailto:test@example.org",
    }
    text = " ".join(page.extract_text() or "" for page in reader.pages)
    assert "Before Link nested after." in text
    assert "Separate line <literal>." in text
    assert "Table link" in text and "Contact" in text
    assert "after.\nSeparate" in text


def test_native_pdf_rejects_nonpassive_or_malformed_link_targets(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf
    bad = ["javascript:alert(1)", "file:///etc/passwd", "pdf:remote.pdf", "#missing",
           "https://user:pass@example.org", "https://example.org:99999", "https://",
           "https://example.org/%zz", "https://example.org/a\\b",
           "https://example.org/%0a", "https://example.org/\u202e",
           "mailto:test@example.org?subject=x%0d%0aBcc:other@example.org",
           "../relative.html", "//example.org", "https://example.org/a\n"]
    nodes = [ContentNode("a", text=f"Retained {i}", attributes={"href": href}, tail="; ")
             for i, href in enumerate(bad)]
    book = BookDocument(bodies=[ContentNode("body", children=[ContentNode("p", children=nodes)])])
    output = tmp_path / "safe.pdf"
    export_pdf(book, output)
    reader = PdfReader(str(output))
    assert not _pdf_uri_links(reader)
    text = " ".join(page.extract_text() or "" for page in reader.pages)
    assert all(f"Retained {i}" in text for i in range(len(bad)))
