from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "src/einkxt_book_converter/ui/app.py").read_text(encoding="utf-8")


def test_desktop_queue_keeps_source_paths_and_bounds_concurrent_conversions() -> None:
    assert "self.files: list[Path] = []" in SOURCE
    assert "self.concurrent_books = QSpinBox()" in SOURCE
    assert "self.concurrent_books.setRange(1, 8)" in SOURCE
    assert "self.settings.setValue(\"conversion/concurrent_books\", concurrency)" in SOURCE
    assert "ThreadPoolExecutor(max_workers=concurrency" in SOURCE
    assert "FIRST_COMPLETED" in SOURCE
    assert "executor.submit(convert_file, source, destination" in SOURCE
    assert "source.read_bytes()" not in SOURCE
    assert "source.read_text(" not in SOURCE
