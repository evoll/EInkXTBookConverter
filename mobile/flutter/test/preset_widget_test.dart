import 'dart:typed_data';
import 'package:einkxt_book_converter/main.dart';
import 'package:einkxt_book_converter/raster_tone.dart';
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

    expect(find.text('Исправить'), findsOneWidget);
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
    expect(find.text('Add file'), findsOneWidget);
    expect(find.text('Profile'), findsOneWidget);
    expect(find.text('Output format'), findsOneWidget);

    final audit = find.ancestor(
      of: find.text('EPUB audit and repair'),
      matching: find.byType(ExpansionTile),
    );
    await tester.ensureVisible(audit);
    await tester.tap(audit);
    await tester.pumpAndSettle();
    expect(find.text('Audit EPUB'), findsOneWidget);
    expect(find.text('Repair'), findsOneWidget);
  });

  testWidgets('changing reader profile clears Atkinson dithering', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const MaterialApp(home: ConverterHome(initialLanguage: 'ru')));

    Future<void> chooseProfile(String label) async {
      if (find.text('Готово').evaluate().isNotEmpty) {
        await tester.tap(find.text('Готово'));
        await tester.pumpAndSettle();
      }
      final dropdowns = find.byType(DropdownButtonFormField<String>);
      await tester.ensureVisible(dropdowns.at(1));
      await tester.tap(dropdowns.at(1));
      await tester.pumpAndSettle();
      await tester.tap(find.text(label).last);
      await tester.pumpAndSettle();
    }

    Future<Finder> enableGrayscale() async {
      if (find.text('Оттенки серого').evaluate().isEmpty) {
        await tester.ensureVisible(find.text('Доп. настройки'));
        await tester.tap(find.text('Доп. настройки'));
        await tester.pumpAndSettle();
      }
      final grayscale = find.ancestor(
        of: find.text('Оттенки серого'),
        matching: find.byType(SwitchListTile),
      );
      await tester.ensureVisible(grayscale);
      await tester.tap(grayscale);
      await tester.pumpAndSettle();
      return find.byType(DropdownButtonFormField<ImageDither>);
    }

    await chooseProfile('Xteink X4/X4C/X4 Pro');
    var dithering = await enableGrayscale();
    await tester.ensureVisible(dithering);
    await tester.tap(dithering);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Аткинсон').last);
    await tester.pumpAndSettle();
    expect(tester.state<FormFieldState<ImageDither>>(dithering).value, ImageDither.atkinson);

    await chooseProfile('Xteink X3');
    dithering = await enableGrayscale();
    expect(tester.state<FormFieldState<ImageDither>>(dithering).value, ImageDither.none);
  });

  testWidgets('an explicit image preset survives changing the reader profile', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const MaterialApp(home: ConverterHome(initialLanguage: 'en')));
    await tester.tap(find.text('Advanced'));
    await tester.pumpAndSettle();
    final presets = find.byType(DropdownButtonFormField<ImageProcessingPreset>);
    await tester.tap(presets);
    await tester.pumpAndSettle();
    await tester.tap(find.text('4 gray levels').last);
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('Done'));
    await tester.tap(find.text('Done'));
    await tester.pumpAndSettle();

    await tester.tap(find.byType(DropdownButtonFormField<String>).at(1));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Xteink X3').last);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Advanced'));
    await tester.pumpAndSettle();
    expect(tester.state<FormFieldState<ImageProcessingPreset>>(presets).value, ImageProcessingPreset.gray4);
    expect(tester.state<FormFieldState<int>>(find.byType(DropdownButtonFormField<int>)).value, 4);
    expect(tester.state<FormFieldState<ImageDither>>(find.byType(DropdownButtonFormField<ImageDither>)).value, ImageDither.atkinson);
    expect(find.text('Maximum image side: 792 px'), findsOneWidget);
  });
}
