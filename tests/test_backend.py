from einkxt_book_converter.conversion.calibre import find_ebook_convert


def test_backend_detection_returns_string_or_none():
    result = find_ebook_convert()
    assert result is None or isinstance(result, str)
