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


def _pdf_internal_destinations(reader):
    page_ids = {page.indirect_reference.idnum: index for index, page in enumerate(reader.pages)}
    return [[page_ids[annotation.get_object()["/Dest"][0].idnum]
             for annotation in page.get("/Annots", []) if "/Dest" in annotation.get_object()]
            for page in reader.pages]


def test_native_pdf_scoped_links_notes_and_cross_document_targets(tmp_path):
    from copy import deepcopy
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf

    def link(text, href, **attrs):
        return ContentNode("a", text=text, attributes={"href": href, **attrs}, tail="; ")

    first = ContentNode("body", children=[
        ContentNode("p", text="First chapter", attributes={"id": "same"}),
        ContentNode("p", children=[
            link("Note reference", "../Notes/two.xhtml#%D1%81%D0%BD%D0%BE%D1%81%D0%BA%D0%B0", id="reference"),
            link("Chapter start", "../Notes/two.xhtml"),
            link("Local first", "#same"),
            link("Missing local", "#сноска"),
        ]),
    ])
    second = ContentNode("body", children=[
        ContentNode("p", text="Second chapter", attributes={"id": "same"}),
        ContentNode("section", attributes={"id": "сноска"}, children=[
            ContentNode("p", text="Note body ", children=[link("Back to reference", "../Text/one.xhtml#reference")]),
        ]),
        ContentNode("p", children=[link("Local second", "#same")]),
    ])
    book = BookDocument(bodies=[first, second], source_format="epub",
                        properties={"epub_spine_files": ["Text/one.xhtml", "Notes/two.xhtml"]})
    snapshot = deepcopy(book.bodies)
    output = tmp_path / "scoped.pdf"
    export_pdf(book, output)
    reader = PdfReader(output)
    assert len(reader.pages) == 2
    assert _pdf_internal_destinations(reader) == [[1, 1, 0], [0, 1]]
    assert "Missing local" in reader.pages[0].extract_text()
    assert "Note body" in reader.pages[1].extract_text()
    assert book.bodies == snapshot
    assert any("1 unresolved" in message for message in book.diagnostics)


