"""Guard Android native conversion response filenames against unsafe headers."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT / "mobile" / "flutter" / "lib" / "native_api_service.dart"
).read_text(encoding="utf-8")


def test_native_response_filename_is_decoded_defensively_and_validated() -> None:
    converter = SOURCE.split("ConvertedBook _convertedBook", 1)[1].split(
        "String _mimeType", 1
    )[0]

    assert "try {" in converter
    assert "Uri.decodeComponent(encoded)" in converter
    assert "catch (_)" in converter
    assert "_safeResponseFileName(serverName, sourceName, extension)" in converter
    assert "name.contains('/')" in converter
    assert "name.contains('\\\\')" in converter
    assert "name.length > 180" in converter
    assert "unsafeCharacters.hasMatch(name)" in converter
    assert "endsWith(suffix.toLowerCase())" in converter


def test_response_filename_must_match_selected_output_format() -> None:
    converter = SOURCE.split("String _safeResponseFileName", 1)[1].split(
        "String _mimeType", 1
    )[0]

    assert "final suffix = '.$extension';" in converter
    assert "if (!name.toLowerCase().endsWith(suffix.toLowerCase())) return fallback;" in converter
    assert "final fallback = '$fallbackStem.$extension';" in converter
    assert "reservedDeviceNames.contains(stem.split('.').first.toLowerCase())" in converter
    assert "reservedDeviceNames.contains(fallbackStem.split('.').first.toLowerCase())" in converter


def test_response_mime_type_is_derived_from_the_selected_format() -> None:
    converter = SOURCE.split("ConvertedBook _convertedBook", 1)[1].split(
        "String _safeResponseFileName", 1
    )[0]

    assert "mimeType: _mimeType(extension)" in converter
    assert "response.headers.value(HttpHeaders.contentTypeHeader)" not in converter
