"""Regression guards for Android persisted conversion-setting validation."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT
    / "mobile"
    / "flutter"
    / "lib"
    / "main.dart"
).read_text(encoding="utf-8")


def test_restored_dropdown_preferences_are_validated_against_supported_values() -> None:
    assert "String restoredChoice(String key, String fallback, Set<String> allowed)" in SOURCE
    assert "candidate != null && allowed.contains(candidate) ? candidate : fallback" in SOURCE


def test_restored_output_compression_and_paragraph_detection_are_allowlisted() -> None:
    assert "'output_compression', _outputCompression, const {'standard', 'maximum', 'fast'}" in SOURCE
    assert "'paragraph_detection', _paragraphDetection, const {'auto', 'blank-lines', 'single-line', 'none'}" in SOURCE


def test_restored_text_encodings_and_line_modes_are_allowlisted() -> None:
    for encoding in (
        "'auto'", "'utf-8'", "'utf-8-sig'", "'cp1251'", "'cp1252'", "'latin-1'",
        "'utf-16'", "'utf-16-le'", "'utf-16-be'", "'utf-32'", "'utf-32-le'", "'utf-32-be'",
    ):
        assert encoding in SOURCE
    assert "'txt_line_mode', _txtLineMode, const {'paragraphs', 'lines'}" in SOURCE


def test_restored_pdf_page_size_is_allowlisted() -> None:
    assert "'pdf_page_size', _pdfPageSize, const {'A4', 'A5', 'A6', 'LETTER', 'LEGAL'}" in SOURCE


def test_restored_processing_preset_is_allowlisted() -> None:
    assert "restoredChoice('preset', _preset, const {'balanced', 'eink_x4', 'xteink_x3', 'archive', 'compact'})" in SOURCE
