import 'dart:io';

/// Hashes a path-backed selection in bounded chunks without buffering its contents.
Future<String> bookDeduplicationKeyForFile(
  String name,
  File file, {
  required int expectedLength,
  int maxBytes = 128 * 1024 * 1024,
  bool english = true,
}) async {
  String message(String russian, String englishText) => english ? englishText : russian;
  if (expectedLength < 0 || expectedLength > maxBytes) {
    throw FormatException(message(
      'Выбранная книга превышает лимит 128 МиБ на файл.',
      'The selected book exceeds the 128 MiB per-file limit.',
    ));
  }
  var first = 0x811c9dc5;
  var second = 0x9e3779b9;
  var total = 0;
  try {
    await for (final chunk in file.openRead()) {
      total += chunk.length;
      if (total > maxBytes) {
        throw FormatException(message(
          'Выбранная книга превышает лимит 128 МиБ на файл.',
          'The selected book exceeds the 128 MiB per-file limit.',
        ));
      }
      if (total > expectedLength) {
        throw FormatException(message(
          'Файл изменился во время подготовки очереди.',
          'The selected book changed while its queue identity was calculated.',
        ));
      }
      for (final byte in chunk) {
        first = ((first ^ byte) * 0x01000193) & 0xffffffff;
        second = ((second * 33) ^ (byte + 0x9d)) & 0xffffffff;
      }
      // Let Flutter render between chunks when hashing a large path-backed book.
      await Future<void>.delayed(Duration.zero);
    }
  } on FileSystemException {
    throw FormatException(message(
      'Не удалось прочитать исходный файл. Проверьте доступ к нему и выберите книгу снова.',
      'Could not read the source file. Check file access and select the book again.',
    ));
  }
  if (total != expectedLength) {
    throw FormatException(message(
      'Файл изменился во время подготовки очереди.',
      'The selected book changed while its queue identity was calculated.',
    ));
  }
  final fingerprint = '${first.toRadixString(16).padLeft(8, '0')}'
      '${second.toRadixString(16).padLeft(8, '0')}';
  return '${name.toLowerCase()}|$total|$fingerprint';
}

class FolderCacheHandoffService {
  const FolderCacheHandoffService();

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
    final canonicalRetained = <String>{};
    for (final path in retainedPaths) {
      try {
        canonicalRetained.add(await File(path).resolveSymbolicLinks());
      } catch (_) {
        // A missing retained path cannot refer to an existing handoff.
      }
    }
    for (final entry in entries) {
      if (entry is! Map || entry['path'] is! String) continue;
      final path = entry['path'] as String;
      if (retainedPaths.contains(path)) continue;
      try {
        if (await FileSystemEntity.type(path, followLinks: false) != FileSystemEntityType.file) continue;
        final canonicalPath = await File(path).resolveSymbolicLinks();
        // Android may expose the same cache through /data/user/0 and /data/data.
        // Compare resolved paths before deleting a handoff retained by the queue.
        if (canonicalRetained.contains(canonicalPath)) continue;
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
}
