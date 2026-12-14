import 'dart:io';

/// Stable content-aware queue identity. Independent FNV-1a and DJB2 32-bit
/// fingerprints distinguish same-name, same-size books with different bytes;
/// this is for accidental duplicate detection, not cryptographic integrity.
String bookDeduplicationKey(String name, List<int> bytes) {
  var first = 0x811c9dc5;
  var second = 0x9e3779b9;
  for (final byte in bytes) {
    first = ((first ^ byte) * 0x01000193) & 0xffffffff;
    second = ((second * 33) ^ (byte + 0x9d)) & 0xffffffff;
  }
  final fingerprint = '${first.toRadixString(16).padLeft(8, '0')}'
      '${second.toRadixString(16).padLeft(8, '0')}';
  return '${name.toLowerCase()}|${bytes.length}|$fingerprint';
}

/// Hashes a path-backed selection in bounded chunks without buffering its contents.
Future<String> bookDeduplicationKeyForFile(
  String name,
  File file, {
  required int expectedLength,
  int maxBytes = 128 * 1024 * 1024,
}) async {
  if (expectedLength < 0 || expectedLength > maxBytes) {
    throw const FormatException('The selected book exceeds the 128 MiB per-file limit.');
  }
  var first = 0x811c9dc5;
  var second = 0x9e3779b9;
  var total = 0;
  await for (final chunk in file.openRead()) {
    total += chunk.length;
    if (total > maxBytes || total > expectedLength) {
      throw const FormatException('The selected book changed while its queue identity was calculated.');
    }
    for (final byte in chunk) {
      first = ((first ^ byte) * 0x01000193) & 0xffffffff;
      second = ((second * 33) ^ (byte + 0x9d)) & 0xffffffff;
    }
    // Let Flutter render between chunks when hashing a large path-backed book.
    await Future<void>.delayed(Duration.zero);
  }
  if (total != expectedLength) {
    throw const FormatException('The selected book changed while its queue identity was calculated.');
  }
  final fingerprint = '${first.toRadixString(16).padLeft(8, '0')}'
      '${second.toRadixString(16).padLeft(8, '0')}';
  return '${name.toLowerCase()}|$total|$fingerprint';
}

class FolderImportedBook {
  const FolderImportedBook({
    required this.name,
    required this.path,
    required this.sizeBytes,
    required this.deduplicationKey,
  });
  final String name;
  final String path;
  final int sizeBytes;
  final String deduplicationKey;
}

class FolderImportResult {
  const FolderImportResult({
    required this.books,
    required this.skippedUnsupported,
    required this.skippedDuplicates,
    required this.skippedLimits,
    required this.readFailures,
  });
  final List<FolderImportedBook> books;
  final int skippedUnsupported;
  final int skippedDuplicates;
  final int skippedLimits;
  final int readFailures;
}

/// Reads SAF cache files without exceeding the remaining Flutter queue budget.
class FolderImportService {
  const FolderImportService({
    this.maxInputFileBytes = 128 * 1024 * 1024,
    this.maxQueuedBytes = 256 * 1024 * 1024,
    this.maxQueuedBooks = 1000,
  }) : assert(maxInputFileBytes > 0),
       assert(maxQueuedBytes > 0),
       assert(maxQueuedBooks > 0);

  final int maxInputFileBytes;
  final int maxQueuedBytes;
  final int maxQueuedBooks;

  /// Removes only native folder handoffs that did not remain in the queue.
  Future<void> cleanupUnusedEntries(
    List<dynamic> entries, {
    required String cacheRootPath,
    required Set<String> retainedPaths,
  }) async {
    late final String canonicalCacheRoot;
    try {
      canonicalCacheRoot = await Directory(cacheRootPath).resolveSymbolicLinks();
    } catch (_) {
      return;
    }
    for (final entry in entries) {
      if (entry is! Map || entry['path'] is! String) continue;
      final path = entry['path'] as String;
      if (retainedPaths.contains(path)) continue;
      try {
        if (await FileSystemEntity.type(path, followLinks: false) != FileSystemEntityType.file) continue;
        final canonicalPath = await File(path).resolveSymbolicLinks();
        final file = File(canonicalPath);
        final name = file.uri.pathSegments.last;
        const prefix = 'einkxt-folder-';
        const suffix = '.bin';
        final identity = name.startsWith(prefix) && name.endsWith(suffix)
            ? name.substring(prefix.length, name.length - suffix.length)
            : '';
        final separator = identity.lastIndexOf('-');
        final validName = separator > 0 &&
            int.tryParse(identity.substring(0, separator)) != null &&
            int.tryParse(identity.substring(separator + 1)) != null;
        if (file.parent.path == canonicalCacheRoot && validName) await file.delete();
      } catch (_) {
        // A provider or cache cleanup race must not interrupt queue import.
      }
    }
  }

