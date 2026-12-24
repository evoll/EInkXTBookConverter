import 'dart:typed_data';

import 'package:einkxt_book_converter/main.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('import actions adapt to compact screens and large text', (tester) async {
    tester.view.physicalSize = const Size(320, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(MaterialApp(
      theme: ThemeData(useMaterial3: true, brightness: Brightness.dark),
      home: MediaQuery(
        data: const MediaQueryData(size: Size(320, 800), textScaler: TextScaler.linear(1.4)),
        child: const ConverterHome(initialLanguage: 'ru'),
      ),
    ));
    await tester.pumpAndSettle();
    final file = find.text('Добавить файл');
    final folder = find.text('Добавить папку');
    expect(file, findsOneWidget);
    expect(folder, findsOneWidget);
    expect(tester.getTopLeft(folder).dy, greaterThan(tester.getTopLeft(file).dy));
    expect(find.byKey(const ValueKey('empty-import-card')), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('queue shows format and size while navigation retains selection', (tester) async {
    tester.view.physicalSize = const Size(360, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(MaterialApp(home: ConverterHome(
      initialLanguage: 'en',
      initialBooks: [SelectedBook('long-name.epub', Uint8List(2048))],
    )));
    expect(find.text('long-name.epub'), findsOneWidget);
    expect(find.textContaining('2.0 KB'), findsOneWidget);
    await tester.tap(find.text('Settings'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Converter'));
    await tester.pumpAndSettle();
    expect(find.text('long-name.epub'), findsOneWidget);
    expect(find.text('Ready to convert'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
