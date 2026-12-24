import 'dart:convert';
import 'dart:typed_data';

import 'package:archive/archive.dart';
import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:xml/xml.dart';

void main() {
  test('DOCX nested tables and merged cells survive EPUB and DOCX exports', () async {
    const xml = '''<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
    <w:body><w:tbl><w:tr><w:tc><w:tcPr><w:gridSpan w:val="2"/><w:vMerge w:val="restart"/></w:tcPr>
    <w:p><w:r><w:t>Outer</w:t></w:r></w:p><w:tbl><w:tr><w:tc><w:p><w:r><w:t>Nested</w:t></w:r></w:p></w:tc></w:tr></w:tbl><w:p/>
    </w:tc></w:tr><w:tr><w:tc><w:tcPr><w:gridSpan w:val="2"/><w:vMerge/></w:tcPr><w:p/></w:tc>
    <w:tc><w:p><w:r><w:t>Next</w:t></w:r></w:p></w:tc></w:tr></w:tbl></w:body></w:document>''';
    final archive = Archive()
      ..add(ArchiveFile.string('[Content_Types].xml',
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/word/document.xml" '
          'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
          '</Types>'))
      ..add(ArchiveFile.string('word/document.xml', xml));
    final input = Uint8List.fromList(ZipEncoder().encodeBytes(archive));
    const service = ConversionService();
    for (final format in ['epub', 'html', 'docx', 'txt', 'fb2', 'fb3', 'odt', 'rtf']) {
      final result = await service.convert(fileName: 'table.docx', input: input, outputFormat: format);
      if (format == 'epub' || format == 'docx' || format == 'odt' || format == 'fb3') {
        final files = ZipDecoder().decodeBytes(result.bytes, verify: true);
        final text = files.files.where((f) => f.isFile && (f.name.endsWith('.xhtml') ||
            f.name == 'word/document.xml' || f.name == 'content.xml' || f.name == 'fb3/body.xml'))
            .map((f) => utf8.decode(f.content)).join();
        expect(text, contains('Nested'));
        if (format == 'epub') {
          expect(text, contains('colspan="2"'));
          expect(text, contains('rowspan="2"'));
        } else if (format == 'docx') {
          expect(text, contains('<w:gridSpan w:val="2"/>'));
          expect(text, contains('<w:vMerge/>'));
        } else if (format == 'fb3') {
          expect(text, contains('colspan="2"'));
          expect(text, contains('rowspan="2"'));
        }
      } else {
        final text = utf8.decode(result.bytes);
        expect(text, contains('Nested'));
        expect(text, isNot(contains('EINKXT_TABLE:')));
        if (format == 'fb2') {
          final document = XmlDocument.parse(text);
          final cell = document.descendants.whereType<XmlElement>()
              .firstWhere((element) => element.name.local == 'td');
          expect(cell.getAttribute('colspan'), '2');
          expect(cell.getAttribute('rowspan'), '2');
          expect(cell.innerText, contains('Outer Nested'));
        }
      }
    }
  });

  test('FictionBook table spans survive Android reimport and export', () async {
    const source = '''<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">
    <description><title-info><book-title>Table</book-title><lang>en</lang></title-info></description>
    <body><section><title><p>Chapter</p></title><table>
    <tr><th colspan="2" rowspan="2">Merged</th><td>First</td></tr>
    <tr><td>Second</td></tr></table><p>After</p></section></body></FictionBook>''';
    const service = ConversionService();
    for (final format in ['fb2', 'epub', 'docx', 'fb3']) {
      final result = await service.convert(fileName: 'table.fb2',
          input: Uint8List.fromList(utf8.encode(source)), outputFormat: format);
      final text = format == 'fb2' ? utf8.decode(result.bytes) :
          ZipDecoder().decodeBytes(result.bytes, verify: true).files
            .where((f) => f.isFile && (f.name.endsWith('.xhtml') ||
                f.name == 'word/document.xml' || f.name == 'fb3/body.xml'))
            .map((f) => utf8.decode(f.content)).join();
      expect(text, contains('Merged'));
      expect(text, contains('Second'));
      expect(text, contains('After'));
      if (format == 'docx') {
        expect(text, contains('<w:gridSpan w:val="2"/>'));
        expect(text, contains('<w:vMerge/>'));
        expect(text, contains('<w:tblHeader/>'));
        final roundTrip = await service.convert(fileName: 'table.docx', input: result.bytes, outputFormat: 'epub');
        final epub = ZipDecoder().decodeBytes(roundTrip.bytes, verify: true);
        final chapters = epub.files.where((f) => f.isFile && f.name.endsWith('.xhtml'))
            .map((f) => utf8.decode(f.content)).join();
        expect(chapters, contains('<th colspan="2" rowspan="2">'));
      } else {
        expect(text, contains('colspan="2"'));
        expect(text, contains('rowspan="2"'));
        expect(text, contains('<th colspan="2" rowspan="2">'));
      }
    }
  });

  test('FictionBook table links remain readable in Office exports', () async {
    const source = '''<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"
      xmlns:l="http://www.w3.org/1999/xlink">
    <description><title-info><book-title>Links</book-title><lang>en</lang></title-info></description>
    <body><section><table><tr><td><a l:href="https://example.org/book">Source</a></td></tr></table>
    </section></body></FictionBook>''';
    const service = ConversionService();
    for (final format in ['docx', 'odt']) {
      final result = await service.convert(fileName: 'links.fb2',
          input: Uint8List.fromList(utf8.encode(source)), outputFormat: format);
      final files = ZipDecoder().decodeBytes(result.bytes, verify: true);
      final content = files.files.firstWhere((f) =>
          f.name == (format == 'docx' ? 'word/document.xml' : 'content.xml'));
      final text = utf8.decode(content.content);
      expect(text, contains('Source (https://example.org/book)'));
      expect(text, isNot(contains('EINKXT_LINK:')));
    }
  });
}
