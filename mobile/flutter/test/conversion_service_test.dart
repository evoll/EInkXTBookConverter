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
