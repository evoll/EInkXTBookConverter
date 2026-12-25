from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from einkxt_book_converter.importers.pdf import import_pdf


def test_recover_standalone_bold_headings_without_losing_text(tmp_path):
    source = tmp_path / "headings.pdf"
    pdf = canvas.Canvas(str(source), pagesize=A4)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(60, 780, "A clear title")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(60, 750, "First paragraph contains enough ordinary body text.")
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(60, 720, "A section heading")
    pdf.setFont("Helvetica", 10)
    pdf.drawString(60, 690, "The section body remains in its original order.")
    pdf.save()
    book = import_pdf(source)
    nodes = book.bodies[0].children
    assert [(n.tag, n.text) for n in nodes] == [
        ("h1", "A clear title"),
        ("p", "First paragraph contains enough ordinary body text."),
        ("h2", "A section heading"),
        ("p", "The section body remains in its original order."),
    ]


def test_regular_text_is_not_promoted_to_heading(tmp_path):
    source = tmp_path / "plain.pdf"
    pdf = canvas.Canvas(str(source), pagesize=A4)
    pdf.setFont("Helvetica", 12)
    pdf.drawString(60, 750, "A regular line of text with no heading styling.")
    pdf.save()
    book = import_pdf(source)
    assert all(n.tag == "p" for n in book.bodies[0].children)
