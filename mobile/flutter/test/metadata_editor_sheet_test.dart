// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:einkxt_book_converter/metadata_editor_sheet.dart';

void main() {
  testWidgets('metadata editor applies localized title and author changes', (tester) async {
    tester.view.physicalSize = const Size(1200, 1600);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    for (final (english, heading, hint, apply) in [
      (true, 'Book metadata', 'One value per line', 'Apply'),
      (false, 'Метаданные книги', 'По одному значению на строку', 'Применить'),
    ]) {
      Map<String, Object>? result;
      await tester.pumpWidget(MaterialApp(
        home: Builder(
          builder: (context) => Scaffold(
            body: TextButton(
              onPressed: () async {
                result = await showDialog<Map<String, Object>>(
                  context: context,
                  builder: (_) => MetadataEditor(
                    source: const {'title': 'Original title', 'authors': ['Original author']},
                    edits: const {'title': 'Original title', 'authors': ['Original author']},
                    english: english,
                  ),
                );
              },
              child: const Text('Open editor'),
            ),
          ),
        ),
      ));

      await tester.tap(find.text('Open editor'));
      await tester.pumpAndSettle();
      expect(find.text(heading), findsOneWidget);
      expect(find.text(hint), findsWidgets);
      expect(find.textContaining('AZW8'), findsOneWidget);

      final fields = find.byType(TextField);
      await tester.enterText(fields.at(0), 'Edited title');
      await tester.enterText(fields.at(1), 'First author\nSecond author');
      await tester.tap(find.text(apply));
      await tester.pumpAndSettle();

      expect(result, {
        'title': 'Edited title',
        'authors': ['First author', 'Second author'],
      });
    }
  });

  testWidgets('series index validation stays in the editor and follows language', (tester) async {
    tester.view.physicalSize = const Size(1200, 1600);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    for (final (english, heading, apply, error) in [
      (true, 'Book metadata', 'Apply', 'Enter a series name.'),
      (false, 'Метаданные книги', 'Применить', 'Укажите название серии.'),
    ]) {
      Map<String, Object>? result;
      await tester.pumpWidget(MaterialApp(
        home: Builder(
          builder: (context) => Scaffold(
            body: TextButton(
              onPressed: () async {
                result = await showDialog<Map<String, Object>>(
                  context: context,
                  builder: (_) => MetadataEditor(
                    source: const {'series': '', 'series_index': ''},
                    edits: const {'series_index': '2'},
                    english: english,
                  ),
                );
              },
              child: const Text('Open editor'),
            ),
          ),
        ),
      ));

      await tester.tap(find.text('Open editor'));
      await tester.pumpAndSettle();
      await tester.tap(find.text(apply));
      await tester.pumpAndSettle();

      expect(find.text(error), findsOneWidget);
      expect(find.text(heading), findsOneWidget);
      expect(result, isNull);
      await tester.tap(find.text(english ? 'Cancel' : 'Отмена'));
      await tester.pumpAndSettle();
    }
  });
}
