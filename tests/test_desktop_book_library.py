from pathlib import Path

from einkxt_book_converter.library import BookLibrary, split_reader_text, search_reader_sections


def test_library_persists_independent_copy_and_position(tmp_path):
    source = tmp_path / "sample.txt"
    source.write_text("A small book.\n\nNext part.", encoding="utf-8")
    library = BookLibrary(tmp_path / "library")
    book = library.add(source)
    assert library.add(source).id == book.id
    source.unlink()
    assert "Next part." in library.read_text(book)
    library.save_position(book, 2)
    assert BookLibrary(library.root).list()[0].position == 2
    library.remove(book)
    assert library.list() == []


def test_corrupt_record_isolated_and_unicode_chunks(tmp_path):
    source = tmp_path / "book.txt"
    source.write_text("Original", encoding="utf-8")
    library = BookLibrary(tmp_path / "library")
    a = library.add(source)
    source.write_text("Different", encoding="utf-8")
    b = library.add(source)
    assert a.id != b.id
    (library.path(a).parent / "record.json").write_text("{}", encoding="utf-8")
    assert library.list() == [b]
    text = "😀" * 5000
    chunks = split_reader_text(text)
    assert len(chunks) == 2
    assert "".join(chunks) == text


def test_library_cover_is_bounded_and_original_unchanged(tmp_path):
    import base64
    from io import BytesIO
    from PIL import Image

    buffer = BytesIO()
    Image.new("RGB", (640, 960), "navy").save(buffer, "PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode()
    source = tmp_path / "cover.fb2"
    source.write_text(f'<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
                      f'<description><title-info><book-title>Book</book-title><coverpage><image l:href="#cover"/></coverpage></title-info></description>'
                      f'<body><section><p>Text</p></section></body><binary id="cover" content-type="image/png">{encoded}</binary></FictionBook>', encoding="utf-8")
    original = source.read_bytes()
    library = BookLibrary(tmp_path / "library")
    book = library.add(source)
    cover = library.cover_path(book)
    assert cover is not None
    with Image.open(cover) as image:
        assert max(image.size) <= 320
    assert library.path(book).read_bytes() == original
    assert source.read_bytes() == original

def test_reader_search_literal_unicode_and_excerpt():
    parts = ["No result", "😀" * 50 + " ПРИВЕТ [мир]? " + "x" * 120, "привет [мир]?"]
    hits = search_reader_sections(parts, "  привет [мир]? ")
    assert [index for index, _ in hits] == [1, 2]
    assert hits[0][1].startswith("…")
    assert "ПРИВЕТ [мир]?" in hits[0][1]
    assert hits[0][1].endswith("…")
    assert search_reader_sections(parts, " ") == []
    assert search_reader_sections(parts, "not found") == []


def test_reader_bookmarks_persist_independently_of_position(tmp_path):
    source = tmp_path / "book.txt"
    source.write_text("Test book", encoding="utf-8")
    library = BookLibrary(tmp_path / "library")
    book = library.add(source)
    assert library.read_bookmarks(book) == []
    library.save_bookmarks(book, [4, 1, 4])
    library.save_position(book, 2)
    reopened = BookLibrary(library.root)
    saved = reopened.list()[0]
    assert saved.position == 2
    assert reopened.read_bookmarks(saved) == [1, 4]
    reopened.save_bookmarks(saved, [4])
    assert reopened.read_bookmarks(saved) == [4]
    assert reopened.list()[0].position == 2
    (library.path(saved).parent / "bookmarks.json").write_text("invalid", encoding="utf-8")
    assert reopened.read_bookmarks(saved) == []
    assert reopened.read_text(saved).strip() == "Test book"


def test_pdf_page_reader_renders_one_page_without_ocr(tmp_path):
    import pytest
    pytest.importorskip("pypdfium2")
    from io import BytesIO
    from PIL import Image, ImageChops
    from reportlab.pdfgen import canvas
    from einkxt_book_converter.pdf_reader import PdfPageReader, MAX_PAGE_SIDE

    source = tmp_path / "pages.pdf"
    pdf = canvas.Canvas(str(source), pagesize=(300, 500))
    pdf.setFillColorRGB(0, 0, 0)
    pdf.rect(30, 30, 120, 120, fill=1)
    pdf.showPage()
    pdf.setPageSize((500, 300))
    pdf.drawString(40, 100, "Second page")
    pdf.showPage()
    pdf.save()
    library = BookLibrary(tmp_path / "library")
    book = library.add(source)
    library.save_position(book, 7)
    assert library.read_pdf_position(book) == 0
    with PdfPageReader(library.path(book)) as reader:
        assert reader.page_count == 2
        with Image.open(BytesIO(reader.render(0))) as first, Image.open(BytesIO(reader.render(1))) as second:
            assert first.height > first.width
            assert second.width > second.height
            assert max(first.size) == max(second.size) == MAX_PAGE_SIDE
            assert ImageChops.difference(first.convert("RGB"), Image.new("RGB", first.size, "white")).getbbox()
        with pytest.raises(ValueError):
            reader.render(2)
    library.save_pdf_position(book, 1)
    assert library.read_pdf_position(book) == 1
    assert library.list()[0].position == 7
    assert library.path(book).read_bytes() == source.read_bytes()


def test_favorites_and_pdf_progress_survive_record_updates(tmp_path):
    source = tmp_path / "book.pdf"
    source.write_bytes(b"sample")
    library = BookLibrary(tmp_path / "library")
    book = library.add(source)
    assert not library.list()[0].favorite
    library.set_favorite(book, True)
    library.save_pdf_position(book, 3)
    library.save_position(book, 8)
    saved = BookLibrary(library.root).list()[0]
    assert saved.favorite
    assert saved.reading_position == 3
    assert saved.position == 8
    assert library.add(source).favorite
    library.set_favorite(saved, False)
    assert not library.list()[0].favorite
    assert library.list()[0].reading_position == 3
