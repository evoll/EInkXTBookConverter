import 'dart:io';
import 'dart:typed_data';

import 'package:einkxt_book_converter/book_library.dart';
import 'package:einkxt_book_converter/library_page.dart';
import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:flutter_test/flutter_test.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';

void main() {
  test('private copies persist independently of original paths', () async {
    final root = await Directory.systemTemp.createTemp('book-library-test');
    addTearDown(() => root.delete(recursive: true));
    final library = BookLibrary(root);
    final bytes = Uint8List.fromList([1, 2, 3]);
    final book = await library.add(
      '../book.fb2.zip',
      bytes,
      title: 'Book',
      author: 'Author',
    );
    expect((await library.add('../book.fb2.zip', bytes)).id, book.id);
    expect((await BookLibrary(root).list()).single.title, 'Book');
    expect(await library.read(book), bytes);
    await library.savePosition(book, 4);
    expect((await BookLibrary(root).list()).single.position, 4);
    await library.add('../book.fb2.zip', Uint8List.fromList([3, 2, 1]));
    expect(await library.list(), hasLength(2));
    await library.remove(book);
    expect(await library.list(), hasLength(1));
  });

  test('corrupt record cannot hide neighboring valid books', () async {
    final root = await Directory.systemTemp.createTemp('book-library-test');
    addTearDown(() => root.delete(recursive: true));
    final library = BookLibrary(root);
    final a = await library.add('a.txt', Uint8List.fromList([1]));
    await library.add('b.txt', Uint8List.fromList([2]));
    await File('${root.path}/${a.id}/record.json').writeAsString('invalid');
    expect((await library.list()).single.name, 'b.txt');
  });

  test(
    'cover derivatives survive reopening without replacing original bytes',
    () async {
      final root = await Directory.systemTemp.createTemp('book-library-test');
      addTearDown(() => root.delete(recursive: true));
      final library = BookLibrary(root);
      final bytes = Uint8List.fromList([1, 2, 3]);
      final cover = Uint8List.fromList([4, 5, 6]);
      final book = await library.add('book.fb2', bytes, cover: cover);
      final reopened = (await BookLibrary(root).list()).single;
      expect(reopened.coverPath, isNotNull);
      expect(await File(reopened.coverPath!).readAsBytes(), cover);
      expect(await library.read(book), bytes);
    },
  );

  testWidgets('reader jumps and persists the chosen section', (tester) async {
    final positions = <int>[];
    await tester.pumpWidget(
      MaterialApp(
        home: LibraryReader(
          book: const LibraryBook(
            id: 'test',
            name: 'book.txt',
            title: 'Book',
            author: '',
            size: 12000,
            addedAt: 0,
          ),
          text: List.filled(12000, 'a').join(),
          english: true,
          onPosition: (position) async {
            positions.add(position);
          },
        ),
      ),
    );
    await tester.tap(find.text('1 / 3'));
    await tester.pumpAndSettle();
    expect(find.text('Go to section'), findsOneWidget);
    final slider = tester.widget<Slider>(find.byType(Slider));
    slider.onChanged!(2);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Go'));
    await tester.pumpAndSettle();
    expect(positions, [2]);
    expect(find.text('3 / 3'), findsOneWidget);
  });

  test('favorite and PDF progress survive record updates', () async {
    final root = await Directory.systemTemp.createTemp('favorites-test');
    addTearDown(() => root.delete(recursive: true));
    final library = BookLibrary(root);
    final bytes = Uint8List.fromList([1, 2, 3]);
    final book = await library.add('book.pdf', bytes);
    await library.setFavorite(book, true);
    await library.savePosition(book, 8);
    await library.savePdfPosition(book, 3);
    final saved = (await BookLibrary(root).list()).single;
    expect(saved.favorite, isTrue);
    expect(saved.position, 8);
    expect(saved.readingPosition, 3);
    expect((await library.add('book.pdf', bytes)).favorite, isTrue);
    await library.setFavorite(saved, false);
    expect((await library.list()).single.favorite, isFalse);
  });

  testWidgets('library favorites filter and PDF progress indicator', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: LibraryPage(
            books: const [
              LibraryBook(
                id: 'a',
                name: 'a.pdf',
                title: 'PDF book',
                author: '',
                size: 1,
                addedAt: 0,
                favorite: true,
                pdfPosition: 2,
              ),
              LibraryBook(
                id: 'b',
                name: 'b.txt',
                title: 'Plain book',
                author: '',
                size: 1,
                addedAt: 0,
              ),
            ],
            english: true,
            busy: false,
            onImport: () {},
            onAddQueue: () {},
            onRead: (_) {},
            onQueue: (_) {},
            onRemove: (_) {},
            onFavorite: (_) {},
            onRefresh: () {},
          ),
        ),
      ),
    );
    await tester.tap(find.byTooltip('Show list'));
    await tester.pumpAndSettle();
    expect(find.text('★ PDF book'), findsOneWidget);
    expect(find.text('Plain book'), findsOneWidget);
    expect(find.textContaining('Continue reading'), findsOneWidget);
    await tester.tap(find.byTooltip('Show favorites only'));
    await tester.pumpAndSettle();
    expect(find.text('★ PDF book'), findsOneWidget);
    expect(find.text('Plain book'), findsNothing);
    await tester.tap(find.byTooltip('Show all books'));
    await tester.pumpAndSettle();
    expect(find.text('Plain book'), findsOneWidget);
  });

  test('bookmarks survive position changes and reopening', () async {
    final root = await Directory.systemTemp.createTemp('bookmarks-test');
    addTearDown(() => root.delete(recursive: true));
    final library = BookLibrary(root);
    final book = await library.add('book.txt', Uint8List.fromList([1, 2, 3]));
    expect(await library.readBookmarks(book), isEmpty);
    await library.saveBookmarks(book, [4, 1, 4]);
    await library.savePosition(book, 2);
    final reopened = BookLibrary(root);
    final saved = (await reopened.list()).single;
    expect(saved.position, 2);
    expect(await reopened.readBookmarks(saved), [1, 4]);
    await reopened.saveBookmarks(saved, [4]);
    expect(await reopened.readBookmarks(saved), [4]);
    await File('${root.path}/${book.id}/bookmarks.json')
        .writeAsString('invalid');
    expect(await reopened.readBookmarks(saved), isEmpty);
    expect(await reopened.read(saved), [1, 2, 3]);
  });

  testWidgets('reader adds and removes bookmarks and navigates to them', (
    tester,
  ) async {
    final positions = <int>[];
    final saved = <List<int>>[];
    await tester.pumpWidget(
      MaterialApp(
        home: LibraryReader(
          book: const LibraryBook(
            id: 'test',
            name: 'book.txt',
            title: 'Book',
            author: '',
            size: 12000,
            addedAt: 0,
          ),
          text: List.filled(12000, 'a').join(),
          english: true,
          bookmarks: const [2],
          onBookmarks: (values) async {
            saved.add(values);
          },
          onPosition: (position) async {
            positions.add(position);
          },
        ),
      ),
    );
    await tester.tap(find.byTooltip('Bookmarks'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Bookmark current section'));
    await tester.pumpAndSettle();
    expect(saved.last, [0, 2]);
    await tester.tap(find.byTooltip('Bookmarks'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Section 3'));
    await tester.pumpAndSettle();
    expect(positions, [2]);
    await tester.tap(find.byTooltip('Bookmarks'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Remove current bookmark'));
    await tester.pumpAndSettle();
    expect(saved.last, [0]);
  });

  test('reader search is literal and returns Unicode excerpts', () {
    final parts = [
      'Other',
      '${List.filled(50, '😀').join()} ПРИВЕТ [мир]? ${List.filled(120, 'x').join()}',
      'привет [мир]?',
    ];
    final hits = searchReaderSections(parts, '  привет [мир]? ');
    expect(hits.map((hit) => hit.section), [1, 2]);
    expect(hits.first.excerpt, contains('ПРИВЕТ [мир]?'));
    expect(hits.first.excerpt, startsWith('…'));
    expect(hits.first.excerpt, endsWith('…'));
    expect(searchReaderSections(parts, ' '), isEmpty);
  });

  testWidgets('reader search opens the matching section and saves position', (
    tester,
  ) async {
    final positions = <int>[];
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
          text: '${List.filled(4500, 'a').join()} NEEDLE [sample]',
          english: true,
          onPosition: (position) async {
            positions.add(position);
          },
        ),
      ),
    );
    await tester.tap(find.byTooltip('Search book'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextField), 'needle [sample]');
    await tester.tap(find.byTooltip('Find'));
    await tester.pumpAndSettle();
    expect(find.text('Sections: 1'), findsOneWidget);
    await tester.tap(find.text('Section 2'));
    await tester.pumpAndSettle();
    expect(positions, [1]);
    expect(find.text('2 / 2'), findsOneWidget);
  });

  test(
    'reader imports original text and splits Unicode without losses',
    () async {
      final text = await const ConversionService().readBookText(
        fileName: 'book.txt',
        input: Uint8List.fromList('Hello world.\n\nNext chapter.'.codeUnits),
      );
      expect(text, contains('Hello world.'));
      expect(text, contains('Next chapter.'));
      final long = List.filled(5000, '😀').join();
      expect(splitReaderText(long).join(), long);
      expect(splitReaderText(long), hasLength(2));
    },
  );
}
