import 'dart:io';
import 'dart:typed_data';

import 'package:einkxt_book_converter/book_library.dart';
import 'package:einkxt_book_converter/library_page.dart';
import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('private copies persist independently of original paths', () async {
    final root = await Directory.systemTemp.createTemp('book-library-test');
    addTearDown(() => root.delete(recursive: true));
    final library = BookLibrary(root);
    final bytes = Uint8List.fromList([1, 2, 3]);
    final book = await library.add('../book.fb2.zip', bytes, title: 'Book', author: 'Author');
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

  test('cover derivatives survive reopening without replacing original bytes', () async {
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
  });

  test('reader imports original text and splits Unicode without losses', () async {
    final text = await const ConversionService().readBookText(fileName: 'book.txt',
      input: Uint8List.fromList('Hello world.\n\nNext chapter.'.codeUnits));
    expect(text, contains('Hello world.'));
    expect(text, contains('Next chapter.'));
    final long = List.filled(5000, '😀').join();
    expect(splitReaderText(long).join(), long);
    expect(splitReaderText(long), hasLength(2));
  });
}
