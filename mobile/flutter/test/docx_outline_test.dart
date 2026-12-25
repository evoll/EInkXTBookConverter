import 'dart:typed_data';

import 'package:archive/archive.dart';
import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('DOCX inherits custom outlines and honors direct body override', () async {
    const ns = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main';
    final archive = Archive()
      ..add(ArchiveFile.string('[Content_Types].xml', '<Types/>'))
      ..add(ArchiveFile.string('word/styles.xml', '''
        <w:styles xmlns:w="$ns">
          <w:style w:type="paragraph" w:styleId="Base"><w:pPr><w:outlineLvl w:val="2"/></w:pPr></w:style>
          <w:style w:type="paragraph" w:styleId="Custom"><w:basedOn w:val="Base"/></w:style>
          <w:style w:type="paragraph" w:styleId="Cycle"><w:basedOn w:val="Cycle"/></w:style>
        </w:styles>'''))
      ..add(ArchiveFile.string('word/document.xml', '''
        <w:document xmlns:w="$ns"><w:body>
          <w:p><w:pPr><w:pStyle w:val="Custom"/></w:pPr><w:r><w:t>Chapter</w:t></w:r></w:p>
          <w:p><w:pPr><w:pStyle w:val="Custom"/><w:outlineLvl w:val="9"/></w:pPr><w:r><w:t>Body</w:t></w:r></w:p>
          <w:p><w:pPr><w:pStyle w:val="Cycle"/></w:pPr><w:r><w:t>Tail</w:t></w:r></w:p>
        </w:body></w:document>'''));
    final result = await const ConversionService().convert(
      fileName: 'styles.docx', input: Uint8List.fromList(ZipEncoder().encodeBytes(archive)), outputFormat: 'epub');
    final epub = ZipDecoder().decodeBytes(result.bytes);
    final chapters = epub.files.where((f) => f.name.endsWith('.xhtml'))
        .map((f) => String.fromCharCodes(f.content as List<int>)).join();
    expect(chapters, contains('Chapter'));
    expect(chapters, contains('Body'));
    expect(chapters, contains('Tail'));
    expect(chapters, contains(RegExp(r'<h3[^>]*>Chapter</h3>')));
  });
}
