import 'dart:typed_data';

import 'package:einkxt_book_converter/main.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('offers offline chapter preview for a locally supported book', (tester) async {
    await tester.pumpWidget(MaterialApp(
      home: ConverterHome(initialBooks: [
        SelectedBook('plain.txt', Uint8List.fromList('Offline preview.'.codeUnits)),
      ]),
    ));
    await tester.pumpAndSettle();
    final advanced = find.text('Расширенные параметры Desktop');
    await tester.scrollUntilVisible(
      advanced,
      300,
      scrollable: find.descendant(
        of: find.byType(ListView),
        matching: find.byType(Scrollable),
      ).first,
    );
    final advancedTile = find.ancestor(
      of: advanced,
      matching: find.byType(ExpansionTile),
    );
    final advancedHeader = find.descendant(
      of: advancedTile,
      matching: find.byType(ListTile),
    );
    await tester.ensureVisible(advancedHeader);
    await tester.tap(advancedHeader);
    await tester.pumpAndSettle();
    expect(find.text('Предпросмотр разделения глав'), findsOneWidget);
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
    expect(find.textContaining('Файлы ещё не выбраны.'), findsOneWidget);
  });
}
