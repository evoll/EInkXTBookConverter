from pathlib import Path

from einkxt_book_converter.library import BookLibrary, split_reader_text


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