def test_native_pdf_duplicate_and_table_targets_remain_text(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf

    def link(text, href):
        return ContentNode("a", text=text, attributes={"href": href}, tail="; ")

    body = ContentNode("body", children=[
        ContentNode("p", children=[link("Duplicate link", "#duplicate"),
                                   link("Table target link", "#cell"),
                                   link("Legacy named target", "#legacy"),
                                   link("Empty target link", "#empty")]),
        ContentNode("p", text="Duplicate one", attributes={"id": "duplicate"}),
        ContentNode("p", text="Duplicate two", attributes={"id": "duplicate"}),
        ContentNode("p", children=[ContentNode("a", attributes={"name": "legacy"}, tail="Legacy target text")]),
        ContentNode("p", attributes={"id": "empty"}),
        ContentNode("table", children=[ContentNode("tr", children=[
            ContentNode("td", attributes={"id": "cell"}, text="Cell target"),
            ContentNode("td", children=[link("Table link to legacy", "#legacy")]),
        ])]),
    ])
    book = BookDocument(bodies=[body])
    output = tmp_path / "ambiguous.pdf"
    export_pdf(book, output)
    reader = PdfReader(output)
    assert _pdf_internal_destinations(reader) == [[0, 0, 0]]
    assert not _pdf_uri_links(reader)
    text = reader.pages[0].extract_text()
    assert all(value in text for value in ("Duplicate link", "Table target link", "Cell target", "Legacy target text"))
    assert any("2 unresolved" in message for message in book.diagnostics)


def test_native_pdf_fictionbook_cross_body_notes(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf
    xlink = "{http://www.w3.org/1999/xlink}href"
    body = ContentNode("body", children=[ContentNode("p", text="Book ", children=[
        ContentNode("a", text="Note", attributes={"id": "ref", xlink: "#note"})
    ])])
    notes = ContentNode("body", children=[ContentNode("section", attributes={"id": "note"}, children=[
        ContentNode("p", text="Footnote text ", children=[ContentNode("a", text="Return", attributes={xlink: "#ref"})])
    ])])
    output = tmp_path / "fictionbook.pdf"
    export_pdf(BookDocument(bodies=[body, notes], source_format="fb2"), output)
    assert _pdf_internal_destinations(PdfReader(output)) == [[1], [0]]


def test_native_pdf_long_paragraph_anchor_follows_page_split(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf
    body = ContentNode("body", children=[
        ContentNode("p", children=[ContentNode("a", text="Find the target", attributes={"href": "#later"})]),
        ContentNode("p", text="Repeated filler text for page layout. " * 300, children=[
            ContentNode("span", attributes={"id": "later"}, text="Unique anchored destination"),
        ]),
    ])
    output = tmp_path / "long-anchor.pdf"
    export_pdf(BookDocument(bodies=[body]), output, page_size="A6")
    reader = PdfReader(output)
    page_index = next(i for i, p in enumerate(reader.pages) if "Unique anchored destination" in " ".join(p.extract_text().split()))
    assert page_index > 0
    assert _pdf_internal_destinations(reader)[0] == [page_index]


def test_pdf_navigation_corpus_inspector_counts_local_destinations(tmp_path):
    from tools.pdf_navigation_corpus import inspect_pdf
    output = tmp_path / "navigation-report.pdf"
    pdf = canvas.Canvas(str(output), pagesize=A4)
    pdf.bookmarkPage("first", fit="XYZ", left=72, top=760, zoom=0)
    pdf.drawString(72, 760, "Local and external links")
    pdf.linkRect("", "second", (72, 700, 200, 720))
    pdf.linkURL("https://example.org/", (72, 650, 200, 670))
    pdf.showPage()
    pdf.bookmarkPage("second", fit="XYZ", left=72, top=760, zoom=0)
    pdf.drawString(72, 760, "Destination")
    pdf.linkRect("", "first", (72, 700, 200, 720))
    pdf.save()
    assert inspect_pdf(output) == {"pages": 2, "pdf_internal_annotations": 2, "invalid_page_destinations": 0,
                                   "invalid_annotation_rectangles": 0, "invalid_destination_coordinates": 0}


def test_pdf_native_list_markers_order_and_navigation(tmp_path):
    source = tmp_path / "list.html"
    output = tmp_path / "list.pdf"
    source.write_text(
        '<html><body><p><a href="#item">Jump to item</a></p>'
        '<ol start="4"><li>Alpha<ul><li>Nested bullet</li></ul></li>'
        '<li id="item" value="8"><p>Beta</p><p>Continuation</p></li><li>Gamma</li></ol>'
        '<ol reversed=""><li>Reverse first</li><li>Reverse last</li></ol>'
        '<ol type="A" start="26"><li>Letter Z</li><li>Letter AA</li></ol>'
        '<ol type="i" start="9"><li>Roman nine</li><li>Roman ten</li></ol>'
        '<ul><li style="list-style-type: none">Custom marker</li></ul></body></html>',
        encoding="utf-8")
    convert_native(source, output, clean=False)
    reader = PdfReader(output)
    result = " ".join(" ".join((page.extract_text() or "").split()) for page in reader.pages)
    for phrase in ("4. Alpha", "• Nested bullet", "8. Beta", "Continuation", "9. Gamma",
                   "2. Reverse first", "1. Reverse last", "Z. Letter Z", "AA. Letter AA",
                   "ix. Roman nine", "x. Roman ten", "Custom marker"):
        assert phrase in result, result
    assert "• Custom marker" not in result
    assert result.index("Alpha") < result.index("Nested bullet") < result.index("Beta")
    assert result.index("Beta") < result.index("Continuation") < result.index("Gamma")
    assert sum('/Dest' in annotation.get_object() for page in reader.pages
               for annotation in page.get('/Annots', [])) == 1


def test_pdf_markdown_tasks_and_multipage_list_item(tmp_path):
    source = tmp_path / "tasks.md"
    output = tmp_path / "tasks.pdf"
    source.write_text("- [x] Completed task\n- [ ] Pending task\n\n1. " +
                      "long item text " * 1600 + "\n2. Last item\n", encoding="utf-8")
    convert_native(source, output, clean=False)
    reader = PdfReader(output)
    result = " ".join(" ".join((page.extract_text() or "").split()) for page in reader.pages)
    assert len(reader.pages) > 2
    assert "[x] Completed task" in result
    assert "[ ] Pending task" in result
    assert result.count("long item text") == 1600
    assert "2. Last item" in result


def test_pdf_inline_typography_uses_real_fonts_and_preserves_links(tmp_path):
    source = tmp_path / "typography.html"
    output = tmp_path / "typography.pdf"
    source.write_text(
        '<html><body><p>Normal <strong>Bold <em>Both</em> Tail</strong> '
        '<em>Italic</em> <u>Underlined</u> <del>Deleted</del> '
        'Base<sup>High</sup><sub>Low</sub> End '
        '<a href="https://example.org/"><strong>Styled link</strong></a> '
        '&lt;img src="bad"&gt;.</p>'
        '<table><tr><th>Label</th><th><em>Italic header</em></th></tr>'
        '<tr><td><strong>Cell bold</strong></td><td><s>Cell strike</s></td></tr></table>'
        '</body></html>', encoding="utf-8")
    convert_native(source, output, clean=False)
    page = PdfReader(output).pages[0]
    fonts = {}
    font, size, rise = None, 0, 0
    for operands, operation in page.get_contents().operations:
        if operation == b"Tf":
            font, size = operands
        elif operation == b"Ts":
            rise = operands[0]
        elif operation == b"Tj":
            for word in str(operands[0]).split():
                fonts.setdefault(word, (font, size, rise))
    extracted = page.extract_text()
    for word in ("Normal", "Bold", "Both", "Tail", "Italic", "Underlined", "Deleted",
                 "High", "Low", "End", "Styled", "Cell", "strike"):
        assert word in extracted
    assert '<img src="bad">' in ' '.join(extracted.split())
    assert fonts['Normal'][0] != fonts['Bold'][0]
    assert fonts['Bold'][0] == fonts['Tail'][0] == fonts['Styled'][0]
    assert len({fonts[word][0] for word in ("Normal", "Bold", "Both", "Italic")}) == 4
    assert fonts['High'][1] < fonts['Normal'][1]
    assert fonts['Low'][1] < fonts['Normal'][1]
    assert fonts['High'][2] > 0 > fonts['Low'][2]
    assert fonts['End'][1:] == fonts['Normal'][1:]
    annotations = [a.get_object() for a in page.get('/Annots', [])]
    assert any(a.get('/A', {}).get('/URI') == 'https://example.org/' for a in annotations)


def test_pdf_fictionbook_inline_styles_remain_balanced_at_image_break():
    from einkxt_book_converter.book_model import ContentNode
    from einkxt_book_converter.exporters.pdf import _paragraphs
    from reportlab.platypus import Paragraph
    from reportlab.lib.styles import getSampleStyleSheet

    root = ContentNode('p', children=[ContentNode('emphasis', 'Before', children=[
        ContentNode('image', tail='After'),
        ContentNode('strikethrough', 'Crossed', tail='Inside'),
    ], tail='Plain')])
    blocks = list(_paragraphs(root, markup=True))
    assert blocks[0] == ('p', '<i>Before</i>')
    assert blocks[1][0] == 'image'
    assert blocks[2] == ('p', '<i>After</i><i><strike>Crossed</strike></i><i>Inside</i>Plain')
    for kind, content in blocks:
        if kind == 'p':
            Paragraph(content, getSampleStyleSheet()['BodyText'])


def test_pdf_and_html_filename_fallback_not_printed(tmp_path):
    from einkxt_book_converter.exporters.pdf import export_pdf
    from einkxt_book_converter.importers.text import import_html
    source_pdf = tmp_path / "private-source.pdf"
    document = canvas.Canvas(str(source_pdf))
    document.setTitle("")
    document.drawString(72, 760, "Actual page content.")
    document.save()
    source_html = tmp_path / "private-source.html"
    source_html.write_text("<html><body><p>Actual page content.</p></body></html>", encoding="utf-8")
    for book in (import_pdf(source_pdf), import_html(source_html)):
        assert book.metadata.title == "private-source"
        assert book.properties["title_inferred_from_filename"]
        target = tmp_path / "result.pdf"
        export_pdf(book, target)
        reader = PdfReader(target)
        assert reader.metadata.title == "private-source"
        assert "private-source" not in reader.pages[0].extract_text()
        assert "Actual page content." in reader.pages[0].extract_text()


def test_pdf_does_not_duplicate_first_title_but_keeps_later_occurrences(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf
    book = BookDocument(metadata=BookMetadata(title="Actual title", authors=["Author name"]),
                        bodies=[ContentNode("body", children=[
                            ContentNode("h1", children=[ContentNode("strong", "Actual title")]),
                            ContentNode("p", "Body text"),
                            ContentNode("h2", "Actual title"),
                        ])])
    target = tmp_path / "result.pdf"
    export_pdf(book, target)
    reader = PdfReader(target)
    text = reader.pages[0].extract_text()
    assert reader.metadata.title == "Actual title"
    assert text.count("Actual title") == 2
    assert text.index("Actual title") < text.index("Author name") < text.index("Body text")
    assert len(book.bodies[0].children) == 3


def test_pdf_preserves_code_indentation_quote_paragraphs_and_long_lines(tmp_path):
    source = tmp_path / "blocks.html"
    output = tmp_path / "blocks.pdf"
    source.write_text('<p>Before blocks.</p><blockquote><p>First quote paragraph.</p>'
                      '<p>Second quote paragraph.</p></blockquote>'
                      '<pre>root\n    child\n\tmore\n\nend\n' + "W" * 300 +
                      '</pre><p>After blocks.</p>', encoding="utf-8")
    convert_native(source, output, clean=False, options=ConversionOptions(pdf_page_size="A6"))
    reader = PdfReader(output)
    result = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "First quote paragraph.\nSecond quote paragraph." in result
    assert "root\n    child\n    more" in result.replace("\xa0", " ")
    assert result.count("W") == 300
    assert "After blocks." in result
    # The 300-character token must be split into short rendered lines
    # even with the compact A6 margins.
    assert max(line.count("W") for line in result.splitlines()) <= 50


def test_pdf_preserves_fictionbook_stanzas_and_verse_lines(tmp_path):
    source = tmp_path / "verse.fb2"
    output = tmp_path / "verse.pdf"
    source.write_text('<FictionBook><body><section><title><p>Poetry</p></title>'
                      '<poem><stanza><v>First line</v><v>  Indented line</v></stanza>'
                      '<stanza><v>Third line</v></stanza></poem>'
                      '<empty-line/><p>End text.</p></section></body></FictionBook>', encoding="utf-8")
    convert_native(source, output, clean=False)
    reader = PdfReader(output)
    result = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "First line" in result and "Indented line" in result and "Third line" in result
    assert result.index("First line") < result.index("Indented line") < result.index("Third line") < result.index("End text.")
    # Every verse is a separate text line rather than a single flattened run.
    assert "First line" in [line.strip() for line in result.splitlines()]
    assert "Third line" in [line.strip() for line in result.splitlines()]


def test_pdf_navigation_corpus_inspector_rejects_out_of_page_geometry(tmp_path):
    from tools.pdf_navigation_corpus import inspect_pdf
    output = tmp_path / "bad-geometry.pdf"
    pdf = canvas.Canvas(str(output), pagesize=A4)
    pdf.bookmarkPage("outside", fit="XYZ", left=-100, top=2000, zoom=0)
    pdf.drawString(72, 760, "Outside coordinates")
    pdf.linkRect("", "outside", (-50, 700, 200, 720))
    pdf.save()
    report = inspect_pdf(output)
    assert report["invalid_page_destinations"] == 0
    assert report["invalid_annotation_rectangles"] == 1
    assert report["invalid_destination_coordinates"] == 1


def test_pdf_small_page_margins_use_more_readable_width(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf
    # Compare actual first-line positions of the same content.
    book = BookDocument(bodies=[ContentNode("body", children=[ContentNode("p", "Left margin")])])
    offsets = {}
    for size in ("A4", "A5", "A6"):
        output = tmp_path / (size + ".pdf")
        export_pdf(book, output, page_size=size)
        transforms = []
        page = PdfReader(output).pages[0]
        def visitor(text, cm, tm, _font, _size):
            if "Left margin" in text:
                transforms.append(cm[4] + tm[4])
        page.extract_text(visitor_text=visitor)
        assert transforms
        offsets[size] = transforms[0]
    assert offsets["A6"] < offsets["A5"] < offsets["A4"]


def test_pdf_collapses_source_indentation_without_losing_explicit_breaks(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.pdf import export_pdf
    body = ContentNode("body", children=[
        ContentNode("p", "One\n   sentence ", children=[
            ContentNode("em", "\nwith emphasis", tail="\n and tail."),
            ContentNode("br", tail="Explicit new line."),
        ]),
    ])
    target = tmp_path / "whitespace.pdf"
    export_pdf(BookDocument(bodies=[body]), target)
    result = PdfReader(target).pages[0].extract_text()
    assert "One sentence with emphasis and tail.\nExplicit new line." in result


def test_pdf_inline_code_uses_monospace_without_interpreting_markup(tmp_path):
    source = tmp_path / "code.html"
    source.write_text('<p>Before <code>x &lt; y</code> after <strong>bold</strong>.</p>', encoding="utf-8")
    target = tmp_path / "code.pdf"
    convert_native(source, target, clean=False)
    page = PdfReader(target).pages[0]
    fonts = []
    def visit(text, _cm, _tm, font, _size):
        if "x < y" in text and font:
            fonts.append(str(font.get("/BaseFont", "")))
    text = page.extract_text(visitor_text=visit)
    assert "x < y" in text
    # Font availability depends on the platform.
    from einkxt_book_converter.exporters.pdf import _monospace_font
    if _monospace_font():
        assert any("Mono" in font or "Consolas" in font or "Courier" in font for font in fonts)


def test_pdf_outline_tracks_headings_across_pages_and_skipped_levels(tmp_path):
    source = tmp_path / "chapters.html"
    source.write_text('<h1>First <em>chapter</em></h1><p>' + 'filler ' * 400 +
                      '</p><h4>Deep section</h4><p>Text.</p><h2>Second section</h2>'
                      '<h1>Final chapter</h1>', encoding="utf-8")
    target = tmp_path / "outline.pdf"
    convert_native(source, target, clean=False, options=ConversionOptions(pdf_page_size="A6"))
    reader = PdfReader(target)
    def flatten(items):
        for item in items:
            if isinstance(item, list):
                yield from flatten(item)
            else:
                yield item
    entries = list(flatten(reader.outline))
    assert [entry.title for entry in entries] == [
        "First chapter", "Deep section", "Second section", "Final chapter"]
    assert reader.get_destination_page_number(entries[1]) > 0
    assert reader.get_destination_page_number(entries[0]) == 0


def test_pdf_outline_opens_at_heading_position(tmp_path):
    source = tmp_path / "position.html"
    source.write_text('<p>Opening paragraph.</p><h1>Heading position</h1><p>Following text.</p>',
                      encoding="utf-8")
    target = tmp_path / "position.pdf"
    convert_native(source, target, clean=False)
    reader = PdfReader(target)
    entry = reader.outline[0]
    assert entry.title == "Heading position"
    assert entry["/Type"] == "/XYZ"
    assert 0 < float(entry["/Top"]) < float(reader.pages[0].mediabox.top)
    assert float(entry["/Left"]) > 0


def test_pdf_fictionbook_multiline_title_keeps_word_boundaries(tmp_path):
    source = tmp_path / "title.fb2"
    source.write_text('<FictionBook><body><section><title><p>Part One</p>'
                      '<p>The Beginning</p></title><p>Body text.</p></section></body></FictionBook>',
                      encoding="utf-8")
    target = tmp_path / "title.pdf"
    convert_native(source, target, clean=False)
    reader = PdfReader(target)
    assert "Part One The Beginning" in reader.outline[0].title
    assert "Part One The Beginning" in " ".join(reader.pages[0].extract_text().split())
