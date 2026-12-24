from io import BytesIO

from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject
from reportlab.pdfgen.canvas import Canvas

from einkxt_book_converter.importers.pdf import _visible_page_text


def test_cropbox_excludes_hidden_text():
    data = BytesIO()
    canvas = Canvas(data, pagesize=(300, 300))
    canvas.drawString(20, 250, 'Visible text')
    canvas.drawString(20, 20, 'Hidden text')
    canvas.save()
    page = PdfReader(data).pages[0]
    page.cropbox = RectangleObject((0, 100, 300, 300))
    text = _visible_page_text(page)
    assert 'Visible text' in text
    assert 'Hidden text' not in text


def test_uncropped_text_uses_standard_extraction():
    data = BytesIO()
    canvas = Canvas(data)
    canvas.drawString(20, 250, 'Visible text')
    canvas.save()
    page = PdfReader(data).pages[0]
    assert _visible_page_text(page) == page.extract_text()


def test_clear_two_column_page_is_read_column_first():
    from einkxt_book_converter.importers.pdf import _ordered_page_text
    data = BytesIO()
    canvas = Canvas(data, pagesize=(600, 800))
    for index in range(5):
        canvas.drawString(30, 700 - index * 24, f'Left {index}')
        canvas.drawString(330, 700 - index * 24, f'Right {index}')
    canvas.save()
    text = _ordered_page_text(PdfReader(data).pages[0])
    assert text.index('Left 4') < text.index('Right 0')
