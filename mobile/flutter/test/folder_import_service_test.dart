import 'dart:io';
import 'dart:typed_data';

import 'package:flutter_test/flutter_test.dart';
import 'package:einkxt_book_converter/folder_import_service.dart';

void main() {
  late Directory tempDirectory;
  late FolderImportService service;

  setUp(() async {
    tempDirectory = await Directory.systemTemp.createTemp('einkxt-folder-import-');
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
    final file = File('${tempDirectory.path}/$name.cache');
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
      allowedExtensions: {'.fb2.zip'},
      existingKeys: const {'same.fb2.zip|3'},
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

  test('enforces the per-file ceiling and reports missing cache files', () async {
    final tooLarge = await cacheEntry('large.txt', List<int>.filled(9, 1));
    final missing = <String, String>{
      'name': 'missing.txt',
      'path': '${tempDirectory.path}/missing.cache',
    };

    final result = await service.readEntries(
      [tooLarge, missing],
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
      allowedExtensions: {'.epub'},
      existingKeys: const {},
      initialQueuedBytes: 0,
      initialQueuedBooks: 0,
    );

    expect(result.books, isEmpty);
    expect(result.readFailures, 3);
    expect(await File(orphaned['path']!).exists(), isFalse);
  });

  test('accepts empty files without exceeding a zero remaining-byte budget', () async {
    final empty = await cacheEntry('empty.txt', const []);

    final result = await service.readEntries(
      [empty],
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
