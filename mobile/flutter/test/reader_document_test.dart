import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:einkxt_book_converter/book_library.dart';
import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:einkxt_book_converter/library_page.dart';
import 'package:einkxt_book_converter/reader_document.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test(
    'reader chapters use exact offsets in the legacy text representation',
    () async {
      final bytes = Uint8List.fromList(
        utf8.encode(
          '# Первая глава\n\nТекст.\n\n# Вторая глава\n\nДругой текст.\n',
        ),
      );
      const service = ConversionService();
      final document = await service.readBookForReader(
        fileName: 'book.md',
        input: bytes,
      );
      expect(
        document.text,
        await service.readBookText(fileName: 'book.md', input: bytes),
      );
      expect(document.chapters.map((c) => c.title), [
        'Первая глава',
        'Вторая глава',
      ]);
      for (final entry in document.chapters) {
        expect(document.text.substring(entry.offset), startsWith(entry.title));
      }
    },
  );

  test(
    'reading preferences persist separately and malformed settings are safe',
    () async {
      final root = await Directory.systemTemp.createTemp('reader-preferences');
      addTearDown(() => root.delete(recursive: true));
      final library = BookLibrary(root);
      await library.saveReaderAppearance(
        const ReaderAppearance(
          fontSize: 24,
          paper: 'sepia',
          font: 'sans-serif',
          justify: true,
          volumeKeys: false,
        ),
      );
      final saved = await BookLibrary(root).readReaderAppearance();
      expect(saved.fontSize, 24);
      expect(saved.paper, 'sepia');
      expect(saved.font, 'sans-serif');
      expect(saved.justify, isTrue);
      expect(saved.volumeKeys, isFalse);
      await File('${root.path}/reader-appearance.json')
          .writeAsString('invalid');
      expect((await library.readReaderAppearance()).fontSize, 19);
      expect(
        ReaderAppearance.fromJson({'size': 100, 'paper': 'bad'}).fontSize,
        32,
      );
    },
  );

  testWidgets(
    'contents navigates to a semantic chapter and persists its anchor',
    (tester) async {
      final saved = <(int, int)>[];
      final prefix = List.filled(200, 'A previous paragraph. ').join();
      final text = '$prefix\nChapter two\nMore text.';
      await tester.pumpWidget(
        MaterialApp(
          home: LibraryReader(
            book: const LibraryBook(
              id: 'test',
              name: 'book.txt',
              title: 'Book',
              author: '',
              size: 4500,
              addedAt: 0,
            ),
            text: text,
            notes: const [(label: '1', body: 'A footnote')],
            chapters: [ReaderChapter('Chapter two', prefix.length + 1, 1)],
            english: true,
            onPosition: (_) async {},
            onReadingPosition: (part, offset) async {
              saved.add((part, offset));
            },
          ),
        ),
      );
      await tester.tap(find.byTooltip('Contents'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Notes'));
      await tester.pumpAndSettle();
      expect(find.text('A footnote'), findsOneWidget);
      expect(saved, isEmpty);
      await tester.tap(find.text('Chapters'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Chapter two'));
      await tester.pumpAndSettle();
      expect(saved, [(1, prefix.length + 1 - 4000)]);
      final page = tester.widget<SelectableText>(find.byType(SelectableText));
      final heading = page.textSpan!.children!.whereType<TextSpan>().singleWhere(
        (span) => span.text == 'Chapter two',
      );
      expect(heading.style!.fontWeight, FontWeight.bold);
      expect(tester.takeException(), isNull);
    },
  );
}
