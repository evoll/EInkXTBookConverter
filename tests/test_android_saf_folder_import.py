"""Guard Android SAF folder imports against an empty or unbounded file filter."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FLUTTER_SOURCE = (
    ROOT / "mobile" / "flutter" / "lib" / "main.dart"
).read_text(encoding="utf-8")
INPUT_POLICY = (
    ROOT / "mobile/flutter/android/app/src/main/kotlin/com/einkxt/flutter/SafInputPolicy.kt"
).read_text(encoding="utf-8")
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


def test_folder_picker_rejects_an_empty_supported_extension_allowlist() -> None:
    picker = SOURCE.split('"pickBooks" -> {', 1)[1].split(
        '"pickOutputDirectory" -> {', 1
    )[0]

    assert "requestedExtensions.isEmpty()" in picker
    assert '"no_supported_extensions"' in picker
    assert "Folder import requires at least one valid supported book extension." in picker
    assert "pendingDirectoryResult = result" in picker


def test_folder_picker_normalizes_and_bounds_supported_extensions() -> None:
    picker = SOURCE.split('"pickBooks" -> {', 1)[1].split(
        '"pickOutputDirectory" -> {', 1
    )[0]

    assert 'it.lowercase(Locale.ROOT).removePrefix(".")' in picker
    assert 'Regex("[a-z0-9][a-z0-9.+-]{0,31}")' in picker
    assert "rawExtensions.size > 128" in picker
    assert "rawExtensions.asSequence()" in picker
    assert ".filterIsInstance<String>()" in picker
    assert '"too_many_extensions"' in picker
    assert "pendingExtensions = requestedExtensions" in picker


def test_compound_ebook_extensions_remain_supported_by_folder_traversal() -> None:
    traversal = SOURCE.split("private fun collectBooks", 1)[1]

    assert 'SafInputPolicy.isSupportedName(displayName, extensions)' in traversal
    assert 'lower.endsWith(".$normalized")' in INPUT_POLICY
    assert "'.fb2.zip'" in FLUTTER_SOURCE
    assert "extension.replaceFirst('.', '')" in FLUTTER_SOURCE
    assert 'normalized.isNotEmpty()' in INPUT_POLICY
    assert "fileCount[0] >= 1000" in traversal
    copy_policy = (ROOT / "mobile/flutter/android/app/src/main/kotlin/com/einkxt/flutter/SafInputCopy.kt").read_text(encoding="utf-8")
    assert "copyBookToCache(" in traversal
    assert "SafInputCopy.copy(input, output, 256L * 1024 * 1024 - totalBytes[0])" in SOURCE
    assert "maxFileBytes: Long = 128L * 1024 * 1024" in copy_policy
    assert "count.toLong() > maxFileBytes - size" in copy_policy
    assert "count.toLong() > availableBytes - size" in copy_policy


def test_saf_folder_traversal_fails_closed_when_provider_cannot_enumerate() -> None:
    traversal = SOURCE.split("private fun collectBooks", 1)[1]

    assert "val cursor = contentResolver.query(childrenUri, columns, null, null, null)" in traversal
    assert "?: throw IllegalStateException(\"The selected provider could not enumerate folder:" in traversal
    assert "cursor.use {" in traversal


def test_output_name_collision_check_fails_closed_when_provider_query_is_unavailable() -> None:
    output_names = SOURCE.split("private fun uniqueOutputName", 1)[1].split(
        "private fun queryDisplayName", 1
    )[0]

    assert "The selected provider could not enumerate the output folder." in output_names
    assert "?: throw IllegalStateException" in output_names
    assert "cursor.use {" in output_names


def test_folder_import_defers_payload_reads_until_conversion() -> None:
    reader = (
        ROOT / "mobile" / "flutter" / "lib" / "folder_import_service.dart"
    ).read_text(encoding="utf-8")
    main = FLUTTER_SOURCE.split("Future<ConvertedBook> _convertOneBook", 1)[1].split(
        "Future<void> _convert()", 1
    )[0]

    assert "FolderImportedBook(name: rawName, path: file.path, sizeBytes: length" in reader
    assert "file.readAsBytes()" not in reader
    assert "final inputBytes = await book.loadBytes(english: _useEnglish);" in main
    assert "input: inputBytes" in main


def test_single_document_picker_accepts_compound_archive_names() -> None:
    picker = SOURCE.split('"pickBookFiles" -> {', 1)[1].split('"pickOutputDirectory" -> {', 1)[0]
    assert "Intent.ACTION_OPEN_DOCUMENT" in picker
    assert 'type = "*/*"' in picker
    assert "Intent.EXTRA_ALLOW_MULTIPLE" in picker
    handler = SOURCE.split("if (requestCode == fileRequestCode)", 1)[1].split(
        "if (requestCode == outputDirectoryRequestCode)", 1
    )[0]
    assert "queryDisplayName(uri)" in handler
    assert 'SafInputPolicy.resolveName(providerName, uri.lastPathSegment, extensions)' in handler
    assert "copyBookToCache" in handler
    assert "Thread {" in handler
    assert "'pickBookFiles'" in FLUTTER_SOURCE
