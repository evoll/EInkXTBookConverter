import 'dart:convert';
import 'dart:typed_data';
import 'package:archive/archive.dart';
import 'package:xml/xml.dart';
import 'package:markdown/markdown.dart' as md;
import 'package:html/dom.dart' as html_dom;
import 'package:html/parser.dart' as html_parser;

class BookSection {
  const BookSection({required this.title, required this.paragraphs});
  final String title;
  final List<String> paragraphs;
}

class BookContent {
  const BookContent({
    required this.title,
    required this.author,
    required this.paragraphs,
    this.language = 'ru',
    this.sections = const <BookSection>[],
  });
  final String title;
  final String author;
  final List<String> paragraphs;
  final String language;
  final List<BookSection> sections;
}

class ConvertedBook {
  const ConvertedBook({required this.fileName, required this.bytes, required this.mimeType});
  final String fileName;
  final Uint8List bytes;
  final String mimeType;
}

class ConversionService {
  const ConversionService();
  static const supportedInputs = <String>{'txt', 'md', 'markdown', 'fb2', 'epub', 'docx', 'odt', 'html', 'htm', 'xhtml'};
  static const supportedOutputs = <String>{'txt', 'md', 'fb2', 'epub'};

  Future<ConvertedBook> convert({
    required String fileName,
    required Uint8List input,
    required String outputFormat,
  }) async {
    final sourceExtension = _extension(fileName);
    final target = outputFormat.toLowerCase().replaceFirst('.', '');
    if (!supportedInputs.contains(sourceExtension)) {
      throw FormatException('Формат .$sourceExtension пока не поддерживается Flutter-движком.');
    }
    if (!supportedOutputs.contains(target)) {
      throw FormatException('Формат .$target пока не поддерживается Flutter-движком.');
    }
    final isEpub = sourceExtension == 'epub';
    final isOffice = sourceExtension == 'docx' || sourceExtension == 'odt';
    final isMarkdown = sourceExtension == 'md' || sourceExtension == 'markdown';
    final isHtml = sourceExtension == 'html' || sourceExtension == 'htm' || sourceExtension == 'xhtml';
    if (isHtml && input.length > 32 * 1024 * 1024) {
      throw const FormatException('HTML/XHTML document exceeds the 32 MiB import limit.');
    }
    final source = isEpub || isOffice ? null : _decode(input);
    final book = isEpub
        ? _parseEpub(input, fileName)
        : sourceExtension == 'docx'
            ? _parseDocx(input, fileName)
            : sourceExtension == 'odt'
                ? _parseOdt(input, fileName)
                : sourceExtension == 'fb2'
                    ? _parseFb2(source!, fileName)
                    : isHtml
                        ? _parseHtml(source!, fileName)
                        : isMarkdown
                            ? _parseMarkdown(source!, fileName)
                            : _parseText(source!, fileName);
    final bytes = (isMarkdown && target == 'md') || (isEpub && target == 'epub')
        ? Uint8List.fromList(input)
        : switch (target) {
            'fb2' => Uint8List.fromList(utf8.encode(_writeFb2(book))),
            'md' => Uint8List.fromList(utf8.encode(_writeText(book, markdown: true))),
            'epub' => _writeEpub(book),
            _ => Uint8List.fromList(utf8.encode(_writeText(book))),
          };
    return ConvertedBook(
      fileName: '${_stem(fileName)}.$target',
      bytes: bytes,
      mimeType: switch (target) {
        'fb2' => 'application/x-fictionbook+xml',
        'epub' => 'application/epub+zip',
        'md' => 'text/markdown',
        _ => 'text/plain',
      },
    );
  }

  String _extension(String name) {
    final index = name.lastIndexOf('.');
    return index < 0 ? '' : name.substring(index + 1).toLowerCase();
  }

  String _stem(String name) {
    final index = name.lastIndexOf('.');
    return index < 0 ? name : name.substring(0, index);
  }

  static const _windows1251High =
      'ЂЃ‚ѓ„…†‡€‰Љ‹ЊЌЋЏ'
      'ђ‘’“”•–—�™љ›њќћџ'
      ' ЎўЈ¤Ґ¦§Ё©Є«¬\u00ad®Ї'
      '°±Ііґµ¶·ё№є»јЅѕї'
      'АБВГДЕЖЗИЙКЛМНОП'
      'РСТУФХЦЧШЩЪЫЬЭЮЯ'
      'абвгдежзийклмноп'
      'рстуфхцчшщъыьэюя';

  String _decode(Uint8List bytes) {
    if (bytes.length >= 4 &&
        bytes[0] == 0xFF && bytes[1] == 0xFE &&
        bytes[2] == 0x00 && bytes[3] == 0x00) {
      return _decodeUtf32(bytes.sublist(4), littleEndian: true);
    }
    if (bytes.length >= 4 &&
        bytes[0] == 0x00 && bytes[1] == 0x00 &&
        bytes[2] == 0xFE && bytes[3] == 0xFF) {
      return _decodeUtf32(bytes.sublist(4), littleEndian: false);
    }
    if (bytes.length >= 2 && bytes[0] == 0xFF && bytes[1] == 0xFE) {
      return _decodeUtf16(bytes.sublist(2), littleEndian: true);
    }
    if (bytes.length >= 2 && bytes[0] == 0xFE && bytes[1] == 0xFF) {
      return _decodeUtf16(bytes.sublist(2), littleEndian: false);
    }
    final payload = bytes.length >= 3 &&
            bytes[0] == 0xEF && bytes[1] == 0xBB && bytes[2] == 0xBF
        ? bytes.sublist(3)
        : bytes;
    try {
      return utf8.decode(payload);
    } on FormatException {
      return _decodeWindows1251(payload);
    }
  }

  String _decodeUtf16(Uint8List bytes, {required bool littleEndian}) {
    if (bytes.length.isOdd) {
      throw const FormatException('Некорректный UTF-16: нечётное число байтов.');
    }
    final codePoints = <int>[];
    for (var i = 0; i < bytes.length; i += 2) {
      final unit = littleEndian
          ? bytes[i] | (bytes[i + 1] << 8)
          : (bytes[i] << 8) | bytes[i + 1];
      if (unit >= 0xD800 && unit <= 0xDBFF) {
        if (i + 3 >= bytes.length) {
          throw const FormatException('Некорректный UTF-16: отсутствует младший суррогат.');
        }
        final low = littleEndian
            ? bytes[i + 2] | (bytes[i + 3] << 8)
            : (bytes[i + 2] << 8) | bytes[i + 3];
        if (low < 0xDC00 || low > 0xDFFF) {
          throw const FormatException('Некорректный UTF-16: неверная суррогатная пара.');
        }
        codePoints.add(0x10000 + ((unit - 0xD800) << 10) + (low - 0xDC00));
        i += 2;
      } else if (unit >= 0xDC00 && unit <= 0xDFFF) {
        throw const FormatException('Некорректный UTF-16: младший суррогат без старшего.');
      } else {
        codePoints.add(unit);
      }
    }
    return String.fromCharCodes(codePoints);
  }

  String _decodeUtf32(Uint8List bytes, {required bool littleEndian}) {
    if (bytes.length % 4 != 0) {
      throw const FormatException('Некорректный UTF-32: длина не кратна четырём байтам.');
    }
    final codePoints = <int>[];
    for (var i = 0; i < bytes.length; i += 4) {
      final value = littleEndian
          ? bytes[i] | (bytes[i + 1] << 8) | (bytes[i + 2] << 16) | (bytes[i + 3] << 24)
          : (bytes[i] << 24) | (bytes[i + 1] << 16) | (bytes[i + 2] << 8) | bytes[i + 3];
      if (value > 0x10FFFF || (value >= 0xD800 && value <= 0xDFFF)) {
        throw const FormatException('Некорректная кодовая точка в UTF-32.');
      }
      codePoints.add(value);
    }
    return String.fromCharCodes(codePoints);
  }

  String _decodeWindows1251(Uint8List bytes) {
    final output = StringBuffer();
    for (final byte in bytes) {
      output.write(byte < 0x80 ? String.fromCharCode(byte) : _windows1251High[byte - 0x80]);
    }
    return output.toString();
  }

  String _decodeMarkdownEntities(String value) {
    const named = <String, String>{
      'amp': '&',
      'quot': '"',
      'apos': "'",
      'lt': '<',
      'gt': '>',
    };
    return value.replaceAllMapped(
      RegExp(r'&(#x[0-9a-fA-F]+|#\d+|amp|quot|apos|lt|gt);'),
      (match) {
        final entity = match[1]!;
        final namedValue = named[entity];
        if (namedValue != null) return namedValue;
        final codePoint = entity.startsWith('#x')
            ? int.tryParse(entity.substring(2), radix: 16)
            : int.tryParse(entity.substring(1));
        if (codePoint == null ||
            codePoint < 0 ||
            codePoint > 0x10FFFF ||
            (codePoint >= 0xD800 && codePoint <= 0xDFFF)) {
          return match[0]!;
        }
        return String.fromCharCode(codePoint);
      },
    );
  }

  static const _maxEpubInputBytes = 128 * 1024 * 1024;
  static const _maxEpubEntryBytes = 64 * 1024 * 1024;
  static const _maxEpubTotalBytes = 256 * 1024 * 1024;
  static const _maxEpubEntries = 10000;
  static const _maxEpubSpineItems = 2000;

