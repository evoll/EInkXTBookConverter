import 'dart:io';
import 'dart:typed_data';

import 'package:einkxt_book_converter/main.dart';
import 'package:einkxt_book_converter/folder_import_service.dart';
import 'package:einkxt_book_converter/metadata_editor_sheet.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('the metadata form returns only selected fields and allows clearing one', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    Map<String, Object>? result;
    await tester.pumpWidget(MaterialApp(
      home: Builder(builder: (context) => TextButton(
        onPressed: () async {
          result = await showDialog<Map<String, Object>>(
            context: context,
            builder: (context) => const MetadataEditor(
              source: {'title': 'Source title', 'authors': ['Source author']},
              edits: {},
              english: true,
            ),
          );
        },
        child: const Text('Open metadata'),
      )),
    ));
    await tester.tap(find.text('Open metadata'));
    await tester.pumpAndSettle();
    final checkbox = find.widgetWithText(CheckboxListTile, 'Authors');
    final authors = find.byWidgetPredicate(
      (widget) => widget is TextField && widget.decoration?.labelText == 'Authors',
    );
    expect(tester.widget<TextField>(authors).enabled, isFalse);
    await tester.tap(checkbox);
    await tester.pumpAndSettle();
    await tester.enterText(authors, '');
    await tester.tap(find.text('Apply'));
    await tester.pumpAndSettle();
    expect(result, {'authors': <String>[]});
  });

  test('selected queue entries cache their content identity once', () {
    final bytes = Uint8List.fromList([1, 2, 3, 4]);
    final book = SelectedBook('same.epub', bytes);

    expect(book.deduplicationKey, bookDeduplicationKey('same.epub', bytes));
    expect(book.deduplicationKey, isNotEmpty);
  });

  test('path-backed books keep only a source reference until loadBytes is called', () async {
    final directory = await Directory.systemTemp.createTemp('einkxt-lazy-book-');
    addTearDown(() async { if (await directory.exists()) await directory.delete(recursive: true); });
    final source = File('${directory.path}/lazy.epub');
    await source.writeAsBytes([1, 2, 3, 4], flush: true);
    final book = SelectedBook('lazy.epub', null, sourcePath: source.path, sizeBytes: 4);
    expect(book.bytes, isNull);
    expect(book.queuedSizeBytes, 4);
    expect(book.deduplicationKey, 'path:${source.path}');
    expect(await book.loadBytes(), Uint8List.fromList([1, 2, 3, 4]));
  });

  test('unavailable path-backed sources return localized read errors', () async {
    final directory = await Directory.systemTemp.createTemp('einkxt-missing-book-');
    addTearDown(() async { if (await directory.exists()) await directory.delete(recursive: true); });
    final book = SelectedBook(
      'missing.epub',
      null,
      sourcePath: '${directory.path}/missing.epub',
      sizeBytes: 4,
    );

    await expectLater(
      book.loadBytes(english: false),
      throwsA(isA<FormatException>().having(
        (error) => error.message,
        'message',
        contains('Исходный файл больше недоступен.'),
      )),
    );
    await expectLater(
      book.loadBytes(english: true),
      throwsA(isA<FormatException>().having(
        (error) => error.message,
        'message',
        contains('The source file is no longer readable.'),
      )),
    );
  });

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

  test('offline picker accepts all Kindle aliases and compound formats', () {
    for (final name in ['book.MOBI', 'book.AZW', 'book.AZW3', 'book.AZW8',
        'book.fb2.zip', 'book.fbz', 'book.fb3.zip', 'book.kepub.epub',
        'book.epub2', 'book.epub3', 'book.pdf']) {
      expect(isSupportedInputName(name, localInputExtensions), isTrue, reason: name);
    }
    for (final name in ['book.fb2.zip', 'book.fbz', 'book.fb3.zip',
        'book.epub2', 'book.epub3', 'book.kepub.epub', 'book.AZW8']) {
      expect(isOfflineEngineInput(name), isTrue, reason: name);
    }
    expect(isOfflineEngineInput('book.pdf'), isFalse);
    expect(isEpubInput('book.epub2'), isTrue);
    expect(isEpubInput('book.epub3'), isTrue);
    expect(isEpubInput('book.kepub.epub'), isTrue);
    expect(isEpubInput('book.fb2.zip'), isFalse);
    for (final name in ['book.kfx', 'book.zip', 'book.fb2zip', 'book.fb3zip']) {
      expect(isSupportedInputName(name, localInputExtensions), isFalse, reason: name);
    }
  });

  test('offline searchable PDF route requires PDF, enabled search and supported OCR', () {
    bool accepts(String name, String output, {bool enabled = true, String mode = 'auto', String language = 'rus+eng'}) =>
        canUseLocalSearchablePdf(name, output, searchablePdfOutput: enabled,
            pdfOcrMode: mode, pdfOcrLanguage: language);
    expect(accepts('book.PDF', 'pdf'), isTrue);
    expect(accepts('book.pdf', 'pdf', mode: 'all', language: 'eng'), isTrue);
    expect(accepts('book.pdf', 'pdf', enabled: false), isFalse);
    expect(accepts('book.pdf', 'pdf', mode: 'off'), isFalse);
    expect(accepts('book.pdf', 'pdf', language: 'deu'), isFalse);
    expect(accepts('book.epub', 'pdf'), isFalse);
    expect(accepts('book.pdf', 'epub3'), isFalse);
  });

  testWidgets('queue actions expose descriptive localized accessibility labels', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(MaterialApp(
      home: ConverterHome(initialLanguage: 'ru', initialBooks: [
        SelectedBook('first.txt', Uint8List.fromList([1, 2, 3])),
      ]),
    ));

    final removeMenu = tester.widget<PopupMenuButton<String>>(find.byWidgetPredicate(
      (widget) => widget is PopupMenuButton<String> && widget.tooltip == 'Действия с файлом first.txt',
    ));
    expect(removeMenu.tooltip, 'Действия с файлом first.txt');
    final clearAction = tester.widget<Semantics>(find.byWidgetPredicate(
      (widget) => widget is Semantics && widget.properties.label == 'Очистить очередь файлов',
    ));
    expect(clearAction.properties.button, isTrue);
    expect(clearAction.properties.enabled, isTrue);
    expect(tester.takeException(), isNull);
  });

  testWidgets('app bar overflow menu exposes a localized accessible label', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    for (final language in ['ru', 'en']) {
      await tester.pumpWidget(MaterialApp(
        home: ConverterHome(initialLanguage: language, initialBooks: [
          SelectedBook('first.txt', Uint8List.fromList([1, 2, 3])),
        ]),
      ));
      final expectedTooltip = language == 'ru' ? 'Дополнительные действия' : 'More actions';
      final overflowButton = find.byWidgetPredicate(
        (widget) => widget is PopupMenuButton<String> && widget.tooltip == expectedTooltip,
      );
      expect(overflowButton, findsOneWidget);
      expect(tester.widget<PopupMenuButton<String>>(overflowButton).tooltip, expectedTooltip);

      await tester.tap(overflowButton);
      await tester.pumpAndSettle();
      final clearLabel = language == 'ru' ? 'Очистить список' : 'Clear list';
      final clearItem = find.ancestor(
        of: find.text(clearLabel),
        matching: find.byType(PopupMenuItem<String>),
      );
      expect(clearItem, findsOneWidget);
      expect(tester.widget<PopupMenuItem<String>>(clearItem).enabled, isTrue);
      await tester.pumpWidget(const SizedBox.shrink());
    }
  });

  testWidgets('selected books can be removed individually and cleared', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(MaterialApp(
      home: ConverterHome(initialLanguage: 'ru', initialBooks: [
        SelectedBook('first.txt', Uint8List.fromList([1, 2, 3])),
        SelectedBook('second.epub', Uint8List.fromList([4, 5, 6, 7])),
      ]),
    ));

    expect(find.text('Список файлов (2)'), findsOneWidget);
    expect(find.byWidgetPredicate(
      (widget) => widget is Semantics && widget.container && widget.properties.liveRegion == true && widget.properties.label == 'Файлов в очереди: 2',
    ), findsOneWidget);
    expect(find.text('first.txt'), findsOneWidget);
    expect(find.text('second.epub'), findsOneWidget);
    final firstBookSemantics = tester.widget<Semantics>(find.byWidgetPredicate(
      (widget) => widget is Semantics && widget.properties.label == 'Файл first.txt',
    ));
    expect(firstBookSemantics.container, isTrue);
    expect(firstBookSemantics.explicitChildNodes, isTrue);
    final liveStatus = tester.widget<Semantics>(find.byWidgetPredicate(
      (widget) => widget is Semantics && widget.properties.liveRegion == true && widget.properties.label == 'Готово к конвертации',
    ));
    expect(liveStatus.properties.label, 'Готово к конвертации');

    final removeMenu = find.ancestor(
      of: find.byTooltip('Действия с файлом first.txt'),
      matching: find.byType(PopupMenuButton<String>),
    );
    await tester.ensureVisible(removeMenu);
    await tester.tap(removeMenu);
    await tester.pumpAndSettle();
    await tester.tap(find.text('Удалить файл first.txt'));
    await tester.pumpAndSettle();
    await tester.pumpAndSettle();

    expect(find.text('Список файлов (1)'), findsOneWidget);
    expect(find.byWidgetPredicate(
      (widget) => widget is Semantics && widget.container && widget.properties.liveRegion == true && widget.properties.label == 'Файлов в очереди: 1',
    ), findsOneWidget);
    expect(find.text('first.txt'), findsNothing);
    expect(find.text('second.epub'), findsOneWidget);

    await tester.tap(find.text('Очистить'));
    await tester.pumpAndSettle();

    expect(find.textContaining('Список файлов'), findsNothing);
    expect(find.byWidgetPredicate(
      (widget) => widget is Semantics && widget.container && widget.properties.liveRegion == true && widget.properties.label == 'Файлов в очереди: 0',
    ), findsOneWidget);
    expect(find.textContaining('Добавьте файлы или папку'), findsOneWidget);
  });
  testWidgets('converter is the default tab and settings owns language, theme and server controls', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(MaterialApp(
      home: ConverterHome(key: UniqueKey(), initialLanguage: 'ru'),
    ));

    expect(find.text('Добавить файл'), findsOneWidget);
    expect(find.text('Конвертер'), findsOneWidget);
    final converterSemantics = tester.widget<Semantics>(find.byWidgetPredicate((widget) => widget is Semantics && widget.properties.label == 'Конвертер'));
    expect(converterSemantics.properties.button, isTrue);
    expect(converterSemantics.properties.selected, isTrue);
    final settingsSemantics = tester.widget<Semantics>(find.byWidgetPredicate((widget) => widget is Semantics && widget.properties.label == 'Настройки'));
    expect(settingsSemantics.properties.button, isTrue);
    expect(settingsSemantics.properties.selected, isFalse);
    expect(find.text('Конвертировать (0)'), findsOneWidget);
    expect(find.text('Добавьте файлы или папку'), findsOneWidget);
    expect(find.text('Добавить папку'), findsOneWidget);
    expect(find.byKey(const ValueKey('empty-import-card')), findsOneWidget);
    expect(find.byTooltip('Добавить папку'), findsOneWidget);
    expect(find.byIcon(Icons.language), findsNothing);

    await tester.tap(find.text('Настройки'));
    await tester.pumpAndSettle();
    expect(tester.widget<Semantics>(find.byWidgetPredicate((widget) => widget is Semantics && widget.properties.label == 'Настройки')).properties.selected, isTrue);
    expect(tester.widget<Semantics>(find.byWidgetPredicate((widget) => widget is Semantics && widget.properties.label == 'Конвертер')).properties.selected, isFalse);

    expect(find.byTooltip('Добавить папку'), findsNothing);
    expect(find.text('Приложение'), findsOneWidget);
    expect(find.text('Сервер'), findsOneWidget);
    expect(find.text('Язык интерфейса'), findsOneWidget);
    expect(find.text('Тема оформления'), findsOneWidget);
    expect(find.text('Ключ API (опционально)'), findsOneWidget);
    await tester.drag(find.byType(ListView).last, const Offset(0, -1000));
    await tester.pumpAndSettle();
    expect(find.text('Профиль по умолчанию'), findsOneWidget);
    expect(find.text('Формат по умолчанию'), findsOneWidget);
    expect(find.text('Сохранять в выбранную папку'), findsOneWidget);
    expect(find.text('Перезаписывать существующие файлы'), findsOneWidget);
    expect(find.text('Открывать результат после конвертации'), findsOneWidget);
    expect(find.text('Добавить файл'), findsNothing);

    await tester.tap(find.text('Конвертер'));
    await tester.pumpAndSettle();
    expect(find.text('Добавить файл'), findsOneWidget);
  });

  testWidgets('image processing sliders announce localized units to screen readers', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(MaterialApp(
      home: ConverterHome(key: UniqueKey(), initialLanguage: 'ru'),
    ));

    await tester.tap(find.text('Доп. настройки'));
    await tester.pumpAndSettle();
    final sliders = tester.widgetList<Slider>(find.byType(Slider)).toList();
    expect(sliders, hasLength(5));
    expect(sliders[0].semanticFormatterCallback!(125), 'Яркость: 125 процентов');
    expect(sliders[1].semanticFormatterCallback!(80), 'Контраст: 80 процентов');
    expect(sliders[2].semanticFormatterCallback!(35), 'Осветление фона: 35 процентов');
    expect(sliders[3].semanticFormatterCallback!(75), 'Качество JPEG: 75 процентов');
    expect(sliders[4].semanticFormatterCallback!(2048), 'Максимальная сторона изображения: 2048 пикселей');
    expect(tester.takeException(), isNull);
  });

  testWidgets('converter and settings remain usable on compact phone widths', (tester) async {
    for (final size in [const Size(360, 800), const Size(320, 720)]) {
      tester.view.physicalSize = size;
      tester.view.devicePixelRatio = 1;
      await tester.pumpWidget(MaterialApp(
        home: ConverterHome(key: UniqueKey(), initialLanguage: 'ru'),
      ));
      await tester.pumpAndSettle();

      expect(tester.takeException(), isNull);
      expect(find.text('Добавить файл'), findsOneWidget);
      expect(find.text('Конвертировать (0)'), findsOneWidget);

      final settingsTab = find.ancestor(of: find.text('Настройки'), matching: find.byType(InkWell));
      await tester.tap(settingsTab);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.text('Сервер'), findsOneWidget);
      await tester.drag(find.byType(ListView).last, const Offset(0, -1200));
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.text('Профиль по умолчанию'), findsOneWidget);
      expect(find.text('Открывать результат после конвертации'), findsOneWidget);

      final converterTab = find.ancestor(of: find.text('Конвертер'), matching: find.byType(InkWell));
      await tester.tap(converterTab);
      await tester.pumpAndSettle();
      expect(tester.takeException(), isNull);
      expect(find.text('Добавьте файлы или папку'), findsOneWidget);
    }
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
  });

  testWidgets('conversion status details action is disabled when there are no messages', (tester) async {
    tester.view.physicalSize = const Size(900, 1800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    for (final language in ['ru', 'en']) {
      await tester.pumpWidget(MaterialApp(
        home: ConverterHome(initialLanguage: language),
      ));
      final tooltip = language == 'ru' ? 'Состояние конвертации' : 'Conversion status';
      final statusButton = find.ancestor(
        of: find.byTooltip(tooltip),
        matching: find.byType(IconButton),
      );
      expect(statusButton, findsOneWidget);
      expect(tester.widget<IconButton>(statusButton).onPressed, isNull);
      await tester.pumpWidget(const SizedBox.shrink());
    }
  });



}
