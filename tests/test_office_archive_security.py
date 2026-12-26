from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from einkxt_book_converter.importers import office


@pytest.mark.parametrize("importer,main_member", [
    (office.import_docx, "word/document.xml"),
    (office.import_odt, "content.xml"),
])
def test_office_import_rejects_zip_path_traversal(tmp_path: Path, importer, main_member: str):
    source = tmp_path / "malicious.zip"
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(main_member, b"<document/>")
        archive.writestr("../outside.txt", b"not part of the package")
    with pytest.raises(ValueError, match="Unsafe Office package member path"):
        importer(source)


@pytest.mark.parametrize("importer,main_member", [
    (office.import_docx, "word/document.xml"),
    (office.import_odt, "content.xml"),
])
def test_office_import_rejects_extreme_zip_expansion(tmp_path: Path, importer, main_member: str):
    source = tmp_path / "expanded.zip"
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.writestr(main_member, b"<document/>")
        archive.writestr("payload.bin", b"A" * 2_000_000)
    with pytest.raises(ValueError, match="expansion-ratio limit"):
        importer(source)


def test_rtf_import_enforces_input_size_limit(tmp_path: Path, monkeypatch):
    source = tmp_path / "large.rtf"
    source.write_bytes(b"{\\\\rtf1 text}")
    monkeypatch.setattr(office, "MAX_RTF_FILE_SIZE", 4)
    with pytest.raises(ValueError, match="128 MiB input safety limit"):
        office.import_rtf(source)


@pytest.mark.parametrize("target", ["../../outside.png", "%2e%2e/%2e%2e/outside.png", "//remote.invalid/image.png", "https://remote.invalid/image.png"])
def test_office_resource_resolution_rejects_package_escape(target: str):
    with pytest.raises(ValueError, match="Unsafe Office package resource target|escapes its root"):
        office._safe_package_resource("word", target)


def test_office_import_rejects_duplicate_normalized_members(tmp_path: Path):
    source = tmp_path / "duplicate.zip"
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_STORED) as archive:
        archive.writestr("word/document.xml", b"<document/>")
        archive.writestr("word/document.xml", b"<document/>")
    with pytest.raises(ValueError, match="Duplicate Office package member"):
        office.import_docx(source)


def test_office_relationship_can_reference_package_root_from_word_part():
    assert office._safe_package_resource("word", "../media/image.png") == "media/image.png"


def test_rtf_import_reads_plain_text_without_calibre(tmp_path: Path):
    source = tmp_path / "simple.rtf"
    source.write_text(r"{\rtf1\ansi\deff0 Hello\par world}", encoding="latin-1")

    book = office.import_rtf(source)
    extracted = " ".join(node.text or "" for node in book.walk())
    assert "Hello" in extracted
    assert "world" in extracted


@pytest.mark.parametrize("importer,member", [
    (office.import_docx, "word/document.xml"),
    (office.import_odt, "content.xml"),
])
def test_office_import_rejects_excessive_xml_nesting(tmp_path, importer, member):
    source = tmp_path / "deep.zip"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr(member, "<root>" + "<item>" * 300 + "text" + "</item>" * 300 + "</root>")
    with pytest.raises(ValueError, match="nesting exceeds"):
        importer(source)