  String _validateArchiveEntryName(String name) {
    if (name.isEmpty || name.startsWith('/') || name.contains(r'\') ||
        RegExp(r'^[A-Za-z]:').hasMatch(name) || name.contains('//')) {
      throw const FormatException('EPUB содержит небезопасный путь ZIP-записи.');
    }
    if (name.split('/').any((part) => part == '..' || part == '.')) {
      throw const FormatException('EPUB содержит небезопасный путь ZIP-записи.');
    }
    return name;
  }

  String _resolveEpubPath(String baseFile, String reference) {
    final uri = Uri.parse(reference);
    if (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/') || reference.contains(r'\')) {
      throw const FormatException('EPUB содержит внешнюю или абсолютную ссылку на ресурс.');
    }
    final parts = <String>[];
    if (baseFile.isNotEmpty) {
      final base = baseFile.split('/');
      if (base.isNotEmpty) base.removeLast();
      parts.addAll(base);
    }
    for (final encoded in uri.path.split('/')) {
      if (encoded.isEmpty || encoded == '.') continue;
      final segment = Uri.decodeComponent(encoded);
      if (segment == '..') {
        if (parts.isEmpty) throw const FormatException('Ссылка EPUB выходит за пределы корня пакета.');
        parts.removeLast();
      } else {
        if (segment.contains('/') || segment.contains(r'\')) {
          throw const FormatException('EPUB содержит некорректный сегмент пути.');
        }
        parts.add(segment);
      }
    }
    if (parts.isEmpty) throw const FormatException('EPUB содержит пустую ссылку на ресурс.');
    return parts.join('/');
  }

  ArchiveFile _requiredEpubFile(Archive archive, String path) {
    final file = archive.find(path);
    if (file == null || !file.isFile) throw FormatException('В EPUB отсутствует обязательный файл: $path');
    if (file.size > _maxEpubEntryBytes) throw FormatException('Файл EPUB превышает допустимый размер: $path');
    return file;
  }

  String _epubText(Archive archive, String path) {
    final file = _requiredEpubFile(archive, path);
    try {
      final bytes = file.content;
      if (bytes.length != file.size) {
        throw FormatException('Размер распакованной ZIP-записи не совпадает с заголовком: ${file.name}');
      }
      return utf8.decode(bytes, allowMalformed: false);
    } finally {
      file.clear();
    }
  }

  BookContent _parseEpub(Uint8List bytes, String fileName) {
    if (bytes.isEmpty || bytes.length > _maxEpubInputBytes) {
      throw const FormatException('Размер EPUB пуст или превышает лимит 128 МиБ.');
    }
    final archive = ZipDecoder().decodeBytes(bytes, verify: true, throwOnError: true);
    if (archive.isEmpty || archive.length > _maxEpubEntries) {
      throw const FormatException('EPUB содержит недопустимое количество ZIP-записей.');
    }
    final names = <String>{};
    var totalUncompressed = 0;
    for (final entry in archive.files) {
      _validateArchiveEntryName(entry.name);
      if (!names.add(entry.name)) throw FormatException('EPUB содержит повторяющуюся ZIP-запись: ${entry.name}');
      if (entry.isSymbolicLink) throw const FormatException('EPUB не должен содержать символические ссылки.');
      if (entry.size < 0 || entry.size > _maxEpubEntryBytes) {
        throw FormatException('Недопустимый размер ZIP-записи EPUB: ${entry.name}');
      }
      totalUncompressed += entry.size;
      if (totalUncompressed > _maxEpubTotalBytes) {
        throw const FormatException('Распакованный EPUB превышает лимит 256 МиБ.');
      }
    }
    ArchiveFile? firstFile;
    for (final entry in archive.files) {
      if (entry.isFile) {
        firstFile = entry;
        break;
      }
    }
    if (firstFile == null || firstFile.name != 'mimetype') {
      throw const FormatException('EPUB должен начинаться с ZIP-записи mimetype.');
    }
    final mimeEntry = _requiredEpubFile(archive, 'mimetype');
    if (mimeEntry.isCompressed || _epubText(archive, 'mimetype') != 'application/epub+zip') {
      throw const FormatException('EPUB содержит неверную или сжатую запись mimetype.');
    }

    final container = XmlDocument.parse(_epubText(archive, 'META-INF/container.xml'));
    XmlElement? rootfile;
    for (final candidate in container.descendants.whereType<XmlElement>()) {
      if (candidate.name.local == 'rootfile' &&
          candidate.getAttribute('media-type') == 'application/oebps-package+xml') {
        rootfile = candidate;
        break;
      }
    }
    final packageReference = rootfile?.getAttribute('full-path');
    if (packageReference == null || packageReference.isEmpty) {
      throw const FormatException('В EPUB не найден rootfile OPF-пакета.');
    }
    final opfPath = _resolveEpubPath('', packageReference);
    final opf = XmlDocument.parse(_epubText(archive, opfPath));
    XmlElement? metadata;
    XmlElement? manifest;
    XmlElement? spine;
    for (final element in opf.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'metadata') metadata ??= element;
      if (element.name.local == 'manifest') manifest ??= element;
      if (element.name.local == 'spine') spine ??= element;
    }
    final metadataElement = metadata;
    final manifestElement = manifest;
    final spineElement = spine;
    if (metadataElement == null || manifestElement == null || spineElement == null) {
      throw const FormatException('OPF EPUB не содержит metadata, manifest или spine.');
    }
    String metadataValue(String localName) {
      for (final element in metadataElement.descendants.whereType<XmlElement>()) {
        if (element.name.local == localName && element.innerText.trim().isNotEmpty) return element.innerText.trim();
      }
      return '';
    }
    final metadataTitle = metadataValue('title');
    final author = metadataValue('creator');
    final language = metadataValue('language');
    final items = <String, XmlElement>{};
    for (final item in manifestElement.childElements.where((element) => element.name.local == 'item')) {
      final id = item.getAttribute('id');
      if (id == null || id.isEmpty || items.containsKey(id)) {
        throw const FormatException('OPF EPUB содержит отсутствующий или повторяющийся ID manifest item.');
      }
      items[id] = item;
    }
    final readingOrder = <String>[];
    for (final itemref in spineElement.descendants.whereType<XmlElement>().where((element) => element.name.local == 'itemref')) {
      final idref = itemref.getAttribute('idref');
      if (idref == null || !items.containsKey(idref)) {
        throw const FormatException('OPF spine ссылается на отсутствующий manifest item.');
      }
      final item = items[idref]!;
      final mediaType = item.getAttribute('media-type') ?? '';
      if (mediaType == 'application/xhtml+xml' || mediaType == 'text/html') {
        final href = item.getAttribute('href');
        if (href == null || href.isEmpty) throw const FormatException('У XHTML manifest item отсутствует href.');
        readingOrder.add(_resolveEpubPath(opfPath, href));
      }
      if (readingOrder.length > _maxEpubSpineItems) {
        throw const FormatException('EPUB содержит слишком много документов в reading order.');
      }
    }
    if (readingOrder.isEmpty) throw const FormatException('В EPUB нет поддерживаемых XHTML-документов в spine.');

    var title = metadataTitle.isEmpty ? _stem(fileName) : metadataTitle;
    var titleFound = metadataTitle.isNotEmpty;
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    String plainText(XmlNode node, {bool skipNestedLists = false}) {
      if (node is XmlText) return node.value;
      if (node is! XmlElement) return '';
      final tag = node.name.local.toLowerCase();
      if (tag == 'script' || tag == 'style' || tag == 'noscript' || tag == 'nav') return '';
      if (tag == 'img') return node.getAttribute('alt') ?? '';
      if (tag == 'br') return '\n';
      if (skipNestedLists && (tag == 'ul' || tag == 'ol')) return '';
      return node.children.map((child) => plainText(child, skipNestedLists: skipNestedLists)).join();
    }

    for (final chapterPath in readingOrder) {
      final chapter = XmlDocument.parse(_epubText(archive, chapterPath));
      XmlElement? body;
      for (final element in chapter.descendants.whereType<XmlElement>()) {
        if (element.name.local.toLowerCase() == 'body') { body = element; break; }
      }
      if (body == null) throw FormatException('XHTML-документ EPUB не содержит body: $chapterPath');
      final chapterParagraphs = <String>[];
      var sectionTitle = '';
      var firstHeading = true;
      void collect(XmlNode node) {
        if (node is! XmlElement) return;
        final tag = node.name.local.toLowerCase();
        if (tag == 'script' || tag == 'style' || tag == 'noscript' || tag == 'nav') return;
        if (const {'h1', 'h2'}.contains(tag) && firstHeading) {
          firstHeading = false;
          final heading = plainText(node).trim();
          if (heading.isNotEmpty) {
            if (!titleFound && tag == 'h1') {
              title = heading;
              titleFound = true;
            } else {
              sectionTitle = heading;
            }
          }
          return;
        }
        if (tag == 'li') {
          final value = plainText(node, skipNestedLists: true).trim();
          if (value.isNotEmpty) chapterParagraphs.add(value);
          for (final child in node.children) {
            if (child is XmlElement && (child.name.local == 'ul' || child.name.local == 'ol')) collect(child);
          }
          return;
        }
        if (const {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'pre', 'blockquote',
          'figcaption', 'dt', 'dd', 'caption'}.contains(tag)) {
          final value = plainText(node).trim();
          if (value.isNotEmpty) chapterParagraphs.add(value);
          return;
        }
        if (tag == 'tr') {
          final cells = node.childElements
              .where((child) => child.name.local == 'th' || child.name.local == 'td')
              .map((cell) => plainText(cell).trim()).toList(growable: false);
          if (cells.any((cell) => cell.isNotEmpty)) chapterParagraphs.add(cells.join(' | '));
          return;
        }
        if (tag == 'img') {
          final alt = node.getAttribute('alt')?.trim() ?? '';
          if (alt.isNotEmpty) chapterParagraphs.add(alt);
          return;
        }
        for (final child in node.children) { collect(child); }
      }
      collect(body);
      paragraphs.addAll(chapterParagraphs);
      if (chapterParagraphs.isNotEmpty || sectionTitle.isNotEmpty) {
        sections.add(BookSection(title: sectionTitle, paragraphs: chapterParagraphs));
      }
    }
    if (paragraphs.isEmpty) throw const FormatException('В EPUB не найден читаемый текст в документах spine.');
    final parsedPaths = <String>{'mimetype', 'META-INF/container.xml', opfPath, ...readingOrder};
    // Verify CRCs for resources not needed by the text-only adapter too.
    // Each entry is released immediately to keep peak memory bounded.
    for (final entry in archive.files.where((file) => file.isFile && !parsedPaths.contains(file.name))) {
      final decoded = entry.content;
      if (decoded.length != entry.size) {
        throw FormatException('Размер распакованной ZIP-записи не совпадает с заголовком: ${entry.name}');
      }
      entry.clear();
    }
    return BookContent(title: title, author: author, paragraphs: paragraphs,
        language: language.isEmpty ? 'und' : language, sections: sections);
  }

  Uint8List _writeEpub(BookContent book) {
    final archive = Archive();
    final mime = utf8.encode('application/epub+zip');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/container.xml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/>'
        '</rootfiles></container>'));
    final identifier = 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}';
    final modified = DateTime.now().toUtc().toIso8601String();
    final creator = book.author.isEmpty ? '' : '<dc:creator>${_escapeXml(book.author)}</dc:creator>';
    final sections = book.sections.isEmpty
        ? <BookSection>[BookSection(title: '', paragraphs: book.paragraphs)]
        : book.sections;
    final chapterItems = <String>[];
    final spineItems = <String>[];
    final navigationItems = <String>[];
    for (var index = 0; index < sections.length; index++) {
      final section = sections[index];
      final number = (index + 1).toString().padLeft(3, '0');
      final id = 'chapter-$number';
      final href = 'text/$id.xhtml';
      final heading = section.title.isEmpty ? 'Chapter ${index + 1}' : section.title;
      chapterItems.add('<item id="$id" href="$href" media-type="application/xhtml+xml"/>');
      spineItems.add('<itemref idref="$id"/>');
      navigationItems.add('<li><a href="$href">${_escapeXml(heading)}</a></li>');
      final blocks = section.paragraphs.map((value) =>
          '<p>${_escapeXml(value).replaceAll('\n', '<br />')}</p>').join();
      final chapterHeading = section.title.isEmpty ? '' : '<h1>${_escapeXml(section.title)}</h1>';
      archive.add(ArchiveFile.string('EPUB/$href',
          '<?xml version="1.0" encoding="UTF-8"?>'
          '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="${_escapeXml(book.language)}" lang="${_escapeXml(book.language)}">'
          '<head><title>${_escapeXml(heading)}</title><link rel="stylesheet" type="text/css" href="../style.css"/></head>'
          '<body><section epub:type="bodymatter" xmlns:epub="http://www.idpf.org/2007/ops">'
          '$chapterHeading$blocks</section></body></html>'));
    }
    archive.add(ArchiveFile.string('EPUB/package.opf',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" version="3.0" unique-identifier="pub-id">'
        '<metadata><dc:identifier id="pub-id">${_escapeXml(identifier)}</dc:identifier>'
        '<dc:title>${_escapeXml(book.title)}</dc:title>$creator'
        '<dc:language>${_escapeXml(book.language.isEmpty ? 'und' : book.language)}</dc:language>'
        '<meta property="dcterms:modified">$modified</meta></metadata>'
        '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '${chapterItems.join()}<item id="style" href="style.css" media-type="text/css"/></manifest>'
        '<spine>${spineItems.join()}</spine></package>'));
    archive.add(ArchiveFile.string('EPUB/nav.xhtml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<head><title>Contents</title></head><body><nav epub:type="toc" id="toc">'
        '<h1>Contents</h1><ol>${navigationItems.join()}'
        '</ol></nav></body></html>'));
    archive.add(ArchiveFile.string('EPUB/style.css',
        'body { line-height: 1.5; margin: 5%; } p { text-indent: 1.2em; } h1 { text-align: center; }'));
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  Archive _decodeOfficeArchive(Uint8List bytes, String format) {
    if (bytes.isEmpty || bytes.length > _maxEpubInputBytes) {
      throw FormatException('$format: размер файла пуст или превышает лимит 128 МиБ.');
    }
    final archive = ZipDecoder().decodeBytes(bytes, verify: true, throwOnError: true);
    if (archive.isEmpty || archive.length > _maxEpubEntries) {
      throw FormatException('$format: недопустимое количество ZIP-записей.');
    }
    final names = <String>{};
    var totalUncompressed = 0;
    for (final entry in archive.files) {
      _validateArchiveEntryName(entry.name);
      if (!names.add(entry.name)) throw FormatException('$format: повторяющаяся ZIP-запись ${entry.name}.');
      if (entry.isSymbolicLink) throw FormatException('$format: символические ссылки запрещены.');
      if (entry.size < 0 || entry.size > _maxEpubEntryBytes) {
        throw FormatException('$format: недопустимый размер ZIP-записи ${entry.name}.');
      }
      totalUncompressed += entry.size;
      if (totalUncompressed > _maxEpubTotalBytes) {
        throw FormatException('$format: распакованный архив превышает лимит 256 МиБ.');
      }
    }
    return archive;
  }

  String _officeXml(Archive archive, String path, {bool required = true}) {
    final file = archive.find(path);
    if (file == null || !file.isFile) {
      if (!required) return '';
      throw FormatException('Office-пакет не содержит обязательный файл $path.');
    }
    if (file.size > _maxEpubEntryBytes) {
      throw FormatException('Office XML превышает допустимый размер: $path');
    }
    try {
      final bytes = file.content;
      if (bytes.length != file.size) {
        throw FormatException('Размер ZIP-записи не совпадает с заголовком: $path');
      }
      return utf8.decode(bytes, allowMalformed: false);
    } finally {
      file.clear();
    }
  }

  Map<String, String> _officeMetadataMap(Archive archive, String path) {
    final xml = _officeXml(archive, path, required: false);
    if (xml.isEmpty) return const <String, String>{};
    final document = XmlDocument.parse(xml);
    final values = <String, String>{};
    for (final element in document.descendants.whereType<XmlElement>()) {
      final value = element.innerText.trim();
      if (value.isNotEmpty) values.putIfAbsent(element.name.local, () => value);
    }
    return values;
  }

  String _officeAttribute(XmlElement element, String localName) {
    for (final attribute in element.attributes) {
      if (attribute.name.local == localName) return attribute.value;
    }
    return '';
  }

  String _officeLanguage(Archive archive, String path) {
    final xml = _officeXml(archive, path, required: false);
    if (xml.isEmpty) return '';
    final document = XmlDocument.parse(xml);
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'lang') {
        final value = _officeAttribute(element, 'val');
        if (value.isNotEmpty) return value;
      }
    }
    return '';
  }

  String _wordParagraphText(XmlNode node) {
    if (node is! XmlElement) return '';
    final tag = node.name.local;
    if (tag == 'del' || tag == 'instrText' || tag == 'fldChar') return '';
    if (tag == 't' || tag == 'delText') return node.innerText;
    if (tag == 'tab') return '\t';
    if (tag == 'br' || tag == 'cr') return '\n';
    if (tag == 'drawing' || tag == 'pict') {
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr') {
          final description = _officeAttribute(element, 'descr');
          final alt = description.isNotEmpty ? description : _officeAttribute(element, 'title');
          if (alt.isNotEmpty) return '[Изображение: $alt]';
        }
      }
      return '';
    }
    return node.children.map(_wordParagraphText).join();
  }

  BookContent _parseDocx(Uint8List bytes, String fileName) {
    final archive = _decodeOfficeArchive(bytes, 'DOCX');
    _officeXml(archive, '[Content_Types].xml');
    final document = XmlDocument.parse(_officeXml(archive, 'word/document.xml'));
    XmlElement? body;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'body') { body = element; break; }
    }
    if (body == null) throw const FormatException('DOCX не содержит w:body.');
    final metadata = _officeMetadataMap(archive, 'docProps/core.xml');
    final title = metadata['title'] ?? '';
    final author = metadata['creator'] ?? '';
    final language = metadata['language']?.isNotEmpty == true
        ? metadata['language']!
        : _officeLanguage(archive, 'word/styles.xml');
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(title: sectionTitle, paragraphs: List.unmodifiable(sectionParagraphs)));
      }
    }
    for (final paragraph in body.descendants.whereType<XmlElement>().where((e) => e.name.local == 'p')) {
      final styleElements = paragraph.descendants.whereType<XmlElement>()
          .where((e) => e.name.local == 'pStyle').toList(growable: false);
      final style = styleElements.isEmpty ? '' : _officeAttribute(styleElements.first, 'val');
      // Word's built-in Heading 1–9 styles all define structural boundaries.
      // Treat each as a section boundary instead of flattening lower-level headings.
      final isHeading = RegExp(r'^(?:Title|Heading\s*[1-9])$', caseSensitive: false).hasMatch(style);
      final value = _wordParagraphText(paragraph).replaceAll('\u00a0', ' ').trim();
      if (isHeading) {
        flushSection();
        sectionTitle = value;
        sectionParagraphs = <String>[];
        continue;
      }
      if (value.isEmpty) continue;
      final hasNumbering = paragraph.descendants.whereType<XmlElement>().any((e) => e.name.local == 'numPr');
      final text = hasNumbering ? '• $value' : value;
      paragraphs.add(text);
      sectionParagraphs.add(text);
    }
    flushSection();
    if (paragraphs.isEmpty) throw const FormatException('DOCX не содержит читаемых абзацев.');
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  String _odtParagraphText(XmlNode node) {
    if (node is XmlText) return node.value;
    if (node is! XmlElement) return '';
    switch (node.name.local) {
      case 's':
        final count = int.tryParse(_officeAttribute(node, 'c')) ?? 1;
        return List<String>.filled(count.clamp(1, 1000).toInt(), ' ').join();
      case 'tab':
        return '\t';
      case 'line-break':
        return '\n';
      default:
        return node.children.map(_odtParagraphText).join();
    }
  }

  BookContent _parseOdt(Uint8List bytes, String fileName) {
    final archive = _decodeOfficeArchive(bytes, 'ODT');
    ArchiveFile? firstFile;
    for (final entry in archive.files) {
      if (entry.isFile) { firstFile = entry; break; }
    }
    if (firstFile == null || firstFile.name != 'mimetype' || firstFile.isCompressed ||
        _officeXml(archive, 'mimetype') != 'application/vnd.oasis.opendocument.text') {
      throw const FormatException('ODT должен начинаться с несжатой записи mimetype с точным типом документа.');
    }
    final document = XmlDocument.parse(_officeXml(archive, 'content.xml'));
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(title: sectionTitle, paragraphs: List.unmodifiable(sectionParagraphs)));
      }
    }
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local != 'h' && element.name.local != 'p') continue;
      final value = _odtParagraphText(element).replaceAll('\u00a0', ' ').trim();
      if (value.isEmpty) continue;
      if (element.name.local == 'h') {
        flushSection();
        sectionTitle = value;
        sectionParagraphs = <String>[];
      } else {
        paragraphs.add(value);
        sectionParagraphs.add(value);
      }
    }
    flushSection();
    if (paragraphs.isEmpty) throw const FormatException('ODT не содержит читаемых абзацев.');
    final metadata = _officeMetadataMap(archive, 'meta.xml');
    final title = metadata['title'] ?? '';
    final author = metadata['initial-creator'] ?? '';
    final language = metadata['language'] ?? '';
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  BookContent _parseMarkdown(String text, String fileName) {
    final document = md.Document(extensionSet: md.ExtensionSet.gitHubFlavored);
    final nodes = document.parse(text);
    String plainText(md.Node node, {bool skipNestedLists = false}) {
      if (node is md.Element) {
        if (node.tag == 'img') return node.attributes['alt'] ?? '';
        if (node.tag == 'br') return '\n';
        if (skipNestedLists && (node.tag == 'ul' || node.tag == 'ol')) return '';
        return (node.children ?? const <md.Node>[])
            .map((child) => plainText(child, skipNestedLists: skipNestedLists))
            .join();
      }
      return node.textContent;
    }

    var title = _stem(fileName);
    var titleFound = false;
    final paragraphs = <String>[];
    void collect(md.Node node) {
      if (node is! md.Element) return;
      final tag = node.tag;
      if (tag == 'h1' && !titleFound) {
        final heading = plainText(node).trim();
        if (heading.isNotEmpty) {
          title = heading;
          titleFound = true;
        }
        return;
      }
      if (tag == 'li') {
        final value = plainText(node, skipNestedLists: true).trim();
        if (value.isNotEmpty) paragraphs.add(value);
        for (final child in node.children ?? const <md.Node>[]) {
          if (child is md.Element && (child.tag == 'ul' || child.tag == 'ol')) {
            collect(child);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'h1' || tag == 'h2' || tag == 'h3' ||
          tag == 'h4' || tag == 'h5' || tag == 'h6' || tag == 'pre') {
        final blockText = plainText(node);
        final value = (tag == 'pre' ? _decodeMarkdownEntities(blockText) : blockText).trim();
        if (value.isNotEmpty) paragraphs.add(value);
        return;
      }
      if (tag == 'tr') {
        final cells = (node.children ?? const <md.Node>[])
            .whereType<md.Element>()
            .where((child) => child.tag == 'th' || child.tag == 'td')
            .map((cell) => plainText(cell).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) paragraphs.add(cells.join(' | '));
        return;
      }
      for (final child in node.children ?? const <md.Node>[]) {
        collect(child);
      }
    }

    for (final node in nodes) {
      collect(node);
    }
    return BookContent(title: title, author: '', paragraphs: paragraphs);
  }

  BookContent _parseHtml(String text, String fileName) {
    final document = html_parser.parse(text);
    final forbidden = <String>{
      'script', 'style', 'noscript', 'template', 'iframe', 'frame',
      'object', 'embed', 'svg', 'math', 'canvas',
    };

    String plainText(html_dom.Node node, {bool skipNestedLists = false, int depth = 0}) {
      if (depth > 256) throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      if (node is html_dom.Element) {
        final tag = node.localName?.toLowerCase() ?? '';
        if (forbidden.contains(tag)) return '';
        if (tag == 'img') return node.attributes['alt'] ?? '';
        if (tag == 'br') return '\\n';
        if (skipNestedLists && (tag == 'ul' || tag == 'ol')) return '';
        return node.nodes
            .map((child) => plainText(child, skipNestedLists: skipNestedLists, depth: depth + 1))
            .join();
      }
      if (node is html_dom.Text) return node.data;
      return '';
    }

    var title = document.querySelector('title')?.text.trim() ?? '';
    if (title.isEmpty) title = document.querySelector('h1')?.text.trim() ?? '';
    if (title.isEmpty) title = _stem(fileName);
    String metaContent(String attribute, String expected) {
      for (final element in document.querySelectorAll('meta')) {
        if ((element.attributes[attribute] ?? '').toLowerCase() == expected) {
          return element.attributes['content']?.trim() ?? '';
        }
      }
      return '';
    }

    final author = metaContent('name', 'author');
    var language = document.documentElement?.attributes['lang']?.trim() ?? '';
    if (language.isEmpty) language = metaContent('http-equiv', 'content-language');
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionParagraphs = <String>[];

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
        ));
      }
    }

    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }

    void collect(html_dom.Node node, [int depth = 0]) {
      if (depth > 256) throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      if (node is html_dom.Text) {
        addParagraph(node.data.trim());
        return;
      }
      if (node is! html_dom.Element) return;
      final tag = node.localName?.toLowerCase() ?? '';
      if (forbidden.contains(tag)) return;
      if (RegExp(r'^h[1-6]$').hasMatch(tag)) {
        flushSection();
        sectionTitle = plainText(node, depth: depth).trim();
        sectionParagraphs = <String>[];
        return;
      }
      if (tag == 'img') {
        addParagraph((node.attributes['alt'] ?? '').trim());
        return;
      }
      if (tag == 'li') {
        addParagraph(plainText(node, skipNestedLists: true, depth: depth).trim());
        for (final child in node.nodes) {
          if (child is html_dom.Element) {
            final childTag = child.localName?.toLowerCase();
            if (childTag == 'ul' || childTag == 'ol') collect(child, depth + 1);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'pre' || tag == 'blockquote') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'tr') {
        final cells = node.children
            .where((child) => child.localName == 'th' || child.localName == 'td')
            .map((cell) => plainText(cell, depth: depth + 1).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) addParagraph(cells.join(' | '));
        return;
      }
      for (final child in node.nodes) {
        collect(child, depth + 1);
      }
    }

    final root = document.body ?? document.documentElement;
    if (root != null) collect(root);
    flushSection();
    return BookContent(
      title: title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  BookContent _parseText(String text, String fileName) {
    final normalized = text.replaceAll('\r\n', '\n').replaceAll('\r', '\n');
    final paragraphs = normalized
        .split(RegExp(r'\n[ \t]*\n+'))
        .map((block) => block
            .split('\n')
            .map((line) => line.trim())
            .where((line) => line.isNotEmpty)
            .join(' '))
        .where((value) => value.isNotEmpty)
        .toList(growable: false);
    return BookContent(title: _stem(fileName), author: '', paragraphs: paragraphs);
  }

  BookContent _parseFb2(String text, String fileName) {
    final document = XmlDocument.parse(text);
    XmlElement? titleInfo;
    XmlElement? mainBody;
    XmlElement? fallbackBody;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'title-info' && titleInfo == null) {
        titleInfo = element;
      } else if (element.name.local == 'body') {
        fallbackBody ??= element;
        final name = element.getAttribute('name');
        if (name == null || name == 'main') {
          mainBody = element;
          break;
        }
      }
    }
    String childText(XmlElement? parent, String localName) {
      if (parent == null) return '';
      for (final child in parent.childElements) {
        if (child.name.local == localName && child.innerText.trim().isNotEmpty) {
          return child.innerText.trim();
        }
      }
      return '';
    }
    final foundTitle = childText(titleInfo, 'book-title');
    final title = foundTitle.isEmpty ? _stem(fileName) : foundTitle;
    XmlElement? firstAuthor;
    for (final child in titleInfo?.childElements ?? const <XmlElement>[]) {
      if (child.name.local == 'author') {
        firstAuthor = child;
        break;
      }
    }
    final author = <String>[
      childText(firstAuthor, 'first-name'),
      childText(firstAuthor, 'middle-name'),
      childText(firstAuthor, 'last-name'),
    ].where((part) => part.isNotEmpty).join(' ');
    final body = mainBody ?? fallbackBody;
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    if (body != null) {
      void collectFb2Block(XmlElement element, List<String> destination) {
        if (element.name.local == 'section') return;
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = element.innerText.trim();
          if (value.isNotEmpty) {
            destination.add(value);
            if (!identical(destination, paragraphs)) paragraphs.add(value);
          }
          return;
        }
        for (final child in element.childElements) {
          collectFb2Block(child, destination);
        }
      }

      void collectFb2Section(XmlElement section) {
        var sectionTitle = '';
        for (final child in section.childElements) {
          if (child.name.local == 'title' && sectionTitle.isEmpty) {
            sectionTitle = child.innerText.trim();
            break;
          }
        }
        var sectionParagraphs = <String>[];
        var firstSegment = true;
        void flushSectionSegment() {
          if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
            sections.add(BookSection(
              title: firstSegment ? sectionTitle : '',
              paragraphs: List<String>.unmodifiable(sectionParagraphs),
            ));
            firstSegment = false;
            sectionParagraphs = <String>[];
          }
        }

        for (final child in section.childElements) {
          if (child.name.local == 'title') continue;
          if (child.name.local == 'section') {
            // Split the parent around nested sections so flattened exports retain
            // the exact source reading order.
            flushSectionSegment();
            collectFb2Section(child);
          } else {
            collectFb2Block(child, sectionParagraphs);
          }
        }
        flushSectionSegment();
      }

      for (final child in body.childElements) {
        if (child.name.local == 'section') {
          collectFb2Section(child);
        } else {
          collectFb2Block(child, paragraphs);
        }
      }
      if (paragraphs.isEmpty && body.innerText.trim().isNotEmpty) {
        paragraphs.add(body.innerText.trim());
      }
    }
    final language = childText(titleInfo, 'lang');
    return BookContent(
      title: title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'ru' : language,
      sections: sections,
    );
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    if (book.sections.isEmpty) {
      return '$title$author${book.paragraphs.join('\n\n')}\n';
    }
    final content = book.sections.map((section) {
      final heading = section.title.isEmpty ? '' : '${markdown ? '## ' : ''}${section.title}\n\n';
      return '$heading${section.paragraphs.join('\n\n')}';
    }).where((value) => value.isNotEmpty).join('\n\n');
    return '$title$author$content\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map((value) => '<p>${_escapeXml(value)}</p>').join()}</section>'
        : book.sections.map((section) {
            final heading = section.title.isEmpty ? '' : '<title><p>${_escapeXml(section.title)}</p></title>';
            final paragraphs = section.paragraphs.map((value) => '<p>${_escapeXml(value)}</p>').join();
            return '<section>$heading$paragraphs</section>';
          }).join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title><lang>${_escapeXml(book.language)}</lang></title-info>'
        '<document-info><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body>$sections</body></FictionBook>';
  }
}
, caseSensitive: false).hasMatch(style);
      final value = _wordParagraphText(paragraph).replaceAll('\u00a0', ' ').trim();
      if (isHeading) {
        flushSection();
        sectionTitle = value;
        sectionParagraphs = <String>[];
        continue;
      }
      if (value.isEmpty) continue;
      final hasNumbering = paragraph.descendants.whereType<XmlElement>().any((e) => e.name.local == 'numPr');
      final text = hasNumbering ? '• $value' : value;
      paragraphs.add(text);
      sectionParagraphs.add(text);
    }
    flushSection();
    if (paragraphs.isEmpty) throw const FormatException('DOCX не содержит читаемых абзацев.');
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  String _odtParagraphText(XmlNode node) {
    if (node is XmlText) return node.value;
    if (node is! XmlElement) return '';
    switch (node.name.local) {
      case 's':
        final count = int.tryParse(_officeAttribute(node, 'c')) ?? 1;
        return List<String>.filled(count.clamp(1, 1000).toInt(), ' ').join();
      case 'tab':
        return '\t';
      case 'line-break':
        return '\n';
      default:
        return node.children.map(_odtParagraphText).join();
    }
  }

  BookContent _parseOdt(Uint8List bytes, String fileName) {
    final archive = _decodeOfficeArchive(bytes, 'ODT');
    ArchiveFile? firstFile;
    for (final entry in archive.files) {
      if (entry.isFile) { firstFile = entry; break; }
    }
    if (firstFile == null || firstFile.name != 'mimetype' || firstFile.isCompressed ||
        _officeXml(archive, 'mimetype') != 'application/vnd.oasis.opendocument.text') {
      throw const FormatException('ODT должен начинаться с несжатой записи mimetype с точным типом документа.');
    }
    final document = XmlDocument.parse(_officeXml(archive, 'content.xml'));
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(title: sectionTitle, paragraphs: List.unmodifiable(sectionParagraphs)));
      }
    }
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local != 'h' && element.name.local != 'p') continue;
      final value = _odtParagraphText(element).replaceAll('\u00a0', ' ').trim();
      if (value.isEmpty) continue;
      if (element.name.local == 'h') {
        flushSection();
        sectionTitle = value;
        sectionParagraphs = <String>[];
      } else {
        paragraphs.add(value);
        sectionParagraphs.add(value);
      }
    }
    flushSection();
    if (paragraphs.isEmpty) throw const FormatException('ODT не содержит читаемых абзацев.');
    final metadata = _officeMetadataMap(archive, 'meta.xml');
    final title = metadata['title'] ?? '';
    final author = metadata['initial-creator'] ?? '';
    final language = metadata['language'] ?? '';
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  BookContent _parseMarkdown(String text, String fileName) {
    final document = md.Document(extensionSet: md.ExtensionSet.gitHubFlavored);
    final nodes = document.parse(text);
    String plainText(md.Node node, {bool skipNestedLists = false}) {
      if (node is md.Element) {
        if (node.tag == 'img') return node.attributes['alt'] ?? '';
        if (node.tag == 'br') return '\n';
        if (skipNestedLists && (node.tag == 'ul' || node.tag == 'ol')) return '';
        return (node.children ?? const <md.Node>[])
            .map((child) => plainText(child, skipNestedLists: skipNestedLists))
            .join();
      }
      return node.textContent;
    }

    var title = _stem(fileName);
    var titleFound = false;
    final paragraphs = <String>[];
    void collect(md.Node node) {
      if (node is! md.Element) return;
      final tag = node.tag;
      if (tag == 'h1' && !titleFound) {
        final heading = plainText(node).trim();
        if (heading.isNotEmpty) {
          title = heading;
          titleFound = true;
        }
        return;
      }
      if (tag == 'li') {
        final value = plainText(node, skipNestedLists: true).trim();
        if (value.isNotEmpty) paragraphs.add(value);
        for (final child in node.children ?? const <md.Node>[]) {
          if (child is md.Element && (child.tag == 'ul' || child.tag == 'ol')) {
            collect(child);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'h1' || tag == 'h2' || tag == 'h3' ||
          tag == 'h4' || tag == 'h5' || tag == 'h6' || tag == 'pre') {
        final blockText = plainText(node);
        final value = (tag == 'pre' ? _decodeMarkdownEntities(blockText) : blockText).trim();
        if (value.isNotEmpty) paragraphs.add(value);
        return;
      }
      if (tag == 'tr') {
        final cells = (node.children ?? const <md.Node>[])
            .whereType<md.Element>()
            .where((child) => child.tag == 'th' || child.tag == 'td')
            .map((cell) => plainText(cell).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) paragraphs.add(cells.join(' | '));
        return;
      }
      for (final child in node.children ?? const <md.Node>[]) {
        collect(child);
      }
    }

    for (final node in nodes) {
      collect(node);
    }
    return BookContent(title: title, author: '', paragraphs: paragraphs);
  }

  BookContent _parseHtml(String text, String fileName) {
    final document = html_parser.parse(text);
    final forbidden = <String>{
      'script', 'style', 'noscript', 'template', 'iframe', 'frame',
      'object', 'embed', 'svg', 'math', 'canvas',
    };

    String plainText(html_dom.Node node, {bool skipNestedLists = false, int depth = 0}) {
      if (depth > 256) throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      if (node is html_dom.Element) {
        final tag = node.localName?.toLowerCase() ?? '';
        if (forbidden.contains(tag)) return '';
        if (tag == 'img') return node.attributes['alt'] ?? '';
        if (tag == 'br') return '\\n';
        if (skipNestedLists && (tag == 'ul' || tag == 'ol')) return '';
        return node.nodes
            .map((child) => plainText(child, skipNestedLists: skipNestedLists, depth: depth + 1))
            .join();
      }
      if (node is html_dom.Text) return node.data;
      return '';
    }

    var title = document.querySelector('title')?.text.trim() ?? '';
    if (title.isEmpty) title = document.querySelector('h1')?.text.trim() ?? '';
    if (title.isEmpty) title = _stem(fileName);
    String metaContent(String attribute, String expected) {
      for (final element in document.querySelectorAll('meta')) {
        if ((element.attributes[attribute] ?? '').toLowerCase() == expected) {
          return element.attributes['content']?.trim() ?? '';
        }
      }
      return '';
    }

    final author = metaContent('name', 'author');
    var language = document.documentElement?.attributes['lang']?.trim() ?? '';
    if (language.isEmpty) language = metaContent('http-equiv', 'content-language');
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionParagraphs = <String>[];

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
        ));
      }
    }

    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }

    void collect(html_dom.Node node, [int depth = 0]) {
      if (depth > 256) throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      if (node is html_dom.Text) {
        addParagraph(node.data.trim());
        return;
      }
      if (node is! html_dom.Element) return;
      final tag = node.localName?.toLowerCase() ?? '';
      if (forbidden.contains(tag)) return;
      if (RegExp(r'^h[1-6]$').hasMatch(tag)) {
        flushSection();
        sectionTitle = plainText(node, depth: depth).trim();
        sectionParagraphs = <String>[];
        return;
      }
      if (tag == 'img') {
        addParagraph((node.attributes['alt'] ?? '').trim());
        return;
      }
      if (tag == 'li') {
        addParagraph(plainText(node, skipNestedLists: true, depth: depth).trim());
        for (final child in node.nodes) {
          if (child is html_dom.Element) {
            final childTag = child.localName?.toLowerCase();
            if (childTag == 'ul' || childTag == 'ol') collect(child, depth + 1);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'pre' || tag == 'blockquote') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'tr') {
        final cells = node.children
            .where((child) => child.localName == 'th' || child.localName == 'td')
            .map((cell) => plainText(cell, depth: depth + 1).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) addParagraph(cells.join(' | '));
        return;
      }
      for (final child in node.nodes) {
        collect(child, depth + 1);
      }
    }

    final root = document.body ?? document.documentElement;
    if (root != null) collect(root);
    flushSection();
    return BookContent(
      title: title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  BookContent _parseText(String text, String fileName) {
    final normalized = text.replaceAll('\r\n', '\n').replaceAll('\r', '\n');
    final paragraphs = normalized
        .split(RegExp(r'\n[ \t]*\n+'))
        .map((block) => block
            .split('\n')
            .map((line) => line.trim())
            .where((line) => line.isNotEmpty)
            .join(' '))
        .where((value) => value.isNotEmpty)
        .toList(growable: false);
    return BookContent(title: _stem(fileName), author: '', paragraphs: paragraphs);
  }

  BookContent _parseFb2(String text, String fileName) {
    final document = XmlDocument.parse(text);
    XmlElement? titleInfo;
    XmlElement? mainBody;
    XmlElement? fallbackBody;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'title-info' && titleInfo == null) {
        titleInfo = element;
      } else if (element.name.local == 'body') {
        fallbackBody ??= element;
        final name = element.getAttribute('name');
        if (name == null || name == 'main') {
          mainBody = element;
          break;
        }
      }
    }
    String childText(XmlElement? parent, String localName) {
      if (parent == null) return '';
      for (final child in parent.childElements) {
        if (child.name.local == localName && child.innerText.trim().isNotEmpty) {
          return child.innerText.trim();
        }
      }
      return '';
    }
    final foundTitle = childText(titleInfo, 'book-title');
    final title = foundTitle.isEmpty ? _stem(fileName) : foundTitle;
    XmlElement? firstAuthor;
    for (final child in titleInfo?.childElements ?? const <XmlElement>[]) {
      if (child.name.local == 'author') {
        firstAuthor = child;
        break;
      }
    }
    final author = <String>[
      childText(firstAuthor, 'first-name'),
      childText(firstAuthor, 'middle-name'),
      childText(firstAuthor, 'last-name'),
    ].where((part) => part.isNotEmpty).join(' ');
    final body = mainBody ?? fallbackBody;
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    if (body != null) {
      void collectFb2Block(XmlElement element, List<String> destination) {
        if (element.name.local == 'section') return;
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = element.innerText.trim();
          if (value.isNotEmpty) {
            destination.add(value);
            if (!identical(destination, paragraphs)) paragraphs.add(value);
          }
          return;
        }
        for (final child in element.childElements) {
          collectFb2Block(child, destination);
        }
      }

      void collectFb2Section(XmlElement section) {
        var sectionTitle = '';
        for (final child in section.childElements) {
          if (child.name.local == 'title' && sectionTitle.isEmpty) {
            sectionTitle = child.innerText.trim();
            break;
          }
        }
        var sectionParagraphs = <String>[];
        var firstSegment = true;
        void flushSectionSegment() {
          if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
            sections.add(BookSection(
              title: firstSegment ? sectionTitle : '',
              paragraphs: List<String>.unmodifiable(sectionParagraphs),
            ));
            firstSegment = false;
            sectionParagraphs = <String>[];
          }
        }

        for (final child in section.childElements) {
          if (child.name.local == 'title') continue;
          if (child.name.local == 'section') {
            // Split the parent around nested sections so flattened exports retain
            // the exact source reading order.
            flushSectionSegment();
            collectFb2Section(child);
          } else {
            collectFb2Block(child, sectionParagraphs);
          }
        }
        flushSectionSegment();
      }

      for (final child in body.childElements) {
        if (child.name.local == 'section') {
          collectFb2Section(child);
        } else {
          collectFb2Block(child, paragraphs);
        }
      }
      if (paragraphs.isEmpty && body.innerText.trim().isNotEmpty) {
        paragraphs.add(body.innerText.trim());
      }
    }
    final language = childText(titleInfo, 'lang');
    return BookContent(
      title: title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'ru' : language,
      sections: sections,
    );
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    if (book.sections.isEmpty) {
      return '$title$author${book.paragraphs.join('\n\n')}\n';
    }
    final content = book.sections.map((section) {
      final heading = section.title.isEmpty ? '' : '${markdown ? '## ' : ''}${section.title}\n\n';
      return '$heading${section.paragraphs.join('\n\n')}';
    }).where((value) => value.isNotEmpty).join('\n\n');
    return '$title$author$content\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map((value) => '<p>${_escapeXml(value)}</p>').join()}</section>'
        : book.sections.map((section) {
            final heading = section.title.isEmpty ? '' : '<title><p>${_escapeXml(section.title)}</p></title>';
            final paragraphs = section.paragraphs.map((value) => '<p>${_escapeXml(value)}</p>').join();
            return '<section>$heading$paragraphs</section>';
          }).join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title><lang>${_escapeXml(book.language)}</lang></title-info>'
        '<document-info><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body>$sections</body></FictionBook>';
  }
}
, caseSensitive: false).hasMatch(style);
      final value = _wordParagraphText(paragraph).replaceAll('\u00a0', ' ').trim();
      if (isHeading) {
        flushSection();
        sectionTitle = value;
        sectionParagraphs = <String>[];
        continue;
      }
      if (value.isEmpty) continue;
      final hasNumbering = paragraph.descendants.whereType<XmlElement>().any((e) => e.name.local == 'numPr');
      final text = hasNumbering ? '• $value' : value;
      paragraphs.add(text);
      sectionParagraphs.add(text);
    }
    flushSection();
    if (paragraphs.isEmpty) throw const FormatException('DOCX не содержит читаемых абзацев.');
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  String _odtParagraphText(XmlNode node) {
    if (node is XmlText) return node.value;
    if (node is! XmlElement) return '';
    switch (node.name.local) {
      case 's':
        final count = int.tryParse(_officeAttribute(node, 'c')) ?? 1;
        return List<String>.filled(count.clamp(1, 1000).toInt(), ' ').join();
      case 'tab':
        return '\t';
      case 'line-break':
        return '\n';
      default:
        return node.children.map(_odtParagraphText).join();
    }
  }

  BookContent _parseOdt(Uint8List bytes, String fileName) {
    final archive = _decodeOfficeArchive(bytes, 'ODT');
    ArchiveFile? firstFile;
    for (final entry in archive.files) {
      if (entry.isFile) { firstFile = entry; break; }
    }
    if (firstFile == null || firstFile.name != 'mimetype' || firstFile.isCompressed ||
        _officeXml(archive, 'mimetype') != 'application/vnd.oasis.opendocument.text') {
      throw const FormatException('ODT должен начинаться с несжатой записи mimetype с точным типом документа.');
    }
    final document = XmlDocument.parse(_officeXml(archive, 'content.xml'));
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(title: sectionTitle, paragraphs: List.unmodifiable(sectionParagraphs)));
      }
    }
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local != 'h' && element.name.local != 'p') continue;
      final value = _odtParagraphText(element).replaceAll('\u00a0', ' ').trim();
      if (value.isEmpty) continue;
      if (element.name.local == 'h') {
        flushSection();
        sectionTitle = value;
        sectionParagraphs = <String>[];
      } else {
        paragraphs.add(value);
        sectionParagraphs.add(value);
      }
    }
    flushSection();
    if (paragraphs.isEmpty) throw const FormatException('ODT не содержит читаемых абзацев.');
    final metadata = _officeMetadataMap(archive, 'meta.xml');
    final title = metadata['title'] ?? '';
    final author = metadata['initial-creator'] ?? '';
    final language = metadata['language'] ?? '';
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  BookContent _parseMarkdown(String text, String fileName) {
    final document = md.Document(extensionSet: md.ExtensionSet.gitHubFlavored);
    final nodes = document.parse(text);
    String plainText(md.Node node, {bool skipNestedLists = false}) {
      if (node is md.Element) {
        if (node.tag == 'img') return node.attributes['alt'] ?? '';
        if (node.tag == 'br') return '\n';
        if (skipNestedLists && (node.tag == 'ul' || node.tag == 'ol')) return '';
        return (node.children ?? const <md.Node>[])
            .map((child) => plainText(child, skipNestedLists: skipNestedLists))
            .join();
      }
      return node.textContent;
    }

    var title = _stem(fileName);
    var titleFound = false;
    final paragraphs = <String>[];
    void collect(md.Node node) {
      if (node is! md.Element) return;
      final tag = node.tag;
      if (tag == 'h1' && !titleFound) {
        final heading = plainText(node).trim();
        if (heading.isNotEmpty) {
          title = heading;
          titleFound = true;
        }
        return;
      }
      if (tag == 'li') {
        final value = plainText(node, skipNestedLists: true).trim();
        if (value.isNotEmpty) paragraphs.add(value);
        for (final child in node.children ?? const <md.Node>[]) {
          if (child is md.Element && (child.tag == 'ul' || child.tag == 'ol')) {
            collect(child);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'h1' || tag == 'h2' || tag == 'h3' ||
          tag == 'h4' || tag == 'h5' || tag == 'h6' || tag == 'pre') {
        final blockText = plainText(node);
        final value = (tag == 'pre' ? _decodeMarkdownEntities(blockText) : blockText).trim();
        if (value.isNotEmpty) paragraphs.add(value);
        return;
      }
      if (tag == 'tr') {
        final cells = (node.children ?? const <md.Node>[])
            .whereType<md.Element>()
            .where((child) => child.tag == 'th' || child.tag == 'td')
            .map((cell) => plainText(cell).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) paragraphs.add(cells.join(' | '));
        return;
      }
      for (final child in node.children ?? const <md.Node>[]) {
        collect(child);
      }
    }

    for (final node in nodes) {
      collect(node);
    }
    return BookContent(title: title, author: '', paragraphs: paragraphs);
  }

  BookContent _parseHtml(String text, String fileName) {
    final document = html_parser.parse(text);
    final forbidden = <String>{
      'script', 'style', 'noscript', 'template', 'iframe', 'frame',
      'object', 'embed', 'svg', 'math', 'canvas',
    };

    String plainText(html_dom.Node node, {bool skipNestedLists = false, int depth = 0}) {
      if (depth > 256) throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      if (node is html_dom.Element) {
        final tag = node.localName?.toLowerCase() ?? '';
        if (forbidden.contains(tag)) return '';
        if (tag == 'img') return node.attributes['alt'] ?? '';
        if (tag == 'br') return '\\n';
        if (skipNestedLists && (tag == 'ul' || tag == 'ol')) return '';
        return node.nodes
            .map((child) => plainText(child, skipNestedLists: skipNestedLists, depth: depth + 1))
            .join();
      }
      if (node is html_dom.Text) return node.data;
      return '';
    }

    var title = document.querySelector('title')?.text.trim() ?? '';
    if (title.isEmpty) title = document.querySelector('h1')?.text.trim() ?? '';
    if (title.isEmpty) title = _stem(fileName);
    String metaContent(String attribute, String expected) {
      for (final element in document.querySelectorAll('meta')) {
        if ((element.attributes[attribute] ?? '').toLowerCase() == expected) {
          return element.attributes['content']?.trim() ?? '';
        }
      }
      return '';
    }

    final author = metaContent('name', 'author');
    var language = document.documentElement?.attributes['lang']?.trim() ?? '';
    if (language.isEmpty) language = metaContent('http-equiv', 'content-language');
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionParagraphs = <String>[];

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
        ));
      }
    }

    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }

    void collect(html_dom.Node node, [int depth = 0]) {
      if (depth > 256) throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      if (node is html_dom.Text) {
        addParagraph(node.data.trim());
        return;
      }
      if (node is! html_dom.Element) return;
      final tag = node.localName?.toLowerCase() ?? '';
      if (forbidden.contains(tag)) return;
      if (RegExp(r'^h[1-6]$').hasMatch(tag)) {
        flushSection();
        sectionTitle = plainText(node, depth: depth).trim();
        sectionParagraphs = <String>[];
        return;
      }
      if (tag == 'img') {
        addParagraph((node.attributes['alt'] ?? '').trim());
        return;
      }
      if (tag == 'li') {
        addParagraph(plainText(node, skipNestedLists: true, depth: depth).trim());
        for (final child in node.nodes) {
          if (child is html_dom.Element) {
            final childTag = child.localName?.toLowerCase();
            if (childTag == 'ul' || childTag == 'ol') collect(child, depth + 1);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'pre' || tag == 'blockquote') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'tr') {
        final cells = node.children
            .where((child) => child.localName == 'th' || child.localName == 'td')
            .map((cell) => plainText(cell, depth: depth + 1).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) addParagraph(cells.join(' | '));
        return;
      }
      for (final child in node.nodes) {
        collect(child, depth + 1);
      }
    }

    final root = document.body ?? document.documentElement;
    if (root != null) collect(root);
    flushSection();
    return BookContent(
      title: title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  BookContent _parseText(String text, String fileName) {
    final normalized = text.replaceAll('\r\n', '\n').replaceAll('\r', '\n');
    final paragraphs = normalized
        .split(RegExp(r'\n[ \t]*\n+'))
        .map((block) => block
            .split('\n')
            .map((line) => line.trim())
            .where((line) => line.isNotEmpty)
            .join(' '))
        .where((value) => value.isNotEmpty)
        .toList(growable: false);
    return BookContent(title: _stem(fileName), author: '', paragraphs: paragraphs);
  }

  BookContent _parseFb2(String text, String fileName) {
    final document = XmlDocument.parse(text);
    XmlElement? titleInfo;
    XmlElement? mainBody;
    XmlElement? fallbackBody;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'title-info' && titleInfo == null) {
        titleInfo = element;
      } else if (element.name.local == 'body') {
        fallbackBody ??= element;
        final name = element.getAttribute('name');
        if (name == null || name == 'main') {
          mainBody = element;
          break;
        }
      }
    }
    String childText(XmlElement? parent, String localName) {
      if (parent == null) return '';
      for (final child in parent.childElements) {
        if (child.name.local == localName && child.innerText.trim().isNotEmpty) {
          return child.innerText.trim();
        }
      }
      return '';
    }
    final foundTitle = childText(titleInfo, 'book-title');
    final title = foundTitle.isEmpty ? _stem(fileName) : foundTitle;
    XmlElement? firstAuthor;
    for (final child in titleInfo?.childElements ?? const <XmlElement>[]) {
      if (child.name.local == 'author') {
        firstAuthor = child;
        break;
      }
    }
    final author = <String>[
      childText(firstAuthor, 'first-name'),
      childText(firstAuthor, 'middle-name'),
      childText(firstAuthor, 'last-name'),
    ].where((part) => part.isNotEmpty).join(' ');
    final body = mainBody ?? fallbackBody;
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    if (body != null) {
      void collectFb2Block(XmlElement element, List<String> destination) {
        if (element.name.local == 'section') return;
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = element.innerText.trim();
          if (value.isNotEmpty) {
            destination.add(value);
            if (!identical(destination, paragraphs)) paragraphs.add(value);
          }
          return;
        }
        for (final child in element.childElements) {
          collectFb2Block(child, destination);
        }
      }

      void collectFb2Section(XmlElement section) {
        var sectionTitle = '';
        for (final child in section.childElements) {
          if (child.name.local == 'title' && sectionTitle.isEmpty) {
            sectionTitle = child.innerText.trim();
            break;
          }
        }
        var sectionParagraphs = <String>[];
        var firstSegment = true;
        void flushSectionSegment() {
          if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
            sections.add(BookSection(
              title: firstSegment ? sectionTitle : '',
              paragraphs: List<String>.unmodifiable(sectionParagraphs),
            ));
            firstSegment = false;
            sectionParagraphs = <String>[];
          }
        }

        for (final child in section.childElements) {
          if (child.name.local == 'title') continue;
          if (child.name.local == 'section') {
            // Split the parent around nested sections so flattened exports retain
            // the exact source reading order.
            flushSectionSegment();
            collectFb2Section(child);
          } else {
            collectFb2Block(child, sectionParagraphs);
          }
        }
        flushSectionSegment();
      }

      for (final child in body.childElements) {
        if (child.name.local == 'section') {
          collectFb2Section(child);
        } else {
          collectFb2Block(child, paragraphs);
        }
      }
      if (paragraphs.isEmpty && body.innerText.trim().isNotEmpty) {
        paragraphs.add(body.innerText.trim());
      }
    }
    final language = childText(titleInfo, 'lang');
    return BookContent(
      title: title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'ru' : language,
      sections: sections,
    );
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    if (book.sections.isEmpty) {
      return '$title$author${book.paragraphs.join('\n\n')}\n';
    }
    final content = book.sections.map((section) {
      final heading = section.title.isEmpty ? '' : '${markdown ? '## ' : ''}${section.title}\n\n';
      return '$heading${section.paragraphs.join('\n\n')}';
    }).where((value) => value.isNotEmpty).join('\n\n');
    return '$title$author$content\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map((value) => '<p>${_escapeXml(value)}</p>').join()}</section>'
        : book.sections.map((section) {
            final heading = section.title.isEmpty ? '' : '<title><p>${_escapeXml(section.title)}</p></title>';
            final paragraphs = section.paragraphs.map((value) => '<p>${_escapeXml(value)}</p>').join();
            return '<section>$heading$paragraphs</section>';
          }).join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title><lang>${_escapeXml(book.language)}</lang></title-info>'
        '<document-info><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body>$sections</body></FictionBook>';
  }
}
, caseSensitive: false).hasMatch(style);
      final value = _wordParagraphText(paragraph).replaceAll('\u00a0', ' ').trim();
      if (isHeading) {
        flushSection();
        sectionTitle = value;
        sectionParagraphs = <String>[];
        continue;
      }
      if (value.isEmpty) continue;
      final hasNumbering = paragraph.descendants.whereType<XmlElement>().any((e) => e.name.local == 'numPr');
      final text = hasNumbering ? '• $value' : value;
      paragraphs.add(text);
      sectionParagraphs.add(text);
    }
    flushSection();
    if (paragraphs.isEmpty) throw const FormatException('DOCX не содержит читаемых абзацев.');
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  String _odtParagraphText(XmlNode node) {
    if (node is XmlText) return node.value;
    if (node is! XmlElement) return '';
    switch (node.name.local) {
      case 's':
        final count = int.tryParse(_officeAttribute(node, 'c')) ?? 1;
        return List<String>.filled(count.clamp(1, 1000).toInt(), ' ').join();
      case 'tab':
        return '\t';
      case 'line-break':
        return '\n';
      default:
        return node.children.map(_odtParagraphText).join();
    }
  }

  BookContent _parseOdt(Uint8List bytes, String fileName) {
    final archive = _decodeOfficeArchive(bytes, 'ODT');
    ArchiveFile? firstFile;
    for (final entry in archive.files) {
      if (entry.isFile) { firstFile = entry; break; }
    }
    if (firstFile == null || firstFile.name != 'mimetype' || firstFile.isCompressed ||
        _officeXml(archive, 'mimetype') != 'application/vnd.oasis.opendocument.text') {
      throw const FormatException('ODT должен начинаться с несжатой записи mimetype с точным типом документа.');
    }
    final document = XmlDocument.parse(_officeXml(archive, 'content.xml'));
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(title: sectionTitle, paragraphs: List.unmodifiable(sectionParagraphs)));
      }
    }
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local != 'h' && element.name.local != 'p') continue;
      final value = _odtParagraphText(element).replaceAll('\u00a0', ' ').trim();
      if (value.isEmpty) continue;
      if (element.name.local == 'h') {
        flushSection();
        sectionTitle = value;
        sectionParagraphs = <String>[];
      } else {
        paragraphs.add(value);
        sectionParagraphs.add(value);
      }
    }
    flushSection();
    if (paragraphs.isEmpty) throw const FormatException('ODT не содержит читаемых абзацев.');
    final metadata = _officeMetadataMap(archive, 'meta.xml');
    final title = metadata['title'] ?? '';
    final author = metadata['initial-creator'] ?? '';
    final language = metadata['language'] ?? '';
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  BookContent _parseMarkdown(String text, String fileName) {
    final document = md.Document(extensionSet: md.ExtensionSet.gitHubFlavored);
    final nodes = document.parse(text);
    String plainText(md.Node node, {bool skipNestedLists = false}) {
      if (node is md.Element) {
        if (node.tag == 'img') return node.attributes['alt'] ?? '';
        if (node.tag == 'br') return '\n';
        if (skipNestedLists && (node.tag == 'ul' || node.tag == 'ol')) return '';
        return (node.children ?? const <md.Node>[])
            .map((child) => plainText(child, skipNestedLists: skipNestedLists))
            .join();
      }
      return node.textContent;
    }

    var title = _stem(fileName);
    var titleFound = false;
    final paragraphs = <String>[];
    void collect(md.Node node) {
      if (node is! md.Element) return;
      final tag = node.tag;
      if (tag == 'h1' && !titleFound) {
        final heading = plainText(node).trim();
        if (heading.isNotEmpty) {
          title = heading;
          titleFound = true;
        }
        return;
      }
      if (tag == 'li') {
        final value = plainText(node, skipNestedLists: true).trim();
        if (value.isNotEmpty) paragraphs.add(value);
        for (final child in node.children ?? const <md.Node>[]) {
          if (child is md.Element && (child.tag == 'ul' || child.tag == 'ol')) {
            collect(child);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'h1' || tag == 'h2' || tag == 'h3' ||
          tag == 'h4' || tag == 'h5' || tag == 'h6' || tag == 'pre') {
        final blockText = plainText(node);
        final value = (tag == 'pre' ? _decodeMarkdownEntities(blockText) : blockText).trim();
        if (value.isNotEmpty) paragraphs.add(value);
        return;
      }
      if (tag == 'tr') {
        final cells = (node.children ?? const <md.Node>[])
            .whereType<md.Element>()
            .where((child) => child.tag == 'th' || child.tag == 'td')
            .map((cell) => plainText(cell).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) paragraphs.add(cells.join(' | '));
        return;
      }
      for (final child in node.children ?? const <md.Node>[]) {
        collect(child);
      }
    }

    for (final node in nodes) {
      collect(node);
    }
    return BookContent(title: title, author: '', paragraphs: paragraphs);
  }

  BookContent _parseHtml(String text, String fileName) {
    final document = html_parser.parse(text);
    final forbidden = <String>{
      'script', 'style', 'noscript', 'template', 'iframe', 'frame',
      'object', 'embed', 'svg', 'math', 'canvas',
    };

    String plainText(html_dom.Node node, {bool skipNestedLists = false, int depth = 0}) {
      if (depth > 256) throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      if (node is html_dom.Element) {
        final tag = node.localName?.toLowerCase() ?? '';
        if (forbidden.contains(tag)) return '';
        if (tag == 'img') return node.attributes['alt'] ?? '';
        if (tag == 'br') return '\\n';
        if (skipNestedLists && (tag == 'ul' || tag == 'ol')) return '';
        return node.nodes
            .map((child) => plainText(child, skipNestedLists: skipNestedLists, depth: depth + 1))
            .join();
      }
      if (node is html_dom.Text) return node.data;
      return '';
    }

    var title = document.querySelector('title')?.text.trim() ?? '';
    if (title.isEmpty) title = document.querySelector('h1')?.text.trim() ?? '';
    if (title.isEmpty) title = _stem(fileName);
    String metaContent(String attribute, String expected) {
      for (final element in document.querySelectorAll('meta')) {
        if ((element.attributes[attribute] ?? '').toLowerCase() == expected) {
          return element.attributes['content']?.trim() ?? '';
        }
      }
      return '';
    }

    final author = metaContent('name', 'author');
    var language = document.documentElement?.attributes['lang']?.trim() ?? '';
    if (language.isEmpty) language = metaContent('http-equiv', 'content-language');
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionParagraphs = <String>[];

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
        ));
      }
    }

    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }

    void collect(html_dom.Node node, [int depth = 0]) {
      if (depth > 256) throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      if (node is html_dom.Text) {
        addParagraph(node.data.trim());
        return;
      }
      if (node is! html_dom.Element) return;
      final tag = node.localName?.toLowerCase() ?? '';
      if (forbidden.contains(tag)) return;
      if (RegExp(r'^h[1-6]$').hasMatch(tag)) {
        flushSection();
        sectionTitle = plainText(node, depth: depth).trim();
        sectionParagraphs = <String>[];
        return;
      }
      if (tag == 'img') {
        addParagraph((node.attributes['alt'] ?? '').trim());
        return;
      }
      if (tag == 'li') {
        addParagraph(plainText(node, skipNestedLists: true, depth: depth).trim());
        for (final child in node.nodes) {
          if (child is html_dom.Element) {
            final childTag = child.localName?.toLowerCase();
            if (childTag == 'ul' || childTag == 'ol') collect(child, depth + 1);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'pre' || tag == 'blockquote') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'tr') {
        final cells = node.children
            .where((child) => child.localName == 'th' || child.localName == 'td')
            .map((cell) => plainText(cell, depth: depth + 1).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) addParagraph(cells.join(' | '));
        return;
      }
      for (final child in node.nodes) {
        collect(child, depth + 1);
      }
    }

    final root = document.body ?? document.documentElement;
    if (root != null) collect(root);
    flushSection();
    return BookContent(
      title: title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
    );
  }

  BookContent _parseText(String text, String fileName) {
    final normalized = text.replaceAll('\r\n', '\n').replaceAll('\r', '\n');
    final paragraphs = normalized
        .split(RegExp(r'\n[ \t]*\n+'))
        .map((block) => block
            .split('\n')
            .map((line) => line.trim())
            .where((line) => line.isNotEmpty)
            .join(' '))
        .where((value) => value.isNotEmpty)
        .toList(growable: false);
    return BookContent(title: _stem(fileName), author: '', paragraphs: paragraphs);
  }

  BookContent _parseFb2(String text, String fileName) {
    final document = XmlDocument.parse(text);
    XmlElement? titleInfo;
    XmlElement? mainBody;
    XmlElement? fallbackBody;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'title-info' && titleInfo == null) {
        titleInfo = element;
      } else if (element.name.local == 'body') {
        fallbackBody ??= element;
        final name = element.getAttribute('name');
        if (name == null || name == 'main') {
          mainBody = element;
          break;
        }
      }
    }
    String childText(XmlElement? parent, String localName) {
      if (parent == null) return '';
      for (final child in parent.childElements) {
        if (child.name.local == localName && child.innerText.trim().isNotEmpty) {
          return child.innerText.trim();
        }
      }
      return '';
    }
    final foundTitle = childText(titleInfo, 'book-title');
    final title = foundTitle.isEmpty ? _stem(fileName) : foundTitle;
    XmlElement? firstAuthor;
    for (final child in titleInfo?.childElements ?? const <XmlElement>[]) {
      if (child.name.local == 'author') {
        firstAuthor = child;
        break;
      }
    }
    final author = <String>[
      childText(firstAuthor, 'first-name'),
      childText(firstAuthor, 'middle-name'),
      childText(firstAuthor, 'last-name'),
    ].where((part) => part.isNotEmpty).join(' ');
    final body = mainBody ?? fallbackBody;
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    if (body != null) {
      void collectFb2Block(XmlElement element, List<String> destination) {
        if (element.name.local == 'section') return;
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = element.innerText.trim();
          if (value.isNotEmpty) {
            destination.add(value);
            if (!identical(destination, paragraphs)) paragraphs.add(value);
          }
          return;
        }
        for (final child in element.childElements) {
          collectFb2Block(child, destination);
        }
      }

      void collectFb2Section(XmlElement section) {
        var sectionTitle = '';
        for (final child in section.childElements) {
          if (child.name.local == 'title' && sectionTitle.isEmpty) {
            sectionTitle = child.innerText.trim();
            break;
          }
        }
        var sectionParagraphs = <String>[];
        var firstSegment = true;
        void flushSectionSegment() {
          if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
            sections.add(BookSection(
              title: firstSegment ? sectionTitle : '',
              paragraphs: List<String>.unmodifiable(sectionParagraphs),
            ));
            firstSegment = false;
            sectionParagraphs = <String>[];
          }
        }

        for (final child in section.childElements) {
          if (child.name.local == 'title') continue;
          if (child.name.local == 'section') {
            // Split the parent around nested sections so flattened exports retain
            // the exact source reading order.
            flushSectionSegment();
            collectFb2Section(child);
          } else {
            collectFb2Block(child, sectionParagraphs);
          }
        }
        flushSectionSegment();
      }

      for (final child in body.childElements) {
        if (child.name.local == 'section') {
          collectFb2Section(child);
        } else {
          collectFb2Block(child, paragraphs);
        }
      }
      if (paragraphs.isEmpty && body.innerText.trim().isNotEmpty) {
        paragraphs.add(body.innerText.trim());
      }
    }
    final language = childText(titleInfo, 'lang');
    return BookContent(
      title: title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'ru' : language,
      sections: sections,
    );
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    if (book.sections.isEmpty) {
      return '$title$author${book.paragraphs.join('\n\n')}\n';
    }
    final content = book.sections.map((section) {
      final heading = section.title.isEmpty ? '' : '${markdown ? '## ' : ''}${section.title}\n\n';
      return '$heading${section.paragraphs.join('\n\n')}';
    }).where((value) => value.isNotEmpty).join('\n\n');
    return '$title$author$content\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map((value) => '<p>${_escapeXml(value)}</p>').join()}</section>'
        : book.sections.map((section) {
            final heading = section.title.isEmpty ? '' : '<title><p>${_escapeXml(section.title)}</p></title>';
            final paragraphs = section.paragraphs.map((value) => '<p>${_escapeXml(value)}</p>').join();
            return '<section>$heading$paragraphs</section>';
          }).join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title><lang>${_escapeXml(book.language)}</lang></title-info>'
        '<document-info><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body>$sections</body></FictionBook>';
  }
}
