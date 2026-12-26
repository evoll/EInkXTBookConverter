import 'dart:convert';
import 'dart:typed_data';

import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:einkxt_book_converter/mobi_reader.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:archive/archive.dart';

Uint8List mobiFixture({int compression = 1, int encryption = 0, int version = 6}) {
  final text = utf8.encode('<html><body><h1>Глава</h1><p>Проверка текста.</p></body></html>');
  final title = utf8.encode('Книга');
  final header = Uint8List(248 + title.length);
  final h = ByteData.sublistView(header);
  h.setUint16(0, compression);
  h.setUint32(4, text.length);
  h.setUint16(8, 1);
  h.setUint16(12, encryption);
  header.setRange(16, 20, ascii.encode('MOBI'));
  h.setUint32(20, 232);
  h.setUint32(24, 2);
  h.setUint32(28, 65001);
  h.setUint32(36, version);
  h.setUint32(0x54, 248);
  h.setUint32(0x58, title.length);
  h.setUint32(0x6c, 0xffffffff);
  header.setRange(248, header.length, title);
  const start = 94;
  final result = Uint8List(start + header.length + text.length);
  result.setRange(60, 68, ascii.encode('BOOKMOBI'));
  final p = ByteData.sublistView(result);
  p.setUint16(76, 2);
  p.setUint32(78, start);
  p.setUint32(86, start + header.length);
  result.setRange(start, start + header.length, header);
  result.setRange(start + header.length, result.length, text);
  return result;
}

void main() {
  test('reads MOBI6 metadata and converts locally to EPUB and text', () async {
    final bytes = mobiFixture();
    final source = readMobi6(bytes);
    expect(source.title, 'Книга');
    expect(source.html, contains('Проверка текста.'));
    const service = ConversionService();
    final text = await service.convert(fileName: 'book.mobi', input: bytes, outputFormat: 'txt');
    expect(utf8.decode(text.bytes), contains('Проверка текста.'));
    final epub = await service.convert(fileName: 'book.azw', input: bytes, outputFormat: 'epub');
    final restored = await service.convert(fileName: epub.fileName, input: epub.bytes, outputFormat: 'txt');
    expect(utf8.decode(restored.bytes), contains('Проверка текста.'));
  });

  test('preserves a referenced embedded image in EPUB output', () async {
    final original = mobiFixture();
    final data = ByteData.sublistView(original);
    final oldHeader = data.getUint32(78);
    final oldText = data.getUint32(86);
    final header = Uint8List.fromList(original.sublist(oldHeader, oldText));
    final text = utf8.encode('<html><body><p>Text<img recindex="2" alt="Picture"></p></body></html>');
    final image = base64.decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==');
    final h = ByteData.sublistView(header);
    h.setUint32(4, text.length);
    h.setUint32(0x6c, 2);
    const start = 102;
    final bytes = Uint8List(start + header.length + text.length + image.length);
    bytes.setRange(60, 68, ascii.encode('BOOKMOBI'));
    final table = ByteData.sublistView(bytes);
    table.setUint16(76, 3);
    table.setUint32(78, start);
    table.setUint32(86, start + header.length);
    table.setUint32(94, start + header.length + text.length);
    bytes.setRange(start, start + header.length, header);
    bytes.setRange(start + header.length, start + header.length + text.length, text);
    bytes.setRange(start + header.length + text.length, bytes.length, image);
    expect(readMobi6(bytes).images[2], isNotNull);
    final result = await const ConversionService().convert(fileName: 'book.mobi', input: bytes, outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(result.bytes);
    expect(archive.files.any((entry) => entry.name.toLowerCase().endsWith('.png')), isTrue);
  });

  test('rejects DRM, KF8, unsupported compression and invalid record offsets', () {
    expect(() => readMobi6(mobiFixture(encryption: 1)), throwsFormatException);
    expect(() => readMobi6(mobiFixture(version: 8)), throwsFormatException);
    expect(() => readMobi6(mobiFixture(compression: 17480)), throwsFormatException);
    final invalid = mobiFixture();
    ByteData.sublistView(invalid).setUint32(78, 4);
    expect(() => readMobi6(invalid), throwsFormatException);
  });

  test('decodes PalmDOC overlapping references', () {
    final fixture = mobiFixture(compression: 2);
    final data = ByteData.sublistView(fixture);
    final start = data.getUint32(86);
    // ASCII A followed by a distance-one, length-three back-reference.
    final small = Uint8List.fromList([...fixture.sublist(0, start), 65, 0x80, 0x0b]);
    ByteData.sublistView(small).setUint32(data.getUint32(78) + 4, 4);
    expect(readMobi6(small).html, 'AAAA');
  });
}
