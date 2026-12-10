"""Guard bounded Flutter ingestion of Android SAF folder-cache files."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVICE = (
    ROOT / "mobile" / "flutter" / "lib" / "folder_import_service.dart"
).read_text(encoding="utf-8")
MAIN = (ROOT / "mobile" / "flutter" / "lib" / "main.dart").read_text(
    encoding="utf-8"
)


def test_folder_cache_reader_streams_with_per_file_and_queue_byte_limits() -> None:
    assert "Future<Uint8List> _readBounded" in SERVICE
    assert "await for (final chunk in file.openRead())" in SERVICE
    assert "chunk.length > maxBytes - total" in SERVICE
    assert "maxInputFileBytes = 128 * 1024 * 1024" in SERVICE
    assert "maxQueuedBytes = 256 * 1024 * 1024" in SERVICE
    assert "maxQueuedBooks = 1000" in SERVICE


def test_folder_cache_reader_accounts_for_existing_queue_before_buffering() -> None:
    assert "initialQueuedBytes" in SERVICE
    assert "initialQueuedBooks" in SERVICE
    assert "final remainingQueueBytes = maxQueuedBytes - queuedBytes" in SERVICE
    assert "reportedLength > remainingQueueBytes" in SERVICE
    assert "queuedBooks >= maxQueuedBooks" in SERVICE


def test_folder_cache_files_are_removed_on_success_and_failure() -> None:
    assert "finally {" in SERVICE
    assert "if (await file.exists()) await file.delete()" in SERVICE


def test_android_folder_picker_uses_the_bounded_import_service() -> None:
    picker = MAIN.split("Future<void> _pickFolder()", 1)[1].split(
        "Future<void> _convert()", 1
    )[0]
    assert "final _folderImportService = const FolderImportService()" in MAIN
    assert "_folderImportService.readEntries(" in picker
    assert "initialQueuedBytes: initialQueuedBytes" in picker
    assert "initialQueuedBooks: _books.length" in picker


def test_malformed_native_metadata_still_cleans_the_handoff_file() -> None:
    assert "if (entry is! Map)" in SERVICE
    assert "readFailures++;" in SERVICE
    assert "final rawPath = entry['path'];" in SERVICE
    assert "if (rawPath is! String || rawPath.isEmpty)" in SERVICE
    assert "final candidate = File(rawPath);" in SERVICE
    assert "FileSystemEntity.type(candidate.path, followLinks: false)" in SERVICE
    assert "candidate.resolveSymbolicLinks()" in SERVICE
    assert "canonicalFile.parent.path != canonicalCacheRoot" in SERVICE
    assert "cachePrefix = 'einkxt-folder-'" in SERVICE
    assert "cacheSuffix = '.bin'" in SERVICE
    assert "int.tryParse(identity.substring" in SERVICE
    assert "final rawName = entry['name'];" in SERVICE
    assert "if (rawName is! String || rawName.isEmpty)" in SERVICE
    assert SERVICE.index("file = canonicalFile;") < SERVICE.index(
        "final rawName = entry['name'];"
    )
    assert "cleans cache handoffs when native entry metadata is malformed" in (
        ROOT / "mobile" / "flutter" / "test" / "folder_import_service_test.dart"
    ).read_text(encoding="utf-8")


def test_folder_cache_cleanup_is_confined_to_native_app_cache_handoffs() -> None:
    assert "required String cacheRootPath" in SERVICE
    assert "Directory(cacheRootPath).resolveSymbolicLinks()" in SERVICE
    assert "getFolderImportCacheRoot" in MAIN
    assert "cacheRootPath: cacheRootPath" in MAIN
    assert "getFolderImportCacheRoot" in (
        ROOT / "mobile" / "flutter" / "android" / "app" / "src" / "main"
        / "kotlin" / "com" / "einkxt" / "flutter" / "MainActivity.kt"
    ).read_text(encoding="utf-8")
    native = (
        ROOT / "mobile" / "flutter" / "android" / "app" / "src" / "main"
        / "kotlin" / "com" / "einkxt" / "flutter" / "MainActivity.kt"
    ).read_text(encoding="utf-8")
    assert 'File(cacheDir, "einkxt-folder-${System.nanoTime()}-${fileCount[0]}.bin")' in native
    assert "does not delete paths outside the app cache or non-owned cache files" in (
        ROOT / "mobile" / "flutter" / "test" / "folder_import_service_test.dart"
    ).read_text(encoding="utf-8")
