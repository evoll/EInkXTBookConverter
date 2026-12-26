import os
import zipfile

import pytest

from einkxt_book_converter.archive_io import _SnapshotReader, open_bounded_zip
from einkxt_book_converter.importers import epub, fb2_archive


def test_archive_snapshot_does_not_read_appended_bytes(tmp_path):
    source = tmp_path / "source.zip"
    source.write_bytes(b"abc")
    with source.open("rb") as stream:
        reader = _SnapshotReader(stream, 3)
        with source.open("ab") as writer:
            writer.write(b"extra")
        assert reader.seek(0, os.SEEK_END) == 3
        assert reader.seek(0) == 0
        assert reader.read() == b"abc"
        with pytest.raises(OSError):
            reader.seek(4)


def test_bounded_zip_reads_normal_archives(tmp_path):
    source = tmp_path / "source.zip"
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("a.txt", "hello")
    with open_bounded_zip(source, source.stat().st_size) as archive:
        assert archive.read("a.txt") == b"hello"


@pytest.mark.parametrize("module,importer,error", [
    (epub, epub.import_epub, epub.EPUBImportError),
    (fb2_archive, fb2_archive.import_fb2_zip, fb2_archive.FB2ArchiveError),
])
def test_archive_import_rejects_oversized_source_before_zip_parsing(tmp_path, monkeypatch, module, importer, error):
    source = tmp_path / "oversized.zip"
    source.write_bytes(b"not even a zip")
    monkeypatch.setattr(module, "MAX_ARCHIVE_SIZE", 4)
    with pytest.raises(error, match="safety limit"):
        importer(source)


def test_office_and_fb3_reject_oversized_sources(tmp_path, monkeypatch):
    from einkxt_book_converter.importers import fb3, office
    source = tmp_path / "oversized.zip"
    source.write_bytes(b"not even a zip")
    monkeypatch.setattr(office, "MAX_OFFICE_ARCHIVE_SIZE", 4)
    monkeypatch.setattr(fb3, "MAX_TOTAL", 4)
    for importer in (office.import_docx, office.import_odt, fb3.import_fb3):
        with pytest.raises(ValueError, match="512 MiB"):
            importer(source)
