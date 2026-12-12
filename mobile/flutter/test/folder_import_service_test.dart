import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:einkxt_book_converter/folder_import_service.dart';

void main() {
  late Directory tempDirectory;
  late FolderImportService service;
  var nextCacheFile = 0;

  setUp(() async {
    tempDirectory = await Directory.systemTemp.createTemp('einkxt-folder-import-');
    nextCacheFile = 0;
    service = const FolderImportService(
      maxInputFileBytes: 8,
      maxQueuedBytes: 10,
      maxQueuedBooks: 3,
    );
  });

  tearDown(() async {
    if (await tempDirectory.exists()) {
      await tempDirectory.delete(recursive: true);
    }
  });

  Future<Map<String, String>> cacheEntry(String name, List<int> bytes) async {
    final file = File('${tempDirectory.path}/einkxt-folder-1-${nextCacheFile++}.bin');
    await file.writeAsBytes(bytes, flush: true);
    return {'name': name, 'path': file.path};
  }

  test('reads only files fitting the remaining queue budget and cleans cache', () async {
    final fits = await cacheEntry('fits.epub', List<int>.filled(4, 1));
    final noRoom = await cacheEntry('no-room.epub', [2]);
    final tooLarge = await cacheEntry('too-large.epub', List<int>.filled(9, 3));
    final unsupported = await cacheEntry('ignored.exe', [4]);

    final result = await service.readEntries(
      [fits, noRoom, tooLarge, unsupported],
      cacheRootPath: tempDirectory.path,
      allowedExtensions: {'.epub'},
      existingKeys: const {},
      initialQueuedBytes: 6,
      initialQueuedBooks: 1,
    );

    expect(result.books, hasLength(1));
    expect(result.books.single.name, 'fits.epub');
    expect(result.books.single.bytes, Uint8List.fromList(List<int>.filled(4, 1)));
    expect(result.skippedLimits, 2);
    expect(result.skippedUnsupported, 1);
    expect(result.skippedDuplicates, 0);
    expect(result.readFailures, 0);
    for (final entry in [fits, noRoom, tooLarge, unsupported]) {
      expect(await File(entry['path']!).exists(), isFalse);
    }
  });

  test('skips duplicate names and queue-count overflow without reading them', () async {
    final duplicate = await cacheEntry('same.fb2.zip', [1, 2, 3]);
    final newBook = await cacheEntry('new.fb2.zip', [4, 5]);
    final beyondCount = await cacheEntry('last.fb2.zip', [6]);

    final result = await service.readEntries(
      [duplicate, newBook, beyondCount],
      cacheRootPath: tempDirectory.path,
      allowedExtensions: {'.fb2.zip'},
      existingKeys: {bookDeduplicationKey('same.fb2.zip', [1, 2, 3])},
      initialQueuedBytes: 0,
      initialQueuedBooks: 2,
    );

    expect(result.books, hasLength(1));
    expect(result.books.single.name, 'new.fb2.zip');
    expect(result.skippedDuplicates, 1);
    expect(result.skippedLimits, 1);
    expect(result.skippedUnsupported, 0);
    expect(result.readFailures, 0);
  });


  test('keeps same-name same-size books when their content differs', () async {
    final original = await cacheEntry('same.epub', [1, 2, 3, 4]);
    final different = await cacheEntry('same.epub', [4, 3, 2, 1]);

    final result = await service.readEntries(
      [original, different],
      cacheRootPath: tempDirectory.path,
      allowedExtensions: {'.epub'},
      existingKeys: const {},
      initialQueuedBytes: 0,
      initialQueuedBooks: 0,
    );

    expect(result.books, hasLength(2));
    expect(result.books.map((book) => book.bytes).toList(), [
      Uint8List.fromList([1, 2, 3, 4]),
      Uint8List.fromList([4, 3, 2, 1]),
    ]);
    expect(result.skippedDuplicates, 0);
    expect(result.readFailures, 0);
  });

  test('detects identical content after reading the cached file', () async {
    final first = await cacheEntry('same.epub', [1, 2, 3, 4]);
    final second = await cacheEntry('same.epub', [1, 2, 3, 4]);

    final result = await service.readEntries(
      [first, second],
      cacheRootPath: tempDirectory.path,
      allowedExtensions: {'.epub'},
      existingKeys: const {},
      initialQueuedBytes: 0,
      initialQueuedBooks: 0,
    );

    expect(result.books, hasLength(1));
    expect(result.skippedDuplicates, 1);
    expect(result.readFailures, 0);
  });

  test('rejects a cache file that shrinks between size check and stream read', () async {
    final entry = await cacheEntry('changing.epub', [1, 2, 3, 4]);

    service = FolderImportService(
      maxInputFileBytes: 8,
      maxQueuedBytes: 10,
      maxQueuedBooks: 3,
      readFileForTesting: (file, expectedBytes) async {
        expect(expectedBytes, 4);
        return Uint8List.fromList([1, 2]);
      },
    );

    final result = await service.readEntries(
      [entry],
      cacheRootPath: tempDirectory.path,
      allowedExtensions: {'.epub'},
      existingKeys: const {},
      initialQueuedBytes: 0,
      initialQueuedBooks: 0,
    );

    expect(result.books, isEmpty);
    expect(result.readFailures, 1);
    expect(result.skippedLimits, 0);
    expect(await File(entry['path']!).exists(), isFalse);
  });

  test('enforces the per-file ceiling and reports missing cache files', () async {
    final tooLarge = await cacheEntry('large.txt', List<int>.filled(9, 1));
    final missing = <String, String>{
      'name': 'missing.txt',
      'path': '${tempDirectory.path}/missing.cache',
    };

    final result = await service.readEntries(
      [tooLarge, missing],
      cacheRootPath: tempDirectory.path,
      allowedExtensions: {'txt'},
      existingKeys: const {},
      initialQueuedBytes: 0,
      initialQueuedBooks: 0,
    );

    expect(result.books, isEmpty);
    expect(result.skippedLimits, 1);
    expect(result.readFailures, 1);
  });

  test('cleans cache handoffs when native entry metadata is malformed', () async {
    final orphaned = await cacheEntry('orphaned.epub', [1, 2, 3]);
    final result = await service.readEntries(
      [
        {'name': 42, 'path': orphaned['path']},
        {'name': 'missing-path.epub', 'path': ''},
        'not-a-map',
      ],
      cacheRootPath: tempDirectory.path,
      allowedExtensions: {'.epub'},
      existingKeys: const {},
      initialQueuedBytes: 0,
      initialQueuedBooks: 0,
    );

    expect(result.books, isEmpty);
    expect(result.readFailures, 3);
    expect(await File(orphaned['path']!).exists(), isFalse);
  });

  test('does not delete paths outside the app cache or non-owned cache files', () async {
    final outsideDirectory = await Directory.systemTemp.createTemp('einkxt-outside-');
    addTearDown(() async {
      if (await outsideDirectory.exists()) {
        await outsideDirectory.delete(recursive: true);
      }
    });
    final outside = File('${outsideDirectory.path}/einkxt-folder-1-0.bin');
    await outside.writeAsBytes([1, 2, 3], flush: true);
    final unrelated = File('${tempDirectory.path}/important.data');
    await unrelated.writeAsBytes([4, 5, 6], flush: true);
    final signedId = File('${tempDirectory.path}/einkxt-folder--1-1.bin');
    await signedId.writeAsBytes([7, 8, 9], flush: true);

    final result = await service.readEntries(
      [
        {'name': 42, 'path': outside.path},
        {'name': 42, 'path': unrelated.path},
        {'name': 42, 'path': signedId.path},
      ],
      cacheRootPath: tempDirectory.path,
      allowedExtensions: {'.epub'},
      existingKeys: const {},
      initialQueuedBytes: 0,
      initialQueuedBooks: 0,
    );

    expect(result.readFailures, 3);
    expect(await outside.exists(), isTrue);
    expect(await unrelated.exists(), isTrue);
    expect(await signedId.exists(), isFalse);
  });

  test('accepts empty files without exceeding a zero remaining-byte budget', () async {
    final empty = await cacheEntry('empty.txt', const []);

    final result = await service.readEntries(
      [empty],
      cacheRootPath: tempDirectory.path,
      allowedExtensions: {'txt'},
      existingKeys: const {},
      initialQueuedBytes: 10,
      initialQueuedBooks: 0,
    );

    expect(result.books, hasLength(1));
    expect(result.books.single.bytes, isEmpty);
    expect(result.skippedLimits, 0);
  });
}
