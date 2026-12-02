import zipfile

import pytest
from tools.audit_release_zip import audit_archive


def valid_members(version="0.4.42"):
    root = "EInkXTBookConverter/"
    return {
        root + "pyproject.toml": f'[project]\nname="einkxt-book-converter"\nversion="{version}"\n',
        root + "README.md": "readme\n",
        root + "LICENSE": "license\n",
        root + "src/einkxt_book_converter/__init__.py": "",
        root + "tests/test_sample.py": "pass\n",
        root + "docs/readme.md": "docs\n",
        root + "tools/readme.md": "tools\n",
    }


def write_zip(path, members):
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in members.items():
            archive.writestr(name, content)


def test_valid_archive_and_version(tmp_path):
    path = tmp_path / "release.zip"
    write_zip(path, valid_members())
    result = audit_archive(str(path), "0.4.42")
    assert result["valid"]
    assert result["project_version"] == "0.4.42"
    assert result["errors"] == []


def test_version_mismatch_is_rejected(tmp_path):
    path = tmp_path / "release.zip"
    write_zip(path, valid_members("0.4.41"))
    result = audit_archive(str(path), "0.4.42")
    assert not result["valid"]
    assert any("version mismatch" in e for e in result["errors"])


@pytest.mark.parametrize("unsafe,expected", [
    ("EInkXTBookConverter/../outside.txt", "unsafe ZIP path"),
    ("EInkXTBookConverter/tests/__pycache__/x.pyc", "development cache included"),
    ("EInkXTBookConverter/README.md", "case-insensitive path collision"),
    ("EInkXTBookConverter//docs/duplicate-separator.txt", "non-canonical ZIP path"),
    ("EInkXTBookConverter/docs/CON.txt", "Windows reserved device name"),
    ("EInkXTBookConverter/docs/trailing-dot.", "Windows-ambiguous ZIP path component"),
    ("EInkXTBookConverter/docs/trailing-space ", "Windows-ambiguous ZIP path component"),
    ("EInkXTBookConverter/docs/file.txt:stream", "colon or alternate data stream"),
    ("EInkXTBookConverter/docs/cafe\u0301.txt", "non-NFC Unicode path"),
])
def test_unsafe_members_rejected(tmp_path, unsafe, expected):
    path = tmp_path / "release.zip"
    members = valid_members()
    if unsafe.endswith("README.md"):
        members["EInkXTBookConverter/readme.md"] = "collision"
    else:
        members[unsafe] = "bad"
    write_zip(path, members)
    result = audit_archive(str(path), "0.4.42")
    assert not result["valid"]
    assert any(expected in e for e in result["errors"])


def test_symlink_rejected(tmp_path):
    path = tmp_path / "release.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in valid_members().items():
            archive.writestr(name, content)
        link = zipfile.ZipInfo("EInkXTBookConverter/docs/link")
        link.create_system = 3
        link.external_attr = 0o120777 << 16
        archive.writestr(link, "../../outside")
    result = audit_archive(str(path), "0.4.42")
    assert not result["valid"]
    assert any("symbolic link" in e for e in result["errors"])


def test_required_file_missing(tmp_path):
    path = tmp_path / "release.zip"
    members = valid_members()
    del members["EInkXTBookConverter/LICENSE"]
    write_zip(path, members)
    result = audit_archive(str(path), "0.4.42")
    assert any("required release file missing: LICENSE" in e for e in result["errors"])


def test_directory_mode_requires_directory_name_suffix(tmp_path):
    path = tmp_path / "release.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in valid_members().items():
            archive.writestr(name, content)
        directory = zipfile.ZipInfo("EInkXTBookConverter/docs/misnamed-directory")
        directory.create_system = 3
        directory.external_attr = 0o040755 << 16
        archive.writestr(directory, "")
    result = audit_archive(str(path), "0.4.42")
    assert not result["valid"]
    assert any("directory entry missing trailing slash" in error for error in result["errors"])


def test_unicode_normalization_collision_rejected(tmp_path):
    path = tmp_path / "release.zip"
    members = valid_members()
    members["EInkXTBookConverter/docs/café.txt"] = "NFC"
    members["EInkXTBookConverter/docs/cafe\u0301.txt"] = "NFD"
    write_zip(path, members)
    result = audit_archive(str(path), "0.4.42")
    assert not result["valid"]
    assert any("Unicode-normalized path collision" in error for error in result["errors"])


def test_directory_name_requires_directory_mode(tmp_path):
    path = tmp_path / "release.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in valid_members().items():
            archive.writestr(name, content)
        file_mode_directory_name = zipfile.ZipInfo("EInkXTBookConverter/docs/mode-mismatch/")
        file_mode_directory_name.create_system = 3
        file_mode_directory_name.external_attr = 0o100644 << 16
        archive.writestr(file_mode_directory_name, "")
    result = audit_archive(str(path), "0.4.42")
    assert not result["valid"]
    assert any("directory name has non-directory mode" in error for error in result["errors"])


def test_directory_entry_payload_is_rejected_and_checked(tmp_path):
    path = tmp_path / "release.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name, content in valid_members().items():
            archive.writestr(name, content)
        directory_with_data = zipfile.ZipInfo("EInkXTBookConverter/docs/payload/")
        directory_with_data.create_system = 3
        directory_with_data.external_attr = 0o040755 << 16
        archive.writestr(directory_with_data, "unexpected")
    result = audit_archive(str(path), "0.4.42")
    assert not result["valid"]
    assert any("directory ZIP entry contains data" in error for error in result["errors"])
