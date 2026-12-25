import hashlib

import pytest

from tools.verify_candidate_checksums import verify


def test_candidate_checksums_detect_changes_and_unlisted_files(tmp_path):
    file = tmp_path / "book.apk"
    file.write_bytes(b"candidate")
    manifest = tmp_path / "SHA256SUMS"
    manifest.write_text(hashlib.sha256(file.read_bytes()).hexdigest() + "  book.apk\n")
    assert verify(tmp_path) == 1
    file.write_bytes(b"changed")
    with pytest.raises(ValueError, match="mismatch"):
        verify(tmp_path)
    file.write_bytes(b"candidate")
    (tmp_path / "extra").write_text("extra")
    with pytest.raises(ValueError, match="Unlisted"):
        verify(tmp_path)


@pytest.mark.parametrize("entry", [
    "a" * 64 + "  ../escape",
    "a" * 64 + "  file\n" + "a" * 64 + "  FILE",
    "",
    "bad checksum",
])
def test_candidate_checksums_reject_invalid_entries(tmp_path, entry):
    (tmp_path / "file").write_bytes(b"")
    # Use a valid first digest so duplicate detection is exercised.
    if entry.startswith("a" * 64 + "  file"):
        entry = hashlib.sha256(b"").hexdigest() + entry[64:]
    (tmp_path / "SHA256SUMS").write_text(entry)
    with pytest.raises(ValueError):
        verify(tmp_path)


def test_candidate_checksums_reject_symlink(tmp_path):
    target = tmp_path / "target"
    target.write_bytes(b"data")
    (tmp_path / "link").symlink_to(target)
    (tmp_path / "SHA256SUMS").write_text(hashlib.sha256(b"data").hexdigest() + "  link\n")
    with pytest.raises(ValueError, match="regular"):
        verify(tmp_path)


@pytest.mark.parametrize("extra", ["BOOK.APK", "sha256sums"])
def test_candidate_checksums_reject_case_variant_unlisted_entries(tmp_path, extra):
    file = tmp_path / "book.apk"
    file.write_bytes(b"candidate")
    manifest = tmp_path / "SHA256SUMS"
    manifest.write_text(hashlib.sha256(file.read_bytes()).hexdigest() + "  book.apk\n")
    target = tmp_path / extra
    if target.exists():
        pytest.skip("Filesystem is case insensitive")
    target.write_bytes(b"unlisted")
    with pytest.raises(ValueError, match="Unlisted"):
        verify(tmp_path)
