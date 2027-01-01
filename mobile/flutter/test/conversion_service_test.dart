import 'dart:convert';
import 'dart:typed_data';
import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:einkxt_book_converter/raster_tone.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:archive/archive.dart';
import 'package:image/image.dart' as img;
import 'package:xml/xml.dart';

Uint8List _testEpub({String chapterOne = 'Первая глава.', String chapterTwo = 'Вторая глава.', String? extraName, bool withNavigation = false, bool withFootnotes = false, bool withBrokenResource = false, bool withBrokenManifestResource = false, bool withBrokenSrcset = false, bool withImage = false, bool coverOnly = false, bool withExternalImage = false, bool omitSecondChapter = false, bool withInternalHeading = false, String? listMarkup, Uint8List? imageBytes}) {
  final archive = Archive();
  final mime = utf8.encode('application/epub+zip');
  archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
  archive.add(ArchiveFile.string('META-INF/container.xml',
      '<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
      '<rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'));
  archive.add(ArchiveFile.string('OEBPS/package.opf',
      '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" '
      'xmlns:dc="http://purl.org/dc/elements/1.1/" version="3.0" unique-identifier="pub-id">'
      '<metadata><dc:identifier id="pub-id">urn:test:book-001</dc:identifier>'
      '<dc:title>Книга EPUB</dc:title><dc:creator>Автор EPUB</dc:creator>'
      '<dc:description>Описание книги</dc:description><dc:publisher>Издательство EPUB</dc:publisher>'
      '<dc:subject>Фантастика</dc:subject><dc:subject>Приключения</dc:subject>'
      '<dc:date>2024-06-15</dc:date><dc:rights>All rights reserved</dc:rights>'
      '<dc:language>ru</dc:language></metadata>'
      '<manifest><item id="one" href="text/one.xhtml" media-type="application/xhtml+xml"/>'
      '<item id="two" href="text/two.xhtml" media-type="application/xhtml+xml"/>'
      '${coverOnly ? '<item id="front-art" href="images/pixel.png" media-type="image/png" properties="cover-image"/>' : withImage ? '<item id="image" href="images/pixel.png" media-type="image/png"/>' : ''}'
      '${withBrokenManifestResource ? '<item id="missing-resource" href="images/missing.png" media-type="image/png"/>' : ''}'
      '${withNavigation ? '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>' : ''}</manifest>'
      '<spine><itemref idref="one"/><itemref idref="two"/></spine></package>'));
  archive.add(ArchiveFile.string('OEBPS/text/one.xhtml',
      '<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><body><h1>Глава A</h1>'
      '<p>$chapterOne${withImage ? '<img src="../images/pixel.png" alt="Иллюстрация"/> После изображения.' : ''}'
      '${withExternalImage ? '<img src="https://example.org/pixel.png" alt="Внешняя иллюстрация"/>' : ''}'
      '${withBrokenResource ? '<img src="../images/missing.png" alt="Повреждённая ссылка"/>' : ''}'
      '${withBrokenSrcset ? '<img srcset="data:image/png;base64,AAAA 1x, ../images/missing.png 2x" alt="Srcset"/>' : ''}</p>'
      '<ul><li>Пункт A<ul><li>Вложенный A</li></ul></li></ul>'
      '${listMarkup ?? ''}'
      '${withFootnotes ? '<p><a epub:type="noteref" id="ref-1" href="#note-1">1</a></p><a href="#legacy-anchor">Legacy anchor</a><a name="legacy-anchor"></a><aside epub:type="footnote" id="note-1"><p>Текст сноски</p><a epub:type="backlink" href="#ref-1">Назад</a></aside>' : ''}'
      '${withInternalHeading ? '<section><h2>Глава A2</h2><p>Вторая часть главы.</p></section>' : ''}'
      '</body></html>'));
  if (!omitSecondChapter) {
    archive.add(ArchiveFile.string('OEBPS/text/two.xhtml',
        '<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><h2>Глава B</h2>'
        '<p>$chapterTwo</p></body></html>'));
  }
  if (withBrokenResource) {
    archive.add(ArchiveFile.string('OEBPS/assets/missing.png', 'placeholder image payload'));
  }
  if (withImage || coverOnly) {
    final pixel = imageBytes ?? base64.decode(
      'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l3sAAAAASUVORK5CYII=',
    );
    archive.add(ArchiveFile('OEBPS/images/pixel.png', pixel.length, pixel));
  }
  if (withNavigation) {
    archive.add(ArchiveFile.string('OEBPS/nav.xhtml',
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<body><nav epub:type="toc" id="toc"><ol>'
        '<li><a href="https://example.org/appendix">Внешнее приложение</a></li>'
        '<li><a href="#frontmatter">Вступление</a></li>'
        '<li><a href="text/one.xhtml#start">Глава A</a>'
        '<ol><li><a href="text/two.xhtml#part">Глава B</a></li></ol></li>'
        '<li><a href="mailto:editor@example.org">Связаться с редактором</a></li>'
        '</ol></nav></body></html>'));
  }
  if (extraName != null) archive.add(ArchiveFile.string(extraName, 'bad'));
  return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
}


Uint8List _crossSpineNotesEpub({bool wrongBacklink = false}) {
  final archive = Archive();
  final mime = utf8.encode('application/epub+zip');
  archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
  archive.add(ArchiveFile.string('META-INF/container.xml',
      '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
      '<rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'));
  archive.add(ArchiveFile.string('OEBPS/package.opf',
      '<package xmlns="http://www.idpf.org/2007/opf" version="3.0"><manifest>'
      '<item id="a" href="a.xhtml" media-type="application/xhtml+xml"/>'
      '<item id="b" href="b.xhtml" media-type="application/xhtml+xml"/>'
      '</manifest><spine><itemref idref="a"/><itemref idref="b"/></spine></package>'));
  for (final (name, other) in [('a', 'b'), ('b', 'a')]) {
    final back = wrongBacklink && name == 'b' ? name : other;
    archive.add(ArchiveFile.string('OEBPS/$name.xhtml',
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><body>'
        '<a id="ref" epub:type="noteref" href="$other.xhtml#note">1</a>'
        '<aside id="note" epub:type="footnote"><a epub:type="backlink" href="$back.xhtml#ref">Back</a></aside>'
        '</body></html>'));
  }
  return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
}


Uint8List _testFb3({bool withImage = false, bool withCover = false, bool typedImage = false,
    bool unsafeBodyTarget = false, bool duplicateBook = false,
    bool duplicateBody = false, String? extraName}) {
  final archive = Archive();
  archive.add(ArchiveFile.string('[Content_Types].xml',
      '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/fb3/description.xml" ContentType="application/fb3-description+xml"/>'
      '<Override PartName="/fb3/body.xml" ContentType="application/fb3-body+xml"/>'
      '${typedImage ? '<Override PartName="/fb3/img/pixel.bin" ContentType="image/png"/>' : ''}'
      '</Types>'));
  archive.add(ArchiveFile.string('_rels/.rels',
      '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="book" Type="http://www.fictionbook.org/FictionBook3/relationships/Book" Target="fb3/description.xml"/>'
      '${duplicateBook ? '<Relationship Id="other" Type="http://www.fictionbook.org/FictionBook3/relationships/Book" Target="fb3/description.xml"/>' : ''}'
      '</Relationships>'));
  archive.add(ArchiveFile.string('fb3/description.xml',
      '<?xml version="1.0"?><fb3-description xmlns="http://www.fictionbook.org/FictionBook3/description" version="1.0">'
      '<title><main>FB3 тестовая книга</main></title>'
      '<fb3-relations><subject id="author-1" link="author"><title><main>Автор FB3</main></title>'
      '<first-name>Автор</first-name><last-name>FB3</last-name></subject>'
      '${withCover ? '<object id="image1" link="cover"/>' : ''}</fb3-relations>'
      '<fb3-classification><subject>Фантастика</subject></fb3-classification>'
      '<lang>ru</lang><annotation><p>Описание FB3.</p></annotation>'
      '<written><date value="2024-01-02">2024-01-02</date></written>'
      '<paper-publish-info><title>Издательство FB3</title></paper-publish-info>'
      '<document-info id="urn:fb3:test-001"/></fb3-description>'));
  archive.add(ArchiveFile.string('fb3/body.xml',
      '<?xml version="1.0"?><fb3-body xmlns="http://www.fictionbook.org/FictionBook3/body">'
      '<section><title><p>Глава FB3</p></title><p>Текст FB3 для проверки.</p>'
      '${withImage ? '<p><img src="image1" alt="Иллюстрация FB3"/></p>' : ''}'
      '</section></fb3-body>'));
  archive.add(ArchiveFile.string('fb3/_rels/description.xml.rels',
      '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="body" Type="http://www.fictionbook.org/FictionBook3/relationships/body" '
      'Target="${unsafeBodyTarget ? '../../escape.xml' : 'body.xml'}"/>'
      '${duplicateBody ? '<Relationship Id="other" Type="http://www.fictionbook.org/FictionBook3/relationships/body" Target="body.xml"/>' : ''}'
      '</Relationships>'));
  archive.add(ArchiveFile.string('fb3/_rels/body.xml.rels',
      '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '${withImage || withCover ? '<Relationship Id="image1" Type="http://www.fictionbook.org/FictionBook3/relationships/image" Target="/fb3/img/pixel.${typedImage ? 'bin' : 'png'}"/>' : ''}'
      '</Relationships>'));
  if (withImage || withCover) {
    final pixel = Uint8List.fromList(img.encodePng(img.Image(width: 1, height: 1)));
    archive.add(ArchiveFile('fb3/img/pixel.${typedImage ? 'bin' : 'png'}', pixel.length, pixel));
  }
  if (extraName != null) archive.add(ArchiveFile.string(extraName, 'unsafe'));
  return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
}

Uint8List _testDocx({
  String extraName = '',
  bool withImage = false,
  bool withSecondImage = false,
  bool duplicateRelationshipId = false,
  bool conflictingImageContentType = false,
  bool withNotes = false,
  String imageContentType = 'image/png',
  Uint8List? imageBytes,
  Uint8List? secondImageBytes,
}) {
  final archive = Archive();
  archive.add(ArchiveFile.string('[Content_Types].xml',
      '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '${withImage ? '<Default Extension="png" ContentType="$imageContentType"/>${conflictingImageContentType ? '<Default Extension="png" ContentType="image/jpeg"/>' : ''}' : ''}'
      '${withNotes ? '<Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/><Override PartName="/word/endnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.endnotes+xml"/>' : ''}'
      '</Types>'));
  archive.add(ArchiveFile.string('word/document.xml',
      '<?xml version="1.0"?>'
      '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
      '<w:body>'
      '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Первая глава</w:t></w:r></w:p>'
      '<w:p><w:r><w:t>Первый </w:t></w:r>${withNotes ? '<w:r><w:footnoteReference w:id="7"/></w:r><w:r><w:t> повтор </w:t><w:endnoteReference w:id="3"/><w:t> и ещё </w:t><w:footnoteReference w:id="7"/></w:r>' : ''}<w:hyperlink><w:r><w:t>абзац</w:t></w:r></w:hyperlink><w:r><w:tab/><w:br/><w:t>Продолжение.</w:t></w:r></w:p>'
      '${withImage ? '<w:p><w:r><w:drawing><wp:inline><wp:docPr id="1" name="test-image" descr="Рисунок DOCX"/><a:graphic><a:graphicData><a:blip r:embed="rIdImage1"/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>' : ''}'
      '${withSecondImage ? '<w:p><w:r><w:drawing><wp:inline><wp:docPr id="2" name="second-image" descr="Второй рисунок DOCX"/><a:graphic><a:graphicData><a:blip r:embed="rIdImage2"/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>' : ''}'
      '<w:p><w:pPr><w:pStyle w:val="Heading2"/></w:pPr><w:r><w:t>Подраздел 1.1</w:t></w:r></w:p>'
      '<w:p><w:r><w:t>Текст подраздела.</w:t></w:r></w:p>'
      '<w:p><w:pPr><w:pStyle w:val="Heading3"/></w:pPr><w:r><w:t>Подраздел 1.1.1</w:t></w:r></w:p>'
      '<w:p><w:r><w:t>Текст вложенного подраздела.</w:t></w:r></w:p>'
      '<w:p><w:pPr><w:pStyle w:val="Heading9"/></w:pPr><w:r><w:t>Глубокий раздел</w:t></w:r></w:p>'
      '<w:p><w:r><w:t>Текст глубокого раздела.</w:t></w:r></w:p>'
      '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr><w:r><w:t>Пункт списка</w:t></w:r></w:p>'
      '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Вторая глава</w:t></w:r></w:p>'
      '<w:p><w:r><w:t>Второй абзац.</w:t></w:r></w:p>'
      '<w:sectPr/></w:body></w:document>'));
  archive.add(ArchiveFile.string('docProps/core.xml',
      '<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
      'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/">'
      '<dc:title>DOCX книга</dc:title><dc:creator>Автор DOCX</dc:creator><dc:language>ru-RU</dc:language>'
      '<dc:description>Описание DOCX</dc:description><dc:publisher>Издательство DOCX</dc:publisher>'
      '<dc:subject>Фантастика, Приключения</dc:subject><cp:keywords>Роман</cp:keywords>'
      '<dc:identifier>urn:docx:001</dc:identifier><dcterms:created>2021-11-12</dcterms:created>'
      '<dc:rights>Rights DOCX</dc:rights></cp:coreProperties>'));
  if (withImage || withNotes) {
    archive.add(ArchiveFile.string(
      'word/_rels/document.xml.rels',
      '<?xml version="1.0"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '${withImage ? '<Relationship Id="rIdImage1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/>' : ''}'
      '${withSecondImage ? '<Relationship Id="rIdImage2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image2.png"/>' : ''}'
      '${duplicateRelationshipId ? '<Relationship Id="rIdImage1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/>' : ''}'
      '${withNotes ? '<Relationship Id="rIdFootnotes" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/><Relationship Id="rIdEndnotes" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/endnotes" Target="endnotes.xml"/>' : ''}'
      '</Relationships>',
    ));
    if (withImage) {
      final bytes = imageBytes ?? Uint8List.fromList(img.encodePng(img.Image(width: 2, height: 2)));
      archive.add(ArchiveFile('word/media/image1.png', bytes.length, bytes));
    }
    if (withSecondImage) {
      final second = secondImageBytes ?? Uint8List.fromList(img.encodePng(img.Image(width: 2, height: 2)));
      archive.add(ArchiveFile('word/media/image2.png', second.length, second));
    }
    if (withNotes) {
      archive.add(ArchiveFile.string('word/footnotes.xml',
          '<?xml version="1.0"?><w:footnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
          '<w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>'
          '<w:footnote w:id="7"><w:p><w:r><w:t>Текст сноски 1.</w:t></w:r></w:p></w:footnote>'
          '</w:footnotes>'));
      archive.add(ArchiveFile.string('word/endnotes.xml',
          '<?xml version="1.0"?><w:endnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
          '<w:endnote w:id="3"><w:p><w:r><w:t>Текст концевой сноски.</w:t></w:r></w:p></w:endnote>'
          '</w:endnotes>'));
    }
  }
  if (extraName.isNotEmpty) archive.add(ArchiveFile.string(extraName, 'bad'));
  return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
}

Uint8List _testDocxWithCompositeNumbering({bool legal = false}) {
  final source = ZipDecoder().decodeBytes(_testDocx());
  final archive = Archive();
  const originalList =
      '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
      '<w:r><w:t>Пункт списка</w:t></w:r></w:p>';
  const compositeLists =
      '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
      '<w:r><w:t>Top level one</w:t></w:r></w:p>'
      '<w:p><w:pPr><w:numPr><w:ilvl w:val="1"/><w:numId w:val="1"/></w:numPr></w:pPr>'
      '<w:r><w:t>Nested one</w:t></w:r></w:p>'
      '<w:p><w:pPr><w:numPr><w:ilvl w:val="1"/><w:numId w:val="1"/></w:numPr></w:pPr>'
      '<w:r><w:t>Nested two</w:t></w:r></w:p>'
      '<w:p><w:pPr><w:numPr><w:ilvl w:val="2"/><w:numId w:val="1"/></w:numPr></w:pPr>'
      '<w:r><w:t>Third level one</w:t></w:r></w:p>'
      '<w:p><w:pPr><w:numPr><w:ilvl w:val="2"/><w:numId w:val="1"/></w:numPr></w:pPr>'
      '<w:r><w:t>Third level two</w:t></w:r></w:p>'
      '<w:p><w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr></w:pPr>'
      '<w:r><w:t>Top level two</w:t></w:r></w:p>';
  for (final entry in source.files) {
    if (entry.name == 'word/document.xml') {
      final document = utf8.decode(entry.content);
      archive.add(ArchiveFile.string(
        entry.name,
        document.replaceFirst(originalList, compositeLists),
      ));
    } else if (entry.name == '[Content_Types].xml') {
      final types = utf8.decode(entry.content).replaceFirst(
        '</Types>',
        '<Override PartName="/word/numbering.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
        '</Types>',
      );
      archive.add(ArchiveFile.string(entry.name, types));
    } else {
      archive.add(ArchiveFile(entry.name, entry.size, entry.content));
    }
  }
  archive.add(ArchiveFile.string(
    'word/_rels/document.xml.rels',
    '<?xml version="1.0"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rIdNumbering" '
    'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" '
    'Target="numbering.xml"/>'
    '</Relationships>',
  ));
  archive.add(ArchiveFile.string(
    'word/numbering.xml',
    '<?xml version="1.0"?>'
    '<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    '<w:abstractNum w:abstractNumId="0">'
    '<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="decimalZero"/>'
    '<w:lvlText w:val="%1."/></w:lvl>'
    '<w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="lowerLetter"/>'
    '<w:lvlText w:val="%1.%2)"/>${legal ? '<w:isLgl/>' : ''}</w:lvl>'
    '<w:lvl w:ilvl="2"><w:start w:val="1"/><w:numFmt w:val="upperRoman"/>'
    '<w:lvlText w:val="%1.%2.%3."/></w:lvl>'
    '</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
    '</w:numbering>',
  ));
  return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
}

Uint8List _testOdt({
  bool withImage = false,
  bool conflictingImageManifestEntry = false,
  String imageManifestMediaType = 'image/png',
  Uint8List? imageBytes,
}) {
  final archive = Archive();
  archive.add(ArchiveFile.noCompress('mimetype', 39, utf8.encode('application/vnd.oasis.opendocument.text')));
  archive.add(ArchiveFile.string('content.xml',
      '<?xml version="1.0"?><office:document-content '
      'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
      'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
      'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
      'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
      'xmlns:xlink="http://www.w3.org/1999/xlink">'
      '<office:body><office:text>'
      '<text:h text:outline-level="1">Глава ODT</text:h>'
      '<text:p>Вводный абзац до подраздела.</text:p>'
      '<text:h text:outline-level="2">Подраздел ODT</text:h>'
      '<text:p>Абзац <text:span>с форматированием</text:span><text:s text:c="2"/>и<text:tab/>пробелами<text:line-break/>далее.</text:p>'
      '${withImage ? '<text:p>До рисунка <draw:frame text:anchor-type="as-char"><svg:title>Рисунок ODT</svg:title><draw:image xlink:href="Pictures/image1.png"/></draw:frame> после рисунка.</text:p>' : ''}'
      '<text:p>Второй абзац.</text:p>'
      '</office:text></office:body></office:document-content>'));
  archive.add(ArchiveFile.string('meta.xml',
      '<?xml version="1.0"?><office:document-meta '
      'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
      'xmlns:dc="http://purl.org/dc/elements/1.1/" '
      'xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0">'
      '<office:meta><dc:title>ODT книга</dc:title><meta:initial-creator>Автор ODT</meta:initial-creator>'
      '<dc:language>ru</dc:language><dc:description>Описание ODT</dc:description>'
      '<dc:publisher>Издательство ODT</dc:publisher><dc:subject>Фантастика</dc:subject>'
      '<meta:keyword>Приключения</meta:keyword><dc:identifier>urn:odt:001</dc:identifier>'
      '<dc:date>2020-03-04</dc:date><dc:rights>Rights ODT</dc:rights></office:meta></office:document-meta>'));
  if (withImage) {
    final bytes = imageBytes ?? Uint8List.fromList(img.encodePng(img.Image(width: 2, height: 2)));
    archive.add(ArchiveFile('Pictures/image1.png', bytes.length, bytes));
    archive.add(ArchiveFile.string(
      'META-INF/manifest.xml',
      '<?xml version="1.0"?>'
      '<manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">'
      '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
      '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
      '<manifest:file-entry manifest:full-path="Pictures/image1.png" manifest:media-type="$imageManifestMediaType"/>'
      '${conflictingImageManifestEntry ? '<manifest:file-entry manifest:full-path="Pictures/image1.png" manifest:media-type="image/jpeg"/>' : ''}'
      '</manifest:manifest>',
    ));
  }
  return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
}

