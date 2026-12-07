import 'package:einkxt_book_converter/main.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('applying a preset clears Atkinson dithering from previous settings', (tester) async {
    await tester.view.setPhysicalSize(const Size(900, 1800));
    await tester.view.setDevicePixelRatio(1);
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    await tester.pumpWidget(const MaterialApp(home: ConverterHome()));

    Future<void> chooseProfile() async {
      final profileDropdowns = find.byType(DropdownButtonFormField<String>);
      await tester.ensureVisible(profileDropdowns.at(1));
      await tester.tap(profileDropdowns.at(1));
      await tester.pumpAndSettle();
      await tester.tap(find.text('Xteink X4/X4C/X4 Pro').last);
      await tester.pumpAndSettle();
    }

    Future<void> enableDithering() async {
      final grayscale = find.ancestor(
        of: find.text('Преобразовать изображения в оттенки серого'),
        matching: find.byType(SwitchListTile),
      );
      await tester.ensureVisible(grayscale);
      await tester.tap(grayscale);
      await tester.pumpAndSettle();

      final dithering = find.ancestor(
        of: find.text('Дизеринг Atkinson (16 уровней)'),
        matching: find.byType(SwitchListTile),
      );
      await tester.ensureVisible(dithering);
      await tester.tap(dithering);
      await tester.pumpAndSettle();
      expect(tester.widget<SwitchListTile>(dithering).value, isTrue);
    }

    await chooseProfile();
    await enableDithering();

    final presetDropdown = find.byType(DropdownButtonFormField<String>).first;
    await tester.ensureVisible(presetDropdown);
    await tester.tap(presetDropdown);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Balanced').last);
    await tester.pumpAndSettle();

    await chooseProfile();
    final grayscale = find.ancestor(
      of: find.text('Преобразовать изображения в оттенки серого'),
      matching: find.byType(SwitchListTile),
    );
    await tester.ensureVisible(grayscale);
    await tester.tap(grayscale);
    await tester.pumpAndSettle();

    final dithering = find.ancestor(
      of: find.text('Дизеринг Atkinson (16 уровней)'),
      matching: find.byType(SwitchListTile),
    );
    expect(tester.widget<SwitchListTile>(dithering).value, isFalse);
  });
}
