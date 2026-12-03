import 'dart:convert';
import 'dart:typed_data';
import 'package:archive/archive.dart';
import 'package:xml/xml.dart';
import 'package:markdown/markdown.dart' as md;

class BookContent {
  const BookContent({required this.title, required this.author, required this.paragraphs, this.language = 'ru'});
  final String title;
  final String author;
  final List<String> paragraphs;
  final String language;
}

class ConvertedBook {
  const ConvertedBook({required this.fileName, required this.bytes, required this.mimeType});
  final String fileName;
  final Uint8List bytes;
  final String mimeType;
}

class ConversionService {
  const ConversionService();
  static const supportedInputs = <String>{'txt', 'md', 'markdown', 'fb2', 'epub'};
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
    final isMarkdown = sourceExtension == 'md' || sourceExtension == 'markdown';
    final source = isEpub ? null : _decode(input);
    final book = isEpub
        ? _parseEpub(input, fileName)
        : sourceExtension == 'fb2'
            ? _parseFb2(source!, fileName)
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

  String _epubText(Archive archive, String path) =>
      utf8.decode(_requiredEpubFile(archive, path).content, allowMalformed: false);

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
    // Read every entry so ZIP CRC failures cannot hide in images or other
    // resources that the text-only adapter does not otherwise consume.
    for (final entry in archive.files.where((file) => file.isFile)) {
      final decoded = entry.content;
      if (decoded.length != entry.size) {
        throw FormatException('Размер распакованной ZIP-записи не совпадает с заголовком: ${entry.name}');
      }
      entry.clear();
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
    if (metadata == null || manifest == null || spine == null) {
      throw const FormatException('OPF EPUB не содержит metadata, manifest или spine.');
    }
    String metadataValue(String localName) {
      for (final element in metadata!.descendants.whereType<XmlElement>()) {
        if (element.name.local == localName && element.innerText.trim().isNotEmpty) return element.innerText.trim();
      }
      return '';
    }
    final metadataTitle = metadataValue('title');
    final author = metadataValue('creator');
    final language = metadataValue('language');
    final items = <String, XmlElement>{};
    for (final item in manifest!.childElements.where((element) => element.name.local == 'item')) {
      final id = item.getAttribute('id');
      if (id == null || id.isEmpty || items.containsKey(id)) {
        throw const FormatException('OPF EPUB содержит отсутствующий или повторяющийся ID manifest item.');
      }
      items[id] = item;
    }
    final readingOrder = <String>[];
    for (final itemref in spine!.descendants.whereType<XmlElement>().where((element) => element.name.local == 'itemref')) {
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
    void collect(XmlNode node) {
      if (node is! XmlElement) return;
      final tag = node.name.local.toLowerCase();
      if (tag == 'script' || tag == 'style' || tag == 'noscript' || tag == 'nav') return;
      if (tag == 'h1' && !titleFound) {
        final heading = plainText(node).trim();
        if (heading.isNotEmpty) { title = heading; titleFound = true; }
        return;
      }
      if (tag == 'li') {
        final value = plainText(node, skipNestedLists: true).trim();
        if (value.isNotEmpty) paragraphs.add(value);
        for (final child in node.children) {
          if (child is XmlElement && (child.name.local == 'ul' || child.name.local == 'ol')) collect(child);
        }
        return;
      }
      if (const {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'pre', 'blockquote',
        'figcaption', 'dt', 'dd', 'caption'}.contains(tag)) {
        final value = plainText(node).trim();
        if (value.isNotEmpty) paragraphs.add(value);
        return;
      }
      if (tag == 'tr') {
        final cells = node.childElements
            .where((child) => child.name.local == 'th' || child.name.local == 'td')
            .map((cell) => plainText(cell).trim()).toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) paragraphs.add(cells.join(' | '));
        return;
      }
      if (tag == 'img') {
        final alt = node.getAttribute('alt')?.trim() ?? '';
        if (alt.isNotEmpty) paragraphs.add(alt);
        return;
      }
      for (final child in node.children) { collect(child); }
    }

    for (final chapterPath in readingOrder) {
      final chapter = XmlDocument.parse(_epubText(archive, chapterPath));
      XmlElement? body;
      for (final element in chapter.descendants.whereType<XmlElement>()) {
        if (element.name.local.toLowerCase() == 'body') { body = element; break; }
      }
      if (body == null) throw FormatException('XHTML-документ EPUB не содержит body: $chapterPath');
      collect(body);
    }
    if (paragraphs.isEmpty) throw const FormatException('В EPUB не найден читаемый текст в документах spine.');
    return BookContent(title: title, author: author, paragraphs: paragraphs,
        language: language.isEmpty ? 'und' : language);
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
    final modified = DateTime.now().toUtc().toIso8601String().replaceFirst(RegExp(r'\.\d{3}Z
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
    if (body != null) {
      for (final element in body.descendants.whereType<XmlElement>()) {
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = element.innerText.trim();
          if (value.isNotEmpty) paragraphs.add(value);
        }
      }
      if (paragraphs.isEmpty && body.innerText.trim().isNotEmpty) {
        paragraphs.add(body.innerText.trim());
      }
    }
    final language = childText(titleInfo, 'lang');
    return BookContent(title: title, author: author, paragraphs: paragraphs, language: language.isEmpty ? 'ru' : language);
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    return '$title$author${book.paragraphs.join('\n\n')}\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    final paragraphs = book.paragraphs.map((value) => '<p>${_escapeXml(value)}</p>').join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title><lang>${_escapeXml(book.language)}</lang></title-info>'
        '<document-info><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body><section>$paragraphs</section></body></FictionBook>';
  }
}
), 'Z');
    final creator = book.author.isEmpty ? '' : '<dc:creator>${_escapeXml(book.author)}</dc:creator>';
    archive.add(ArchiveFile.string('EPUB/package.opf',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" version="3.0" unique-identifier="pub-id">'
        '<metadata><dc:identifier id="pub-id">${_escapeXml(identifier)}</dc:identifier>'
        '<dc:title>${_escapeXml(book.title)}</dc:title>$creator'
        '<dc:language>${_escapeXml(book.language.isEmpty ? 'und' : book.language)}</dc:language>'
        '<meta property="dcterms:modified">$modified</meta></metadata>'
        '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '<item id="chapter" href="text/chapter-1.xhtml" media-type="application/xhtml+xml"/>'
        '<item id="style" href="style.css" media-type="text/css"/></manifest>'
        '<spine><itemref idref="chapter"/></spine></package>'));
    archive.add(ArchiveFile.string('EPUB/nav.xhtml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<head><title>Contents</title></head><body><nav epub:type="toc" id="toc">'
        '<h1>Contents</h1><ol><li><a href="text/chapter-1.xhtml">${_escapeXml(book.title)}</a></li>'
        '</ol></nav></body></html>'));
    final blocks = book.paragraphs.map((value) =>
        '<p>${_escapeXml(value).replaceAll('\n', '<br />')}</p>').join();
    archive.add(ArchiveFile.string('EPUB/text/chapter-1.xhtml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="${_escapeXml(book.language)}" lang="${_escapeXml(book.language)}">'
        '<head><title>${_escapeXml(book.title)}</title><link rel="stylesheet" type="text/css" href="../style.css"/></head>'
        '<body><section epub:type="bodymatter" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<h1>${_escapeXml(book.title)}</h1>$blocks</section></body></html>'));
    archive.add(ArchiveFile.string('EPUB/style.css',
        'body { line-height: 1.5; margin: 5%; } p { text-indent: 1.2em; } h1 { text-align: center; }'));
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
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
    if (body != null) {
      for (final element in body.descendants.whereType<XmlElement>()) {
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = element.innerText.trim();
          if (value.isNotEmpty) paragraphs.add(value);
        }
      }
      if (paragraphs.isEmpty && body.innerText.trim().isNotEmpty) {
        paragraphs.add(body.innerText.trim());
      }
    }
    final language = childText(titleInfo, 'lang');
    return BookContent(title: title, author: author, paragraphs: paragraphs,
        language: language.isEmpty ? 'ru' : language);
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    return '$title$author${book.paragraphs.join('\n\n')}\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    final paragraphs = book.paragraphs.map((value) => '<p>${_escapeXml(value)}</p>').join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title><lang>${_escapeXml(book.language)}</lang></title-info>'
        '<document-info><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body><section>$paragraphs</section></body></FictionBook>';
  }
}
