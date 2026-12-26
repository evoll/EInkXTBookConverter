import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:einkxt_book_converter/folder_cache_handoff.dart';
import 'package:einkxt_book_converter/folder_import_service.dart';
import 'package:einkxt_book_converter/main.dart' show SelectedBook;
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('queue identity matches the Android SAF copy fingerprint', () {
    expect(bookDeduplicationKey('book.fb2.zip', utf8.encode('abc')),
        'book.fb2.zip|3|1a47e90b499375f8');
  });

  for (final format in ['fb2zip', 'fb3zip']) {
    for (final fromFolder in [false, true]) {
      test('cached $format survives ${fromFolder ? 'folder' : 'single'} handoff and conversion', () async {
        final root = await Directory.systemTemp.createTemp('einkxt-saf-test-');
        addTearDown(() => root.delete(recursive: true));
        const converter = ConversionService();
        final packed = await converter.convert(
          fileName: 'source.txt',
          input: Uint8List.fromList(utf8.encode('Проверка содержимого книги.')),
          outputFormat: format,
        );
        final cached = File('${root.path}/einkxt-folder-1-0.bin');
        await cached.writeAsBytes(packed.bytes, flush: true);
        final relative = fromFolder ? 'Цикл/${packed.fileName}' : packed.fileName;
        final entries = [
          {'name': packed.fileName, 'path': cached.path, 'relativePath': relative},
        ];
        final imported = await const FolderImportService().readEntries(
          entries,
          cacheRootPath: root.path,
          allowedExtensions: {'.fb2.zip', '.fb3.zip'},
          existingKeys: const {},
          initialQueuedBytes: 0,
          initialQueuedBooks: 0,
        );
        expect(imported.readFailures, 0);
        final entry = imported.books.single;
        final selected = SelectedBook(entry.name, null,
          sourcePath: entry.path, relativePath: entry.relativePath,
          sizeBytes: entry.sizeBytes, deduplicationKey: entry.deduplicationKey);
        await const FolderCacheHandoffService().cleanupUnusedEntries(
          entries, cacheRootPath: root.path, retainedPaths: {selected.sourcePath!});
        expect(selected.relativeOutputDirectory, fromFolder ? 'Цикл' : '');
        final converted = await converter.convert(
          fileName: selected.name, input: await selected.loadBytes(), outputFormat: 'txt');
        expect(utf8.decode(converted.bytes), contains('Проверка содержимого книги.'));
      });
    }
  }
}
