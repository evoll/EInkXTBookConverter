"""Complex input generated independently of the converter's DOCX/PDF writers."""
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pypdf import PdfReader, PdfWriter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from einkxt_book_converter.conversion.dispatcher import convert_file
from einkxt_book_converter.importers.epub import import_epub
from einkxt_book_converter.importers.office import import_docx
from einkxt_book_converter.importers.pdf import import_pdf


def test_word_generated_document_preserves_nested_tables_and_links(tmp_path):
    source, output = tmp_path / "word.docx", tmp_path / "word.epub"
    doc = Document()
    doc.core_properties.title = "Independent Word fixture"
    doc.add_heading("Chapter one", level=1)
    doc.add_paragraph("Introduction before the table.")
    table = doc.add_table(rows=2, cols=3)
    table.cell(0, 0).merge(table.cell(1, 0)).text = "Vertical label"
    table.cell(0, 1).merge(table.cell(0, 2)).text = "Horizontal label"
    nested = table.cell(1, 1).add_table(rows=1, cols=1)
    nested.cell(0, 0).text = "Nested value"
    paragraph = doc.add_paragraph("Read ")
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), paragraph.part.relate_to("https://example.org/reference",
             "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
             is_external=True))
    run, text = OxmlElement("w:r"), OxmlElement("w:t")
    text.text = "the reference"
    run.append(text)
    link.append(run)
    paragraph._p.append(link)
    doc.add_paragraph("Closing paragraph.")
    doc.save(source)

    book = import_docx(source)
    tables = [node for node in book.walk() if node.tag == "table"]
    assert len(tables) == 2
    assert any(node.attributes.get("rowspan") == "2" for node in book.walk())
    assert any(node.attributes.get("colspan") == "2" for node in book.walk())
    convert_file(source, output, clean=False)
    restored = import_epub(output)
    text = " ".join((node.text or "") + (node.tail or "") for node in restored.walk())
    for phrase in ("Chapter one", "Vertical label", "Horizontal label", "Nested value", "Closing paragraph."):
        assert phrase in text
    assert any(node.attributes.get("href") == "https://example.org/reference" for node in restored.walk())


def test_independent_pdf_columns_crop_and_page_order(tmp_path):
    raw, cropped, output = tmp_path / "raw.pdf", tmp_path / "cropped.pdf", tmp_path / "book.epub"
    pdf = canvas.Canvas(str(raw), pagesize=A4)
    for page in range(2):
        pdf.drawString(10, 810, "Outside crop")
        for line in range(4):
            y = 730 - line * 35
            pdf.drawString(55, y, f"Left {page} line {line} with text")
            pdf.drawString(325, y, f"Right {page} line {line} with text")
        pdf.showPage()
    pdf.save()
    writer = PdfWriter()
    for page in PdfReader(raw).pages:
        page.cropbox.lower_left = (30, 30)
        page.cropbox.upper_right = (570, 780)
        writer.add_page(page)
    with cropped.open("wb") as stream:
        writer.write(stream)
    book = import_pdf(cropped)
    text = " ".join((node.text or "") for node in book.walk())
    assert "Outside crop" not in text
    assert text.index("Left 0 line 3") < text.index("Right 0 line 0") < text.index("Left 1 line 0")
    convert_file(cropped, output, clean=False)
    restored = " ".join(node.text or "" for node in import_epub(output).walk())
    assert "Right 1 line 3" in restored


def test_release_guides_include_both_vps_instructions():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    directory = root / "packaging/api-server"
    for language, other in (("RU", "EN"), ("EN", "RU")):
        guide = (directory / f"SERVER-README.{language}.md").read_text(encoding="utf-8")
        assert f"SERVER-README.{other}.md" in guide
        for command in ("docker compose up -d --build", "X-API-Key", "Caddyfile.example"):
            assert command in guide


def test_independent_docx_image_survives_epub_to_pdf(tmp_path):
    from PIL import Image
    from docx.shared import Inches
    image = tmp_path / "illustration.png"
    Image.new("RGB", (80, 40), "blue").save(image)
    source, epub, pdf = (tmp_path / name for name in ("illustrated.docx", "illustrated.epub", "illustrated.pdf"))
    doc = Document()
    doc.add_paragraph("Text immediately before the illustration.")
    doc.add_picture(str(image), width=Inches(1))
    doc.add_paragraph("Text immediately after the illustration.")
    doc.save(source)
    convert_file(source, epub, clean=False)
    convert_file(epub, pdf, clean=False)
    reader = PdfReader(pdf)
    assert sum(len(page.images) for page in reader.pages) == 1
    text = " ".join(page.extract_text() for page in reader.pages)
    assert text.index("Text immediately before") < text.index("Text immediately after")
