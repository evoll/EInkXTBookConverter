import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:einkxt_book_converter/book_library.dart';
import 'package:einkxt_book_converter/library_pdf_reader.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('PDF page progress is separate from previous text progress', () async {
    final root = await Directory.systemTemp.createTemp('pdf-progress');
    addTearDown(() => root.delete(recursive: true));
    final library = BookLibrary(root);
    final book = await library.add('book.pdf', Uint8List.fromList([1, 2, 3]));
    await library.savePosition(book, 7);
    expect(await library.readPdfPosition(book), 0);
    await library.savePdfPosition(book, 2);
    final reopened = BookLibrary(root);
    expect(await reopened.readPdfPosition(book), 2);
    expect((await reopened.list()).single.position, 7);
  });

  testWidgets('loads only the requested PDF page and persists navigation', (
    tester,
  ) async {
    final pixels = base64Decode(
      'iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAFklEQVR4nGP8//8/AwMDEwMDAwMDAwAkBgMB/DXemwAAAABJRU5ErkJggg==',
    );
    final requested = <int>[];
    final saved = <int>[];
    await tester.pumpWidget(
      MaterialApp(
        home: LibraryPdfReader(
          title: 'PDF',
          pageCount: 3,
          position: 0,
          english: true,
          loadPage: (page) async {
            requested.add(page);
            return pixels;
          },
          onPosition: (page) async {
            saved.add(page);
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(requested, [0]);
    expect(find.text('1 / 3'), findsOneWidget);
    expect(find.byType(InteractiveViewer), findsOneWidget);
    final surface = find.byKey(const ValueKey('pdf-page-gestures'));
    await tester.tapAt(
      tester.getRect(surface).centerRight - const Offset(12, 0),
    );
    await tester.pumpAndSettle();
    expect(requested, [0, 1]);
    expect(saved, [0, 1]);
    expect(find.text('2 / 3'), findsOneWidget);
    await tester.tap(find.text('2 / 3'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField), '3');
    await tester.tap(find.text('Go'));
    await tester.pumpAndSettle();
    expect(requested, [0, 1, 2]);
    expect(saved, [0, 1, 2]);
    expect(find.text('3 / 3'), findsOneWidget);
    await tester.dragFrom(tester.getCenter(surface), const Offset(140, 0));
    await tester.pumpAndSettle();
    expect(saved.last, 1);
  });
}