  /// Validates native SAF handoff paths and queues references without reading
  /// book payloads into Dart memory. The worker opens each file at conversion.
  Future<FolderImportResult> readEntries(
    List<dynamic> entries, {
    required String cacheRootPath,
    required Set<String> allowedExtensions,
    required Set<String> existingKeys,
    required int initialQueuedBytes,
    required int initialQueuedBooks,
  }) async {
    final books = <FolderImportedBook>[];
    final seen = <String>{...existingKeys};
    var queuedBytes = initialQueuedBytes.clamp(0, maxQueuedBytes).toInt();
    var queuedBooks = initialQueuedBooks.clamp(0, maxQueuedBooks).toInt();
    var skippedUnsupported = 0;
    var skippedDuplicates = 0;
    var skippedLimits = 0;
    var readFailures = 0;
    late final String canonicalCacheRoot;
    try {
      canonicalCacheRoot = await Directory(cacheRootPath).resolveSymbolicLinks();
    } catch (_) {
      return FolderImportResult(books: books, skippedUnsupported: 0, skippedDuplicates: 0, skippedLimits: 0, readFailures: entries.length);
    }

    for (final entry in entries) {
      if (entry is! Map) { readFailures++; continue; }
      final rawPath = entry['path'];
      final rawName = entry['name'];
      if (rawPath is! String || rawPath.isEmpty || rawName is! String || rawName.isEmpty) {
        readFailures++;
        continue;
      }
      late final File file;
      try {
        final candidate = File(rawPath);
        if (await FileSystemEntity.type(candidate.path, followLinks: false) != FileSystemEntityType.file) {
          readFailures++;
          continue;
        }
        final canonicalPath = await candidate.resolveSymbolicLinks();
        final canonicalFile = File(canonicalPath);
        final cacheName = canonicalFile.uri.pathSegments.last;
        const prefix = 'einkxt-folder-';
        const suffix = '.bin';
        final identity = cacheName.startsWith(prefix) && cacheName.endsWith(suffix)
            ? cacheName.substring(prefix.length, cacheName.length - suffix.length) : '';
        final separator = identity.lastIndexOf('-');
        final validName = separator > 0 &&
            int.tryParse(identity.substring(0, separator)) != null &&
            int.tryParse(identity.substring(separator + 1)) != null;
        if (canonicalFile.parent.path != canonicalCacheRoot || !validName) {
          readFailures++;
          continue;
        }
        file = canonicalFile;
      } catch (_) {
        readFailures++;
        continue;
      }
      try {
        if (!_isSupportedName(rawName, allowedExtensions)) { skippedUnsupported++; continue; }
        final length = await file.length();
        if (length > maxInputFileBytes || queuedBooks >= maxQueuedBooks || length > maxQueuedBytes - queuedBytes) {
          skippedLimits++;
          continue;
        }
        final nativeKey = entry['deduplicationKey'];
        final expectedPrefix = '${rawName.toLowerCase()}|$length|';
        final suppliedFingerprint = nativeKey is String && nativeKey.startsWith(expectedPrefix)
            ? nativeKey.substring(expectedPrefix.length)
            : '';
        final key = RegExp(r'^[0-9a-f]{16}$').hasMatch(suppliedFingerprint)
            ? nativeKey as String
            : 'folder:${file.path}:$length';
        if (!seen.add(key)) { skippedDuplicates++; continue; }
        books.add(FolderImportedBook(name: rawName, path: file.path, sizeBytes: length, deduplicationKey: key));
        queuedBytes += length;
        queuedBooks++;
      } catch (_) {
        readFailures++;
      }
    }

    return FolderImportResult(
      books: books,
      skippedUnsupported: skippedUnsupported,
      skippedDuplicates: skippedDuplicates,
      skippedLimits: skippedLimits,
      readFailures: readFailures,
    );
  }

  bool _isSupportedName(String name, Set<String> allowedExtensions) {
    final lower = name.toLowerCase();
    for (final extension in allowedExtensions) {
      final normalized = extension.toLowerCase().replaceFirst('.', '');
      if (normalized.isNotEmpty && lower.endsWith('.$normalized')) return true;
    }
    return false;
  }
}
