"""Guard path-backed Android SAF folder imports and lazy conversion reads."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVICE = (ROOT / "mobile/flutter/lib/folder_import_service.dart").read_text(encoding="utf-8")
MAIN = (ROOT / "mobile/flutter/lib/main.dart").read_text(encoding="utf-8")


def test_folder_import_validates_cache_paths_and_queues_metadata_only() -> None:
    assert "required String cacheRootPath" in SERVICE
    assert "Directory(cacheRootPath).resolveSymbolicLinks()" in SERVICE
    assert "FileSystemEntity.type(candidate.path, followLinks: false)" in SERVICE
    assert "candidate.resolveSymbolicLinks()" in SERVICE
    assert "canonicalFile.parent.path != canonicalCacheRoot" in SERVICE
    assert "einkxt-folder-" in SERVICE
    assert "final length = await file.length()" in SERVICE
    assert "FolderImportedBook(name: rawName, path: file.path, sizeBytes: length" in SERVICE
    assert "file.readAsBytes()" not in SERVICE
    assert "file.openRead()" not in SERVICE
    assert "file.delete()" not in SERVICE


def test_folder_import_applies_per_file_aggregate_and_count_limits() -> None:
    assert "maxInputFileBytes = 128 * 1024 * 1024" in SERVICE
    assert "maxQueuedBytes = 256 * 1024 * 1024" in SERVICE
    assert "maxQueuedBooks = 1000" in SERVICE
    assert "length > maxInputFileBytes" in SERVICE
    assert "length > maxQueuedBytes - queuedBytes" in SERVICE
    assert "queuedBooks >= maxQueuedBooks" in SERVICE
    assert "initialQueuedBytes" in SERVICE
    assert "initialQueuedBooks" in SERVICE


def test_android_folder_picker_keeps_lazy_cache_file_paths_in_the_queue() -> None:
    picker = MAIN.split("Future<void> _pickFolder()", 1)[1].split("Future<void> _convert()", 1)[0]
    assert "_folderImportService.readEntries(" in picker
    assert "sourcePath: book.path" in picker
    assert "sizeBytes: book.sizeBytes" in picker
    assert "initialQueuedBytes: toLibrary ? 0 : initialQueuedBytes" in picker
    assert "initialQueuedBooks: toLibrary ? 0 : _books.length" in picker
    assert "if (toLibrary) { await _addToLibrary(picked); } else { await _addBooks(picked); }" in picker


def test_android_conversion_loads_each_path_backed_book_only_when_needed() -> None:
    selected = MAIN.split("class SelectedBook", 1)[1].split("String inputExtensionForName", 1)[0]
    converter = MAIN.split("Future<ConvertedBook> _convertOneBook", 1)[1].split("Future<void> _convert()", 1)[0]
    assert "final Uint8List? bytes" in selected
    assert "final String? sourcePath" in selected
    assert "Future<Uint8List> loadBytes" in selected
    assert "await for (final chunk in file.openRead())" in selected
    assert "if (chunk.length > maxBytes - total)" in selected
    assert "final inputBytes = await book.loadBytes(english: _useEnglish);" in converter
    assert "input: inputBytes" in converter
    assert "input: book.bytes" not in converter


def test_folder_import_rejects_malformed_and_out_of_cache_entries_without_deleting_them() -> None:
    assert "if (entry is! Map)" in SERVICE
    assert "if (rawPath is! String || rawPath.isEmpty || rawName is! String || rawName.isEmpty)" in SERVICE
    assert "readFailures++;" in SERVICE
    assert "canonicalFile.parent.path != canonicalCacheRoot" in SERVICE
    assert "await File(valid['path']!).exists(), isTrue" in (ROOT / "mobile/flutter/test/folder_import_service_test.dart").read_text(encoding="utf-8")


def test_android_file_picker_retains_paths_instead_of_eagerly_loading_payloads() -> None:
    picker = MAIN.split("Future<void> _pickBooks(", 1)[1].split("Future<void> _pickFolder()", 1)[0]
    assert "final sourcePath = file.path" in picker
    assert "SelectedBook(file.name, null, sourcePath: sourcePath, sizeBytes: length)" in picker
    assert "file.readAsBytes()" in picker  # Compatibility fallback when the platform picker supplies no path.


def test_android_file_and_folder_picker_failures_are_localized_without_raw_exception_details() -> None:
    file_picker = MAIN.split("Future<void> _pickBooks(", 1)[1].split(
        "Future<void> _pickFolder()", 1
    )[0]
    folder_picker = MAIN.split("Future<void> _pickFolder()", 1)[1].split(
        "Future<ConvertedBook> _convertOneBook", 1
    )[0]

    assert "files = await FilePicker.pickFiles(" in file_picker
    assert "Could not open the file picker." in file_picker
    assert "Не удалось открыть выбор файлов." in file_picker
    assert "Could not open folder: $error" not in folder_picker
    assert "Could not open the folder." in folder_picker
    assert "Check access permission and try selecting it again." in folder_picker
    assert "Проверьте разрешение на доступ и попробуйте выбрать её снова." in folder_picker


def test_android_book_analysis_errors_are_localized_without_raw_exception_details() -> None:
    metadata = MAIN.split("Future<void> _editMetadata", 1)[1].split(
        "Future<Map<String, Object>> _readMetadata", 1
    )[0]
    book_operations = MAIN.split("Future<void> _previewSelectedBook()", 1)[1].split(
        "Widget _buildEpubAuditReport()", 1
    )[0]

    assert "Could not read the book metadata." in metadata
    assert "${snapshot.error}" not in metadata
    assert "Could not analyze the book structure." in book_operations
    assert "Could not audit the EPUB." in book_operations
    assert "Could not repair the EPUB." in book_operations
    assert "$error" not in book_operations

def test_android_concurrency_is_bounded_and_persisted() -> None:
    settings = MAIN.split("Map<String, Object?> _conversionSettingsSnapshot()", 1)[1].split("Future<void> _saveConversionSettings()", 1)[0]
    converter = MAIN.split("Future<void> _convert()", 1)[1].split("bool _canAnalyzeOffline", 1)[0]
    assert "int _concurrentBooks = 1" in MAIN
    assert "'concurrent_books': _concurrentBooks" in settings
    assert "min: 1, max: 4" in MAIN
    runner = (ROOT / "mobile/flutter/lib/book_batch_runner.dart").read_text(encoding="utf-8")
    assert "runBookBatches<SelectedBook>" in converter
    assert "concurrency: _concurrentBooks" in converter
    assert "offset += concurrency" in runner
    assert "offset + concurrency < snapshot.length" in runner
    assert "snapshot.sublist(offset, end)" in runner
    assert "Future.wait<ConvertedBook?>" in converter
    assert "Books loaded and converted simultaneously" in MAIN
