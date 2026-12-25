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


def test_column_reordering_falls_back_if_visitor_omits_text():
    from types import SimpleNamespace
    from einkxt_book_converter.importers.pdf import _ordered_page_text

    class Page:
        mediabox = cropbox = SimpleNamespace(left=0, bottom=0, right=1000, top=1000,
                                             width=1000, height=1000)

        def get(self, *_):
            return 0

        def extract_text(self, visitor_text=None):
            original = "L1 R1 L2 R2 L3 R3 omitted"
            if visitor_text is None:
                return original
            for y, left, right in [(800, "L1", "R1"), (600, "L2", "R2"), (400, "L3", "R3")]:
                for x, text in [(50, left), (550, right)]:
                    visitor_text(text, [1, 0, 0, 1, 0, 0], [1, 0, 0, 1, x, y], None, 10)
            return original

    assert _ordered_page_text(Page()) == "L1 R1 L2 R2 L3 R3 omitted"


def test_column_reordering_allows_unseparated_extraction_fragments():
    from types import SimpleNamespace
    from einkxt_book_converter.importers.pdf import _ordered_page_text

    class Page:
        mediabox = cropbox = SimpleNamespace(left=0, bottom=0, right=1000, top=1000,
                                             width=1000, height=1000)

        def get(self, *_):
            return 0

        def extract_text(self, visitor_text=None):
            original = "L1R1L2R2L3R3"
            if visitor_text is not None:
                for y, left, right in [(800, "L1", "R1"), (600, "L2", "R2"), (400, "L3", "R3")]:
                    for x, text in [(50, left), (550, right)]:
                        visitor_text(text, [1, 0, 0, 1, 0, 0], [1, 0, 0, 1, x, y], None, 10)
            return original

    assert _ordered_page_text(Page()) == "L1\nL2\nL3\nR1\nR2\nR3"
