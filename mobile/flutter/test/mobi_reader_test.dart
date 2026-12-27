import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:einkxt_book_converter/mobi_reader.dart';
import 'package:einkxt_book_converter/huffcdic.dart';
import 'package:einkxt_book_converter/mobi_writer.dart';
import 'package:einkxt_book_converter/kf8_writer.dart';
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

(Uint8List, Uint8List) huffFixture({bool recursive = false}) {
  final huff = Uint8List(24 + 1024 + 256);
  huff.setRange(0, 4, ascii.encode('HUFF'));
  final h = ByteData.sublistView(huff);
  h.setUint32(8, 24);
  h.setUint32(12, 1048);
  for (var i = 0; i < 256; i++) { h.setUint32(24 + i * 4, (i << 8) | 0x88); }
  final cdic = Uint8List(21);
  cdic.setRange(0, 4, ascii.encode('CDIC'));
  final c = ByteData.sublistView(cdic);
  c.setUint32(4, cdic.length);
  c.setUint32(8, 1);
  c.setUint32(12, 0);
  c.setUint16(16, 2);
  c.setUint16(18, recursive ? 1 : 0x8001);
  cdic[20] = recursive ? 0 : 65;
  return (huff, cdic);
}

void main() {
  test('rejects a truncated KF8 header', () {
    final input = mobiFixture(version: 8);
    expect(isKf8(input), isTrue);
    expect(() => readKf8(input), throwsFormatException);
  });

  test('KF8 navigation uses fragment rows when sequence numbers repeat', () {
    const html = '<html><body><main><p>One</p><p>Two</p></main></body></html>';
    final bytes = writeKf8(html: html, title: 'Book', author: '', language: 'en',
      publisher: '', description: '', identifier: '', subjects: const [], date: '',
      sectionOffsets: [html.indexOf('<p>One'), html.indexOf('<p>Two')],
      sections: const [(label: 'First label', level: 1), (label: 'Second label', level: 2)]);
    final data = ByteData.sublistView(bytes);
    int record(int index) => data.getUint32(78 + index * 8);
    final firstIndex = data.getUint32(record(0) + 248);
    final entryRecord = record(firstIndex + 1);
    final idxt = entryRecord + data.getUint32(entryRecord + 20);
    final row = entryRecord + data.getUint16(idxt + 6);
    var position = row + 2 + bytes[row];
    // Skip the variable-length CNCX label offset and section number (tags 2/3).
    for (var field = 0; field < 2; field++) {
      while ((bytes[position++] & 128) == 0) {}
    }
    expect(bytes[position], 0x81);
    bytes[position] = 0x80; // Second row now has the same sequence number as the first.
    final source = readKf8(bytes);
    expect(source.html, contains('<h1>First label</h1>'));
    expect(source.html, contains('<h2>Second label</h2>'));
  });

  test('KF8 writer encodes local links to position targets across fragments', () {
    const html = '<html><body><main><section><h1>One</h1><p id="ref">Текст '
        '<a href="#сноска">Note</a></p></section>'
        '<section><h2>Two</h2><aside id="сноска"><a href="#ref">Back</a></aside>'
        '<a href="https://example.org/">External</a></section></main></body></html>';
    final bytes = writeKf8(html: html, title: 'Book', author: '', language: 'en',
      publisher: '', description: '', identifier: '', subjects: const [], date: '',
      sectionOffsets: [html.indexOf('<section>'), html.lastIndexOf('<section>')],
      sections: const [(label: 'One', level: 1), (label: 'Two', level: 2)]);
    final raw = latin1.decode(bytes);
    expect(raw, contains('href="kindle:pos:fid:0001:off:'));
    expect(raw, contains('href="kindle:pos:fid:0000:off:'));
    final restored = readKf8(bytes).html;
    expect(restored, contains('href="#${Uri.encodeComponent('сноска')}"'));
    expect(restored, contains('href="#ref"'));
    expect(restored, contains('href="https://example.org/"'));
  });

  test('KF8 reader scopes repeated IDs before merging chapter bodies', () async {
    const html = '<html><body><main><section><h1>One</h1>'
        '<a href="#same" role="doc-noteref">1</a><aside id="same" role="doc-footnote">First note</aside>'
        '</section><section><h2>Two</h2><a href="#same" role="doc-noteref">2</a>'
        '<aside id="same" role="doc-footnote">Second note</aside></section></main></body></html>';
    final bytes = writeKf8(html: html, title: 'Book', author: '', language: 'en',
      publisher: '', description: '', identifier: '', subjects: const [], date: '',
      sectionOffsets: [html.indexOf('<section>'), html.lastIndexOf('<section>')],
      sections: const [(label: 'One', level: 1), (label: 'Two', level: 2)]);
    final restored = readKf8(bytes).html;
    final refs = RegExp(r'href="#([^"]+)"').allMatches(restored).map((m) => m.group(1)!).toList();
    final ids = RegExp(r'<aside id="([^"]+)"').allMatches(restored).map((m) => m.group(1)!).toList();
    expect(ids, hasLength(2));
    expect(ids.toSet(), hasLength(2));
    expect(refs, ids);
    const service = ConversionService();
    final converted = await service.convert(fileName: 'scoped.azw3', input: bytes, outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(converted.bytes, verify: true, throwOnError: true);
    final chapters = archive.files.where((entry) => entry.name.startsWith('EPUB/text/chapter-') &&
        entry.name.endsWith('.xhtml')).map((entry) => utf8.decode(entry.content)).join();
    expect(RegExp('role="doc-noteref"').allMatches(chapters), hasLength(2));
    expect(chapters, contains('First note'));
    expect(chapters, contains('Second note'));
  });

  test('round trips native MOBI and KF8 interoperability fixtures', () async {
    final directory = Platform.environment['EINKXT_MOBI_INTEROP_DIR']!;
    final input = await File('$directory/native.mobi').readAsBytes();
    const service = ConversionService();
    final output = await service.convert(fileName: 'native.mobi', input: input, outputFormat: 'mobi');
    await File('$directory/android.mobi').writeAsBytes(output.bytes);
    final kf8 = await File('$directory/native.azw3').readAsBytes();
    final converted = await service.convert(fileName: 'native.azw3', input: kf8, outputFormat: 'mobi');
    await File('$directory/android-from-kf8.mobi').writeAsBytes(converted.bytes);
    final azw3 = await service.convert(fileName: 'native.mobi', input: input, outputFormat: 'azw3');
    await File('$directory/android.azw3').writeAsBytes(azw3.bytes);
    final chapters = await File('$directory/chapters.azw3').readAsBytes();
    final navigable = await service.convert(fileName: 'chapters.azw3', input: chapters, outputFormat: 'azw3');
    await File('$directory/android-chapters.azw3').writeAsBytes(navigable.bytes);
    final inline = writeKf8(html: '<html><body><h1>Первый</h1><p>Текст</p><h2>Второй</h2></body></html>',
      title: 'Книга', author: '', language: 'ru', publisher: '', description: '',
      identifier: '', subjects: const [], date: '');
    await File('$directory/android-inline.azw3').writeAsBytes(inline);
    const linkedHtml = '<html><body><main><section><h1>One</h1><p id="ref">Текст '
        '<a href="#note">Note</a></p></section><section><h2>Two</h2>'
        '<aside id="note">Сноска <a href="#ref">Back</a></aside></section></main></body></html>';
    final linked = writeKf8(html: linkedHtml, title: 'Book', author: '', language: 'en',
      publisher: '', description: '', identifier: '', subjects: const [], date: '',
      sectionOffsets: [linkedHtml.indexOf('<section>'), linkedHtml.lastIndexOf('<section>')],
      sections: const [(label: 'One', level: 1), (label: 'Two', level: 2)]);
    await File('$directory/android-links.azw3').writeAsBytes(linked);

    final skeletonOnly = readKf8(await File('$directory/skeleton-only.azw3').readAsBytes());
    expect(skeletonOnly.html, contains('Skeleton-only text'));
    expect(skeletonOnly.html, contains('Inserted text'));
    final shared = await File('$directory/shared-images.mobi').readAsBytes();
    final sharedOutput = await service.convert(fileName: 'shared-images.mobi', input: shared, outputFormat: 'mobi');
    await File('$directory/android-shared-images.mobi').writeAsBytes(sharedOutput.bytes);
    final combo = await File('$directory/combo.mobi').readAsBytes();
    final combined = await service.convert(fileName: 'combo.mobi', input: combo, outputFormat: 'mobi');
    await File('$directory/android-from-combo.mobi').writeAsBytes(combined.bytes);
  }, skip: Platform.environment['EINKXT_MOBI_INTEROP_DIR'] == null);

  test('preserves an unreferenced MOBI cover record', () async {
    final image = base64.decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==');
    final bytes = writeMobi6(html: '<html><body><p>Text</p></body></html>', title: 'Book',
      author: '', language: 'en', publisher: '', description: '', identifier: '',
      subjects: const [], date: '', cover: image, coverMediaType: 'image/png');
    expect(readMobi6(bytes).coverIndex, isNotNull);
    final assets = await const ConversionService().inspectBookImages(fileName: 'book.mobi', input: bytes);
    expect(assets.where((asset) => asset.isCover).length, 1);
    expect(assets.first.bytes, image);
  });

  test('resolves relative MOBI image indices after multiple text records', () async {
    final png = base64.decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==');
    final gif = base64.decode('R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==');
    final html = '<html><body><p>${'Текст ' * 2000}</p>'
        '<img src="data:image/png;base64,${base64.encode(png)}"/>'
        '<img src="data:image/gif;base64,${base64.encode(gif)}"/></body></html>';
    final bytes = writeMobi6(html: html, title: 'Book', author: '', language: 'ru',
      publisher: '', description: '', identifier: '', subjects: const [], date: '');
    final source = readMobi6(bytes);
    expect(source.imageStart, greaterThan(2));
    expect(source.html, contains('recindex="1"'));
    expect(source.html, contains('recindex="2"'));
    final assets = await const ConversionService().inspectBookImages(fileName: 'book.mobi', input: bytes);
    expect(assets.map((a) => a.bytes).toList(), [png, gif]);
  });

  test('writes local MOBI6 and AZW with metadata and reads them back', () async {
    const service = ConversionService();
    final input = Uint8List.fromList(utf8.encode('Текст для электронной книги.'));
    for (final format in ['mobi', 'azw']) {
      final result = await service.convert(fileName: 'book.txt', input: input, outputFormat: format,
        metadataEdits: const {'title': 'Название', 'authors': ['Автор'], 'publisher': 'Издатель'});
      expect(result.fileName, 'book.$format');
      final source = readMobi6(result.bytes);
      expect(source.title, 'Название');
      expect(source.author, 'Автор');
      expect(source.publisher, 'Издатель');
      final restored = await service.convert(fileName: result.fileName, input: result.bytes, outputFormat: 'txt');
      expect(utf8.decode(restored.bytes), contains('Текст для электронной книги.'));
    }
  });

  test('writes separate EXTH author records for MOBI6 and KF8', () async {
    const service = ConversionService();
    for (final format in ['mobi', 'azw3']) {
      final output = await service.convert(fileName: 'book.txt',
        input: Uint8List.fromList(utf8.encode('Текст книги.')),
        outputFormat: format, metadataEdits: const {'authors': ['Первый', 'Второй']});
      final bytes = output.bytes, view = ByteData.sublistView(bytes);
      final header = view.getUint32(78);
      final exth = header + 16 + view.getUint32(header + 20);
      var pos = exth + 12;
      final authors = <String>[];
      for (var i = 0; i < view.getUint32(exth + 8); i++) {
        final type = view.getUint32(pos), size = view.getUint32(pos + 4);
        if (type == 100) authors.add(utf8.decode(bytes.sublist(pos + 8, pos + size)));
        pos += size;
      }
      expect(authors, ['Первый', 'Второй']);
      final metadata = await service.inspectBookMetadata(fileName: 'book.$format', input: bytes);
      expect(metadata['authors'], ['Первый', 'Второй']);
    }
  });

  test('preserves multiple EPUB creators when converting to Kindle formats', () async {
    const service = ConversionService();
    final epub = await service.convert(fileName: 'book.txt',
      input: Uint8List.fromList(utf8.encode('Текст книги.')),
      outputFormat: 'epub', metadataEdits: const {'authors': ['Первый', 'Второй']});
    for (final format in ['mobi', 'azw3']) {
      final output = await service.convert(fileName: epub.fileName,
        input: epub.bytes, outputFormat: format);
      final metadata = await service.inspectBookMetadata(fileName: 'book.$format', input: output.bytes);
      expect(metadata['authors'], ['Первый', 'Второй']);
    }
  });

  test('preserves multiple identifiers through EPUB and Kindle formats', () async {
    const service = ConversionService();
    const ids = ['urn:test:one', 'urn:test:two;part'];
    final epub = await service.convert(fileName: 'book.txt',
      input: Uint8List.fromList(utf8.encode('Текст книги.')),
      outputFormat: 'epub', metadataEdits: const {'identifiers': ids});
    for (final format in ['mobi', 'azw3']) {
      final output = await service.convert(fileName: epub.fileName,
        input: epub.bytes, outputFormat: format);
      final metadata = await service.inspectBookMetadata(fileName: 'book.$format', input: output.bytes);
      expect(metadata['identifiers'], ids);
      final restored = await service.convert(fileName: 'book.$format', input: output.bytes, outputFormat: 'epub');
      final restoredMetadata = await service.inspectBookMetadata(fileName: restored.fileName, input: restored.bytes);
      expect(restoredMetadata['identifiers'], ids);
    }
  });


  test('decodes bounded HUFF/CDIC and rejects recursive phrases', () {
    final (huff, cdic) = huffFixture();
    final decoder = HuffCdicDecoder(huff, [cdic]);
    expect(utf8.decode(decoder.decode(Uint8List.fromList([0]), 1)), 'A');
    final (badHuff, badCdic) = huffFixture(recursive: true);
    final recursive = HuffCdicDecoder(badHuff, [badCdic]);
    expect(() => recursive.decode(Uint8List.fromList([0]), 1), throwsFormatException);
    expect(() => HuffCdicDecoder(Uint8List(20), [cdic]), throwsFormatException);
  });

  test('imports HUFF/CDIC text in a MOBI6 package', () {
    final original = mobiFixture(compression: 17480);
    final table = ByteData.sublistView(original);
    final start = table.getUint32(78), textStart = table.getUint32(86);
    final header = Uint8List.fromList(original.sublist(start, textStart));
    final view = ByteData.sublistView(header);
    view.setUint32(4, 1);
    view.setUint32(112, 2);
    view.setUint32(116, 2);
    final (huff, cdic) = huffFixture();
    const first = 110;
    final bytes = Uint8List(first + header.length + 1 + huff.length + cdic.length);
    bytes.setRange(60, 68, ascii.encode('BOOKMOBI'));
    final offsets = ByteData.sublistView(bytes);
    offsets.setUint16(76, 4);
    offsets.setUint32(78, first);
    offsets.setUint32(86, first + header.length);
    offsets.setUint32(94, first + header.length + 1);
    offsets.setUint32(102, first + header.length + 1 + huff.length);
    bytes.setRange(first, first + header.length, header);
    final huffStart = first + header.length + 1;
    bytes.setRange(huffStart, huffStart + huff.length, huff);
    bytes.setRange(huffStart + huff.length, bytes.length, cdic);
    expect(readMobi6(bytes).html, 'A');
  });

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

  test('analyzes the parsed offline MOBI book rather than binary records', () async {
    const service = ConversionService();
    final report = await service.analyzeStructure(fileName: 'book.mobi', input: mobiFixture());
    final reference = await service.analyzeStructure(
      fileName: 'book.html',
      input: Uint8List.fromList(utf8.encode('<html><body><h1>Глава</h1><p>Проверка текста.</p></body></html>')),
    );
    for (final field in ['chapter_count', 'word_count', 'paragraph_count', 'estimated_text_bytes']) {
      expect(report[field], reference[field], reason: field);
    }
    expect(report['word_count'], greaterThan(0));
    await expectLater(service.analyzeStructure(fileName: 'encrypted.mobi',
        input: mobiFixture(encryption: 1)), throwsFormatException);
  });

  test('preserves EXTH metadata in local EPUB conversion', () async {
    final original = mobiFixture();
    final table = ByteData.sublistView(original);
    final start = table.getUint32(78), textStart = table.getUint32(86);
    final fields = <int, String>{100: 'Автор', 101: 'Издатель', 103: 'Описание',
      104: 'urn:test:book', 105: 'История', 106: '2024', 503: 'Название', 524: 'ru'};
    final records = <List<int>>[];
    for (final entry in fields.entries) {
      final value = utf8.encode(entry.value);
      final record = Uint8List(8 + value.length);
      final view = ByteData.sublistView(record);
      view.setUint32(0, entry.key);
      view.setUint32(4, record.length);
      record.setRange(8, record.length, value);
      records.add(record);
    }
    final exth = Uint8List(12 + records.fold<int>(0, (n, r) => n + r.length));
    exth.setRange(0, 4, ascii.encode('EXTH'));
    final exthView = ByteData.sublistView(exth);
    exthView.setUint32(4, exth.length);
    exthView.setUint32(8, records.length);
    var pos = 12;
    for (final record in records) {
      exth.setRange(pos, pos + record.length, record);
      pos += record.length;
    }
    final header = Uint8List.fromList([
      ...original.sublist(start, start + 248), ...exth, ...original.sublist(start + 248, textStart),
    ]);
    ByteData.sublistView(header).setUint32(0x54, 248 + exth.length);
    final bytes = Uint8List.fromList([
      ...original.sublist(0, start), ...header, ...original.sublist(textStart),
    ]);
    ByteData.sublistView(bytes).setUint32(86, start + header.length);
    final source = readMobi6(bytes);
    expect(source.title, 'Название');
    expect(source.author, 'Автор');
    expect(source.publisher, 'Издатель');
    expect(source.description, 'Описание');
    expect(source.identifier, 'urn:test:book');
    expect(source.subjects, ['История']);
    expect(source.date, '2024');
    expect(source.language, 'ru');
    final result = await const ConversionService().convert(fileName: 'book.mobi', input: bytes, outputFormat: 'epub');
    final metadata = await const ConversionService().inspectBookMetadata(fileName: result.fileName, input: result.bytes);
    expect(metadata['publisher'], 'Издатель');
    expect(metadata['identifiers'], contains('urn:test:book'));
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
    final small = Uint8List.fromList([...fixture.sublist(0, start), 65, 0x80, 0x08]);
    ByteData.sublistView(small).setUint32(data.getUint32(78) + 4, 4);
    expect(readMobi6(small).html, 'AAAA');
  });
}
