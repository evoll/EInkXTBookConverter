"""Regression guards for Android persisted conversion-setting validation."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFERENCE_SOURCE = (ROOT / "mobile" / "flutter" / "lib" / "preference_values.dart").read_text(encoding="utf-8")
SOURCE = (
    ROOT
    / "mobile"
    / "flutter"
    / "lib"
    / "main.dart"
).read_text(encoding="utf-8")


def test_restored_dropdown_preferences_are_validated_against_supported_values() -> None:
    assert "String restoredChoice(String key, String fallback, Set<String> allowed)" in SOURCE
    assert "restoreChoiceValue(decoded[key], fallback, allowed)" in SOURCE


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


def test_restored_language_theme_and_backend_values_are_allowlisted() -> None:
    assert "if (!const {'system', 'light', 'dark'}.contains(_themeMode)) _themeMode = 'system';" in SOURCE
    assert "if (!const {'system', 'ru', 'en'}.contains(_language)) _language = 'system';" in SOURCE
    assert "if (!const {'native', 'calibre', 'auto'}.contains(_serverBackend)) _serverBackend = 'native';" in SOURCE


def test_restored_reader_profile_is_checked_against_profile_catalog() -> None:
    assert "_profiles.any((item) => item.id == profile)" in SOURCE
    assert "if (profile != null && _profiles.any((item) => item.id == profile)) _profile = profile;" in SOURCE


def test_restored_numeric_preferences_are_bounded() -> None:
    assert "restoreIntValue(decoded[key], fallback, min: min, max: max)" in SOURCE
    assert "intValue('jpeg_quality', _jpegQuality.round(), min: 1, max: 100).toDouble()" in SOURCE
    assert "intValue('image_max_side', _imageMaxSide, min: 64, max: 10000)" in SOURCE
    assert "intValue('split_target_kb', _splitTargetKb, min: 1, max: 5000)" in SOURCE
    assert "intValue('long_section_threshold_words', _longSectionThresholdWords, min: 100, max: 100000)" in SOURCE
    assert "value is! num || !value.isFinite" in PREFERENCE_SOURCE


def test_restored_boolean_preferences_reject_non_boolean_values() -> None:
    assert "restoreBoolValue(decoded[key], fallback)" in SOURCE
    assert "value is bool ? value : fallback" in PREFERENCE_SOURCE


def test_restored_output_format_is_validated_before_the_converter_builds() -> None:
    assert "String? restoredOutput;" in SOURCE
    assert "restoreOutputFormat(\n              restoredOutput,\n              _output,\n              localFormats: _localOutputIds.toSet(),\n            )" in SOURCE
    assert "serverFormats: _serverCapabilities?.outputFormats.keys.toSet() ?? const {}," in SOURCE
    assert SOURCE.index("await _restoreServerUrl();") < SOURCE.index("serverFormats: _serverCapabilities?.outputFormats.keys.toSet()")
