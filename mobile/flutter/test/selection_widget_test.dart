import 'dart:typed_data';

import 'package:einkxt_book_converter/main.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('reader profile controls are active and update target dimensions', (tester) async {
    await tester.pumpWidget(const MaterialApp(home: ConverterHome()));

    expect(find.text('Экран: 800 × 480'), findsOneWidget);
    expect(find.text('Оттенки серого'), findsOneWidget);
    expect(find.text('Atkinson'), findsOneWidget);
    expect(find.textContaining('Профиль ограничивает размеры встроенных изображений'), findsOneWidget);

    await tester.tap(find.byType(DropdownButtonFormField<String>).first);
    await tester.pumpAndSettle();
    await tester.tap(find.text('PocketBook Era').last);
    await tester.pumpAndSettle();

    expect(find.text('Экран: 1264 × 1680'), findsOneWidget);
  });

  testWidgets('selected books can be removed individually and cleared', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: ConverterHome(initialBooks: [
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
    expect(find.text('Файлы ещё не выбраны. Поддерживаются TXT, Markdown, FB2, EPUB, DOCX, ODT, HTML и XHTML.'), findsOneWidget);
  });
}
