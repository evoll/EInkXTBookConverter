import zipfile

import pytest

from einkxt_book_converter.importers import fb2, fb2_archive


BOOK = b'<?xml version="1.0"?><FictionBook><body><section><p>Example</p></section></body></FictionBook>'


def test_zip_import_does_not_require_a_reopenable_temporary_file(tmp_path, monkeypatch):
    source = tmp_path / "book.fb2.zip"
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("nested/book.fb2", BOOK)
    observed = []

    def parse(payload):
        observed.append(payload)
        return fb2.import_fb2_bytes(payload)

    monkeypatch.setattr(fb2_archive, "import_fb2_bytes", parse)
    book = fb2_archive.import_fb2_zip(source)
    assert observed == [BOOK]
    assert book.source_format == "fb2.zip"
    assert any(node.text == "Example" for node in book.walk())
    assert list(tmp_path.iterdir()) == [source]


def test_fb2_bytes_obey_size_and_xml_validation(monkeypatch):
    monkeypatch.setattr(fb2, "MAX_FB2_FILE_SIZE", 4)
    with pytest.raises(fb2.FB2ImportError, match="safety limit"):
        fb2.import_fb2_bytes(BOOK)
    monkeypatch.setattr(fb2, "MAX_FB2_FILE_SIZE", 1024)
    with pytest.raises(fb2.FB2ImportError, match="Invalid"):
        fb2.import_fb2_bytes(b"<broken")
    with pytest.raises(fb2.FB2ImportError, match="root"):
        fb2.import_fb2_bytes(b"<other/>")


def test_fb2_path_read_stays_bounded_if_file_grows_after_stat(tmp_path, monkeypatch):
    from pathlib import Path
    from types import SimpleNamespace

    source = tmp_path / "growing.fb2"
    source.write_bytes(BOOK)
    original_stat = Path.stat

    def stale_stat(path, *args, **kwargs):
        if path == source:
            return SimpleNamespace(st_size=1)
        return original_stat(path, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", stale_stat)
    monkeypatch.setattr(fb2, "MAX_FB2_FILE_SIZE", 20)
    with pytest.raises(fb2.FB2ImportError, match="safety limit"):
        fb2.import_fb2(source)


def test_duplicate_fb2_binary_ids_are_not_silently_overwritten(tmp_path):
    payload = (b'<FictionBook><body><p>Text</p></body>'
               b'<binary id="image" content-type="image/png">YQ==</binary>'
               b'<binary id="image" content-type="image/png">Yg==</binary></FictionBook>')
    plain = tmp_path / "book.fb2"
    plain.write_bytes(payload)
    zipped = tmp_path / "book.fb2.zip"
    with zipfile.ZipFile(zipped, "w") as archive:
        archive.writestr("book.fb2", payload)
    for read, source in ((fb2.import_fb2, plain), (fb2_archive.import_fb2_zip, zipped)):
        with pytest.raises(fb2.FB2ImportError, match="Duplicate FB2 binary"):
            read(source)


def test_fb2_rejects_excessive_xml_nesting_before_recursive_import():
    payload = b"<FictionBook><body>" + b"<section>" * 300 + b"text" + b"</section>" * 300 + b"</body></FictionBook>"
    with pytest.raises(fb2.FB2ImportError, match="nesting"):
        fb2.import_fb2_bytes(payload)
