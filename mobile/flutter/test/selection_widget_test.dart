import 'dart:typed_data';

import 'package:einkxt_book_converter/main.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('supported extension matching handles compound ebook suffixes', () {
    const allowed = <String>{'.fb2.zip', '.fbz', '.fb3.zip', '.kepub.epub', '.epub', '.txt'};
    expect(isSupportedInputName('novel.FB2.ZIP', allowed), isTrue);
    expect(isSupportedInputName('novel.fbz', allowed), isTrue);
    expect(isSupportedInputName('novel.fb3.zip', allowed), isTrue);
    expect(isSupportedInputName('novel.kepub.epub', allowed), isTrue);
    expect(isSupportedInputName('notes.txt', allowed), isTrue);
    expect(isSupportedInputName('video.mp4', allowed), isFalse);
    expect(isSupportedInputName('archive.zip', allowed), isFalse);
    expect(isSupportedInputName('no-extension', allowed), isFalse);
  });

  testWidgets('selected books can be removed individually and cleared', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: ConverterHome(initialLanguage: 'ru', initialBooks: [
        SelectedBook('first.txt', Uint8List.fromList([1, 2, 3])),
        SelectedBook('second.epub', Uint8List.fromList([4, 5, 6, 7])),
      ]),
    ));

    expect(find.text('Выбрано книг: 2'), findsOneWidget);
    expect(find.text('first.txt'), findsOneWidget);
    expect(find.text('second.epub'), findsOneWidget);

    await tester.tap(find.byTooltip('Удалить first.txt'));
    await tester.pumpAndSettle();

    expect(find.text('Выбрано книг: 1'), findsOneWidget);
    expect(find.text('first.txt'), findsNothing);
    expect(find.text('second.epub'), findsOneWidget);

    await tester.tap(find.text('Очистить'));
    await tester.pumpAndSettle();

    expect(find.textContaining('Выбрано книг:'), findsNothing);
    expect(find.textContaining('Файлы ещё не выбраны.'), findsOneWidget);
  });
  testWidgets('converter is the default tab and settings owns language, theme and server controls', (tester) async {
    await tester.pumpWidget(const MaterialApp(
      home: ConverterHome(initialLanguage: 'ru'),
    ));

    expect(find.text('Выбрать книги'), findsOneWidget);
    expect(find.text('Конвертер'), findsOneWidget);
    expect(find.byIcon(Icons.language), findsNothing);

    await tester.tap(find.text('Настройки'));
    await tester.pumpAndSettle();

    expect(find.text('Настройки приложения'), findsOneWidget);
    expect(find.text('Сервер конвертации Desktop'), findsOneWidget);
    expect(find.text('Язык приложения'), findsOneWidget);
    expect(find.text('Тема оформления'), findsOneWidget);
    expect(find.text('Выбрать книги'), findsNothing);

    await tester.tap(find.text('Конвертер'));
    await tester.pumpAndSettle();
    expect(find.text('Выбрать книги'), findsOneWidget);
  });

}
