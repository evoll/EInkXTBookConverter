import 'dart:typed_data';
import 'package:einkxt_book_converter/main.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('shows EPUB repair action without a connected native server', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(MaterialApp(
      home: ConverterHome(
        initialBooks: [SelectedBook('offline-book.epub', Uint8List(0))],
        initialLanguage: 'ru',
      ),
    ));
    final audit = find.ancestor(
      of: find.text('Аудит и исправление EPUB'),
      matching: find.byType(ExpansionTile),
    );
    await tester.ensureVisible(audit);
    await tester.tap(audit);
    await tester.pumpAndSettle();

    expect(find.text('Исправить и проверить'), findsOneWidget);
    expect(find.textContaining('Офлайн: ZIP/OPF'), findsOneWidget);
  });

  testWidgets('English locale translates primary Android controls and EPUB audit labels', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(MaterialApp(home: ConverterHome(
      initialBooks: [SelectedBook('offline-book.epub', Uint8List(0))],
      initialLanguage: 'en',
    )));
    expect(find.text('Add books'), findsOneWidget);
    expect(find.text('Reader profile'), findsOneWidget);
    expect(find.text('Output format'), findsOneWidget);

    final audit = find.ancestor(
      of: find.text('EPUB audit and repair'),
      matching: find.byType(ExpansionTile),
    );
    await tester.ensureVisible(audit);
    await tester.tap(audit);
    await tester.pumpAndSettle();
    expect(find.text('Audit EPUB'), findsOneWidget);
    expect(find.text('Repair and verify'), findsOneWidget);
    expect(find.text('Offline: ZIP/OPF, resources, links, fragments and footnotes; resource path repair is available locally. The server adds advanced operations.'), findsOneWidget);
  });

  testWidgets('changing image profile or preset clears Atkinson dithering', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const MaterialApp(home: ConverterHome(initialLanguage: 'ru')));

    Future<void> chooseProfile(String label) async {
      final dropdowns = find.byType(DropdownButtonFormField<String>);
      await tester.ensureVisible(dropdowns.at(1));
      await tester.tap(dropdowns.at(1));
      await tester.pumpAndSettle();
      await tester.tap(find.text(label).last);
      await tester.pumpAndSettle();
    }

    Future<Finder> enableGrayscale() async {
      final grayscale = find.ancestor(
        of: find.text('Преобразовать изображения в оттенки серого'),
        matching: find.byType(SwitchListTile),
      );
      await tester.ensureVisible(grayscale);
      await tester.tap(grayscale);
      await tester.pumpAndSettle();
      return find.ancestor(
        of: find.text('Дизеринг Atkinson (16 уровней)'),
        matching: find.byType(SwitchListTile),
      );
    }

    await chooseProfile('Xteink X4/X4C/X4 Pro');
    var dithering = await enableGrayscale();
    await tester.ensureVisible(dithering);
    await tester.tap(dithering);
    await tester.pumpAndSettle();
    expect(tester.widget<SwitchListTile>(dithering).value, isTrue);

    // A named profile change must restore the profile's default (off).
    await chooseProfile('Xteink X3');
    dithering = await enableGrayscale();
    expect(tester.widget<SwitchListTile>(dithering).value, isFalse);

    // Re-enable dithering, then verify presets also restore their baseline.
    await tester.tap(dithering);
    await tester.pumpAndSettle();
    final preset = find.byType(DropdownButtonFormField<String>).first;
    await tester.ensureVisible(preset);
    await tester.tap(preset);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Сбалансированный').last);
    await tester.pumpAndSettle();

    await chooseProfile('Xteink X4/X4C/X4 Pro');
    dithering = await enableGrayscale();
    expect(tester.widget<SwitchListTile>(dithering).value, isFalse);
  });
}
