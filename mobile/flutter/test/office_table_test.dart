import 'dart:convert';
import 'dart:typed_data';

import 'package:archive/archive.dart';
import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:flutter_test/flutter_test.dart';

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
        }
      } else {
        final text = utf8.decode(result.bytes);
        expect(text, contains('Nested'));
        expect(text, isNot(contains('EINKXT_TABLE:')));
      }
    }
  });
}
