import 'dart:io';
import 'dart:typed_data';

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

class FolderImportedBook {
  const FolderImportedBook({
    required this.name,
    required this.bytes,
    required this.deduplicationKey,
  });
  final String name;
  final Uint8List bytes;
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
    this.readFileForTesting,
  }) : assert(maxInputFileBytes > 0),
       assert(maxQueuedBytes > 0),
       assert(maxQueuedBooks > 0);

  final int maxInputFileBytes;
  final int maxQueuedBytes;
  final int maxQueuedBooks;

  /// Optional deterministic reader override for exercising file-change races.
  final Future<Uint8List> Function(File file, int expectedBytes)? readFileForTesting;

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
      return FolderImportResult(
        books: books,
        skippedUnsupported: skippedUnsupported,
        skippedDuplicates: skippedDuplicates,
        skippedLimits: skippedLimits,
        readFailures: entries.length,
      );
    }

    for (final entry in entries) {
      if (entry is! Map) {
        readFailures++;
        continue;
      }
      final rawPath = entry['path'];
      if (rawPath is! String || rawPath.isEmpty) {
        readFailures++;
        continue;
      }

      // Only delete regular native handoff files inside the app cache. A
      // malformed method-channel path must never become an arbitrary delete.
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
        const cachePrefix = 'einkxt-folder-';
        const cacheSuffix = '.bin';
        final identity = cacheName.startsWith(cachePrefix) && cacheName.endsWith(cacheSuffix)
            ? cacheName.substring(cachePrefix.length, cacheName.length - cacheSuffix.length)
            : '';
        final separator = identity.lastIndexOf('-');
        final validCacheName = separator > 0 &&
            int.tryParse(identity.substring(0, separator)) != null &&
            int.tryParse(identity.substring(separator + 1)) != null;
        if (canonicalFile.parent.path != canonicalCacheRoot || !validCacheName) {
          readFailures++;
          continue;
        }
        file = canonicalFile;
      } catch (_) {
        readFailures++;
        continue;
      }
      try {
        final rawName = entry['name'];
        if (rawName is! String || rawName.isEmpty) {
          readFailures++;
          continue;
        }
        final name = rawName;
        if (!_isSupportedName(name, allowedExtensions)) {
          skippedUnsupported++;
          continue;
        }
        final reportedLength = await file.length();
        if (reportedLength > maxInputFileBytes) {
          skippedLimits++;
          continue;
        }
        final remainingQueueBytes = maxQueuedBytes - queuedBytes;
        if (queuedBooks >= maxQueuedBooks || reportedLength > remainingQueueBytes) {
          skippedLimits++;
          continue;
        }

        final bytes = await (readFileForTesting ?? _readBounded)(file, reportedLength);
        if (bytes.length != reportedLength) {
          throw const FormatException('Cached folder import changed while it was being read.');
        }
        if (bytes.length > maxInputFileBytes ||
            bytes.length > remainingQueueBytes ||
            queuedBooks >= maxQueuedBooks) {
          skippedLimits++;
          continue;
        }

        final actualKey = bookDeduplicationKey(name, bytes);
        if (seen.contains(actualKey)) {
          skippedDuplicates++;
          continue;
        }
        seen.add(actualKey);
        books.add(FolderImportedBook(name: name, bytes: bytes, deduplicationKey: actualKey));
        queuedBytes += bytes.length;
        queuedBooks++;
      } catch (_) {
        readFailures++;
      } finally {
        try {
          if (await file.exists()) await file.delete();
        } catch (_) {
          // The app cache is private; Android can remove leftovers later.
        }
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
      final normalized = extension.toLowerCase().replaceFirst(RegExp(r'^\.'), '');
      if (normalized.isNotEmpty && lower.endsWith('.$normalized')) return true;
    }
    return false;
  }

  Future<Uint8List> _readBounded(File file, int maxBytes) async {
    final builder = BytesBuilder(copy: false);
    var total = 0;
    await for (final chunk in file.openRead()) {
      if (chunk.length > maxBytes - total) {
        throw const FormatException('Cached folder import exceeds its byte limit.');
      }
      total += chunk.length;
      builder.add(chunk);
    }
    return builder.takeBytes();
  }
}