void main() {
  const service = ConversionService();

  test('rejects XML without a FictionBook root', () async {
    await expectLater(
      service.convert(fileName: 'book.fb2', input: Uint8List.fromList(utf8.encode('<other><p>Text</p></other>')),
          outputFormat: 'txt'),
      throwsA(isA<FormatException>().having((e) => e.message, 'message', contains('FictionBook'))),
    );
  });

  test('preserves direct FB2 paragraphs around sections', () async {
    const source = '<FictionBook><body><p>Before section</p><section><title><p>Chapter</p></title>'
        '<p>Inside section</p></section><p>After section</p></body>'
        '<binary id="unused">VU5JUVVFQklOQVJZ</binary></FictionBook>';
    final result = await service.convert(
      fileName: 'book.fb2', input: Uint8List.fromList(utf8.encode(source)), outputFormat: 'txt',
    );
    final text = utf8.decode(result.bytes);
    expect(text.indexOf('Before section'), lessThan(text.indexOf('Inside section')));
    expect(text.indexOf('Inside section'), lessThan(text.indexOf('After section')));
    expect(text, isNot(contains('VU5JUVVFQklOQVJZ')));
  });

  for (final extension in ['docx', 'odt', 'epub']) {
    test('rejects excessive $extension XML nesting', () async {
      final deep = '<root>${'<item>' * 300}text${'</item>' * 300}</root>';
      final archive = Archive();
      if (extension == 'epub') {
        final original = ZipDecoder().decodeBytes(_testEpub());
        for (final file in original.files) {
          archive.add(file.name == 'OEBPS/text/one.xhtml'
              ? ArchiveFile.string(file.name, deep)
              : file);
        }
      } else {
        if (extension == 'odt') {
          final mime = utf8.encode('application/vnd.oasis.opendocument.text');
          archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
        } else {
          archive.add(ArchiveFile.string('[Content_Types].xml',
              '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>'));
        }
        archive.add(ArchiveFile.string(extension == 'docx' ? 'word/document.xml' : 'content.xml', deep));
      }
      final bytes = Uint8List.fromList(ZipEncoder().encodeBytes(archive));
      await expectLater(
        service.convert(fileName: 'deep.$extension', input: bytes, outputFormat: 'fb2'),
        throwsA(isA<FormatException>().having((e) => e.message, 'message', contains('nesting'))),
      );
    });
  }

  test('rejects excessive FB2 XML nesting', () async {
    final open = List.filled(300, '<section>').join();
    final close = List.filled(300, '</section>').join();
    final source = '<FictionBook><body>${open}Text$close</body></FictionBook>';
    await expectLater(
      service.convert(fileName: 'book.fb2', input: Uint8List.fromList(utf8.encode(source)), outputFormat: 'epub'),
      throwsA(isA<FormatException>().having((e) => e.message, 'message', contains('nesting'))),
    );
  });

  test('rejects duplicate FB2 binary resource IDs', () async {
    const source = '<FictionBook><body><p>Text</p></body>'
        '<binary id="same">YQ==</binary><binary id="same">Yg==</binary></FictionBook>';
    await expectLater(
      service.convert(fileName: 'book.fb2', input: Uint8List.fromList(utf8.encode(source)), outputFormat: 'epub'),
      throwsA(isA<FormatException>().having((e) => e.message, 'message', contains('Duplicate FB2 binary'))),
    );
  });

  test('inspects source metadata and updates only the exported EPUB', () async {
    final input = _testEpub();
    final source = await service.inspectBookMetadata(fileName: 'book.epub', input: input);
    expect(source['title'], 'Книга EPUB');
    expect(source['authors'], ['Автор EPUB']);
    final output = await service.convert(
      fileName: 'book.epub',
      input: input,
      outputFormat: 'epub',
      metadataEdits: const {
        'title': 'Updated title',
        'authors': <String>[],
        'identifiers': ['urn:example:updated'],
        'series': 'Updated series',
        'series_index': '2.5',
        'language': '',
      },
    );
    final edited = await service.inspectBookMetadata(fileName: output.fileName, input: output.bytes);
    expect(edited['title'], 'Updated title');
    expect(edited['authors'], isEmpty);
    expect(edited['language'], 'und');
    expect(edited['identifiers'], ['urn:example:updated']);
    expect(edited['series'], 'Updated series');
    expect(edited['series_index'], '2.5');
    expect(edited['rights'], 'All rights reserved');
    expect((await service.inspectBookMetadata(fileName: 'book.epub', input: input))['title'], 'Книга EPUB');
  });

  test('applies device image limits and Atkinson grayscale to EPUB assets', () async {
    final sourceImage = img.Image(width: 8, height: 4);
    for (final pixel in sourceImage) {
      pixel
        ..r = 210
        ..g = 80
        ..b = 30;
    }
    final sourcePng = img.encodePng(sourceImage);
    final result = await service.convert(
      fileName: 'illustrated.epub',
      input: _testEpub(withImage: true, imageBytes: sourcePng),
      outputFormat: 'fb2',
      optimizeImages: true,
      imageMaxSide: 4,
      grayscaleImages: true,
      atkinsonDither: true,
      jpegQuality: 84,
    );
    final document = XmlDocument.parse(utf8.decode(result.bytes));
    final binary = document.findAllElements('binary').single;
    final converted = img.decodePng(base64.decode(binary.innerText));
    expect(converted, isNotNull);
    expect(converted!.width, 4);
    expect(converted.height, 2);
    for (final pixel in converted) {
      expect(pixel.r, pixel.g);
      expect(pixel.g, pixel.b);
    }
  });

  test('applies brightness, whitening and fixed gray levels to EPUB 2 images', () async {
    final png = img.Image(width: 4, height: 1, numChannels: 4)
      ..setPixelRgba(0, 0, 30, 30, 30, 70)
      ..setPixelRgba(1, 0, 65, 65, 65, 100)
      ..setPixelRgba(2, 0, 140, 140, 140, 150)
      ..setPixelRgba(3, 0, 220, 220, 220, 255);
    final source = _testEpub(withImage: true, imageBytes: img.encodePng(png));
    final result = await service.convert(
      fileName: 'illustrated.epub',
      input: source,
      outputFormat: 'epub2',
      optimizeImages: true,
      grayscaleImages: true,
      rasterTone: const RasterTone(
        brightness: 1.2,
        whitening: 30,
        grayLevels: 4,
        dither: ImageDither.floydSteinberg,
      ),
    );
    final entry = ZipDecoder().decodeBytes(result.bytes).files.singleWhere((file) => file.name.endsWith('.png'));
    final output = img.decodePng(entry.content)!;
    expect(output.map((pixel) => pixel.a), [70, 100, 150, 255]);
    expect(output.getPixel(3, 0).r, 255);
    for (final pixel in output) {
      expect(const {0, 85, 170, 255}, contains(pixel.r));
      expect(pixel.r, pixel.g);
      expect(pixel.r, pixel.b);
    }
  });

  test('inspects an unreferenced EPUB cover and reuses the export image transform', () async {
    final image = img.Image(width: 8, height: 4);
    final source = _testEpub(coverOnly: true, imageBytes: img.encodePng(image));
    final assets = await service.inspectBookImages(fileName: 'covered.epub', input: source);
    expect(assets.single.isCover, isTrue);
    expect(assets.single.sourcePath, 'OEBPS/images/pixel.png');
    const tone = RasterTone(grayLevels: 4, dither: ImageDither.floydSteinberg);
    final preview = await service.previewImage(
      assets.single, optimize: true, maxSide: 4, grayscale: true, rasterTone: tone, jpegQuality: 84,
    );
    expect(preview.originalSize, (8, 4));
    expect(preview.processedSize, (4, 2));
    final output = await service.convert(
      fileName: 'covered.epub', input: source, outputFormat: 'epub2',
      optimizeImages: true, imageMaxSide: 4, grayscaleImages: true, rasterTone: tone,
    );
    final zip = ZipDecoder().decodeBytes(output.bytes);
    final cover = zip.files.singleWhere((entry) => entry.name.endsWith('.png'));
    expect(cover.content, orderedEquals(preview.processed!.bytes));
    expect(utf8.decode(zip.find('EPUB/package.opf')!.content),
        contains('<meta name="cover" content="epub-image-001"/>'));
  });

  test('per-book image exclusions preserve selected EPUB assets during export', () async {
    final image = img.Image(width: 8, height: 4);
    final source = _testEpub(coverOnly: true, imageBytes: img.encodePng(image));
    final output = await service.convert(
      fileName: 'covered.epub', input: source, outputFormat: 'epub2',
      optimizeImages: true, imageMaxSide: 4,
      imageOptimizationExclusions: const ['OEBPS/images/pixel.png'],
    );
    final zip = ZipDecoder().decodeBytes(output.bytes);
    final cover = zip.files.singleWhere((entry) => entry.name.endsWith('.png'));
    expect(cover.content, orderedEquals(img.encodePng(image)));
  });

  test('optimizes embedded images in offline DOCX and ODT exports', () async {
    final sourceImage = img.Image(width: 8, height: 4);
    for (final pixel in sourceImage) {
      pixel
        ..r = 210
        ..g = 80
        ..b = 30;
    }
    final sourcePng = img.encodePng(sourceImage);

    final docx = await service.convert(
      fileName: 'illustrated.docx',
      input: _testDocx(withImage: true, imageBytes: sourcePng),
      outputFormat: 'docx',
      optimizeImages: true,
      imageMaxSide: 4,
      grayscaleImages: true,
      atkinsonDither: true,
      jpegQuality: 84,
    );
    final docxArchive = ZipDecoder().decodeBytes(docx.bytes);
    final docxImage = docxArchive.find('word/media/image-001.png');
    expect(docxImage, isNotNull);
    final convertedDocxImage = img.decodePng(docxImage!.content);
    expect(convertedDocxImage, isNotNull);
    expect(convertedDocxImage!.width, 4);
    expect(convertedDocxImage.height, 2);
    for (final pixel in convertedDocxImage) {
      expect(pixel.r, pixel.g);
      expect(pixel.g, pixel.b);
    }

    final odt = await service.convert(
      fileName: 'illustrated.odt',
      input: _testOdt(withImage: true, imageBytes: sourcePng),
      outputFormat: 'odt',
      optimizeImages: true,
      imageMaxSide: 4,
      grayscaleImages: true,
      atkinsonDither: true,
      jpegQuality: 84,
    );
    final odtArchive = ZipDecoder().decodeBytes(odt.bytes);
    final odtImage = odtArchive.find('Pictures/image-001.png');
    expect(odtImage, isNotNull);
    final convertedOdtImage = img.decodePng(odtImage!.content);
    expect(convertedOdtImage, isNotNull);
    expect(convertedOdtImage!.width, 4);
    expect(convertedOdtImage.height, 2);
    for (final pixel in convertedOdtImage) {
      expect(pixel.r, pixel.g);
      expect(pixel.g, pixel.b);
    }
  });

  test('imports nested EPUB navigation and skips external destinations', () async {
    final result = await service.convert(
      fileName: 'navigation.epub',
      input: _testEpub(withNavigation: true),
      outputFormat: 'md',
    );
    final markdown = utf8.decode(result.bytes);
    expect(markdown, contains('## Глава A'));
    expect(markdown, contains('### Глава B'));
    expect(markdown, contains('Первая глава.'));
    expect(markdown, contains('Вторая глава.'));
    expect(markdown, isNot(contains('Внешнее приложение')));
    expect(markdown, isNot(contains('Связаться с редактором')));
  });

  test('preserves nested EPUB navigation through FB2 and back to EPUB', () async {
    final fb2 = await service.convert(
      fileName: 'navigation.epub',
      input: _testEpub(withNavigation: true),
      outputFormat: 'fb2',
    );
    final result = await service.convert(
      fileName: 'navigation.fb2',
      input: fb2.bytes,
      outputFormat: 'epub',
    );
    final archive = ZipDecoder().decodeBytes(result.bytes, verify: true, throwOnError: true);
    final navigation = utf8.decode(archive.find('EPUB/nav.xhtml')!.content);
    expect(
      navigation,
      contains(
        '<li><a href="text/chapter-001.xhtml">Глава A</a><ol>'
        '<li><a href="text/chapter-002.xhtml">Глава B</a></li></ol></li>',
      ),
    );
    final package = utf8.decode(archive.find('EPUB/package.opf')!.content);
    expect(package, contains('idref="chapter-001"'));
    expect(package, contains('idref="chapter-002"'));
  });

  test('preserves nested FB2 section hierarchy through import and export', () async {
    const source = '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
        '<description><title-info><book-title>Вложенная книга</book-title><lang>ru</lang></title-info></description>'
        '<body><section><title><p>Глава</p></title><p>Текст главы.</p>'
        '<section><title><p>Подраздел</p></title><p>Текст подраздела.</p>'
        '<section><title><p>Вложенный подраздел</p></title><p>Глубокий текст.</p></section>'
        '</section></section></body></FictionBook>';
    final result = await service.convert(
      fileName: 'nested.fb2',
      input: Uint8List.fromList(utf8.encode(source)),
      outputFormat: 'fb2',
    );
    final xml = utf8.decode(result.bytes);
    expect(xml, contains('<section><title><p>Глава</p></title><p>Текст главы.</p>'
        '<section><title><p>Подраздел</p></title><p>Текст подраздела.</p>'
        '<section><title><p>Вложенный подраздел</p></title><p>Глубокий текст.</p></section>'
        '</section></section>'));
  });

  test('imports DOCX paragraphs, metadata, headings, lists and line breaks', () async {
    final result = await service.convert(
      fileName: 'source.docx', input: _testDocx(), outputFormat: 'fb2');
    final xml = utf8.decode(result.bytes);
    expect(xml, contains('<book-title>DOCX книга</book-title>'));
    expect(xml, contains('<first-name>Автор</first-name>'));
    expect(xml, contains('<last-name>DOCX</last-name>'));
    expect(xml, contains('<lang>ru-RU</lang>'));
    expect(xml, contains('<annotation><p>Описание DOCX</p></annotation>'));
    expect(xml, contains('<publisher>Издательство DOCX</publisher>'));
    expect(xml, contains('<keywords>Фантастика, Приключения, Роман</keywords>'));
    expect(xml, contains('<id>urn:docx:001</id>'));
    expect(xml, contains('<date>2021-11-12</date>'));
    expect(xml, contains('<custom-info info-type="rights">Rights DOCX</custom-info>'));
    expect(xml, contains('Первый абзац'));
    expect(xml, contains('Продолжение.'));
    expect(xml, contains('• Пункт списка'));
    expect(xml, contains('<title><p>Первая глава</p></title>'));
    expect(xml, contains('<title><p>Вторая глава</p></title>'));
  });

  test('preserves semantic HTML notes and repeated references through KF8', () async {
    final source = Uint8List.fromList(utf8.encode(
      '<html><body><h1>Chapter</h1><p>Text <a role="doc-noteref" href="#note">a</a>.</p>'
      '<h2>Next chapter</h2><p>Again <a role="doc-noteref" href="#note">a</a>.</p>'
      '<section class="notes"><h2>Notes</h2><aside id="note" role="doc-footnote">'
      '<p>Note content.</p><a role="doc-backlink" href="#ref">Back</a></aside></section>'
      '<p><a href="#missing">Unresolved</a></p></body></html>'));
    final kindle = await service.convert(fileName: 'notes.html', input: source, outputFormat: 'azw3');
    final epub = await service.convert(fileName: 'notes.azw3', input: kindle.bytes, outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(epub.bytes, verify: true, throwOnError: true);
    final chapters = archive.files.where((entry) => entry.name.startsWith('EPUB/text/chapter-') &&
        entry.name.endsWith('.xhtml')).map((entry) => utf8.decode(entry.content)).join();
    expect(RegExp('role="doc-noteref"').allMatches(chapters), hasLength(2));
    expect(RegExp(r'Note content\.').allMatches(chapters), hasLength(1));
    expect(chapters, contains('role="doc-footnote"'));
    expect(chapters, contains('Unresolved'));
    expect(chapters, isNot(contains('>Back<')));
  });

  test('preserves DOCX footnotes and endnotes in offline Android outputs', () async {
    final input = _testDocx(withNotes: true);

    final html = await service.convert(
      fileName: 'notes.docx', input: input, outputFormat: 'html');
    final htmlText = utf8.decode(html.bytes);
    expect(htmlText, contains('role="doc-noteref"'));
    expect(htmlText, contains('role="doc-footnote"'));
    expect(htmlText, contains('role="doc-endnote"'));
    expect(htmlText, contains('Текст сноски 1.'));
    expect(htmlText, contains('Текст концевой сноски.'));
    expect(RegExp(r'href="#docx-footnote-7"').allMatches(htmlText), hasLength(2));
    expect(htmlText, contains('href="#docx-footnote-7-ref-2"'));

    final epub = await service.convert(
      fileName: 'notes.docx', input: input, outputFormat: 'epub');
    final epubArchive = ZipDecoder().decodeBytes(epub.bytes, verify: true, throwOnError: true);
    final chapter = utf8.decode(epubArchive.find('EPUB/text/chapter-001.xhtml')!.content);
    final epubChapters = epubArchive.files
        .where((entry) => entry.name.startsWith('EPUB/text/chapter-') && entry.name.endsWith('.xhtml'))
        .map((entry) => utf8.decode(entry.content))
        .join('\n');
    expect(chapter, contains('epub:type="noteref"'));
    expect(epubChapters, contains('epub:type="footnote"'));
    expect(epubChapters, contains('epub:type="endnote"'));
    expect(epubChapters, contains('Текст сноски 1.'));
    expect(epubChapters, contains('Текст концевой сноски.'));

    final docx = await service.convert(
      fileName: 'notes.docx', input: input, outputFormat: 'docx');
    final docxArchive = ZipDecoder().decodeBytes(docx.bytes, verify: true, throwOnError: true);
    final document = utf8.decode(docxArchive.find('word/document.xml')!.content);
    expect(RegExp(r'<w:footnoteReference w:id="7"').allMatches(document), hasLength(2));
    expect(document, contains('<w:endnoteReference w:id="3"'));
    expect(utf8.decode(docxArchive.find('word/footnotes.xml')!.content), contains('Текст сноски 1.'));
    expect(utf8.decode(docxArchive.find('word/endnotes.xml')!.content), contains('Текст концевой сноски.'));
    final docxRoundTrip = await service.convert(
      fileName: 'notes-round-trip.docx', input: docx.bytes, outputFormat: 'txt');
    expect(utf8.decode(docxRoundTrip.bytes), contains('Footnote 1: Текст сноски 1.'));
    expect(utf8.decode(docxRoundTrip.bytes), contains('Endnote 1: Текст концевой сноски.'));

    final text = await service.convert(
      fileName: 'notes.docx', input: input, outputFormat: 'txt');
    final textValue = utf8.decode(text.bytes);
    expect(textValue, contains('[1]'));
    expect(textValue, contains('Footnote 1: Текст сноски 1.'));
    expect(textValue, contains('Endnote 1: Текст концевой сноски.'));
  });

  test('preserves composite multilevel DOCX numbering markers', () async {
    final result = await service.convert(
      fileName: 'composite-numbering.docx',
      input: _testDocxWithCompositeNumbering(),
      outputFormat: 'txt',
    );
    final text = utf8.decode(result.bytes);
    expect(text, contains('01. Top level one'));
    expect(text, contains('01.a) Nested one'));
    expect(text, contains('01.b) Nested two'));
    expect(text, contains('01.b.I. Third level one'));
    expect(text, contains('01.b.II. Third level two'));
    expect(text, contains('02. Top level two'));
  });

  test('renders legal DOCX numbering with decimal ancestors', () async {
    final result = await service.convert(
      fileName: 'legal.docx',
      input: _testDocxWithCompositeNumbering(legal: true),
      outputFormat: 'txt',
    );
    final text = utf8.decode(result.bytes);
    expect(text, contains('1.1) Nested one'));
    expect(text, contains('1.2) Nested two'));
  });

  test('preserves DOCX Heading 2–3 boundaries in reading order', () async {
    final result = await service.convert(
      fileName: 'hierarchy.docx', input: _testDocx(), outputFormat: 'md');
    final markdown = utf8.decode(result.bytes);
    final expected = [
      '## Первая глава',
      'Подраздел 1.1',
      'Текст подраздела.',
      'Подраздел 1.1.1',
      'Текст вложенного подраздела.',
      'Глубокий раздел',
      'Текст глубокого раздела.',
      'Пункт списка',
      '## Вторая глава',
    ];
    var previous = -1;
    for (final fragment in expected) {
      final current = markdown.indexOf(fragment);
      expect(current, greaterThan(previous), reason: 'Missing or out-of-order DOCX fragment: $fragment');
      previous = current;
    }
    expect(markdown, contains('### Подраздел 1.1'));
    expect(markdown, contains('#### Подраздел 1.1.1'));
    expect(markdown, contains('###### Глубокий раздел'));
  });

  test('imports ODT text, metadata, headings and repeated spaces', () async {
    final result = await service.convert(
      fileName: 'source.odt', input: _testOdt(), outputFormat: 'md');
    final markdown = utf8.decode(result.bytes);
    expect(markdown, contains('# ODT книга'));
    expect(markdown, contains('Автор: Автор ODT'));
    expect(markdown, contains('## Глава ODT'));
    expect(markdown, contains('### Подраздел ODT'));
    expect(markdown, contains('Вводный абзац до подраздела.'));
    expect(markdown, contains('Абзац с форматированием  и\tпробелами\nдалее.'));
    expect(markdown, contains('Второй абзац.'));

    final fb2 = await service.convert(
      fileName: 'metadata.odt',
      input: _testOdt(),
      outputFormat: 'fb2',
    );
    final xml = utf8.decode(fb2.bytes);
    expect(xml, contains('<annotation><p>Описание ODT</p></annotation>'));
    expect(xml, contains('<publisher>Издательство ODT</publisher>'));
    expect(xml, contains('<keywords>Фантастика, Приключения</keywords>'));
    expect(xml, contains('<id>urn:odt:001</id>'));
    expect(xml, contains('<date>2020-03-04</date>'));
    expect(xml, contains('<custom-info info-type="rights">Rights ODT</custom-info>'));
  });

  test('rejects unsafe and malformed Office ZIP packages', () async {
    await expectLater(
      service.convert(fileName: 'unsafe.docx', input: _testDocx(extraName: '../outside.xml'), outputFormat: 'fb2'),
      throwsFormatException,
    );
    final incomplete = Archive();
    incomplete.add(ArchiveFile.string('word/styles.xml', '<styles/>'));
    await expectLater(
      service.convert(
        fileName: 'incomplete.docx',
        input: Uint8List.fromList(ZipEncoder().encodeBytes(incomplete)),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
    await expectLater(
      service.convert(fileName: 'incomplete.odt', input: Uint8List.fromList([1, 2, 3]), outputFormat: 'fb2'),
      throwsFormatException,
    );
  });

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
        '## Раздел\n\nТекст раздела.\n\n### Подраздел\n\nТекст подраздела.\n\n'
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
    expect(xml, contains('<title><p>Раздел</p></title>'));
    expect(xml, contains('<title><p>Подраздел</p></title>'));
  });

  test('preserves Markdown heading depth in EPUB output', () async {
    const source = '# Книга\n\nВступление.\n\n## Раздел\n\nТекст раздела.\n\n### Подраздел\n\nТекст подраздела.';
    final result = await service.convert(
      fileName: 'headings.md',
      input: Uint8List.fromList(utf8.encode(source)),
      outputFormat: 'epub',
    );
    final archive = ZipDecoder().decodeBytes(result.bytes);
    final chapters = archive.files
        .where((file) => file.name.endsWith('.xhtml') && file.name.startsWith('EPUB/text/'))
        .map((file) => utf8.decode(file.content as List<int>))
        .toList();
    expect(chapters.join('\\n'), contains('<h1>Раздел</h1>'));
    expect(chapters.join('\\n'), contains('<h2>Подраздел</h2>'));
    expect(chapters.join('\\n'), contains('Вступление.'));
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

  test('imports FB2.zip and FBZ offline and exports FB2.zip', () async {
    const fb2 = '<?xml version="1.0"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
      '<description><title-info><book-title>Архив FB2</book-title>'
      '<author><first-name>Тест</first-name><last-name>Автор</last-name></author>'
      '<lang>ru</lang></title-info></description>'
      '<body><section><title><p>Глава из архива</p></title><p>Текст упакованной книги.</p></section></body>'
      '</FictionBook>';
    final fb2Bytes = Uint8List.fromList(utf8.encode(fb2));
    final inputArchive = Archive()
      ..addFile(ArchiveFile('books/archived.fb2', fb2Bytes.length, fb2Bytes));
    final zipped = Uint8List.fromList(ZipEncoder().encodeBytes(inputArchive));

    final epub = await service.convert(
      fileName: 'archive.fb2.zip',
      input: zipped,
      outputFormat: 'epub',
    );
    expect(epub.fileName, 'archive.epub');
    final epubReport = await service.auditEpub(fileName: epub.fileName, input: epub.bytes);
    expect(epubReport['healthy'], isTrue);

    final fbz = await service.convert(
      fileName: 'archive.fbz',
      input: zipped,
      outputFormat: 'txt',
    );
    expect(fbz.fileName, 'archive.txt');
    expect(utf8.decode(fbz.bytes), contains('Текст упакованной книги.'));

    final packed = await service.convert(
      fileName: 'plain.txt',
      input: Uint8List.fromList(utf8.encode('Текст для архива FB2.')),
      outputFormat: 'fb2zip',
    );
    expect(packed.fileName, 'plain.fb2.zip');
    expect(packed.mimeType, 'application/zip');
    final outputArchive = ZipDecoder().decodeBytes(packed.bytes, verify: true, throwOnError: true);
    expect(outputArchive.files.where((entry) => entry.isFile && entry.name.endsWith('.fb2')), hasLength(1));
    expect(utf8.decode(outputArchive.files.single.content), contains('Текст для архива FB2.'));

    final structure = await service.analyzeStructure(
      fileName: 'archive.fb2.zip',
      input: zipped,
    );
    expect(structure['analysis_mode'], 'offline_flutter');
    expect(structure['word_count'], greaterThan(0));
  });

  test('rejects unsafe and ambiguous FB2 ZIP archives', () async {
    final fb2Bytes = Uint8List.fromList(utf8.encode(
      '<?xml version="1.0"?><FictionBook><description><title-info><book-title>Test</book-title></title-info></description><body><p>Text</p></body></FictionBook>',
    ));
    final unsafe = Archive()
      ..addFile(ArchiveFile('../escape.fb2', fb2Bytes.length, fb2Bytes));
    await expectLater(
      service.convert(
        fileName: 'unsafe.fb2.zip',
        input: Uint8List.fromList(ZipEncoder().encodeBytes(unsafe)),
        outputFormat: 'txt',
      ),
      throwsFormatException,
    );

    final ambiguous = Archive()
      ..addFile(ArchiveFile('one.fb2', fb2Bytes.length, fb2Bytes))
      ..addFile(ArchiveFile('two.fb2', fb2Bytes.length, fb2Bytes));
    await expectLater(
      service.convert(
        fileName: 'ambiguous.fbz',
        input: Uint8List.fromList(ZipEncoder().encodeBytes(ambiguous)),
        outputFormat: 'txt',
      ),
      throwsFormatException,
    );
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
    final delimiter = markdown.indexOf('\n---\n');
    expect(delimiter, greaterThan(0));
    final body = markdown.substring(delimiter + 5);
    expect(markdown.substring(0, delimiter), contains('Текст аннотации'));
    expect(body, contains('Глава первая'));
    expect(body, contains('Основной текст.'));
    expect(body, isNot(contains('Текст аннотации')));
    expect(body, isNot(contains('Сноска не должна')));
  });

  test('preserves named Markdown notes and ignores fenced code definitions', () async {
    const markdown = 'Text[^alpha] and again[^alpha].\n\n'
        '```\n[^code]: literal\n```\n\n'
        '[^alpha]: A note.\n\n    Second paragraph.';
    final input = Uint8List.fromList(utf8.encode(markdown));
    final epub = await service.convert(fileName: 'notes.md', input: input, outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(epub.bytes);
    final chapters = archive.files.where((file) => file.name.endsWith('.xhtml'))
        .map((file) => utf8.decode(file.content as List<int>)).join();
    expect(RegExp('role="doc-noteref"').allMatches(chapters).length, 2);
    expect(chapters, contains('A note.'));
    expect(chapters, contains('Second paragraph.'));
    expect(chapters, contains('[^code]: literal'));
    final output = await service.convert(fileName: 'notes.epub', input: epub.bytes, outputFormat: 'md');
    final text = utf8.decode(output.bytes);
    expect(RegExp(r'\[\^footnote-1\]').allMatches(text).length, 3);
    expect(text, contains('[^footnote-1]: A note.'));
  });

  test('round trips native OpenDocument notes on Android', () async {
    const markdown = 'Text[^alpha] and again[^alpha].\n\n[^alpha]: A note.\n\n    Second paragraph.';
    final odt = await service.convert(fileName: 'notes.md',
        input: Uint8List.fromList(utf8.encode(markdown)), outputFormat: 'odt');
    final archive = ZipDecoder().decodeBytes(odt.bytes);
    final xml = utf8.decode(archive.find('content.xml')!.content as List<int>);
    expect(RegExp(r'<text:note ').allMatches(xml), hasLength(1));
    expect(RegExp(r'<text:note-ref ').allMatches(xml), hasLength(1));
    expect(xml, contains('Second paragraph.'));
    final output = await service.convert(fileName: 'notes.odt', input: odt.bytes, outputFormat: 'md');
    final text = utf8.decode(output.bytes);
    expect(RegExp(r'\[\^footnote-1\]').allMatches(text), hasLength(3));
    expect(text, contains('A note.'));
    expect(text, contains('Second paragraph.'));
  });

  test('preserves custom OpenDocument note citations and references', () async {
    final archive = Archive();
    final mime = utf8.encode('application/vnd.oasis.opendocument.text');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('content.xml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
        '<office:body><office:text><text:p>Text'
        '<text:note text:id="custom" text:note-class="footnote">'
        '<text:note-citation text:label="* &amp; †">* &amp; †</text:note-citation>'
        '<text:note-body><text:p>Note.</text:p></text:note-body></text:note>'
        ' again<text:note-ref text:ref-name="custom">* &amp; †</text:note-ref>'
        '</text:p></office:text></office:body></office:document-content>'));
    final input = Uint8List.fromList(ZipEncoder().encodeBytes(archive));
    final result = await service.convert(fileName: 'custom.odt', input: input, outputFormat: 'odt');
    final output = ZipDecoder().decodeBytes(result.bytes);
    final xml = utf8.decode(output.find('content.xml')!.content as List<int>);
    expect(xml, contains('<text:note-citation text:label="* &amp; †">* &amp; †</text:note-citation>'));
    expect(xml, contains('>* &amp; †</text:note-ref>'));
    expect(xml, contains('text:note-class="footnote" text:reference-format="text"'));
  });

  test('resolves EPUB notes across chapters on Android', () async {
    const markdown = '# First\n\nText[^alpha].\n\n# Second\n\nAgain[^alpha].\n\n[^alpha]: Shared note.';
    final epub = await service.convert(fileName: 'notes.md',
        input: Uint8List.fromList(utf8.encode(markdown)), outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(epub.bytes);
    final chapters = archive.files.where((file) => file.name.contains('/text/chapter-') && file.name.endsWith('.xhtml'))
        .map((file) => utf8.decode(file.content as List<int>)).toList();
    expect(chapters.length, greaterThan(1));
    expect(chapters.first, contains('href="chapter-'));
    final result = await service.convert(fileName: 'notes.epub', input: epub.bytes, outputFormat: 'md');
    final text = utf8.decode(result.bytes);
    expect(RegExp(r'\[\^footnote-1\]').allMatches(text).length, 3);
    expect(text, contains('[^footnote-1]: Shared note.'));
  });

  test('imports explicitly linked notes outside the EPUB spine', () async {
    final archive = Archive();
    final mime = utf8.encode('application/epub+zip');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/container.xml',
        '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'));
    archive.add(ArchiveFile.string('book.opf',
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0">'
        '<metadata/><manifest><item id="body" href="body.xhtml" media-type="application/xhtml+xml"/>'
        '<item id="notes" href="notes.xhtml" media-type="application/xhtml+xml"/></manifest>'
        '<spine><itemref idref="body"/></spine></package>'));
    archive.add(ArchiveFile.string('body.xhtml',
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<body><p>Text <a epub:type="noteref" href="notes.xhtml#n%C3%B4te">1</a>.</p></body></html>'));
    archive.add(ArchiveFile.string('notes.xhtml',
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<body><aside epub:type="footnote" id="nôte"><p>Outside note.</p>'
        '<a epub:type="backlink" href="body.xhtml">↩</a></aside></body></html>'));
    final result = await service.convert(fileName: 'book.epub',
        input: Uint8List.fromList(ZipEncoder().encodeBytes(archive)), outputFormat: 'md');
    final text = utf8.decode(result.bytes);
    expect(RegExp(r'\[\^footnote-1\]').allMatches(text).length, 2);
    expect(text, contains('[^footnote-1]: Outside note.'));
    expect(text, isNot(contains('↩')));
  });

  test('preserves standard FB2 note references and bodies in EPUB', () async {
    const fb2 = '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" '
        'xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><book-title>Заметки</book-title></title-info></description>'
        '<body><section><p>Текст <a type="note" l:href="#n1">1</a> '
        'и снова <a type="note" l:href="#n1">1</a>.</p></section></body>'
        '<body name="notes"><section><p id="n1">Текст сноски.</p></section></body>'
        '</FictionBook>';
    final document = await service.readBookForReader(
      fileName: 'notes.fb2', input: Uint8List.fromList(utf8.encode(fb2)));
    expect(document.notes.single.body, 'Текст сноски.');
    final result = await service.convert(
      fileName: 'notes.fb2', input: Uint8List.fromList(utf8.encode(fb2)), outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(result.bytes);
    final chapters = archive.files.where((file) => file.name.endsWith('.xhtml'))
        .map((file) => utf8.decode(file.content as List<int>)).join();
    expect(RegExp('role="doc-noteref"').allMatches(chapters).length, 2);
    expect(RegExp('role="doc-footnote"').allMatches(chapters).length, 1);
    expect(chapters, contains('Текст сноски.'));
  });

  test('preserves FB2 authors, genres, date and rights', () async {
    const source = '<FictionBook><description><title-info><genre>Fantasy</genre>'
        '<genre match="0">Ignored</genre><author><nickname>Pen Name</nickname></author>'
        '<author><first-name>Second</first-name><last-name>Author</last-name></author>'
        '<book-title>Book</book-title><keywords>One, Two</keywords>'
        '<date value="2024-01-02">January</date><lang>en</lang></title-info>'
        '<custom-info info-type="rights">Rights text</custom-info></description>'
        '<body><p>Text</p></body></FictionBook>';
    final result = await service.convert(
      fileName: 'metadata.fb2', input: Uint8List.fromList(utf8.encode(source)), outputFormat: 'fb2');
    final text = utf8.decode(result.bytes);
    expect(text, contains('<first-name>Pen</first-name>'));
    expect(text, contains('<first-name>Second</first-name>'));
    expect(text, contains('Fantasy, One, Two'));
    expect(text, contains('2024-01-02'));
    expect(text, contains('Rights text'));
    expect(text, isNot(contains('Ignored')));
    final roundTrip = await service.convert(
      fileName: 'metadata.fb2', input: result.bytes, outputFormat: 'fb2');
    final repeated = utf8.decode(roundTrip.bytes);
    expect(repeated, contains('<keywords>Fantasy, One, Two</keywords>'));
    expect(repeated, isNot(contains('<keywords>other')));
    expect(repeated, isNot(contains('<keywords>unrecognised')));
  });

  test('does not duplicate notes embedded in the main FictionBook body', () async {
    const source = '<FictionBook xmlns:l="http://www.w3.org/1999/xlink">'
        '<body><section><p>Text <a type="note" l:href="#n1">1</a>.</p></section>'
        '<section id="n1"><p>Embedded note text.</p></section></body></FictionBook>';
    final fb2 = await service.convert(
      fileName: 'notes.fb2', input: Uint8List.fromList(utf8.encode(source)), outputFormat: 'fb2');
    final text = utf8.decode(fb2.bytes);
    expect(text.split('Embedded note text.').length - 1, 1);
    final fb3 = await service.convert(
      fileName: 'notes.fb2', input: Uint8List.fromList(utf8.encode(source)), outputFormat: 'fb3');
    final epub = await service.convert(
      fileName: 'notes.fb3', input: fb3.bytes, outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(epub.bytes);
    final chapters = archive.files.where((file) => file.name.endsWith('.xhtml'))
        .map((file) => utf8.decode(file.content as List<int>)).join();
    expect(chapters.split('Embedded note text.').length - 1, 1);
  });

  test('preserves auxiliary FB2 bodies without duplicating indexed notes', () async {
    const source = '<FictionBook xmlns:l="http://www.w3.org/1999/xlink">'
        '<body><section><p>Main <a type="note" l:href="#n1">1</a></p></section></body>'
        '<body name="notes"><section><p id="n1">Referenced note.</p>'
        '<p>Unreferenced note.</p></section></body>'
        '<body name="appendix"><section><p>Unreferenced appendix.</p></section></body></FictionBook>';
    final result = await service.convert(
      fileName: 'aux.fb2', input: Uint8List.fromList(utf8.encode(source)), outputFormat: 'fb2');
    final text = utf8.decode(result.bytes);
    expect(text, contains('Unreferenced appendix.'));
    expect(text, isNot(contains('Unreferenced note.')));
    expect(text.split('Referenced note.').length - 1, 1);
  });

  test('keeps FB2 note bodies in FB3 exports', () async {
    const source = '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" '
        'xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><book-title>Заметки</book-title></title-info></description>'
        '<body><section><p>Текст <a type="note" l:href="#n1">1</a>.</p></section></body>'
        '<body name="notes"><section><p id="n1">Уникальная сноска.</p></section></body>'
        '</FictionBook>';
    final result = await service.convert(
      fileName: 'notes.fb2', input: Uint8List.fromList(utf8.encode(source)), outputFormat: 'fb3');
    final archive = ZipDecoder().decodeBytes(result.bytes);
    final body = archive.files.firstWhere((file) => file.name == 'fb3/body.xml');
    expect(utf8.decode(body.content as List<int>), contains('Уникальная сноска.'));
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

  test('round-trips parent FB2 paragraphs after nested sections', () async {
    const source = '<?xml version="1.0"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
        '<description><title-info><book-title>Продолжение раздела</book-title></title-info></description>'
        '<body><section><title><p>Часть</p></title><p>Вступление.</p>'
        '<section><title><p>Глава</p></title><p>Текст главы.</p></section>'
        '<p>Продолжение части.</p></section>'
        '<section><title><p>Следующая часть</p></title><p>Другой текст.</p></section></body></FictionBook>';
    final result = await service.convert(
      fileName: 'continuation.fb2',
      input: Uint8List.fromList(utf8.encode(source)),
      outputFormat: 'fb2',
    );
    final xml = utf8.decode(result.bytes);
    expect(xml, contains(
      '<section><title><p>Часть</p></title><p>Вступление.</p>'
      '<section><title><p>Глава</p></title><p>Текст главы.</p></section>'
      '<p>Продолжение части.</p></section>'
      '<section><title><p>Следующая часть</p></title><p>Другой текст.</p></section>',
    ));
  });

  test('writes nested EPUB navigation entries for hierarchical FB2 sections', () async {
    const source = '<?xml version="1.0"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
        '<description><title-info><book-title>Навигация</book-title></title-info></description>'
        '<body><section><title><p>Часть</p></title><p>Вступление.</p>'
        '<section><title><p>Глава</p></title><p>Текст главы.</p>'
        '<section><title><p>Подглава</p></title><p>Текст подглавы.</p></section>'
        '</section></section></body></FictionBook>';
    final result = await service.convert(
      fileName: 'hierarchy.fb2',
      input: Uint8List.fromList(utf8.encode(source)),
      outputFormat: 'epub',
    );
    final archive = ZipDecoder().decodeBytes(result.bytes, verify: true, throwOnError: true);
    final navigation = utf8.decode(archive.find('EPUB/nav.xhtml')!.content);
    expect(navigation, contains(
      '<li><a href="text/chapter-001.xhtml">Часть</a><ol>'
      '<li><a href="text/chapter-002.xhtml">Глава</a><ol>'
      '<li><a href="text/chapter-003.xhtml">Подглава</a></li>'
      '</ol></li></ol></li>',
    ));
    final opf = utf8.decode(archive.find('EPUB/package.opf')!.content);
    expect(opf, contains('idref="chapter-001"'));
    expect(opf, contains('idref="chapter-002"'));
    expect(opf, contains('idref="chapter-003"'));
  });

  test('preserves nested FB2 sections and their reading order', () async {
    const fb2 = '<?xml version="1.0"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
        '<description><title-info><book-title>Вложенные разделы</book-title></title-info></description>'
        '<body><section><title><p>Часть первая</p></title><p>Вступление части.</p>'
        '<section><title><p>Глава 1</p></title><p>Текст главы 1.</p>'
        '<section><title><p>Подглава 1.1</p></title><p>Текст подглавы.</p></section>'
        '<p>Продолжение главы 1.</p></section>'
        '<p>Заключение части.</p></section>'
        '<section><title><p>Часть вторая</p></title><p>Текст второй части.</p></section></body></FictionBook>';
    final result = await service.convert(
      fileName: 'nested.fb2',
      input: Uint8List.fromList(utf8.encode(fb2)),
      outputFormat: 'md',
    );
    final markdown = utf8.decode(result.bytes);
    final expected = [
      '## Часть первая',
      'Вступление части.',
      '## Глава 1',
      'Текст главы 1.',
      '## Подглава 1.1',
      'Текст подглавы.',
      'Продолжение главы 1.',
      'Заключение части.',
      '## Часть вторая',
      'Текст второй части.',
    ];
    var previous = -1;
    for (final fragment in expected) {
      final current = markdown.indexOf(fragment);
      expect(current, greaterThan(previous), reason: 'Missing or out-of-order fragment: $fragment');
      previous = current;
    }
  });

  test('imports EPUB metadata and XHTML in OPF spine reading order', () async {
    final result = await service.convert(
      fileName: 'source.epub', input: _testEpub(), outputFormat: 'fb2');
    final xml = utf8.decode(result.bytes);
    expect(xml, contains('<book-title>Книга EPUB</book-title>'));
    expect(xml, contains('<first-name>Автор</first-name>'));
    expect(xml, contains('<last-name>EPUB</last-name>'));
    expect(xml.indexOf('Первая глава.'), lessThan(xml.indexOf('Вторая глава.')));
    expect(xml, contains('Вложенный A'));
    expect(xml, contains('<title><p>Глава A</p></title>'));
    expect(xml, contains('<title><p>Глава B</p></title>'));
  });

  test('preserves EPUB chapter boundaries in Markdown and EPUB output', () async {
    final source = _testEpub();
    final markdown = await service.convert(
      fileName: 'source.epub', input: source, outputFormat: 'md');
    final markdownText = utf8.decode(markdown.bytes);
    expect(markdownText, contains('## Глава A'));
    expect(markdownText, contains('## Глава B'));
    expect(markdownText.indexOf('Первая глава.'), lessThan(markdownText.indexOf('## Глава B')));

    final fb2 = await service.convert(
      fileName: 'source.epub', input: source, outputFormat: 'fb2');
    final generated = await service.convert(
      fileName: 'roundtrip.fb2', input: fb2.bytes, outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(generated.bytes, verify: true, throwOnError: true);
    final opf = utf8.decode(archive.find('EPUB/package.opf')!.content);
    expect(opf, contains('idref="chapter-001"'));
    expect(opf, contains('idref="chapter-002"'));
    final nav = utf8.decode(archive.find('EPUB/nav.xhtml')!.content);
    expect(nav, contains('Глава A'));
    expect(nav, contains('Глава B'));
    final first = utf8.decode(archive.find('EPUB/text/chapter-001.xhtml')!.content);
    final second = utf8.decode(archive.find('EPUB/text/chapter-002.xhtml')!.content);
    expect(first, contains('Первая глава.'));
    expect(second, contains('Вторая глава.'));
    expect(first, contains('Глава A'));
    expect(second, contains('Глава B'));
  });

  test('retains top-level FB2 section titles when exporting EPUB', () async {
    const fb2 = '<?xml version="1.0"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
        '<description><title-info><book-title>Разделы</book-title></title-info></description>'
        '<body><section><title><p>Первая глава</p></title><p>Первый текст.</p></section>'
        '<section><title><p>Вторая глава</p></title><p>Второй текст.</p></section></body></FictionBook>';
    final result = await service.convert(
      fileName: 'sections.fb2', input: Uint8List.fromList(utf8.encode(fb2)), outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(result.bytes, verify: true, throwOnError: true);
    final opf = utf8.decode(archive.find('EPUB/package.opf')!.content);
    expect(opf, contains('idref="chapter-001"'));
    expect(opf, contains('idref="chapter-002"'));
    final first = utf8.decode(archive.find('EPUB/text/chapter-001.xhtml')!.content);
    final second = utf8.decode(archive.find('EPUB/text/chapter-002.xhtml')!.content);
    expect(first, contains('Первая глава'));
    expect(first, contains('Первый текст.'));
    expect(second, contains('Вторая глава'));
    expect(second, contains('Второй текст.'));
  });

  test('exports a valid EPUB 3 package and keeps mimetype as the first entry', () async {
    final result = await service.convert(
      fileName: 'book.txt',
      input: Uint8List.fromList(utf8.encode('Первый абзац.\n\nВторой абзац.')),
      outputFormat: 'epub',
    );
    expect(result.fileName, 'book.epub');
    expect(result.mimeType, 'application/epub+zip');
    final archive = ZipDecoder().decodeBytes(result.bytes, verify: true, throwOnError: true);
    expect(archive.files.first.name, 'mimetype');
    expect(utf8.decode(archive.files.first.content), 'application/epub+zip');
    final opf = utf8.decode(archive.find('EPUB/package.opf')!.content);
    expect(opf, contains('version="3.0"'));
    expect(opf, contains('idref="chapter-001"'));
    final nav = utf8.decode(archive.find('EPUB/nav.xhtml')!.content);
    expect(nav, contains('epub:type="toc"'));
    final chapter = utf8.decode(archive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(chapter, contains('Первый абзац.'));
    expect(chapter, contains('Второй абзац.'));
    final roundTrip = await service.convert(
      fileName: 'generated.epub', input: result.bytes, outputFormat: 'fb2');
    final roundTripXml = utf8.decode(roundTrip.bytes);
    expect(roundTripXml, contains('Первый абзац.'));
    expect(roundTripXml, contains('Второй абзац.'));
    expect(roundTripXml, contains('<lang>ru</lang>'));
  });

  test('rejects EPUB files with misplaced or invalid mimetype entries', () async {
    final source = ZipDecoder().decodeBytes(_testEpub());
    final originalMime = source.find('mimetype')!;
    source.removeFile(originalMime);
    final misplaced = Archive();
    for (final entry in source.files) {
      misplaced.add(ArchiveFile(entry.name, entry.size, entry.content));
    }
    misplaced.add(ArchiveFile.noCompress('mimetype', 20, utf8.encode('application/epub+zip')));
    await expectLater(
      service.convert(
        fileName: 'misplaced.epub',
        input: Uint8List.fromList(ZipEncoder().encodeBytes(misplaced)),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );

    final invalid = Archive();
    final invalidMime = utf8.encode('application/x-zip');
    invalid.add(ArchiveFile.noCompress('mimetype', invalidMime.length, invalidMime));
    for (final entry in source.files) {
      invalid.add(ArchiveFile(entry.name, entry.size, entry.content));
    }
    await expectLater(
      service.convert(
        fileName: 'invalid-mimetype.epub',
        input: Uint8List.fromList(ZipEncoder().encodeBytes(invalid)),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
  });

  test('exports a valid EPUB 2 package with NCX navigation offline', () async {
    final source = _testEpub();
    final result = await service.convert(
      fileName: 'source.epub',
      input: source,
      outputFormat: 'epub2',
    );
    expect(result.fileName, 'source.epub');
    expect(result.mimeType, 'application/epub+zip');
    final archive = ZipDecoder().decodeBytes(result.bytes, verify: true, throwOnError: true);
    expect(archive.files.first.name, 'mimetype');
    expect(utf8.decode(archive.files.first.content), 'application/epub+zip');
    final opf = utf8.decode(archive.find('EPUB/package.opf')!.content);
    expect(() => XmlDocument.parse(opf), returnsNormally);
    expect(opf, contains('version="2.0"'));
    expect(opf, contains('toc="ncx"'));
    expect(opf, contains('application/x-dtbncx+xml'));
    expect(opf, isNot(contains('properties="nav"')));
    expect(archive.find('EPUB/toc.ncx'), isNotNull);
    final ncx = utf8.decode(archive.find('EPUB/toc.ncx')!.content);
    expect(() => XmlDocument.parse(ncx), returnsNormally);
    expect(ncx, contains('http://www.daisy.org/z3986/2005/ncx/'));
    expect(ncx, contains('<navPoint'));
    final chapter = utf8.decode(archive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(() => XmlDocument.parse(chapter), returnsNormally);
    expect(chapter, contains('<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN"'));
    expect(chapter, contains('<body><div>'));
    expect(chapter, isNot(contains('epub:type')));
    expect(chapter, isNot(contains('<section')));
    expect(archive.find('EPUB/nav.xhtml'), isNull);
    final roundTrip = await service.convert(
      fileName: result.fileName,
      input: result.bytes,
      outputFormat: 'txt',
    );
    expect(utf8.decode(roundTrip.bytes), contains('Первая глава.'));
    expect(utf8.decode(roundTrip.bytes), contains('Вторая глава.'));
  });

  test('splits EPUB spine documents at existing top-level heading boundaries offline', () async {
    final source = _testEpub(withInternalHeading: true);
    final unchanged = await service.convert(
      fileName: 'source.epub',
      input: source,
      outputFormat: 'epub',
    );
    expect(unchanged.bytes, orderedEquals(source));

    final split = await service.convert(
      fileName: 'source.epub',
      input: source,
      outputFormat: 'epub',
      splitChapters: true,
      splitTargetKb: 30,
    );
    final archive = ZipDecoder().decodeBytes(split.bytes, verify: true, throwOnError: true);
    final opf = utf8.decode(archive.find('EPUB/package.opf')!.content);
    expect(RegExp(r'<itemref\b').allMatches(opf), hasLength(3));
    final first = utf8.decode(archive.find('EPUB/text/chapter-001.xhtml')!.content);
    final second = utf8.decode(archive.find('EPUB/text/chapter-002.xhtml')!.content);
    final third = utf8.decode(archive.find('EPUB/text/chapter-003.xhtml')!.content);
    expect(first, contains('Глава A'));
    expect(first, contains('Первая глава.'));
    expect(first, isNot(contains('Вторая часть главы.')));
    expect(second, contains('Глава A2'));
    expect(second, contains('Вторая часть главы.'));
    expect(third, contains('Глава B'));
    expect(third, contains('Вторая глава.'));

    final epub2 = await service.convert(
      fileName: 'source.epub',
      input: source,
      outputFormat: 'epub2',
      splitChapters: true,
      splitTargetKb: 30,
    );
    final epub2Archive = ZipDecoder().decodeBytes(epub2.bytes, verify: true, throwOnError: true);
    final epub2Opf = utf8.decode(epub2Archive.find('EPUB/package.opf')!.content);
    expect(epub2Opf, contains('version="2.0"'));
    expect(RegExp(r'<itemref\b').allMatches(epub2Opf), hasLength(3));
  });

  test('preserves original EPUB bytes for EPUB-to-EPUB conversion', () async {
    final source = _testEpub();
    final result = await service.convert(fileName: 'source.epub', input: source, outputFormat: 'epub');
    expect(result.bytes, orderedEquals(source));
  });

  test('rejects unsafe ZIP entry paths and package references', () async {
    await expectLater(
      service.convert(fileName: 'unsafe.epub', input: _testEpub(extraName: '../outside.txt'), outputFormat: 'fb2'),
      throwsFormatException,
    );
    final archive = ZipDecoder().decodeBytes(_testEpub());
    final opf = utf8.decode(archive.find('OEBPS/package.opf')!.content)
        .replaceFirst('href="text/one.xhtml"', 'href="../../outside.xhtml"');
    archive.removeFile(archive.find('OEBPS/package.opf')!);
    archive.add(ArchiveFile.string('OEBPS/package.opf', opf));
    final malicious = Uint8List.fromList(ZipEncoder().encodeBytes(archive));
    await expectLater(
      service.convert(fileName: 'unsafe-reference.epub', input: malicious, outputFormat: 'fb2'),
      throwsFormatException,
    );
  });

  test('exports HTML offline with safe links, headings and escaped content', () async {
    const source = '<!doctype html><html lang="ru"><head>'
        '<title>HTML книга</title><meta name="author" content="Автор">'
        '</head><body><script>alert("unsafe")</script>'
        '<h1>Первая глава</h1><p>Текст <a href="https://example.org/read?a=1&amp;b=2">ссылка</a>. '
        '<a href="javascript:alert(1)">опасно</a> &amp; безопасно.</p>'
        '</body></html>';
    final result = await service.convert(
      fileName: 'source.html',
      input: Uint8List.fromList(utf8.encode(source)),
      outputFormat: 'html',
    );
    final html = utf8.decode(result.bytes);
    expect(result.fileName, 'source.html');
    expect(result.mimeType, 'text/html;charset=utf-8');
    expect(html, contains('<html lang="ru">'));
    expect(html, contains('<title>HTML книга</title>'));
    expect(html, contains('<h1>Первая глава</h1>'));
    expect(html, contains('<a href="https://example.org/read?a=1&amp;b=2">ссылка</a>'));
    expect(html, contains('опасно'));
    expect(html, isNot(contains('javascript:')));
    expect(html, isNot(contains('<script')));
    expect(html, contains('&amp; безопасно.'));
  });

  test('imports HTML structure and metadata while discarding active content', () async {
    const html = '''
      <!doctype html>
      <html lang="ru"><head>
        <title>HTML книга</title>
        <meta name="author" content="Автор HTML">
        <meta name="description" content="Описание HTML">
        <meta name="publisher" content="Издательство HTML">
        <meta name="keywords" content="Фантастика, Приключения">
        <meta name="identifier" content="urn:html:001">
        <meta name="date" content="2019-08-09">
        <meta name="rights" content="Rights HTML">
      </head><body>
        <script>document.cookie = "unsafe";</script>
        <style>body { display: none; }</style>
        <h1>Главный заголовок</h1>
        <p>Обычный <strong>абзац</strong> с <a href="javascript:alert(1)">опасной ссылкой</a>.</p>
        <ul><li>Первый пункт</li><li>Второй пункт<ul><li>Вложенный пункт</li></ul></li></ul>
        <p><img src="https://example.invalid/cover.png" alt="Описание обложки"></p>
        <table><tr><th>Колонка A</th><th>Колонка B</th></tr><tr><td>Значение A</td><td>Значение B</td></tr></table>
        <svg><text>Скрытый SVG текст</text></svg>
      </body></html>
    ''';
    final result = await service.convert(
      fileName: 'source.html',
      input: Uint8List.fromList(utf8.encode(html)),
      outputFormat: 'fb2',
    );
    final xml = utf8.decode(result.bytes);
    expect(xml, contains('<book-title>HTML книга</book-title>'));
    expect(xml, contains('<lang>ru</lang>'));
    expect(xml, contains('<annotation><p>Описание HTML</p></annotation>'));
    expect(xml, contains('<publisher>Издательство HTML</publisher>'));
    expect(xml, contains('<keywords>Фантастика, Приключения</keywords>'));
    expect(xml, contains('<id>urn:html:001</id>'));
    expect(xml, contains('<date>2019-08-09</date>'));
    expect(xml, contains('<custom-info info-type="rights">Rights HTML</custom-info>'));
    expect(xml, contains('<first-name>Автор</first-name>'));
    expect(xml, contains('<last-name>HTML</last-name>'));
    expect(xml, contains('<title><p>Главный заголовок</p></title>'));
    expect(xml, contains('Обычный абзац с опасной ссылкой.'));
    expect(xml, contains('Первый пункт'));
    expect(xml, contains('Второй пункт'));
    expect(xml, contains('Вложенный пункт'));
    expect(xml, contains('Описание обложки'));
    expect(xml, contains('Колонка A | Колонка B'));
    expect(xml, contains('Значение A | Значение B'));
    expect(xml, isNot(contains('document.cookie')));
    expect(xml, isNot(contains('display: none')));
    expect(xml, isNot(contains('Скрытый SVG текст')));
    expect(xml, isNot(contains('javascript:')));
  });

  test('preserves section titles when exporting structured books to TXT', () async {
    const html = '<html><body><p>Вступление.</p>'
        '<h1>Первая глава</h1><p>Первый текст.</p>'
        '<h2>Вложенная глава</h2><p>Вложенный текст.</p>'
        '</body></html>';
    final result = await service.convert(
      fileName: 'structured.html',
      input: Uint8List.fromList(utf8.encode(html)),
      outputFormat: 'txt',
    );
    final text = utf8.decode(result.bytes);
    final expected = [
      'Вступление.',
      'Первая глава',
      'Первый текст.',
      'Вложенная глава',
      'Вложенный текст.',
    ];
    var previous = -1;
    for (final fragment in expected) {
      final current = text.indexOf(fragment);
      expect(current, greaterThan(previous), reason: 'Missing or out-of-order fragment: $fragment');
      previous = current;
    }
  });

  test('maps HTML heading boundaries to Markdown sections and EPUB spine chapters', () async {
    const html = '<html lang="ru"><head><title>Структурированная книга</title></head><body>'
        '<p>Вступление до первой главы.</p>'
        '<h1>Первая глава</h1><p>Текст первой главы.</p>'
        '<h2>Вторая глава</h2><p>Текст второй главы.</p>'
        '</body></html>';
    final input = Uint8List.fromList(utf8.encode(html));

    final markdownResult = await service.convert(
      fileName: 'structured.html', input: input, outputFormat: 'md');
    final markdown = utf8.decode(markdownResult.bytes);
    expect(markdown, contains('Вступление до первой главы.'));
    expect(markdown, contains('## Первая глава'));
    expect(markdown, contains('### Вторая глава'));

    final epubResult = await service.convert(
      fileName: 'structured.html', input: input, outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(epubResult.bytes);
    final package = utf8.decode(archive.find('EPUB/package.opf')!.content);
    final navigation = utf8.decode(archive.find('EPUB/nav.xhtml')!.content);
    expect(package, contains('chapter-001'));
    expect(package, contains('chapter-002'));
    expect(package, contains('chapter-003'));
    expect(navigation, contains('Первая глава'));
    expect(navigation, contains('Вторая глава'));
    expect(utf8.decode(archive.find('EPUB/text/chapter-001.xhtml')!.content),
        contains('Вступление до первой главы.'));
    expect(utf8.decode(archive.find('EPUB/text/chapter-002.xhtml')!.content),
        contains('<h1>Первая глава</h1>'));
    expect(utf8.decode(archive.find('EPUB/text/chapter-003.xhtml')!.content),
        contains('<h2>Вторая глава</h2>'));
  });

  test('preserves bounded inline HTML data images through EPUB and FB2 export', () async {
    final image = img.Image(width: 3, height: 2);
    for (final pixel in image) {
      pixel
        ..r = 35
        ..g = 120
        ..b = 210
        ..a = 255;
    }
    final imageBytes = Uint8List.fromList(img.encodePng(image));
    final dataUri = 'data:image/png;base64,${base64.encode(imageBytes)}';
    final html = '<html><body><h1>Книга с изображениями</h1>'
        '<p>Первое <img src="$dataUri" alt="Встроенный рисунок"/> и второе '
        '<img src="$dataUri" alt="Повторный рисунок"/> и третье '
        '<img src="$dataUri" alt="Встроенный рисунок"/>.</p></body></html>';
    final input = Uint8List.fromList(utf8.encode(html));

    final epub = await service.convert(
      fileName: 'inline-images.html',
      input: input,
      outputFormat: 'epub',
    );
    final archive = ZipDecoder().decodeBytes(
      epub.bytes,
      verify: true,
      throwOnError: true,
    );
    final exportedImage = archive.find('EPUB/images/html-image-001.png');
    final exportedImageWithDistinctAlt = archive.find('EPUB/images/html-image-002.png');
    expect(exportedImage, isNotNull);
    expect(exportedImageWithDistinctAlt, isNotNull);
    expect(exportedImage!.content, orderedEquals(imageBytes));
    expect(exportedImageWithDistinctAlt!.content, orderedEquals(imageBytes));
    final chapter = utf8.decode(archive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(chapter, contains('alt="Встроенный рисунок"'));
    expect(chapter, contains('alt="Повторный рисунок"'));
    expect(
      RegExp(r'src="../images/html-image-001.png"').allMatches(chapter),
      hasLength(2),
    );
    expect(chapter, contains('src="../images/html-image-002.png"'));
    expect(chapter, isNot(contains('data:image/png;base64')));

    final fb2 = await service.convert(
      fileName: 'inline-images.html',
      input: input,
      outputFormat: 'fb2',
    );
    final fb2Xml = XmlDocument.parse(utf8.decode(fb2.bytes));
    final binaries = fb2Xml.findAllElements('binary').toList(growable: false);
    expect(binaries, hasLength(2));
    expect(binaries.map((node) => node.getAttribute('id')).toList(), [
      'html-image-001',
      'html-image-002',
    ]);
    for (final binary in binaries) {
      expect(base64.decode(binary.innerText), orderedEquals(imageBytes));
    }
    final fb2Text = utf8.decode(fb2.bytes);
    expect(
      RegExp(r'<image l:href="#html-image-001"/>').allMatches(fb2Text),
      hasLength(2),
    );
    expect(
      RegExp(r'<image l:href="#html-image-002"/>').allMatches(fb2Text),
      hasLength(1),
    );

    final markdown = await service.convert(
      fileName: 'inline-images.html',
      input: input,
      outputFormat: 'md',
    );
    final markdownText = utf8.decode(markdown.bytes);
    expect(markdownText, contains('Встроенный рисунок'));
    expect(markdownText, contains('Повторный рисунок'));
    expect(markdownText, isNot(contains('EINKXT_ASSET')));
  });

  test('ignores malformed and remote HTML image sources without fetching them', () async {
    final malformed = 'data:image/png;base64,${base64.encode(<int>[1, 2, 3])}';
    final png = img.Image(width: 3, height: 2);
    final truncatedPng = Uint8List.fromList(img.encodePng(png).take(33).toList());
    final truncated = 'data:image/png;base64,${base64.encode(truncatedPng)}';
    final oversizedHeader = Uint8List.fromList(img.encodePng(png));
    final header = ByteData.sublistView(oversizedHeader);
    header.setUint32(16, 5000, Endian.big);
    header.setUint32(20, 5000, Endian.big);
    final oversized = 'data:image/png;base64,${base64.encode(oversizedHeader)}';
    final mismatched = 'data:image/jpeg;base64,${base64.encode(img.encodePng(png))}';
    final html = '<html><body><p>'
        '<img src="$malformed" alt="Повреждённое изображение"/> '
        '<img src="$truncated" alt="Обрезанное изображение"/> '
        '<img src="$oversized" alt="Слишком большое изображение"/> '
        '<img src="$mismatched" alt="Несовпадающий формат"/> '
        '<img src="https://example.invalid/remote.png" alt="Внешнее изображение"/>'
        '</p></body></html>';
    final result = await service.convert(
      fileName: 'untrusted-images.html',
      input: Uint8List.fromList(utf8.encode(html)),
      outputFormat: 'epub',
    );
    final archive = ZipDecoder().decodeBytes(
      result.bytes,
      verify: true,
      throwOnError: true,
    );
    expect(archive.files.where((file) => file.name.startsWith('EPUB/images/')), isEmpty);
    final chapter = utf8.decode(archive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(chapter, contains('Повреждённое изображение'));
    expect(chapter, contains('Обрезанное изображение'));
    expect(chapter, contains('Слишком большое изображение'));
    expect(chapter, contains('Несовпадающий формат'));
    expect(chapter, contains('Внешнее изображение'));
    expect(chapter, isNot(contains('example.invalid')));
    expect(chapter, isNot(contains('data:image/png;base64')));
  });

  test('rejects excessively nested HTML before recursive extraction overflows', () async {
    final nested = '${List<String>.filled(300, "<div>").join()}Nested text${List<String>.filled(300, "</div>").join()}';
    await expectLater(
      service.convert(
        fileName: 'deep.html',
        input: Uint8List.fromList(utf8.encode(nested)),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
  });

  test('accepts HTM and XHTML extensions through the HTML5 importer', () async {
    const source = '<html lang="en"><head><title>Alternate HTML</title></head>'
        '<body><h2>Section</h2><p>Text survives.</p></body></html>';
    for (final name in ['book.htm', 'book.xhtml']) {
      final result = await service.convert(
        fileName: name,
        input: Uint8List.fromList(utf8.encode(source)),
        outputFormat: 'md',
      );
      final text = utf8.decode(result.bytes);
      expect(text, contains('# Alternate HTML'));
      expect(text, contains('## Section'));
      expect(text, contains('Text survives.'));
    }
  });

  test('preflights EPUB and Office ZIP expansion limits before inflation', () async {
    Uint8List withOversizedCentralDirectoryEntry(Uint8List source) {
      final bytes = Uint8List.fromList(source);
      final view = ByteData.sublistView(bytes);
      const eocd = 0x06054b50;
      var endOffset = -1;
      for (var offset = bytes.length - 22; offset >= 0; offset--) {
        if (view.getUint32(offset, Endian.little) == eocd &&
            offset + 22 + view.getUint16(offset + 20, Endian.little) == bytes.length) {
          endOffset = offset;
          break;
        }
      }
      expect(endOffset, greaterThanOrEqualTo(0));
      final centralOffset = view.getUint32(endOffset + 16, Endian.little);
      expect(view.getUint32(centralOffset, Endian.little), 0x02014b50);
      // The central-directory uncompressed-size field must be rejected
      // before ZipDecoder attempts to allocate or inflate the entry.
      view.setUint32(centralOffset + 24, 64 * 1024 * 1024 + 1, Endian.little);
      return bytes;
    }

    await expectLater(
      service.convert(
        fileName: 'oversized.epub',
        input: withOversizedCentralDirectoryEntry(_testEpub()),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
    await expectLater(
      service.convert(
        fileName: 'oversized.docx',
        input: withOversizedCentralDirectoryEntry(_testDocx()),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
  });

  test('rejects ZIP local-header mismatches and payload pointers outside data area', () async {
    Uint8List mutateLocalHeaderName(Uint8List source) {
      final bytes = Uint8List.fromList(source);
      final view = ByteData.sublistView(bytes);
      const eocd = 0x06054b50;
      var endOffset = -1;
      for (var offset = bytes.length - 22; offset >= 0; offset--) {
        if (view.getUint32(offset, Endian.little) == eocd &&
            offset + 22 + view.getUint16(offset + 20, Endian.little) == bytes.length) {
          endOffset = offset;
          break;
        }
      }
      expect(endOffset, greaterThanOrEqualTo(0));
      final centralOffset = view.getUint32(endOffset + 16, Endian.little);
      expect(view.getUint32(centralOffset, Endian.little), 0x02014b50);
      final localOffset = view.getUint32(centralOffset + 42, Endian.little);
      expect(view.getUint32(localOffset, Endian.little), 0x04034b50);
      final localNameLength = view.getUint16(localOffset + 26, Endian.little);
      expect(localNameLength, greaterThan(0));
      bytes[localOffset + 30] ^= 0x01;
      return bytes;
    }

    Uint8List pointCentralEntryIntoDirectory(Uint8List source) {
      final bytes = Uint8List.fromList(source);
      final view = ByteData.sublistView(bytes);
      const eocd = 0x06054b50;
      var endOffset = -1;
      for (var offset = bytes.length - 22; offset >= 0; offset--) {
        if (view.getUint32(offset, Endian.little) == eocd &&
            offset + 22 + view.getUint16(offset + 20, Endian.little) == bytes.length) {
          endOffset = offset;
          break;
        }
      }
      expect(endOffset, greaterThanOrEqualTo(0));
      final centralOffset = view.getUint32(endOffset + 16, Endian.little);
      view.setUint32(centralOffset + 42, centralOffset, Endian.little);
      return bytes;
    }

    for (final input in <({String name, Uint8List bytes})>[
      (name: 'mismatched.epub', bytes: _testEpub()),
      (name: 'mismatched.docx', bytes: _testDocx()),
    ]) {
      await expectLater(
        service.convert(
          fileName: input.name,
          input: mutateLocalHeaderName(input.bytes),
          outputFormat: 'fb2',
        ),
        throwsFormatException,
      );
      await expectLater(
        service.convert(
          fileName: input.name,
          input: pointCentralEntryIntoDirectory(input.bytes),
          outputFormat: 'fb2',
        ),
        throwsFormatException,
      );
    }
  });

  test('preserves core EPUB metadata through FB2 and back', () async {
    final fb2 = await service.convert(
      fileName: 'metadata.epub',
      input: _testEpub(),
      outputFormat: 'fb2',
    );
    final fb2Xml = utf8.decode(fb2.bytes);
    expect(fb2Xml, contains('<annotation><p>Описание книги</p></annotation>'));
    expect(fb2Xml, contains('<keywords>Фантастика, Приключения</keywords>'));
    expect(fb2Xml, contains('<date>2024-06-15</date>'));
    expect(fb2Xml, contains('<custom-info info-type="rights">All rights reserved</custom-info>'));
    expect(fb2Xml, contains('<publisher>Издательство EPUB</publisher>'));
    expect(fb2Xml, contains('<id>urn:test:book-001</id>'));

    final epub = await service.convert(
      fileName: 'metadata.fb2',
      input: fb2.bytes,
      outputFormat: 'epub',
    );
    final archive = ZipDecoder().decodeBytes(epub.bytes, verify: true, throwOnError: true);
    final package = archive.find('EPUB/package.opf');
    expect(package, isNotNull);
    final packageXml = utf8.decode(package!.content);
    expect(packageXml, contains('<dc:identifier id="pub-id">urn:test:book-001</dc:identifier>'));
    expect(packageXml, contains('<dc:description>Описание книги</dc:description>'));
    expect(packageXml, contains('<dc:publisher>Издательство EPUB</dc:publisher>'));
    expect(packageXml, contains('<dc:subject>Фантастика</dc:subject>'));
    expect(packageXml, contains('<dc:subject>Приключения</dc:subject>'));
    expect(packageXml, contains('<dc:date>2024-06-15</dc:date>'));
    expect(packageXml, contains('<dc:rights>All rights reserved</dc:rights>'));
  });

  test('preserves EPUB raster images in FB2 and uses alt text in text exports', () async {
    const pngBase64 =
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l3sAAAAASUVORK5CYII=';
    final fb2 = await service.convert(
      fileName: 'illustrated.epub',
      input: _testEpub(withImage: true),
      outputFormat: 'fb2',
    );
    final fb2Xml = utf8.decode(fb2.bytes);
    expect(fb2Xml, contains('<image l:href="#epub-image-001"/>'));
    expect(
      fb2Xml,
      contains('<binary id="epub-image-001" content-type="image/png">$pngBase64</binary>'),
    );
    expect(fb2Xml, contains('После изображения.'));

    final epubRoundTrip = await service.convert(
      fileName: 'illustrated.fb2',
      input: fb2.bytes,
      outputFormat: 'epub',
    );
    final roundTripArchive = ZipDecoder().decodeBytes(
      epubRoundTrip.bytes,
      verify: true,
      throwOnError: true,
    );
    final restoredImage = roundTripArchive.find('EPUB/images/fb2-image-001.png');
    expect(restoredImage, isNotNull);
    expect(restoredImage!.content, orderedEquals(base64.decode(pngBase64)));
    final restoredChapter = roundTripArchive.find('EPUB/text/chapter-001.xhtml');
    expect(restoredChapter, isNotNull);
    final restoredChapterText = utf8.decode(restoredChapter!.content);
    expect(
      restoredChapterText,
      contains('<img src="../images/fb2-image-001.png" alt="" />'),
    );
    expect(restoredChapterText, contains('После изображения.'));

    final markdown = await service.convert(
      fileName: 'illustrated.epub',
      input: _testEpub(withImage: true),
      outputFormat: 'md',
    );
    final markdownText = utf8.decode(markdown.bytes);
    expect(markdownText, contains('Иллюстрация'));
    expect(markdownText, contains('После изображения.'));
    expect(markdownText, isNot(contains('EINKXT_ASSET')));

    final externalImageText = await service.convert(
      fileName: 'external-image.epub',
      input: _testEpub(withExternalImage: true),
      outputFormat: 'md',
    );
    final externalMarkdown = utf8.decode(externalImageText.bytes);
    expect(externalMarkdown, contains('Внешняя иллюстрация'));
    expect(externalMarkdown, isNot(contains('EINKXT_ASSET')));
  });


  test('exports native DOCX with heading hierarchy and round-trips metadata', () async {
    final exported = await service.convert(
      fileName: 'source.docx',
      input: _testDocx(),
      outputFormat: 'docx',
    );
    expect(
      exported.mimeType,
      'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    );
    final archive = ZipDecoder().decodeBytes(
      exported.bytes,
      verify: true,
      throwOnError: true,
    );
    final document = utf8.decode(archive.find('word/document.xml')!.content);
    expect(document, contains('w:val="Heading1"'));
    expect(document, contains('w:val="Heading2"'));
    expect(document, contains('w:val="Heading3"'));
    expect(document, contains('w:val="Heading9"'));
    expect(document, contains('<w:tab/>'));
    expect(document, contains('<w:br/>'));
    expect(archive.find('docProps/custom.xml'), isNotNull);
    expect(document, contains('Подраздел 1.1'));
    final roundTrip = await service.convert(
      fileName: 'roundtrip.docx',
      input: exported.bytes,
      outputFormat: 'fb2',
    );
    final fb2 = utf8.decode(roundTrip.bytes);
    expect(fb2, contains('<book-title>DOCX книга</book-title>'));
    expect(fb2, contains('<publisher>Издательство DOCX</publisher>'));
    expect(fb2, contains('<id>urn:docx:001</id>'));
    expect(fb2, contains('<date>2021-11-12</date>'));
    expect(fb2, contains('Rights DOCX'));
    expect(fb2, contains('<title><p>Подраздел 1.1</p></title>'));
    expect(fb2, contains('<title><p>Глубокий раздел</p></title>'));

    final illustrated = await service.convert(
      fileName: 'illustrated.epub',
      input: _testEpub(withImage: true),
      outputFormat: 'docx',
    );
    final illustratedArchive = ZipDecoder().decodeBytes(illustrated.bytes, verify: true, throwOnError: true);
    final illustratedDocument = utf8.decode(illustratedArchive.find('word/document.xml')!.content);
    expect(illustratedDocument, contains('Иллюстрация'));
    expect(illustratedDocument, isNot(contains('EINKXT_ASSET')));
  });

  test('exports native ODT with heading hierarchy and round-trips metadata', () async {
    final exported = await service.convert(
      fileName: 'source.odt',
      input: _testOdt(),
      outputFormat: 'odt',
    );
    expect(exported.mimeType, 'application/vnd.oasis.opendocument.text');
    final archive = ZipDecoder().decodeBytes(
      exported.bytes,
      verify: true,
      throwOnError: true,
    );
    expect(archive.files.first.name, 'mimetype');
    expect(archive.files.first.isCompressed, isFalse);
    final content = utf8.decode(archive.find('content.xml')!.content);
    expect(content, contains('text:outline-level="1"'));
    expect(content, contains('text:outline-level="2"'));
    expect(content, contains('Глава ODT'));
    expect(content, contains('Подраздел ODT'));
    expect(content, contains('<text:tab/>'));
    expect(content, contains('<text:line-break/>'));
    expect(content, contains('<text:s text:c="2"/>'));
    final roundTrip = await service.convert(
      fileName: 'roundtrip.odt',
      input: exported.bytes,
      outputFormat: 'fb2',
    );
    final fb2 = utf8.decode(roundTrip.bytes);
    expect(fb2, contains('<book-title>ODT книга</book-title>'));
    expect(fb2, contains('<publisher>Издательство ODT</publisher>'));
    expect(fb2, contains('<id>urn:odt:001</id>'));
    expect(fb2, contains('<date>2020-03-04</date>'));
    expect(fb2, contains('Rights ODT'));
    expect(fb2, contains('<title><p>Глава ODT</p></title>'));
    expect(fb2, contains('<title><p>Подраздел ODT</p></title>'));

    final illustrated = await service.convert(
      fileName: 'illustrated.epub',
      input: _testEpub(withImage: true),
      outputFormat: 'odt',
    );
    final illustratedArchive = ZipDecoder().decodeBytes(illustrated.bytes, verify: true, throwOnError: true);
    final illustratedContent = utf8.decode(illustratedArchive.find('content.xml')!.content);
    expect(illustratedContent, contains('Иллюстрация'));
    expect(illustratedContent, isNot(contains('EINKXT_ASSET')));
  });

  test('imports and round-trips embedded DOCX images through native Office exports', () async {
    final source = img.Image(width: 3, height: 2);
    for (final pixel in source) {
      pixel
        ..r = 180
        ..g = 90
        ..b = 30;
    }
    final imageBytes = Uint8List.fromList(img.encodePng(source));
    final input = _testDocx(withImage: true, imageBytes: imageBytes);

    final fb2Result = await service.convert(
      fileName: 'illustrated.docx',
      input: input,
      outputFormat: 'fb2',
    );
    final fb2Xml = utf8.decode(fb2Result.bytes);
    expect(fb2Xml, contains('<image l:href="#docx-image-001"/>'));
    expect(fb2Xml, contains('<binary id="docx-image-001" content-type="image/png">'));

    final docxResult = await service.convert(
      fileName: 'illustrated.docx',
      input: input,
      outputFormat: 'docx',
    );
    final docxArchive = ZipDecoder().decodeBytes(
      docxResult.bytes,
      verify: true,
      throwOnError: true,
    );
    final restoredDocxImage = docxArchive.find('word/media/image-001.png');
    expect(restoredDocxImage, isNotNull);
    expect(restoredDocxImage!.content, orderedEquals(imageBytes));
    final documentXml = utf8.decode(docxArchive.find('word/document.xml')!.content);
    expect(documentXml, contains('r:embed="rIdImage1"'));
    expect(documentXml, contains('descr="Рисунок DOCX"'));
    expect(documentXml, contains('<wp:extent cx="1440000" cy="960000"/>'));
    expect(documentXml, contains('<a:ext cx="1440000" cy="960000"/>'));
    final relationshipsXml = utf8.decode(
      docxArchive.find('word/_rels/document.xml.rels')!.content,
    );
    expect(relationshipsXml, contains('Target="media/image-001.png"'));

    final docxRoundTrip = await service.convert(
      fileName: 'roundtrip.docx',
      input: docxResult.bytes,
      outputFormat: 'fb2',
    );
    final docxRoundTripXml = utf8.decode(docxRoundTrip.bytes);
    final docxBinary = XmlDocument.parse(docxRoundTripXml).findAllElements('binary').single;
    expect(base64.decode(docxBinary.innerText), orderedEquals(imageBytes));

    final odtResult = await service.convert(
      fileName: 'illustrated.docx',
      input: input,
      outputFormat: 'odt',
    );
    final odtArchive = ZipDecoder().decodeBytes(
      odtResult.bytes,
      verify: true,
      throwOnError: true,
    );
    final restoredOdtImage = odtArchive.find('Pictures/image-001.png');
    expect(restoredOdtImage, isNotNull);
    expect(restoredOdtImage!.content, orderedEquals(imageBytes));
    final odtContent = utf8.decode(odtArchive.find('content.xml')!.content);
    expect(odtContent, contains('xlink:href="Pictures/image-001.png"'));
    expect(odtContent, contains('<svg:title>Рисунок DOCX</svg:title>'));
    expect(odtContent, contains('svg:width="4.00cm" svg:height="2.67cm"'));
    expect(odtContent, isNot(contains('draw:style-name="Graphics"')));
    final odtRoundTrip = await service.convert(
      fileName: 'roundtrip.odt',
      input: odtResult.bytes,
      outputFormat: 'fb2',
    );
    final odtRoundTripXml = utf8.decode(odtRoundTrip.bytes);
    final odtBinary = XmlDocument.parse(odtRoundTripXml).findAllElements('binary').single;
    expect(base64.decode(odtBinary.innerText), orderedEquals(imageBytes));
  });

  test('rejects DOCX image parts with mismatched OPC content types', () async {
    await expectLater(
      service.convert(
        fileName: 'mismatched-content-type.docx',
        input: _testDocx(
          withImage: true,
          imageContentType: 'image/jpeg',
        ),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
  });

  test('rejects conflicting DOCX image content-type defaults', () async {
    await expectLater(
      service.convert(
        fileName: 'conflicting-content-types.docx',
        input: _testDocx(
          withImage: true,
          conflictingImageContentType: true,
        ),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
  });

  test('rejects duplicate DOCX relationship identifiers', () async {
    await expectLater(
      service.convert(
        fileName: 'duplicate-relationships.docx',
        input: _testDocx(
          withImage: true,
          duplicateRelationshipId: true,
        ),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
  });

  test('preserves multiple DOCX image relationships and unique DrawingML identifiers', () async {
    final firstImage = img.Image(width: 3, height: 2);
    for (final pixel in firstImage) {
      pixel
        ..r = 190
        ..g = 25
        ..b = 50;
    }
    final secondImage = img.Image(width: 2, height: 3);
    for (final pixel in secondImage) {
      pixel
        ..r = 20
        ..g = 75
        ..b = 210;
    }
    final firstBytes = Uint8List.fromList(img.encodePng(firstImage));
    final secondBytes = Uint8List.fromList(img.encodePng(secondImage));
    final input = _testDocx(
      withImage: true,
      withSecondImage: true,
      imageBytes: firstBytes,
      secondImageBytes: secondBytes,
    );

    final imported = await service.convert(
      fileName: 'two-images.docx',
      input: input,
      outputFormat: 'fb2',
    );
    final importedXml = XmlDocument.parse(utf8.decode(imported.bytes));
    final binaries = importedXml.findAllElements('binary').toList(growable: false);
    expect(binaries, hasLength(2));
    expect(binaries.map((node) => node.getAttribute('id')).toList(), [
      'docx-image-001',
      'docx-image-002',
    ]);
    expect(base64.decode(binaries[0].innerText), orderedEquals(firstBytes));
    expect(base64.decode(binaries[1].innerText), orderedEquals(secondBytes));

    final exported = await service.convert(
      fileName: 'two-images.docx',
      input: input,
      outputFormat: 'docx',
    );
    final archive = ZipDecoder().decodeBytes(
      exported.bytes,
      verify: true,
      throwOnError: true,
    );
    expect(
      archive.find('word/media/image-001.png')!.content,
      orderedEquals(firstBytes),
    );
    expect(
      archive.find('word/media/image-002.png')!.content,
      orderedEquals(secondBytes),
    );
    final document = utf8.decode(archive.find('word/document.xml')!.content);
    expect(document, contains('r:embed="rIdImage1"'));
    expect(document, contains('r:embed="rIdImage2"'));
    expect(document, contains('wp:docPr id="1"'));
    expect(document, contains('wp:docPr id="2"'));
    expect(document, contains('<pic:cNvPr id="1"'));
    expect(document, contains('<pic:cNvPr id="2"'));
    expect(document, contains('cx="1440000" cy="960000"'));
    expect(document, contains('cx="720000" cy="1080000"'));
  });

  test('imports and round-trips embedded ODT images through native Office exports', () async {
    final source = img.Image(width: 2, height: 3);
    for (final pixel in source) {
      pixel
        ..r = 25
        ..g = 140
        ..b = 220;
    }
    final imageBytes = Uint8List.fromList(img.encodePng(source));
    final input = _testOdt(withImage: true, imageBytes: imageBytes);

    final fb2Result = await service.convert(
      fileName: 'illustrated.odt',
      input: input,
      outputFormat: 'fb2',
    );
    final fb2Xml = utf8.decode(fb2Result.bytes);
    expect(fb2Xml, contains('<image l:href="#odt-image-001"/>'));
    final fb2Binary = XmlDocument.parse(fb2Xml).findAllElements('binary').single;
    expect(base64.decode(fb2Binary.innerText), orderedEquals(imageBytes));

    final odtResult = await service.convert(
      fileName: 'illustrated.odt',
      input: input,
      outputFormat: 'odt',
    );
    final odtArchive = ZipDecoder().decodeBytes(
      odtResult.bytes,
      verify: true,
      throwOnError: true,
    );
    final restoredOdtImage = odtArchive.find('Pictures/image-001.png');
    expect(restoredOdtImage, isNotNull);
    expect(restoredOdtImage!.content, orderedEquals(imageBytes));
    final manifest = utf8.decode(odtArchive.find('META-INF/manifest.xml')!.content);
    expect(manifest, contains('manifest:full-path="Pictures/image-001.png"'));
    final odtContent = utf8.decode(odtArchive.find('content.xml')!.content);
    expect(odtContent, contains('xlink:href="Pictures/image-001.png"'));
    expect(odtContent, contains('<svg:title>Рисунок ODT</svg:title>'));
    expect(odtContent, contains('svg:width="2.00cm" svg:height="3.00cm"'));

    final docxResult = await service.convert(
      fileName: 'illustrated.odt',
      input: input,
      outputFormat: 'docx',
    );
    final docxArchive = ZipDecoder().decodeBytes(
      docxResult.bytes,
      verify: true,
      throwOnError: true,
    );
    final restoredDocxImage = docxArchive.find('word/media/image-001.png');
    expect(restoredDocxImage, isNotNull);
    expect(restoredDocxImage!.content, orderedEquals(imageBytes));
    final docxXml = utf8.decode(docxArchive.find('word/document.xml')!.content);
    expect(docxXml, contains('r:embed="rIdImage1"'));
    expect(docxXml, contains('descr="Рисунок ODT"'));
  });

  test('rejects conflicting ODT image manifest media types', () async {
    await expectLater(
      service.convert(
        fileName: 'conflicting-manifest.odt',
        input: _testOdt(
          withImage: true,
          conflictingImageManifestEntry: true,
        ),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
    await expectLater(
      service.convert(
        fileName: 'mismatched-manifest.odt',
        input: _testOdt(
          withImage: true,
          imageManifestMediaType: 'image/jpeg',
        ),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
  });

  test('never fetches or embeds external Office image references', () async {
    final externalDocx = Archive()
      ..add(ArchiveFile.string(
        '[Content_Types].xml',
        '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
      ))
      ..add(ArchiveFile.string(
        'word/document.xml',
        '<?xml version="1.0"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
        '<w:body><w:p><w:r><w:drawing><wp:inline>'
        '<wp:docPr id="1" name="external" descr="Внешний рисунок"/>'
        '<a:blip r:embed="rIdExternal"/>'
        '</wp:inline></w:drawing></w:r></w:p></w:body></w:document>',
      ))
      ..add(ArchiveFile.string(
        'word/_rels/document.xml.rels',
        '<?xml version="1.0"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rIdExternal" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
        'Target="https://example.invalid/image.png" TargetMode="External"/>'
        '</Relationships>',
      ));
    final docx = await service.convert(
      fileName: 'external.docx',
      input: Uint8List.fromList(ZipEncoder().encodeBytes(externalDocx)),
      outputFormat: 'fb2',
    );
    final docxXml = utf8.decode(docx.bytes);
    expect(docxXml, contains('Внешний рисунок'));
    expect(XmlDocument.parse(docxXml).findAllElements('binary'), isEmpty);

    final externalOdt = Archive()
      ..add(ArchiveFile.noCompress(
        'mimetype',
        39,
        utf8.encode('application/vnd.oasis.opendocument.text'),
      ))
      ..add(ArchiveFile.string(
        'content.xml',
        '<?xml version="1.0"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:xlink="http://www.w3.org/1999/xlink">'
        '<office:body><office:text><text:p><draw:frame><svg:title>Внешний рисунок ODT</svg:title>'
        '<draw:image xlink:href="https://example.invalid/image.png"/></draw:frame></text:p>'
        '</office:text></office:body></office:document-content>',
      ));
    final odt = await service.convert(
      fileName: 'external.odt',
      input: Uint8List.fromList(ZipEncoder().encodeBytes(externalOdt)),
      outputFormat: 'fb2',
    );
    final odtXml = utf8.decode(odt.bytes);
    expect(odtXml, contains('Внешний рисунок ODT'));
    expect(XmlDocument.parse(odtXml).findAllElements('binary'), isEmpty);

    final invalidPng = Uint8List.fromList(utf8.encode('not a PNG image'));
    await expectLater(
      service.convert(
        fileName: 'mislabeled.docx',
        input: _testDocx(withImage: true, imageBytes: invalidPng),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
    await expectLater(
      service.convert(
        fileName: 'mislabeled.odt',
        input: _testOdt(withImage: true, imageBytes: invalidPng),
        outputFormat: 'fb2',
      ),
      throwsFormatException,
    );
  });

  test('imports valid heading-only DOCX and ODT documents', () async {
    final docxArchive = Archive()
      ..add(ArchiveFile.string(
        '[Content_Types].xml',
        '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
      ))
      ..add(ArchiveFile.string(
        'word/document.xml',
        '<?xml version="1.0"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
        '<w:r><w:t>Единственная глава DOCX</w:t></w:r></w:p></w:body></w:document>',
      ));
    final docx = await service.convert(
      fileName: 'headings.docx',
      input: Uint8List.fromList(ZipEncoder().encodeBytes(docxArchive)),
      outputFormat: 'fb2',
    );
    expect(utf8.decode(docx.bytes), contains('<title><p>Единственная глава DOCX</p></title>'));

    final odtArchive = Archive()
      ..add(ArchiveFile.noCompress(
        'mimetype',
        39,
        utf8.encode('application/vnd.oasis.opendocument.text'),
      ))
      ..add(ArchiveFile.string(
        'content.xml',
        '<?xml version="1.0"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
        '<office:body><office:text>'
        '<text:h text:outline-level="1">Единственная глава ODT</text:h>'
        '</office:text></office:body></office:document-content>',
      ));
    final odt = await service.convert(
      fileName: 'headings.odt',
      input: Uint8List.fromList(ZipEncoder().encodeBytes(odtArchive)),
      outputFormat: 'fb2',
    );
    expect(utf8.decode(odt.bytes), contains('<title><p>Единственная глава ODT</p></title>'));
  });

  test('preserves EPUB alphabetic and Roman ordered list types', () async {
    final result = await service.convert(
      fileName: 'typed-lists.epub',
      input: _testEpub(
        listMarkup: '<ol type="a"><li>Буква a</li><li>Буква b</li></ol>'
            '<ol type="A"><li>Буква A</li></ol>'
            '<ol type="i"><li>Римская i</li><li>Римская ii</li></ol>'
            '<ol type="I"><li>Римская I</li></ol>',
      ),
      outputFormat: 'md',
    );
    final markdown = utf8.decode(result.bytes);
    expect(markdown, contains('a. Буква a'));
    expect(markdown, contains('b. Буква b'));
    expect(markdown, contains('A. Буква A'));
    expect(markdown, contains('i. Римская i'));
    expect(markdown, contains('ii. Римская ii'));
    expect(markdown, contains('I. Римская I'));
  });

  test('preserves explicit alphabetic and Roman types for ambiguous singleton markers in EPUB', () async {
    const source = '<html><body><h1>Неоднозначные маркеры</h1>'
        '<ol type="a"><li>Буквенный пункт i</li></ol>'
        '<ol type="i"><li>Римский пункт i</li></ol>'
        '<ol type="A"><li>Буквенный пункт I</li></ol>'
        '<ol type="I"><li>Римский пункт I</li></ol>'
        '</body></html>';
    final result = await service.convert(fileName: 'ambiguous-list-types.html', input: Uint8List.fromList(utf8.encode(source)), outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(result.bytes, verify: true);
    final chapter = archive.files.firstWhere((file) => file.name.endsWith('chapter-001.xhtml'));
    final xhtml = utf8.decode(chapter.content as List<int>);
    expect(xhtml, contains('<ol type="a"><li>Буквенный пункт i</li></ol>'));
    expect(xhtml, contains('<ol type="i"><li>Римский пункт i</li></ol>'));
    expect(xhtml, contains('<ol type="A"><li>Буквенный пункт I</li></ol>'));
    expect(xhtml, contains('<ol type="I"><li>Римский пункт I</li></ol>'));
  });

  test('exports imported ordered and nested lists as semantic EPUB lists', () async {
    final source = '<html><body><h1>Списки</h1>'
        '<ol type="a"><li>Первый<ul><li>Вложенный</li></ul></li><li>Второй</li></ol>'
        '<ol type="I" start="4"><li>Четвёртый</li><li>Пятый</li></ol>'
        '</body></html>';
    final result = await service.convert(
      fileName: 'semantic-lists.html',
      input: Uint8List.fromList(utf8.encode(source)),
      outputFormat: 'epub',
    );
    final archive = ZipDecoder().decodeBytes(result.bytes, verify: true);
    final chapter = archive.files.firstWhere((file) => file.name.endsWith('chapter-001.xhtml'));
    final xhtml = utf8.decode(chapter.content as List<int>);
    expect(xhtml, contains('<ol type="a"><li>Первый<ul><li>Вложенный</li></ul></li><li>Второй</li></ol>'));
    expect(xhtml, contains('<ol type="I" start="4"><li>Четвёртый</li><li>Пятый</li></ol>'));
  });

  test('preserves HTML alphabetic and Roman ordered list types', () async {
    final extendedAlphabeticItems = List.generate(
      27,
      (index) => '<li>Элемент ${index + 1}</li>',
    ).join();
    final source = '<html><body><h1>Типы списков</h1>'
        '<ol type="a">$extendedAlphabeticItems</ol>'
        '<ol type="A"><li>Буква A</li></ol>'
        '<ol type="i"><li>Римская i</li><li>Римская ii</li>'
        '<li>Римская iii</li><li>Римская iv</li></ol>'
        '<ol type="I"><li>Римская I</li></ol>'
        '</body></html>';
    final result = await service.convert(
      fileName: 'typed-lists.html',
      input: Uint8List.fromList(utf8.encode(source)),
      outputFormat: 'md',
    );
    final markdown = utf8.decode(result.bytes);
    expect(markdown, contains('a. Элемент 1'));
    expect(markdown, contains('z. Элемент 26'));
    expect(markdown, contains('aa. Элемент 27'));
    expect(markdown, contains('A. Буква A'));
    expect(markdown, contains('i. Римская i'));
    expect(markdown, contains('ii. Римская ii'));
    expect(markdown, contains('iii. Римская iii'));
    expect(markdown, contains('iv. Римская iv'));
    expect(markdown, contains('I. Римская I'));
  });

  test('honors EPUB ordered list start, item value and reversed numbering', () async {
    final result = await service.convert(
      fileName: 'numbered-lists.epub',
      input: _testEpub(
        listMarkup: '<ol start="4"><li>Четвёртый</li><li value="9">Девятый</li>'
            '<li>Десятый</li></ol><ol reversed="reversed">'
            '<li>Второй в обратном списке</li><li>Первый в обратном списке</li></ol>',
      ),
      outputFormat: 'md',
    );
    final markdown = utf8.decode(result.bytes);
    expect(markdown, contains('4. Четвёртый'));
    expect(markdown, contains('9. Девятый'));
    expect(markdown, contains('10. Десятый'));
    expect(markdown, contains('2. Второй в обратном списке'));
    expect(markdown, contains('1. Первый в обратном списке'));
  });

  test('honors HTML ordered list start, item value and reversed numbering', () async {
    const source = '<html><body><h1>Нумерация</h1>'
        '<ol start="3"><li>Третий пункт</li><li value="8">Восьмой пункт</li>'
        '<li>Девятый пункт</li></ol>'
        '<ol reversed><li>Два</li><li>Один</li></ol>'
        '</body></html>';
    final result = await service.convert(
      fileName: 'numbered-lists.html',
      input: Uint8List.fromList(utf8.encode(source)),
      outputFormat: 'md',
    );
    final markdown = utf8.decode(result.bytes);
    expect(markdown, contains('3. Третий пункт'));
    expect(markdown, contains('8. Восьмой пункт'));
    expect(markdown, contains('9. Девятый пункт'));
    expect(markdown, contains('2. Два'));
    expect(markdown, contains('1. Один'));
  });

  test('preserves nested EPUB list structure in Markdown output', () async {
    final result = await service.convert(
      fileName: 'lists.epub',
      input: _testEpub(),
      outputFormat: 'md',
    );
    final markdown = utf8.decode(result.bytes);
    expect(markdown, contains('- Пункт A'));
    expect(markdown, contains('    - Вложенный A'));
  });

  test('preserves ordered and nested HTML lists in Markdown output', () async {
    const source = '<html><body><h1>Списки</h1>'
        '<ol><li>Первый пункт<ol><li>Вложенный нумерованный</li></ol></li>'
        '<li>Второй пункт</li></ol>'
        '<ul><li>Маркированный пункт</li></ul>'
        '</body></html>';
    final result = await service.convert(
      fileName: 'lists.html',
      input: Uint8List.fromList(utf8.encode(source)),
      outputFormat: 'md',
    );
    final markdown = utf8.decode(result.bytes);
    expect(markdown, contains('1. Первый пункт'));
    expect(markdown, contains('    1. Вложенный нумерованный'));
    expect(markdown, contains('2. Второй пункт'));
    expect(markdown, contains('- Маркированный пункт'));
  });

  test('preserves safe external hyperlinks imported from EPUB and FB2', () async {
    final epubInput = _testEpub(
      chapterOne: 'Перед <a href="https://example.org/epub?x=1&amp;y=2">EPUB-ссылка</a> '
          'и <a href="mailto:reader@example.org">почта</a> '
          'и <a href="javascript:alert(1)">опасная ссылка</a>.',
    );
    final epubToFb2 = await service.convert(
      fileName: 'linked.epub', input: epubInput, outputFormat: 'fb2');
    final epubToFb2Xml = utf8.decode(epubToFb2.bytes);
    expect(epubToFb2Xml, contains('<a l:href="https://example.org/epub?x=1&amp;y=2">EPUB-ссылка</a>'));
    expect(epubToFb2Xml, contains('<a l:href="mailto:reader@example.org">почта</a>'));
    expect(epubToFb2Xml, contains('опасная ссылка'));
    expect(epubToFb2Xml, isNot(contains('javascript:')));

    final epubToMarkdown = await service.convert(
      fileName: 'linked.epub', input: epubInput, outputFormat: 'md');
    final epubMarkdown = utf8.decode(epubToMarkdown.bytes);
    expect(epubMarkdown, contains('[EPUB-ссылка](<https://example.org/epub?x=1&y=2>)'));
    expect(epubMarkdown, contains('[почта](<mailto:reader@example.org>)'));
    expect(epubMarkdown, isNot(contains('javascript:')));

    const fb2Input = '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" '
        'xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><book-title>FB2 со ссылками</book-title><lang>ru</lang></title-info></description>'
        '<body><section><title><p>Глава</p></title>'
        '<p>Перед <a l:href="https://example.org/fb2">FB2-ссылка</a> после. '
        '<a l:href="mailto:reader@example.org">почта</a> '
        '<a l:href="javascript:alert(1)">опасная ссылка</a>.</p>'
        '</section></body></FictionBook>';
    final fb2Bytes = Uint8List.fromList(utf8.encode(fb2Input));
    final fb2ToEpub = await service.convert(
      fileName: 'linked.fb2', input: fb2Bytes, outputFormat: 'epub');
    final fb2EpubArchive = ZipDecoder().decodeBytes(
      fb2ToEpub.bytes, verify: true, throwOnError: true);
    final fb2Chapter = utf8.decode(
      fb2EpubArchive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(fb2Chapter, contains('<a href="https://example.org/fb2">FB2-ссылка</a>'));
    expect(fb2Chapter, contains('<a href="mailto:reader@example.org">почта</a>'));
    expect(fb2Chapter, contains('опасная ссылка'));
    expect(fb2Chapter, isNot(contains('javascript:')));

    final fb2ToMarkdown = await service.convert(
      fileName: 'linked.fb2', input: fb2Bytes, outputFormat: 'md');
    final fb2Markdown = utf8.decode(fb2ToMarkdown.bytes);
    expect(fb2Markdown, contains('[FB2-ссылка](<https://example.org/fb2>)'));
    expect(fb2Markdown, contains('[почта](<mailto:reader@example.org>)'));
    expect(fb2Markdown, isNot(contains('javascript:')));
  });

  test('preserves safe HTML hyperlinks through EPUB, FB2, Markdown and Office exports', () async {
    const html = '<html><body><h1>Книга со ссылками</h1>'
        '<p>Посетите <a href="https://example.com/a?x=1&amp;y=2">Example</a>, '
        '<a href="#chapter-2">вторую главу</a> и '
        '<a href="mailto:reader@example.com">почту</a>. '
        '<a href="javascript:alert(1)">опасная ссылка</a> '
        '<a href="../outside">относительный адрес</a> '
        '<a href="https://user:pass@example.com/private">ссылка с учётными данными</a>.</p>'
        '</body></html>';
    final input = Uint8List.fromList(utf8.encode(html));

    final epub = await service.convert(
      fileName: 'links.html', input: input, outputFormat: 'epub');
    final epubArchive = ZipDecoder().decodeBytes(
      epub.bytes, verify: true, throwOnError: true);
    final chapter = utf8.decode(
      epubArchive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(chapter, contains('<a href="https://example.com/a?x=1&amp;y=2">Example</a>'));
    expect(chapter, contains('вторую главу'));
    expect(chapter, isNot(contains('#chapter-2')));
    expect(chapter, contains('<a href="mailto:reader@example.com">почту</a>'));
    expect(chapter, contains('опасная ссылка'));
    expect(chapter, contains('относительный адрес'));
    expect(chapter, contains('ссылка с учётными данными'));
    expect(chapter, isNot(contains('javascript:')));
    expect(chapter, isNot(contains('user:pass')));

    final fb2 = await service.convert(
      fileName: 'links.html', input: input, outputFormat: 'fb2');
    final fb2Xml = utf8.decode(fb2.bytes);
    expect(fb2Xml, contains('<a l:href="https://example.com/a?x=1&amp;y=2">Example</a>'));
    expect(fb2Xml, contains('вторую главу'));
    expect(fb2Xml, isNot(contains('#chapter-2')));
    expect(fb2Xml, contains('<a l:href="mailto:reader@example.com">почту</a>'));
    expect(fb2Xml, isNot(contains('javascript:')));
    expect(fb2Xml, isNot(contains('user:pass')));

    final markdown = await service.convert(
      fileName: 'links.html', input: input, outputFormat: 'md');
    final markdownText = utf8.decode(markdown.bytes);
    expect(markdownText, contains('[Example](<https://example.com/a?x=1&y=2>)'));
    expect(markdownText, contains('вторую главу'));
    expect(markdownText, isNot(contains('#chapter-2')));
    expect(markdownText, contains('[почту](<mailto:reader@example.com>)'));
    expect(markdownText, isNot(contains('javascript:')));

    final plainText = await service.convert(
      fileName: 'links.html', input: input, outputFormat: 'txt');
    final plainTextBody = utf8.decode(plainText.bytes);
    expect(plainTextBody, contains('Example (https://example.com/a?x=1&y=2)'));
    expect(plainTextBody, contains('вторую главу'));
    expect(plainTextBody, isNot(contains('#chapter-2')));
    expect(plainTextBody, contains('почту (mailto:reader@example.com)'));

    final docx = await service.convert(
      fileName: 'links.html', input: input, outputFormat: 'docx');
    final docxArchive = ZipDecoder().decodeBytes(
      docx.bytes, verify: true, throwOnError: true);
    final docxXml = utf8.decode(docxArchive.find('word/document.xml')!.content);
    expect(docxXml, contains('https://example.com/a?x=1&amp;y=2'));
    expect(docxXml, contains('mailto:reader@example.com'));
    expect(docxXml, isNot(contains('javascript:')));

    final odt = await service.convert(
      fileName: 'links.html', input: input, outputFormat: 'odt');
    final odtArchive = ZipDecoder().decodeBytes(
      odt.bytes, verify: true, throwOnError: true);
    final odtXml = utf8.decode(odtArchive.find('content.xml')!.content);
    expect(odtXml, contains('https://example.com/a?x=1&amp;y=2'));
    expect(odtXml, contains('mailto:reader@example.com'));
    expect(odtXml, isNot(contains('javascript:')));
  });

  test('preserves preformatted HTML and Markdown code blocks across exports', () async {
    const code = '  final snippet = ```value```;\n\tprint(snippet);\n';
    const html = '<html><body><pre><code>  final snippet = ```value```;\n\tprint(snippet);\n</code></pre></body></html>';
    final htmlInput = Uint8List.fromList(utf8.encode(html));

    final markdown = await service.convert(
      fileName: 'code.html', input: htmlInput, outputFormat: 'md');
    final markdownText = utf8.decode(markdown.bytes);
    expect(markdownText, contains('''````
$code````'''));

    final plainText = await service.convert(
      fileName: 'code.html', input: htmlInput, outputFormat: 'txt');
    expect(utf8.decode(plainText.bytes), contains(code));

    final epub = await service.convert(
      fileName: 'code.html', input: htmlInput, outputFormat: 'epub');
    final epubArchive = ZipDecoder().decodeBytes(epub.bytes, verify: true, throwOnError: true);
    final epubChapter = utf8.decode(epubArchive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(epubChapter, contains('<pre><code>$code</code></pre>'));
    expect(epubChapter, isNot(contains('EINKXT_PREFORMATTED')));

    final fb2 = await service.convert(
      fileName: 'code.html', input: htmlInput, outputFormat: 'fb2');
    final fb2Text = utf8.decode(fb2.bytes);
    expect(fb2Text, contains('<code>$code</code>'));
    expect(fb2Text, isNot(contains('EINKXT_PREFORMATTED')));

    final docx = await service.convert(
      fileName: 'code.html', input: htmlInput, outputFormat: 'docx');
    final docxArchive = ZipDecoder().decodeBytes(docx.bytes, verify: true, throwOnError: true);
    final docxXml = utf8.decode(docxArchive.find('word/document.xml')!.content);
    final docxStyles = utf8.decode(docxArchive.find('word/styles.xml')!.content);
    expect(docxXml, contains('w:pStyle w:val="CodeBlock"'));
    expect(docxXml, contains('w:br'));
    expect(docxXml, contains('w:tab'));
    expect(docxStyles, contains('Courier New'));
    expect(docxXml, isNot(contains('EINKXT_PREFORMATTED')));

    final docxRoundTrip = await service.convert(
      fileName: 'code.docx', input: docx.bytes, outputFormat: 'md');
    expect(utf8.decode(docxRoundTrip.bytes), contains('''````
$code````'''));

    final odt = await service.convert(
      fileName: 'code.html', input: htmlInput, outputFormat: 'odt');
    final odtArchive = ZipDecoder().decodeBytes(odt.bytes, verify: true, throwOnError: true);
    final odtXml = utf8.decode(odtArchive.find('content.xml')!.content);
    expect(odtXml, contains('<text:line-break/>'));
    expect(odtXml, contains('text:style-name="CodeBlock"'));
    expect(odtXml, contains('<text:tab/>'));
    expect(odtXml, contains('final snippet = ```value```;'));
    expect(odtXml, isNot(contains('EINKXT_PREFORMATTED')));

    final odtRoundTrip = await service.convert(
      fileName: 'code.odt', input: odt.bytes, outputFormat: 'md');
    expect(utf8.decode(odtRoundTrip.bytes), contains('''````
$code````'''));

    const markdownSource = '```\n  final answer = 42;\n  print(answer);\n```\n';
    final markdownEpub = await service.convert(
      fileName: 'code.md',
      input: Uint8List.fromList(utf8.encode(markdownSource)),
      outputFormat: 'epub');
    final markdownArchive = ZipDecoder().decodeBytes(
      markdownEpub.bytes, verify: true, throwOnError: true);
    final markdownChapter = utf8.decode(
      markdownArchive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(markdownChapter, contains('<pre><code>'));
    expect(markdownChapter, contains('final answer = 42;'));
  });

  test('preserves EPUB preformatted code indentation and line breaks across exports', () async {
    const code = '  const marker = ```value```;\n\tprint(marker);\n';
    const html = '<html><body><pre><code>  const marker = ```value```;\n\tprint(marker);\n</code></pre></body></html>';
    final htmlInput = Uint8List.fromList(utf8.encode(html));
    final epub = await service.convert(
      fileName: 'code.html', input: htmlInput, outputFormat: 'epub');

    final markdown = await service.convert(
      fileName: 'code.epub', input: epub.bytes, outputFormat: 'md');
    expect(utf8.decode(markdown.bytes), contains('''````
$code````'''));

    final plainText = await service.convert(
      fileName: 'code.epub', input: epub.bytes, outputFormat: 'txt');
    expect(utf8.decode(plainText.bytes), contains(code));

    final fb2 = await service.convert(
      fileName: 'code.epub', input: epub.bytes, outputFormat: 'fb2');
    final fb2Text = utf8.decode(fb2.bytes);
    expect(fb2Text, contains('<code>$code</code>'));
    expect(fb2Text, isNot(contains('EINKXT_PREFORMATTED')));

    final docx = await service.convert(
      fileName: 'code.epub', input: epub.bytes, outputFormat: 'docx');
    final docxArchive = ZipDecoder().decodeBytes(
      docx.bytes, verify: true, throwOnError: true);
    final docxXml = utf8.decode(docxArchive.find('word/document.xml')!.content);
    expect(docxXml, contains('w:pStyle w:val="CodeBlock"'));
    expect(docxXml, contains('w:br'));
    expect(docxXml, contains('w:tab'));
    expect(docxXml, isNot(contains('EINKXT_PREFORMATTED')));

    final odt = await service.convert(
      fileName: 'code.epub', input: epub.bytes, outputFormat: 'odt');
    final odtArchive = ZipDecoder().decodeBytes(
      odt.bytes, verify: true, throwOnError: true);
    final odtXml = utf8.decode(odtArchive.find('content.xml')!.content);
    expect(odtXml, contains('<text:line-break/>'));
    expect(odtXml, contains('<text:tab/>'));
    expect(odtXml, contains('<text:s text:c="2"/>'));
    expect(odtXml, isNot(contains('EINKXT_PREFORMATTED')));
  });

  test('preserves code block language metadata across HTML, EPUB and Markdown', () async {
    const html = '<html><body><pre><code class="language-python">print("ok")\n</code></pre></body></html>';
    final htmlInput = Uint8List.fromList(utf8.encode(html));
    final epubFromHtml = await service.convert(
      fileName: 'python.html', input: htmlInput, outputFormat: 'epub');
    final htmlArchive = ZipDecoder().decodeBytes(
      epubFromHtml.bytes, verify: true, throwOnError: true);
    final htmlChapter = utf8.decode(
      htmlArchive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(htmlChapter, contains('class="language-python"'));

    final markdownFromEpub = await service.convert(
      fileName: 'python.epub', input: epubFromHtml.bytes, outputFormat: 'md');
    expect(
      utf8.decode(markdownFromEpub.bytes),
      contains('```python\nprint("ok")\n```'),
    );

    const naturalLanguageHtml = '<html><body><pre lang="en">plain text</pre></body></html>';
    final naturalLanguageEpub = await service.convert(
      fileName: 'natural-language.html',
      input: Uint8List.fromList(utf8.encode(naturalLanguageHtml)),
      outputFormat: 'epub',
    );
    final naturalLanguageArchive = ZipDecoder().decodeBytes(
      naturalLanguageEpub.bytes, verify: true, throwOnError: true);
    final naturalLanguageChapter = utf8.decode(
      naturalLanguageArchive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(naturalLanguageChapter, isNot(contains('class="language-en"')));

    const unsafeLanguageHtml =
        '<html><body><pre><code class="language-python&quot; onclick=&quot;alert(1)">print(1)</code></pre></body></html>';
    final unsafeLanguageEpub = await service.convert(
      fileName: 'unsafe-language.html',
      input: Uint8List.fromList(utf8.encode(unsafeLanguageHtml)),
      outputFormat: 'epub',
    );
    final unsafeLanguageArchive = ZipDecoder().decodeBytes(
      unsafeLanguageEpub.bytes, verify: true, throwOnError: true);
    final unsafeLanguageChapter = utf8.decode(
      unsafeLanguageArchive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(unsafeLanguageChapter, isNot(contains('onclick=')));
    expect(unsafeLanguageChapter, isNot(contains('class="language-python"')));
    const markdown = '```rust\nfn main() {}\n```';
    final markdownInput = Uint8List.fromList(utf8.encode(markdown));
    final epubFromMarkdown = await service.convert(
      fileName: 'rust.md', input: markdownInput, outputFormat: 'epub');
    final markdownArchive = ZipDecoder().decodeBytes(
      epubFromMarkdown.bytes, verify: true, throwOnError: true);
    final markdownChapter = utf8.decode(
      markdownArchive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(markdownChapter, contains('class="language-rust"'));

    final markdownRoundTrip = await service.convert(
      fileName: 'rust.epub', input: epubFromMarkdown.bytes, outputFormat: 'md');
    expect(
      utf8.decode(markdownRoundTrip.bytes),
      contains('```rust\nfn main() {}\n```'),
    );
  });
  test('preserves HTML and Markdown horizontal rules through EPUB and text exports', () async {
    const html = '<html><body><p>До разделителя</p><hr/><p>После разделителя</p></body></html>';
    final htmlInput = Uint8List.fromList(utf8.encode(html));

    final markdown = await service.convert(
      fileName: 'horizontal-rule.html', input: htmlInput, outputFormat: 'md');
    final markdownText = utf8.decode(markdown.bytes);
    expect(markdownText, contains('До разделителя\n\n---\n\nПосле разделителя'));

    final plainText = await service.convert(
      fileName: 'horizontal-rule.html', input: htmlInput, outputFormat: 'txt');
    expect(utf8.decode(plainText.bytes), contains('────────'));
    expect(utf8.decode(plainText.bytes), isNot(contains('EINKXT_HORIZONTAL_RULE')));

    final fb2 = await service.convert(
      fileName: 'horizontal-rule.html', input: htmlInput, outputFormat: 'fb2');
    final fb2Text = utf8.decode(fb2.bytes);
    expect(fb2Text, contains('────────'));
    expect(fb2Text, isNot(contains('EINKXT_HORIZONTAL_RULE')));

    final docx = await service.convert(
      fileName: 'horizontal-rule.html', input: htmlInput, outputFormat: 'docx');
    final docxArchive = ZipDecoder().decodeBytes(docx.bytes, verify: true, throwOnError: true);
    final docxXml = utf8.decode(docxArchive.find('word/document.xml')!.content);
    expect(docxXml, contains('────────'));
    expect(docxXml, isNot(contains('EINKXT_HORIZONTAL_RULE')));

    final odt = await service.convert(
      fileName: 'horizontal-rule.html', input: htmlInput, outputFormat: 'odt');
    final odtArchive = ZipDecoder().decodeBytes(odt.bytes, verify: true, throwOnError: true);
    final odtXml = utf8.decode(odtArchive.find('content.xml')!.content);
    expect(odtXml, contains('────────'));
    expect(odtXml, isNot(contains('EINKXT_HORIZONTAL_RULE')));

    final epub = await service.convert(
      fileName: 'horizontal-rule.html', input: htmlInput, outputFormat: 'epub');
    final archive = ZipDecoder().decodeBytes(epub.bytes, verify: true, throwOnError: true);
    final chapter = utf8.decode(archive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(chapter, contains('<hr />'));
    expect(chapter, isNot(contains('EINKXT_HORIZONTAL_RULE')));

    final markdownInput = Uint8List.fromList(utf8.encode(
      '# Разделы\n\nДо разделителя\n\n---\n\nПосле разделителя\n'));
    final markdownEpub = await service.convert(
      fileName: 'horizontal-rule.md', input: markdownInput, outputFormat: 'epub');
    final markdownArchive = ZipDecoder().decodeBytes(
      markdownEpub.bytes, verify: true, throwOnError: true);
    final markdownChapter = utf8.decode(
      markdownArchive.find('EPUB/text/chapter-001.xhtml')!.content);
    expect(markdownChapter, contains('<hr />'));
  });

  test('keeps inline HTML text together inside generic containers', () async {
    const html = '<html><body><div>Перед <strong>жирным</strong> и '
        '<span>выделенным <em>курсивом</em></span> после.<br>Новая строка.'
        '</div><blockquote>Цитата <em>выделена</em>.</blockquote>'
        '<div>Следующий <b>абзац</b>.</div></body></html>';
    final result = await service.convert(
      fileName: 'inline-containers.html',
      input: Uint8List.fromList(utf8.encode(html)),
      outputFormat: 'md',
    );
    final markdown = utf8.decode(result.bytes);
    final lineBreak = String.fromCharCode(10);
    final paragraphBreak = lineBreak * 2;
    expect(markdown, contains('Перед жирным и выделенным курсивом после.$lineBreak' 'Новая строка.'));
    expect(markdown, contains('Цитата выделена.'));
    expect(markdown, contains('Следующий абзац.'));
    expect(markdown, contains('Новая строка.$paragraphBreak' 'Цитата выделена.'));
    expect(markdown, isNot(contains('Перед$paragraphBreak' 'жирным')));
    expect(markdown, isNot(contains('выделенным$paragraphBreak' 'курсивом')));
  });

  test('round trips ODT lists with opaque style names and explicit starts', () async {
    final archive = Archive();
    final mime = utf8.encode('application/vnd.oasis.opendocument.text');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('content.xml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0">'
        '<office:automatic-styles><text:list-style style:name="Opaque42">'
        '<text:list-level-style-number text:level="1" style:num-format="A" style:num-suffix="."/>'
        '</text:list-style></office:automatic-styles><office:body><office:text>'
        '<text:list text:style-name="Opaque42"><text:list-item text:start-value="3">'
        '<text:p>Third</text:p></text:list-item><text:list-item text:start-value="8">'
        '<text:p>Eighth</text:p></text:list-item></text:list>'
        '</office:text></office:body></office:document-content>'));
    final input = Uint8List.fromList(ZipEncoder().encodeBytes(archive));
    final result = await service.convert(fileName: 'lists.odt', input: input, outputFormat: 'odt');
    final output = ZipDecoder().decodeBytes(result.bytes);
    final xml = utf8.decode(output.find('content.xml')!.content as List<int>);
    expect(xml, contains('style:num-format="A"'));
    expect(xml, contains('text:start-value="3"'));
    expect(xml, contains('text:start-value="8"'));
    expect(xml, contains('Third'));
    expect(xml, contains('Eighth'));
  });

  test('exports HTML ordered and nested lists as semantic DOCX and ODT lists', () async {
    const source = '<html><body><h1>Списки</h1>'
        '<ol type="A" start="3"><li>Третий пункт</li>'
        '<li value="8">Восьмой пункт</li><li>Девятый пункт'
        '<ul><li>Вложенный маркированный</li></ul></li></ol>'
        '<ul><li>Обычный маркированный</li></ul>'
        '<ol type="i"><li>Римский первый</li><li>Римский второй</li></ol>'
        '<ol start="4"><li>Четвёртый пункт</li></ol></body></html>';
    final input = Uint8List.fromList(utf8.encode(source));

    final docx = await service.convert(
      fileName: 'semantic-lists.html',
      input: input,
      outputFormat: 'docx',
    );
    final docxArchive = ZipDecoder().decodeBytes(
      docx.bytes,
      verify: true,
      throwOnError: true,
    );
    final documentXml = utf8.decode(docxArchive.find('word/document.xml')!.content);
    final numberingXml = utf8.decode(docxArchive.find('word/numbering.xml')!.content);
    expect(documentXml, contains('<w:numPr>'));
    expect(documentXml, contains('<w:ilvl w:val="1"/>'));
    expect(numberingXml, contains('<w:numFmt w:val="upperLetter"/>'));
    expect(numberingXml, contains('<w:numFmt w:val="bullet"/>'));
    expect(numberingXml, contains('<w:numFmt w:val="lowerRoman"/>'));
    expect(numberingXml, contains('<w:numFmt w:val="decimal"/>'));
    expect(numberingXml, contains('<w:startOverride w:val="3"/>'));
    expect(numberingXml, contains('<w:startOverride w:val="8"/>'));
    expect(numberingXml, contains('<w:lvlText w:val="%2."/>'));

    final odt = await service.convert(
      fileName: 'semantic-lists.html',
      input: input,
      outputFormat: 'odt',
    );
    final odtArchive = ZipDecoder().decodeBytes(
      odt.bytes,
      verify: true,
      throwOnError: true,
    );
    final contentXml = utf8.decode(odtArchive.find('content.xml')!.content);
    expect(contentXml, contains('text:style-name="ListUpperAlpha"'));
    expect(contentXml, contains('text:style-name="ListBullet"'));
    expect(contentXml, contains('<text:list-item text:start-value='));
    expect(contentXml, contains('Вложенный маркированный'));
    expect(contentXml, contains('Обычный маркированный'));
    expect(contentXml, contains('style:num-format="A"'));
    expect(contentXml, contains('style:num-format="i"'));
    expect(contentXml, contains('style:num-format="1"'));
    expect(contentXml, contains('text:start-value="3"'));
    expect(contentXml, contains('text:start-value="8"'));
    expect(contentXml, contains('text:level="2"'));

    final docxRoundTrip = await service.convert(
      fileName: 'semantic-lists.docx',
      input: docx.bytes,
      outputFormat: 'md',
    );
    final docxMarkdown = utf8.decode(docxRoundTrip.bytes);
    expect(docxMarkdown, contains('C. Третий пункт'));
    expect(docxMarkdown, contains('H. Восьмой пункт'));
    expect(docxMarkdown, contains('I. Девятый пункт'));
    expect(docxMarkdown, contains('    ◦ Вложенный маркированный'));
    expect(docxMarkdown, contains('• Обычный маркированный'));
    expect(docxMarkdown, contains('i. Римский первый'));
    expect(docxMarkdown, contains('ii. Римский второй'));
    expect(docxMarkdown, contains('4. Четвёртый пункт'));

    final odtRoundTrip = await service.convert(
      fileName: 'semantic-lists.odt',
      input: odt.bytes,
      outputFormat: 'md',
    );
    final odtMarkdown = utf8.decode(odtRoundTrip.bytes);
    expect(odtMarkdown, contains('C. Третий пункт'));
    expect(odtMarkdown, contains('H. Восьмой пункт'));
    expect(odtMarkdown, contains('I. Девятый пункт'));
    expect(odtMarkdown, contains('    ◦ Вложенный маркированный'));
    expect(odtMarkdown, contains('• Обычный маркированный'));
    expect(odtMarkdown, contains('i. Римский первый'));
    expect(odtMarkdown, contains('ii. Римский второй'));
    expect(odtMarkdown, contains('4. Четвёртый пункт'));
  });

  test('ODT list continuation respects independent lists and explicit references', () async {
    const content = '<?xml version="1.0"?><office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0">'
        '<office:automatic-styles><text:list-style style:name="N">'
        '<text:list-level-style-number text:level="1" style:num-format="1"/>'
        '</text:list-style><text:list-style style:name="Roman">'
        '<text:list-level-style-number text:level="1" style:num-format="i"/>'
        '</text:list-style></office:automatic-styles><office:body><office:text>'
        '<text:list xml:id="first" text:style-name="N">'
        '<text:list-header><text:p>List heading</text:p></text:list-header>'
        '<text:list-item><text:p>First</text:p></text:list-item>'
        '<text:list-item><text:p>Second</text:p></text:list-item></text:list>'
        '<text:list text:style-name="N"><text:list-item><text:p>Independent</text:p></text:list-item></text:list>'
        '<text:list text:style-name="N" text:continue-numbering="true">'
        '<text:list-item><text:p>Continued</text:p></text:list-item></text:list>'
        '<text:list text:style-name="N" text:continue-list="first">'
        '<text:list-item text:style-override="Roman"><text:p>Referenced</text:p></text:list-item></text:list>'
        '</office:text></office:body></office:document-content>';
    final archive = Archive()
      ..add(ArchiveFile.noCompress('mimetype', 39, utf8.encode('application/vnd.oasis.opendocument.text')))
      ..add(ArchiveFile.string('content.xml', content));
    final result = await service.convert(
      fileName: 'continued.odt',
      input: Uint8List.fromList(ZipEncoder().encodeBytes(archive)),
      outputFormat: 'odt',
    );
    final output = ZipDecoder().decodeBytes(result.bytes);
    final xml = utf8.decode(output.find('content.xml')!.content);
    expect(xml, contains('List heading'));
    expect(xml, contains('text:style-name="ListLowerRoman"'));
    final starts = RegExp(r'<text:list-item text:start-value="(\d+)">')
        .allMatches(xml).map((match) => int.parse(match.group(1)!)).toList();
    expect(starts, [1, 2, 1, 2, 3]);
  });

  test('imports RTF Unicode text, paragraphs and skips metadata destinations', () async {
    final rtf = r'{\rtf1\ansi\uc1{\fonttbl{\f0 Arial;}} \u1055?\u1088?\u1080?\u1074?\u1077?\u1090?{\*\generator ignored;}\par Второй\line ряд}';
    final converted = await service.convert(
      fileName: 'source.rtf',
      input: Uint8List.fromList(utf8.encode(rtf)),
      outputFormat: 'txt',
    );
    final text = utf8.decode(converted.bytes);
    expect(text, contains('Привет'));
    expect(text, contains('Второй ряд'));
    expect(text, isNot(contains('ignored')));
  });

  test('decodes Windows-1251 RTF hex escapes and rejects malformed groups', () async {
    final rtf = r"{\rtf1\ansi\ansicpg1251 \'cf\'f0\'e8\'e2\'e5\'f2}";
    final converted = await service.convert(
      fileName: 'legacy.rtf',
      input: Uint8List.fromList(utf8.encode(rtf)),
      outputFormat: 'txt',
    );
    expect(utf8.decode(converted.bytes), contains('Привет'));
    final binary = await service.convert(
      fileName: 'binary.rtf',
      input: Uint8List.fromList(utf8.encode(r'{\rtf1 before{\pict\bin3 }}{}after}')),
      outputFormat: 'txt',
    );
    expect(utf8.decode(binary.bytes), contains('beforeafter'));
    expect(
      () => service.convert(
        fileName: 'broken.rtf',
        input: Uint8List.fromList(utf8.encode(r'{\rtf1 broken')),
        outputFormat: 'txt',
      ),
      throwsFormatException,
    );
  });

  test('round-trips basic RTF text with escaped delimiters and Unicode', () async {
    final source = 'Первая {глава}\n\nТекст \\ с символами 📖 и табуляцией\tконец.';
    final rtf = await service.convert(
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode(source)),
      outputFormat: 'rtf',
    );
    expect(rtf.fileName, 'source.rtf');
    expect(rtf.mimeType, 'application/rtf');
    final restored = await service.convert(
      fileName: rtf.fileName,
      input: rtf.bytes,
      outputFormat: 'txt',
    );
    final text = utf8.decode(restored.bytes);
    expect(text, contains('Первая {глава}'));
    expect(text, contains('Текст \\ с символами 📖 и табуляцией'));
  });

  test('imports Kobo EPUB extensions and exports KEPUB-compatible EPUB 3 packages', () async {
    final source = _testEpub(chapterOne: 'Текст Kobo главы.');
    final converted = await service.convert(
      fileName: 'reader.kepub.epub',
      input: source,
      outputFormat: 'kepub',
    );
    expect(converted.fileName, 'reader.kepub.epub');
    expect(converted.mimeType, 'application/epub+zip');
    final archive = ZipDecoder().decodeBytes(converted.bytes);
    expect(archive.files.first.name, 'mimetype');
    expect(archive.files.first.isCompressed, isFalse);
    expect(archive.findFile('mimetype'), isNotNull);
    expect(utf8.decode(archive.findFile('mimetype')!.content as List<int>), 'application/epub+zip');
    final restored = await service.convert(
      fileName: converted.fileName,
      input: converted.bytes,
      outputFormat: 'txt',
    );
    expect(utf8.decode(restored.bytes), contains('Текст Kobo главы.'));
  });

  test('accepts the short .kepub extension for Kobo EPUB input', () async {
    final source = _testEpub(chapterOne: 'Short KEPUB extension.');
    final converted = await service.convert(
      fileName: 'reader.kepub',
      input: source,
      outputFormat: 'txt',
    );
    expect(utf8.decode(converted.bytes), contains('Short KEPUB extension.'));
  });

  test('preserves an FB3 cover even when it is absent from the body', () async {
    final result = await service.convert(
      fileName: 'book.fb3', input: _testFb3(withCover: true, typedImage: true), outputFormat: 'epub',
    );
    final archive = ZipDecoder().decodeBytes(result.bytes, verify: true, throwOnError: true);
    final opf = archive.files.firstWhere((file) => file.name.endsWith('.opf'));
    expect(utf8.decode(opf.content), contains('cover-image'));
    final fb3 = await service.convert(fileName: 'book.fb3', input: _testFb3(withCover: true), outputFormat: 'fb3');
    final restored = await service.convert(fileName: fb3.fileName, input: fb3.bytes, outputFormat: 'epub');
    final restoredArchive = ZipDecoder().decodeBytes(restored.bytes, verify: true, throwOnError: true);
    final restoredOpf = restoredArchive.files.firstWhere((file) => file.name.endsWith('.opf'));
    expect(utf8.decode(restoredOpf.content), contains('cover-image'));
  });

  test('rejects ambiguous FB3 Book and body relationships', () async {
    for (final input in [_testFb3(duplicateBook: true), _testFb3(duplicateBody: true)]) {
      await expectLater(
        service.convert(fileName: 'book.fb3', input: input, outputFormat: 'txt'),
        throwsA(isA<FormatException>().having((e) => e.message, 'message', contains('неоднозначные'))),
      );
    }
  });

  test('imports FB3 OPC packages with metadata and body structure', () async {
    final converted = await service.convert(
      fileName: 'book.fb3',
      input: _testFb3(),
      outputFormat: 'txt',
    );
    final text = utf8.decode(converted.bytes);
    expect(text, contains('Текст FB3 для проверки.'));
    expect(text, contains('Автор FB3'));
    expect(converted.fileName, 'book.txt');
  });

  test('exports FB3 and round-trips the OPC relationships and metadata', () async {
    final converted = await service.convert(
      fileName: 'book.txt',
      input: Uint8List.fromList(utf8.encode('Первая глава.\n\nТекст для FB3.')),
      outputFormat: 'fb3',
    );
    expect(converted.fileName, 'book.fb3');
    final archive = ZipDecoder().decodeBytes(converted.bytes, verify: true, throwOnError: true);
    expect(archive.findFile('fb3/description.xml'), isNotNull);
    expect(archive.findFile('fb3/body.xml'), isNotNull);
    expect(archive.findFile('fb3/_rels/description.xml.rels'), isNotNull);
    final restored = await service.convert(
      fileName: converted.fileName,
      input: converted.bytes,
      outputFormat: 'txt',
    );
    expect(utf8.decode(restored.bytes), contains('Текст для FB3.'));
  });

  test('imports and exports the FB3.zip wrapper format', () async {
    final converted = await service.convert(
      fileName: 'book.txt',
      input: Uint8List.fromList(utf8.encode('Содержимое FB3 ZIP.')),
      outputFormat: 'fb3zip',
    );
    expect(converted.fileName, 'book.fb3.zip');
    final wrapper = ZipDecoder().decodeBytes(converted.bytes, verify: true, throwOnError: true);
    expect(wrapper.files.where((file) => file.name.endsWith('.fb3')).length, 1);
    final restored = await service.convert(
      fileName: converted.fileName,
      input: converted.bytes,
      outputFormat: 'txt',
    );
    expect(utf8.decode(restored.bytes), contains('Содержимое FB3 ZIP.'));
  });

  test('reader indexes internal EPUB headings and resolves footnotes', () async {
    final document = await service.readBookForReader(fileName: 'book.epub',
      input: _testEpub(withInternalHeading: true, withFootnotes: true));
    final entry = document.chapters.singleWhere((item) => item.title == 'Глава A2');
    expect(document.text.substring(entry.offset), startsWith(entry.title));
    expect(document.notes.single.body, contains('Текст сноски'));
  });

  test('reader exposes FB3 illustrations before and after EPUB conversion', () async {
    final source = _testFb3(withImage: true);
    final book = await service.readBookForReader(fileName: 'book.fb3', input: source);
    expect(book.illustrations.single.bytes, isNotEmpty);
    final epub = await service.convert(fileName: 'book.fb3', input: source, outputFormat: 'epub');
    final converted = await service.readBookForReader(fileName: 'book.epub', input: epub.bytes);
    expect(converted.illustrations.single.bytes, orderedEquals(book.illustrations.single.bytes));
  });

  test('preserves bounded FB3 image relationships during import', () async {
    final converted = await service.convert(
      fileName: 'illustrated.fb3',
      input: _testFb3(withImage: true),
      outputFormat: 'epub',
    );
    final archive = ZipDecoder().decodeBytes(converted.bytes, verify: true, throwOnError: true);
    expect(archive.files.any((file) => file.name.toLowerCase().endsWith('.png')), isTrue);
  });

  test('rejects FB3 relationship traversal and unsafe ZIP paths', () async {
    await expectLater(
      service.convert(fileName: 'bad.fb3', input: _testFb3(unsafeBodyTarget: true), outputFormat: 'txt'),
      throwsFormatException,
    );
    await expectLater(
      service.convert(fileName: 'bad.fb3', input: _testFb3(extraName: '../escape.xml'), outputFormat: 'txt'),
      throwsFormatException,
    );
  });

  test('audits EPUB ZIP, OPF manifest and spine offline without a server', () async {
    final valid = await service.auditEpub(fileName: 'valid.epub', input: _testEpub());
    expect(valid['analysis_mode'], 'offline_flutter');
    expect(valid['missing'], isEmpty);
    expect(valid['missing_manifest'], isEmpty);
    expect(valid['offline_scope'], contains('manifest'));

    final broken = await service.auditEpub(
      fileName: 'broken.epub',
      input: _testEpub(omitSecondChapter: true),
    );
    expect(broken['missing'], isEmpty);
    expect(broken['missing_manifest'], hasLength(1));
    expect((broken['missing_manifest'] as List).single['resolved_target'], 'OEBPS/text/two.xhtml');
    expect(broken['missing_spine'], isEmpty);
    expect(broken['unique_repairs'], isEmpty);

    final navigation = await service.auditEpub(
      fileName: 'navigation.epub',
      input: _testEpub(withNavigation: true),
    );
    final navReport = navigation['navigation'] as Map;
    expect(navReport['internal_links'], 3);
    expect(navReport['missing_fragments'], hasLength(3));
    expect(navReport['healthy'], isFalse);
  });

  test('audits missing EPUB content resources and proposes unique offline repairs', () async {
    final report = await service.auditEpub(
      fileName: 'resources.epub',
      input: _testEpub(withBrokenResource: true),
    );
    final missing = report['missing'] as List;
    expect(missing, hasLength(1));
    expect(missing.single['kind'], 'content');
    expect(missing.single['resolved_target'], 'OEBPS/images/missing.png');
    final unique = report['unique_repairs'] as List;
    expect(unique, hasLength(1));
    expect(unique.single['replacement'], '../assets/missing.png');
  });

  test('uses the selected Windows-1251 encoding and keeps each TXT line separate', () async {
    final source = Uint8List.fromList([
      0xCF, 0xF0, 0xE8, 0xE2, 0xE5, 0xF2, 0x0A,
      0xCC, 0xE8, 0xF0,
    ]);
    final converted = await service.convert(
      fileName: 'windows-1251.txt',
      input: source,
      outputFormat: 'fb2',
      txtEncoding: 'cp1251',
      txtLineMode: 'lines',
    );
    final xml = XmlDocument.parse(utf8.decode(converted.bytes));
    final paragraphs = xml.findAllElements('p').map((element) => element.innerText).toList();
    expect(paragraphs, containsAllInOrder(['Привет', 'Мир']));
  });

  test('whole-file TXT paragraph mode normalizes all whitespace', () async {
    final converted = await service.convert(
      fileName: 'whole-file.txt',
      input: Uint8List.fromList(utf8.encode(' First   line\nSecond\tline ')),
      outputFormat: 'fb2',
      paragraphDetection: 'none',
    );
    final xml = XmlDocument.parse(utf8.decode(converted.bytes));
    final paragraphs = xml.findAllElements('p').map((element) => element.innerText).toList();
    expect(paragraphs, ['First line Second line']);
  });

  test('TXT line mode takes precedence over whole-file paragraph mode', () async {
    final converted = await service.convert(
      fileName: 'lines.txt',
      input: Uint8List.fromList(utf8.encode('First line\nSecond line')),
      outputFormat: 'fb2',
      txtLineMode: 'lines',
      paragraphDetection: 'none',
    );
    final xml = XmlDocument.parse(utf8.decode(converted.bytes));
    final paragraphs = xml.findAllElements('p').map((element) => element.innerText).toList();
    expect(paragraphs, containsAllInOrder(['First line', 'Second line']));
  });

  test('supports explicit UTF-16 little-endian TXT decoding', () async {
    final source = Uint8List.fromList([
      0xFF, 0xFE, 0x41, 0x00, 0x42, 0x00,
    ]);
    final converted = await service.convert(
      fileName: 'utf16.txt',
      input: source,
      outputFormat: 'fb2',
      txtEncoding: 'utf-16-le',
    );
    expect(utf8.decode(converted.bytes), contains('AB'));
  });

  test('auto UTF-16 detects a big-endian byte order mark', () async {
    final source = Uint8List.fromList([
      0xFE, 0xFF, 0x00, 0x41, 0x00, 0x42,
    ]);
    final converted = await service.convert(
      fileName: 'utf16-be.txt',
      input: source,
      outputFormat: 'fb2',
      txtEncoding: 'utf-16',
    );
    expect(utf8.decode(converted.bytes), contains('AB'));
  });

  test('decodes Windows-1252 punctuation explicitly', () async {
    final source = Uint8List.fromList([0x50, 0x72, 0x69, 0x63, 0x65, 0x3A, 0x20, 0x80]);
    final converted = await service.convert(
      fileName: 'windows-1252.txt',
      input: source,
      outputFormat: 'fb2',
      txtEncoding: 'cp1252',
    );
    expect(utf8.decode(converted.bytes), contains('Price: €'));
  });

  test('repairs uniquely identified EPUB resources offline and re-audits the result', () async {
    final original = _testEpub(withBrokenResource: true, withBrokenSrcset: true);
    final repaired = await service.repairEpub(
      fileName: 'resources.epub',
      input: original,
    );
    expect(repaired.mimeType, 'application/epub+zip');
    final report = await service.auditEpub(
      fileName: repaired.fileName,
      input: repaired.bytes,
    );
    expect(report['missing'], isEmpty);
    expect(report['unique_repairs'], isEmpty);
    expect(report['healthy'], isTrue);
  });

  test('audits and repairs missing OPF manifest resource references offline', () async {
    final original = _testEpub(
      withBrokenResource: true,
      withBrokenManifestResource: true,
    );
    final audit = await service.auditEpub(fileName: 'manifest.epub', input: original);
    final manifestIssues = audit['missing_manifest'] as List;
    expect(manifestIssues, hasLength(1));
    expect(manifestIssues.single['target'], 'images/missing.png');
    expect(audit['missing'], hasLength(1));
    expect(audit['unique_repairs'], hasLength(2));

    final repaired = await service.repairEpub(
      fileName: 'manifest.epub',
      input: original,
    );
    final verified = await service.auditEpub(
      fileName: repaired.fileName,
      input: repaired.bytes,
    );
    expect(verified['missing'], isEmpty);
    expect(verified['missing_manifest'], isEmpty);
    expect(verified['healthy'], isTrue);
  });

  test('does not split data-URI commas while auditing srcset resources', () async {
    final report = await service.auditEpub(
      fileName: 'srcset.epub',
      input: _testEpub(withBrokenResource: true, withBrokenSrcset: true),
    );
    final missing = report['missing'] as List;
    expect(missing, hasLength(2));
    expect(missing.where((item) => item['kind'] == 'srcset'), hasLength(1));
    expect(missing.where((item) => item['kind'] == 'content'), hasLength(1));
    expect(report['unique_repairs'], hasLength(2));
  });

  test('audits EPUB footnotes, backlinks and legacy named anchors offline', () async {
    final report = await service.auditEpub(
      fileName: 'footnotes.epub',
      input: _testEpub(withFootnotes: true),
    );
    final navigation = report['navigation'] as Map;
    expect(navigation['healthy'], isTrue);
    expect(navigation['footnotes'], 1);
    expect(navigation['note_backlinks'], 1);
    expect(navigation['orphan_footnotes'], isEmpty);
    expect(navigation['missing_backlinks'], isEmpty);
    expect(navigation['missing_fragments'], isEmpty);
    expect(navigation['internal_links'], 3);
  });

  test('audits cross-document notes with repeated IDs', () async {
    for (final wrong in [false, true]) {
      final report = await service.auditEpub(
        fileName: 'cross-spine.epub',
        input: _crossSpineNotesEpub(wrongBacklink: wrong),
      );
      final navigation = report['navigation'] as Map;
      expect(navigation['footnotes'], 2);
      expect(navigation['note_backlinks'], 2);
      expect(navigation['duplicate_ids'], isEmpty);
      expect((navigation['missing_backlinks'] as List).isNotEmpty, wrong);
      expect((navigation['broken_backlinks'] as List).isNotEmpty, wrong);
      expect(navigation['healthy'], !wrong);
    }
  });

  test('analyzes EPUB structure offline in a worker isolate', () async {
    final report = await service.analyzeStructure(
      fileName: 'structure.epub',
      input: _testEpub(
        chapterOne: List<String>.filled(100, 'слово').join(' '),
        chapterTwo: List<String>.filled(100, 'текст').join(' '),
      ),
      targetKb: 1,
      longSectionThresholdWords: 2,
    );
    expect(report['analysis_mode'], 'offline_flutter');
    expect(report['chapter_count'], 2);
    expect(report['top_level_heading_count'], greaterThanOrEqualTo(1));
    expect(report['word_count'], greaterThan(0));
    expect(report['target_kb'], 1);
    expect(report['long_sections'], isNotEmpty);
    expect(report['proposed_splits'], hasLength(2));
  });

  test('analyzes plain text without server and reports missing chapter headings', () async {
    final report = await service.analyzeStructure(
      fileName: 'plain.txt',
      input: Uint8List.fromList(utf8.encode('Просто текст без заголовков.\n\nЕщё один абзац.')),
    );
    expect(report['analysis_mode'], 'offline_flutter');
    expect(report['chapter_count'], 1);
    expect(report['missing_heading_count'], 1);
    expect(report['warnings'], isNotEmpty);
    expect(report['paragraph_count'], greaterThan(0));
  });

  test('rejects formats that are not implemented instead of faking conversion', () async {
    expect(
      () => service.convert(fileName: 'book.azw3', input: Uint8List(0), outputFormat: 'fb2'),
      throwsFormatException,
    );
  });
  test('preserves rich EPUB metadata through Markdown', () async {
    final markdown = await service.convert(
      fileName: 'book.epub', input: _testEpub(), outputFormat: 'md',
    );
    expect(utf8.decode(markdown.bytes), startsWith('---\n'));
    final fb2 = await service.convert(
      fileName: 'book.md', input: markdown.bytes, outputFormat: 'fb2',
    );
    final document = XmlDocument.parse(utf8.decode(fb2.bytes));
    expect(document.findAllElements('book-title').first.innerText, 'Книга EPUB');
    expect(document.findAllElements('lang').first.innerText, 'ru');
    expect(utf8.decode(fb2.bytes), contains('Описание книги'));
    expect(utf8.decode(fb2.bytes), contains('Издательство EPUB'));
  });

  test('preserves rights through Markdown and FictionBook', () async {
    final source = Uint8List.fromList(utf8.encode(
      '---\ntitle: Book\nrights: "© Автор"\n---\nBody.\n',
    ));
    final fb2 = await service.convert(fileName: 'book.md', input: source, outputFormat: 'fb2');
    expect(utf8.decode(fb2.bytes), contains('info-type="rights"'));
    final markdown = await service.convert(fileName: 'book.fb2', input: fb2.bytes, outputFormat: 'md');
    expect(utf8.decode(markdown.bytes), contains('rights: "© Автор"'));
  });


  test('preserves rights through Office formats', () async {
    final source = Uint8List.fromList(utf8.encode(
      '---\ntitle: Book\nrights: "© Автор"\n---\nBody.\n',
    ));
    for (final format in ['docx', 'odt']) {
      final office = await service.convert(fileName: 'book.md', input: source, outputFormat: format);
      final markdown = await service.convert(fileName: 'book.$format', input: office.bytes, outputFormat: 'md');
      expect(utf8.decode(markdown.bytes), contains('rights: "© Автор"'), reason: format);
    }
  });


  test('edits and clears rights in EPUB and FictionBook', () async {
    final source = Uint8List.fromList(utf8.encode('Body.'));
    for (final format in ['epub', 'fb2', 'fb3']) {
      final edited = await service.convert(fileName: 'book.txt', input: source,
          outputFormat: format, metadataEdits: const {'rights': '© Автор'});
      final metadata = await service.inspectBookMetadata(fileName: edited.fileName, input: edited.bytes);
      expect(metadata['rights'], '© Автор', reason: format);
      final cleared = await service.convert(fileName: edited.fileName, input: edited.bytes,
          outputFormat: format, metadataEdits: const {'rights': ''});
      final after = await service.inspectBookMetadata(fileName: cleared.fileName, input: cleared.bytes);
      expect(after['rights'] ?? '', '', reason: format);
    }
    await expectLater(service.convert(fileName: 'book.txt', input: source,
        outputFormat: 'azw3', metadataEdits: const {'rights': 'Copyright'}), throwsFormatException);
  });

}
