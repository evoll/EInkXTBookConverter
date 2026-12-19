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
