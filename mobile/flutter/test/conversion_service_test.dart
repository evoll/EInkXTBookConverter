import 'dart:convert';
import 'dart:typed_data';
import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  const service = ConversionService();

  test('converts UTF-8 text paragraphs to FB2 and preserves Cyrillic', () async {
    final source = Uint8List.fromList(utf8.encode('Первая глава.\n\nВторая глава.'));
    final result = await service.convert(fileName: 'Книга.txt', input: source, outputFormat: 'fb2');
    final xml = utf8.decode(result.bytes);
    expect(result.fileName, 'Книга.fb2');
    expect(xml, contains('Первая глава.'));
    expect(xml, contains('Вторая глава.'));
    expect(xml, contains('Книга'));
  });

  test('decodes Windows-1251 Russian TXT without replacement characters', () async {
    final source = Uint8List.fromList([0xCF, 0xF0, 0xE8, 0xE2, 0xE5, 0xF2]);
    final result = await service.convert(fileName: 'legacy.txt', input: source, outputFormat: 'fb2');
    final xml = utf8.decode(result.bytes);
    expect(xml, contains('Привет'));
    expect(xml, isNot(contains('�')));
  });

  test('decodes UTF-16 little-endian BOM and joins wrapped lines inside paragraphs', () async {
    final units = 'Первая строка\nпродолжение. 🙂\n\nВторой абзац.'.codeUnits;
    final bytes = <int>[0xFF, 0xFE];
    for (final unit in units) {
      bytes..add(unit & 0xFF)..add((unit >> 8) & 0xFF);
    }
    final result = await service.convert(
      fileName: 'utf16.txt', input: Uint8List.fromList(bytes), outputFormat: 'fb2');
    final xml = utf8.decode(result.bytes);
    expect(xml, contains('Первая строка продолжение. 🙂'));
    expect(xml, contains('Второй абзац.'));
    expect(xml, isNot(contains('Первая строка\nпродолжение.')));
  });

  test('decodes UTF-8 BOM and UTF-32 big-endian BOM', () async {
    final utf8Bytes = Uint8List.fromList([0xEF, 0xBB, 0xBF, ...utf8.encode('Книга')]);
    final utf8Result = await service.convert(
      fileName: 'bom.txt', input: utf8Bytes, outputFormat: 'fb2');
    expect(utf8.decode(utf8Result.bytes), contains('Книга'));

    final utf32Bytes = <int>[0x00, 0x00, 0xFE, 0xFF];
    for (final point in 'Тест'.runes) {
      utf32Bytes
        ..add((point >> 24) & 0xFF)
        ..add((point >> 16) & 0xFF)
        ..add((point >> 8) & 0xFF)
        ..add(point & 0xFF);
    }
    final utf32Result = await service.convert(
      fileName: 'utf32.txt', input: Uint8List.fromList(utf32Bytes), outputFormat: 'fb2');
    expect(utf8.decode(utf32Result.bytes), contains('Тест'));
  });

  test('parses Markdown headings, inline formatting, links, lists, quotes and tables', () async {
    const markdown = '# Пример книги\n\n'
        'Вводный **жирный** текст и [ссылка](https://example.com).\n\n'
        '- Первый пункт\n- Второй пункт\n\n'
        '> Цитата\n\n'
        '| A | B |\n|---|---|\n| X | Y |';
    final result = await service.convert(
      fileName: 'source.md', input: Uint8List.fromList(utf8.encode(markdown)), outputFormat: 'fb2');
    final xml = utf8.decode(result.bytes);
    expect(xml, contains('<book-title>Пример книги</book-title>'));
    expect(xml, contains('Вводный жирный текст и ссылка.'));
    expect(xml, contains('Первый пункт'));
    expect(xml, contains('Второй пункт'));
    expect(xml, contains('Цитата'));
    expect(xml, contains('X | Y'));
    expect(xml, isNot(contains('**жирный**')));
  });

  test('preserves fenced code and image alternative text on Markdown import', () async {
    final fence = String.fromCharCode(96) * 3;
    final markdown = '# Иллюстрация и код\n\n'
        '![Схема устройства](https://example.com/device.png)\n\n'
        '$fence dart\n'
        'void main() {\n'
        '  print("Привет");\n'
        '}\n'
        '$fence';
    final result = await service.convert(
      fileName: 'details.md',
      input: Uint8List.fromList(utf8.encode(markdown)),
      outputFormat: 'fb2',
    );
    final xml = utf8.decode(result.bytes);
    expect(xml, contains('Схема устройства'));
    expect(xml, contains('void main() {'));
    expect(xml, contains('print(&quot;Привет&quot;);'));
    expect(xml, isNot(contains('&amp;quot;')));
    expect(xml, isNot(contains('https://example.com/device.png')));
  });

  test('keeps nested Markdown list items as separate paragraphs', () async {
    const markdown = '- Родительский пункт\n'
        '  - Вложенный первый\n'
        '  - Вложенный второй\n'
        '- Следующий пункт';
    final result = await service.convert(
      fileName: 'lists.md',
      input: Uint8List.fromList(utf8.encode(markdown)),
      outputFormat: 'fb2',
    );
    final xml = utf8.decode(result.bytes);
    expect(xml, contains('Родительский пункт'));
    expect(xml, contains('Вложенный первый'));
    expect(xml, contains('Вложенный второй'));
    expect(xml, contains('Следующий пункт'));
    expect(xml, isNot(contains('Родительский пункт Вложенный первый')));
  });

  test('preserves Markdown source markup when converting Markdown to Markdown', () async {
    const markdown = '# Заголовок\n\nТекст с **выделением** и кодом.\n';
    final result = await service.convert(
      fileName: 'source.markdown', input: Uint8List.fromList(utf8.encode(markdown)), outputFormat: 'md');
    expect(utf8.decode(result.bytes), markdown);
    expect(result.fileName, 'source.md');
  });

  test('extracts FB2 content only from the main body and reads title-info author', () async {
    const fb2 = '<?xml version="1.0"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
        '<description><title-info><book-title>Основная книга</book-title>'
        '<author><first-name>Иван</first-name><last-name>Петров</last-name></author>'
        '<annotation><p>Текст аннотации не должен попасть в книгу.</p></annotation>'
        '</title-info></description>'
        '<body><section><title><p>Глава первая</p></title><p>Основной текст.</p></section></body>'
        '<body name="notes"><section><p>Сноска не должна дублироваться.</p></section></body>'
        '</FictionBook>';
    final result = await service.convert(
      fileName: 'source.fb2', input: Uint8List.fromList(utf8.encode(fb2)), outputFormat: 'md');
    final markdown = utf8.decode(result.bytes);
    expect(markdown, contains('# Основная книга'));
    expect(markdown, contains('Автор: Иван Петров'));
    expect(markdown, contains('Глава первая'));
    expect(markdown, contains('Основной текст.'));
    expect(markdown, isNot(contains('Текст аннотации')));
    expect(markdown, isNot(contains('Сноска не должна')));
  });

  test('decodes UTF-16 big-endian and UTF-32 little-endian BOMs', () async {
    final utf16 = <int>[0xFE, 0xFF];
    for (final unit in 'BE текст'.codeUnits) {
      utf16..add((unit >> 8) & 0xFF)..add(unit & 0xFF);
    }
    final utf16Result = await service.convert(
      fileName: 'utf16be.txt', input: Uint8List.fromList(utf16), outputFormat: 'fb2');
    expect(utf8.decode(utf16Result.bytes), contains('BE текст'));

    final utf32 = <int>[0xFF, 0xFE, 0x00, 0x00];
    for (final point in 'LE тест'.runes) {
      utf32
        ..add(point & 0xFF)
        ..add((point >> 8) & 0xFF)
        ..add((point >> 16) & 0xFF)
        ..add((point >> 24) & 0xFF);
    }
    final utf32Result = await service.convert(
      fileName: 'utf32le.txt', input: Uint8List.fromList(utf32), outputFormat: 'fb2');
    expect(utf8.decode(utf32Result.bytes), contains('LE тест'));
  });

  test('rejects malformed UTF-16 surrogate pairs', () async {
    final invalid = Uint8List.fromList([0xFF, 0xFE, 0x00, 0xD8, 0x41, 0x00]);
    await expectLater(
      service.convert(fileName: 'invalid.txt', input: invalid, outputFormat: 'fb2'),
      throwsFormatException,
    );
  });

  test('imports FB2 paragraphs and exports Markdown', () async {
    const fb2 = '<?xml version="1.0"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
        '<description><title-info><book-title>Тест</book-title></title-info></description>'
        '<body><section><p>Первый абзац</p><p>Второй абзац</p></section></body></FictionBook>';
    final result = await service.convert(
      fileName: 'source.fb2', input: Uint8List.fromList(utf8.encode(fb2)), outputFormat: 'md');
    final markdown = utf8.decode(result.bytes);
    expect(markdown, contains('# Тест'));
    expect(markdown, contains('Первый абзац'));
    expect(markdown, contains('Второй абзац'));
  });

  test('rejects formats that are not implemented instead of faking conversion', () async {
    expect(
      () => service.convert(fileName: 'book.epub', input: Uint8List(0), outputFormat: 'fb2'),
      throwsFormatException,
    );
  });
}
