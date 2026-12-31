import 'dart:typed_data';

import 'package:einkxt_book_converter/main.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('import actions adapt to compact screens and large text', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(320, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(
      MaterialApp(
        theme: ThemeData(useMaterial3: true, brightness: Brightness.dark),
        home: const MediaQuery(
          data: MediaQueryData(
            size: Size(320, 800),
            textScaler: TextScaler.linear(1.4),
          ),
          child: ConverterHome(initialLanguage: 'ru'),
        ),
      ),
    );
    await tester.pumpAndSettle();
    final file = find.text('Добавить файл');
    final folder = find.text('Добавить папку');
    expect(file, findsOneWidget);
    expect(folder, findsOneWidget);
    expect(
      tester.getTopLeft(folder).dy,
      greaterThan(tester.getTopLeft(file).dy),
    );
    expect(find.byKey(const ValueKey('empty-import-card')), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('pasted text joins the normal conversion queue', (tester) async {
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(
      const MaterialApp(home: ConverterHome(initialLanguage: 'en')),
    );
    await tester.ensureVisible(find.text('Paste text'));
    await tester.tap(find.text('Paste text'));
    await tester.pumpAndSettle();
    await tester.enterText(
      find
          .descendant(
            of: find.byType(AlertDialog),
            matching: find.byType(TextField),
          )
          .at(0),
      'My story',
    );
    await tester.enterText(
      find
          .descendant(
            of: find.byType(AlertDialog),
            matching: find.byType(TextField),
          )
          .at(1),
      'First chapter of a test book.',
    );
    await tester.pump(); // Rebuild the submit button after entering text.
    await tester.tap(find.text('Add'));
    await tester.pumpAndSettle();
    expect(find.text('Convert (1)'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('My story.txt'),
      100,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('My story.txt'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets(
    'queue shows format and size while navigation retains selection',
    (tester) async {
      tester.view.physicalSize = const Size(360, 800);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      await tester.pumpWidget(
        MaterialApp(
          home: ConverterHome(
            initialLanguage: 'en',
            initialBooks: [SelectedBook('long-name.epub', Uint8List(2048))],
          ),
        ),
      );
      expect(find.text('long-name.epub'), findsOneWidget);
      expect(find.textContaining('2.0 KB'), findsOneWidget);
      await tester.tap(find.text('More'));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Converter'));
      await tester.pumpAndSettle();
      expect(find.text('long-name.epub'), findsOneWidget);
      expect(find.text('Ready to convert'), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );
}
