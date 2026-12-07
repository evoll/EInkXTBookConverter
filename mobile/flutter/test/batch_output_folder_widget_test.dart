import 'dart:async';
import 'dart:io';

import 'package:einkxt_book_converter/main.dart';
import 'package:einkxt_book_converter/conversion_service.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';


class _FakeConversionService extends ConversionService {
  const _FakeConversionService();

  @override
  Future<ConvertedBook> convert({
    required String fileName,
    required Uint8List input,
    required String outputFormat,
    bool optimizeImages = false,
    int imageMaxSide = 0,
    bool grayscaleImages = false,
    bool atkinsonDither = false,
    int jpegQuality = 84,
    String txtEncoding = 'auto',
    String txtLineMode = 'paragraphs',
    String paragraphDetection = 'auto',
  }) async {
    return ConvertedBook(
      fileName: fileName.replaceFirst(RegExp(r'\.txt
  testWidgets('batch conversion selects one output folder and saves every result there', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    const settingsChannel = MethodChannel('einkxt/settings');
    const directoryChannel = MethodChannel('einkxt/directory');
    final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    messenger.setMockMethodCallHandler(settingsChannel, (call) async => null);

    var folderSelections = 0;
    final folderPicked = Completer<void>();
    final savedNames = <String>[];
    final savedAll = Completer<void>();
    messenger.setMockMethodCallHandler(directoryChannel, (call) async {
      if (call.method == 'pickOutputDirectory') {
        folderSelections++;
        if (!folderPicked.isCompleted) folderPicked.complete();
        return 'Batch folder';
      }
      if (call.method == 'saveOutputFile') {
        final arguments = Map<String, Object?>.from(call.arguments as Map);
        final temporary = File(arguments['tempPath']! as String);
        expect(await temporary.exists(), isTrue);
        expect(await temporary.length(), greaterThan(0));
        savedNames.add(arguments['fileName']! as String);
        if (savedNames.length == 2 && !savedAll.isCompleted) savedAll.complete();
        return arguments['fileName'];
      }
      return null;
    });
    addTearDown(() {
      messenger.setMockMethodCallHandler(settingsChannel, null);
      messenger.setMockMethodCallHandler(directoryChannel, null);
    });

    await tester.pumpWidget(MaterialApp(
      home: ConverterHome(conversionService: const _FakeConversionService(), initialBooks: [
        SelectedBook('first.txt', Uint8List.fromList('First book text'.codeUnits)),
        SelectedBook('second.txt', Uint8List.fromList('Second book text'.codeUnits)),
      ]),
    ));

    final convertButton = find.ancestor(
      of: find.text('Конвертировать').last,
      matching: find.byType(FilledButton),
    );
    expect(tester.widget<FilledButton>(convertButton).onPressed, isNotNull);
    await tester.ensureVisible(convertButton);
    await tester.tap(convertButton);
    await tester.runAsync(() => folderPicked.future.timeout(const Duration(seconds: 5)));
    await tester.runAsync(() => savedAll.future.timeout(const Duration(seconds: 5)));
    // The converter keeps an indeterminate progress indicator mounted until
    // its async finally block runs; avoid pumpAndSettle on that animation.
    await tester.pump(const Duration(milliseconds: 100));

    expect(folderSelections, 1);
    expect(savedNames, ['first.fb2', 'second.fb2']);
  });
}
, caseSensitive: false), '.$outputFormat'),
      bytes: Uint8List.fromList([1, 2, 3]),
      mimeType: 'application/octet-stream',
    );
  }
}

void main() {
  testWidgets('batch conversion selects one output folder and saves every result there', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    const settingsChannel = MethodChannel('einkxt/settings');
    const directoryChannel = MethodChannel('einkxt/directory');
    final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
    messenger.setMockMethodCallHandler(settingsChannel, (call) async => null);

    var folderSelections = 0;
    final folderPicked = Completer<void>();
    final savedNames = <String>[];
    final savedAll = Completer<void>();
    messenger.setMockMethodCallHandler(directoryChannel, (call) async {
      if (call.method == 'pickOutputDirectory') {
        folderSelections++;
        if (!folderPicked.isCompleted) folderPicked.complete();
        return 'Batch folder';
      }
      if (call.method == 'saveOutputFile') {
        final arguments = Map<String, Object?>.from(call.arguments as Map);
        final temporary = File(arguments['tempPath']! as String);
        expect(await temporary.exists(), isTrue);
        expect(await temporary.length(), greaterThan(0));
        savedNames.add(arguments['fileName']! as String);
        if (savedNames.length == 2 && !savedAll.isCompleted) savedAll.complete();
        return arguments['fileName'];
      }
      return null;
    });
    addTearDown(() {
      messenger.setMockMethodCallHandler(settingsChannel, null);
      messenger.setMockMethodCallHandler(directoryChannel, null);
    });

    await tester.pumpWidget(MaterialApp(
      home: ConverterHome(initialBooks: [
        SelectedBook('first.txt', Uint8List.fromList('First book text'.codeUnits)),
        SelectedBook('second.txt', Uint8List.fromList('Second book text'.codeUnits)),
      ]),
    ));

    final convertButton = find.ancestor(
      of: find.text('Конвертировать').last,
      matching: find.byType(FilledButton),
    );
    expect(tester.widget<FilledButton>(convertButton).onPressed, isNotNull);
    await tester.ensureVisible(convertButton);
    await tester.tap(convertButton);
    await tester.runAsync(() => folderPicked.future.timeout(const Duration(seconds: 5)));
    await tester.runAsync(() => savedAll.future.timeout(const Duration(seconds: 20)));
    // The converter keeps an indeterminate progress indicator mounted until
    // its async finally block runs; avoid pumpAndSettle on that animation.
    await tester.pump(const Duration(milliseconds: 100));

    expect(folderSelections, 1);
    expect(savedNames, ['first.fb2', 'second.fb2']);
  });
}
