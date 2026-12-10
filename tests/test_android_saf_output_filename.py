"""Guard Android SAF output names and document MIME types at the native boundary."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (
    ROOT
    / "mobile"
    / "flutter"
    / "android"
    / "app"
    / "src"
    / "main"
    / "kotlin"
    / "com"
    / "einkxt"
    / "flutter"
    / "MainActivity.kt"
).read_text(encoding="utf-8")


def test_saf_output_name_is_sanitized_before_document_creation() -> None:
    save = SOURCE.split("private fun saveOutputFile", 1)[1].split(
        "private fun sanitizeOutputFileName", 1
    )[0]
    assert "val safeName = sanitizeOutputFileName(fileName)" in save
    assert "DocumentsContract.createDocument(" in save
    assert "uniqueOutputName(treeUri, rootId, safeName)" in save


def test_output_name_sanitizer_removes_paths_controls_and_format_spoofing() -> None:
    sanitizer = SOURCE.split("private fun sanitizeOutputFileName", 1)[1].split(
        "private fun outputMimeType", 1
    )[0]
    assert "0x2F" in sanitizer and "0x5C" in sanitizer
    assert "Character.isISOControl(codePoint)" in sanitizer
    assert "Character.FORMAT.toInt()" in sanitizer
    assert "trimEnd('.', ' ')" in sanitizer
    assert "reservedDeviceNames" in sanitizer
    assert "stem.substringBefore('.').lowercase(Locale.ROOT)" in sanitizer
    assert "processedCodePoints < 512" in sanitizer
    assert "boundedStem.length + codePointLength > boundedStemLength" in sanitizer
    assert "return boundedStem.toString() + extension" in sanitizer


def test_saf_mime_type_is_derived_from_the_sanitized_filename() -> None:
    save = SOURCE.split("private fun saveOutputFile", 1)[1].split(
        "private fun sanitizeOutputFileName", 1
    )[0]
    mime = SOURCE.split("private fun outputMimeType", 1)[1].split(
        "private fun uniqueOutputName", 1
    )[0]
    assert "outputMimeType(safeName)" in save
    assert "mimeType.ifBlank" not in save
    assert 'lower.endsWith(".kepub.epub")' in mime
    assert 'lower.endsWith(".fb2.zip")' in mime
    assert 'lower.endsWith(".fb3")' in mime
    assert 'lower.endsWith(".pdf")' in mime
    assert 'lower.endsWith(".docx")' in mime
    assert '"application/octet-stream"' in mime


def test_untrusted_method_channel_mime_argument_is_not_used_for_saf_creation() -> None:
    handler = SOURCE.split('"saveOutputFile" -> {', 1)[1].split(
        "else -> result.notImplemented()", 1
    )[0]
    assert "call.argument<String>(\"mimeType\")" not in handler
    assert "saveOutputFile(fileName, tempPath)" in handler
