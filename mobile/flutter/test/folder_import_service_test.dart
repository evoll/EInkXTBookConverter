import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:einkxt_book_converter/folder_import_service.dart';
import 'package:einkxt_book_converter/folder_cache_handoff.dart';

void main() {
  late Directory tempDirectory;
  late FolderImportService service;
  var nextCacheFile = 0;

  setUp(() async {
    tempDirectory = await Directory.systemTemp.createTemp('einkxt-folder-import-');
    nextCacheFile = 0;
    service = const FolderImportService(maxInputFileBytes: 8, maxQueuedBytes: 10, maxQueuedBooks: 3);
  });

  tearDown(() async {
    if (await tempDirectory.exists()) await tempDirectory.delete(recursive: true);
  });

  Future<Map<String, String>> cacheEntry(String name, List<int> bytes) async {
    final file = File('${tempDirectory.path}/einkxt-folder-1-${nextCacheFile++}.bin');
    await file.writeAsBytes(bytes, flush: true);
    return {'name': name, 'path': file.path};
  }

  test('queues validated paths without reading or deleting cached book payloads', () async {
    final entry = await cacheEntry('book.epub', [1, 2, 3, 4]);
    final result = await service.readEntries([entry], cacheRootPath: tempDirectory.path, allowedExtensions: {'.epub'}, existingKeys: const {}, initialQueuedBytes: 0, initialQueuedBooks: 0);
    expect(result.books, hasLength(1));
    final queued = result.books.single;
    expect(queued.name, 'book.epub');
    expect(queued.path, entry['path']);
    expect(queued.sizeBytes, 4);
    expect(await File(queued.path).readAsBytes(), [1, 2, 3, 4]);
    expect(await File(queued.path).exists(), isTrue);
    expect(result.readFailures, 0);
  });

  test('retains queued compound archives when cache paths use aliases', () async {
    final fb2 = await cacheEntry('Первый.fb2.zip', [1, 2, 3]);
    final fb3 = await cacheEntry('Второй.fb3.zip', [4, 5]);
    final unused = await cacheEntry('duplicate.fb2.zip', [1]);
    final alias = '${tempDirectory.path}/./${File(fb2['path']!).uri.pathSegments.last}';
    final entries = [
      {...fb2, 'relativePath': 'Цикл/Первый.fb2.zip'},
      {...fb3, 'relativePath': 'Цикл/Второй.fb3.zip'},
    ];
    final result = await service.readEntries(entries,
      cacheRootPath: tempDirectory.path, allowedExtensions: {'.fb2.zip', '.fb3.zip'},
      existingKeys: const {}, initialQueuedBytes: 0, initialQueuedBooks: 0);
    expect(result.books.map((book) => book.relativePath),
      ['Цикл/Первый.fb2.zip', 'Цикл/Второй.fb3.zip']);
    await const FolderCacheHandoffService().cleanupUnusedEntries(
      [{'path': alias}, fb3, unused], cacheRootPath: tempDirectory.path,
      retainedPaths: result.books.map((book) => book.path).toSet());
    expect(await File(fb2['path']!).exists(), isTrue);
    expect(await File(fb3['path']!).exists(), isTrue);
    expect(await File(unused['path']!).exists(), isFalse);
  });

  test('enforces per-file, aggregate-byte and queue-count limits from metadata', () async {
    final fits = await cacheEntry('fits.epub', [1, 2, 3, 4]);
    final noRoom = await cacheEntry('no-room.epub', [2]);
    final tooLarge = await cacheEntry('too-large.epub', List<int>.filled(9, 3));
    final result = await service.readEntries([fits, noRoom, tooLarge], cacheRootPath: tempDirectory.path, allowedExtensions: {'.epub'}, existingKeys: const {}, initialQueuedBytes: 8, initialQueuedBooks: 1);
    expect(result.books, hasLength(1));
    expect(result.books.single.name, 'no-room.epub');
    expect(result.skippedLimits, 2);
    expect(result.readFailures, 0);
  });

  test('uses stable path identity for repeated folder entries without hashing payloads', () async {
    final first = await cacheEntry('same.epub', [1, 2, 3, 4]);
    final second = await cacheEntry('same.epub', [1, 2, 3, 4]);
    final result = await service.readEntries([first, first, second], cacheRootPath: tempDirectory.path, allowedExtensions: {'.epub'}, existingKeys: const {}, initialQueuedBytes: 0, initialQueuedBooks: 0);
    expect(result.books, hasLength(2));
    expect(result.skippedDuplicates, 1);
    expect(result.books.map((book) => book.sizeBytes), [4, 4]);
  });

  test('rejects missing, malformed, symlinked and out-of-cache paths', () async {
    final valid = await cacheEntry('valid.epub', [1, 2, 3]);
    final outsideDirectory = await Directory.systemTemp.createTemp('einkxt-outside-');
    addTearDown(() async { if (await outsideDirectory.exists()) await outsideDirectory.delete(recursive: true); });
    final outside = File('${outsideDirectory.path}/einkxt-folder-1-8.bin');
    await outside.writeAsBytes([1]);
    final link = File('${tempDirectory.path}/einkxt-folder-1-9.bin');
    await Link(link.path).create(outside.path);
    final result = await service.readEntries([valid, {'name': 'missing.epub', 'path': '${tempDirectory.path}/missing.bin'}, {'name': 'outside.epub', 'path': outside.path}, {'name': 'link.epub', 'path': link.path}, {'name': 7, 'path': valid['path']}], cacheRootPath: tempDirectory.path, allowedExtensions: {'.epub'}, existingKeys: const {}, initialQueuedBytes: 0, initialQueuedBooks: 0);
    expect(result.books, hasLength(1));
    expect(result.readFailures, 4);
    expect(await outside.exists(), isTrue);
    expect(await File(valid['path']!).exists(), isTrue);
  });

  test('counts provider errors and unsupported selections separately', () async {
    final valid = await cacheEntry('Book.fb2.zip', [1, 2]);
    final result = await service.readEntries([
      {'name': 'unknown.zip', 'unsupported': 'true'},
      {'readError': 'Document name is unavailable'},
      {'name': 'unreadable.fb2.zip', 'readError': 'Read failed'},
      valid,
    ], cacheRootPath: tempDirectory.path, allowedExtensions: {'.fb2.zip'},
      existingKeys: const {}, initialQueuedBytes: 0, initialQueuedBooks: 0);
    expect(result.books.single.name, 'Book.fb2.zip');
    expect(result.skippedUnsupported, 1);
    expect(result.readFailures, 2);
  });

  test('accepts empty files and preserves their path', () async {
    final empty = await cacheEntry('empty.txt', const []);
    final result = await service.readEntries([empty], cacheRootPath: tempDirectory.path, allowedExtensions: {'txt'}, existingKeys: const {}, initialQueuedBytes: 10, initialQueuedBooks: 0);
    expect(result.books, hasLength(1));
    expect(result.books.single.sizeBytes, 0);
    expect(result.skippedLimits, 0);
  });

  test('path-backed selection identity localizes source read and change errors', () async {
    final missing = File('${tempDirectory.path}/missing.epub');
    await expectLater(
      bookDeduplicationKeyForFile('missing.epub', missing, expectedLength: 4, english: false),
      throwsA(isA<FormatException>().having(
        (error) => error.message,
        'message',
        contains('Не удалось прочитать исходный файл.'),
      )),
    );
    await expectLater(
      bookDeduplicationKeyForFile('missing.epub', missing, expectedLength: 4, english: true),
      throwsA(isA<FormatException>().having(
        (error) => error.message,
        'message',
        contains('Could not read the source file.'),
      )),
    );

    final changed = File('${tempDirectory.path}/changed.epub');
    await changed.writeAsBytes([1, 2], flush: true);
    await expectLater(
      bookDeduplicationKeyForFile('changed.epub', changed, expectedLength: 1, english: false),
      throwsA(isA<FormatException>().having(
        (error) => error.message,
        'message',
        contains('Файл изменился во время подготовки очереди.'),
      )),
    );
    await expectLater(
      bookDeduplicationKeyForFile('changed.epub', changed, expectedLength: 1, english: true),
      throwsA(isA<FormatException>().having(
        (error) => error.message,
        'message',
        contains('The selected book changed while its queue identity was calculated.'),
      )),
    );
  });
}
