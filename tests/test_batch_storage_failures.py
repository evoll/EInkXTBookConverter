"""Storage failure and large-library regression tests for native conversion."""
import errno
from pathlib import Path

import pytest

from einkxt_book_converter.conversion import dispatcher


@pytest.mark.parametrize("failure", ["write", "publish"])
def test_failed_conversion_keeps_previous_output_and_removes_staging(tmp_path, monkeypatch, failure):
    source = tmp_path / "source.txt"
    destination = tmp_path / "book.fb2"
    source.write_text("Source text", encoding="utf-8")
    destination.write_bytes(b"previous output")

    def convert(_source, staged, **_kwargs):
        staged.write_bytes(b"partial output")
        if failure == "write":
            raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(dispatcher, "can_convert_native", lambda *_: True)
    monkeypatch.setattr(dispatcher, "convert_native", convert)
    original_replace = Path.replace

    def replace(path, target):
        if failure == "publish" and target == destination:
            raise OSError(errno.ENOSPC, "No space left on device")
        return original_replace(path, target)

    monkeypatch.setattr(Path, "replace", replace)
    with pytest.raises(OSError) as exc:
        dispatcher.convert_file(source, destination)
    assert exc.value.errno == errno.ENOSPC
    assert destination.read_bytes() == b"previous output"
    assert source.read_text(encoding="utf-8") == "Source text"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["book.fb2", "source.txt"]


def test_large_library_continues_after_one_failed_write(tmp_path, monkeypatch):
    inputs, outputs = tmp_path / "input", tmp_path / "output"
    inputs.mkdir()
    for i in range(120):
        (inputs / f"{i:03}.txt").write_text(f"Unique chapter {i}", encoding="utf-8")
    original = dispatcher.convert_native

    def convert(source, staged, **kwargs):
        if source.stem == "060":
            staged.write_bytes(b"partial")
            raise OSError(errno.ENOSPC, "No space left on device")
        return original(source, staged, **kwargs)

    monkeypatch.setattr(dispatcher, "convert_native", convert)
    failed = []
    for source in sorted(inputs.iterdir()):
        try:
            dispatcher.convert_file(source, outputs / (source.stem + ".fb2"))
        except OSError as error:
            failed.append((source, error.errno))
    assert [(p.stem, code) for p, code in failed] == [("060", errno.ENOSPC)]
    assert len(list(outputs.iterdir())) == 119
    # Retrying the failed item after space becomes available leaves other outputs intact.
    monkeypatch.setattr(dispatcher, "convert_native", original)
    dispatcher.convert_file(failed[0][0], outputs / "060.fb2")
    assert len(list(outputs.iterdir())) == 120
    assert b"Unique chapter 60" in (outputs / "060.fb2").read_bytes()
