from pathlib import Path
from types import SimpleNamespace

from einkxt_book_converter.conversion import calibre


def test_azw8_input_is_passed_to_calibre_as_temporary_azw3_alias(tmp_path, monkeypatch):
    source = tmp_path / "source.azw8"
    source.write_bytes(b"KF8 fixture")
    destination = tmp_path / "result.epub"
    captured = {}

    monkeypatch.setattr(calibre, "find_ebook_convert", lambda: "/usr/bin/ebook-convert")

    def fake_run(command, **kwargs):
        alias = Path(command[1])
        captured["alias"] = alias
        captured["bytes"] = alias.read_bytes()
        captured["source_argument"] = alias
        Path(command[2]).write_bytes(b"EPUB output")
        return SimpleNamespace(returncode=0, stderr="", stdout="")

    monkeypatch.setattr(calibre.subprocess, "run", fake_run)
    calibre.convert_file(source, destination)

    assert captured["alias"].suffix == ".azw3"
    assert captured["bytes"] == b"KF8 fixture"
    assert captured["source_argument"] != source
    assert not captured["alias"].exists()
    assert source.read_bytes() == b"KF8 fixture"
    assert destination.read_bytes() == b"EPUB output"
