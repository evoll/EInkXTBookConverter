import 'dart:convert';
import 'dart:typed_data';
import 'package:xml/xml.dart';
import 'package:markdown/markdown.dart' as md;

class BookContent {
  const BookContent({required this.title, required this.author, required this.paragraphs});
  final String title;
  final String author;
  final List<String> paragraphs;
}

class ConvertedBook {
  const ConvertedBook({required this.fileName, required this.bytes, required this.mimeType});
  final String fileName;
  final Uint8List bytes;
  final String mimeType;
}

class ConversionService {
  const ConversionService();
  static const supportedInputs = <String>{'txt', 'md', 'markdown', 'fb2'};
  static const supportedOutputs = <String>{'txt', 'md', 'fb2'};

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
    final source = _decode(input);
    final isMarkdown = sourceExtension == 'md' || sourceExtension == 'markdown';
    final book = sourceExtension == 'fb2'
        ? _parseFb2(source, fileName)
        : isMarkdown
            ? _parseMarkdown(source, fileName)
            : _parseText(source, fileName);
    final bytes = isMarkdown && target == 'md'
        ? Uint8List.fromList(utf8.encode(source))
        : switch (target) {
            'fb2' => Uint8List.fromList(utf8.encode(_writeFb2(book))),
            'md' => Uint8List.fromList(utf8.encode(_writeText(book, markdown: true))),
            _ => Uint8List.fromList(utf8.encode(_writeText(book))),
          };
    return ConvertedBook(
      fileName: '${_stem(fileName)}.$target',
      bytes: bytes,
      mimeType: switch (target) {
        'fb2' => 'application/x-fictionbook+xml',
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
    return BookContent(title: title, author: author, paragraphs: paragraphs);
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
        '<book-title>${_escapeXml(book.title)}</book-title><lang>ru</lang></title-info>'
        '<document-info><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body><section>$paragraphs</section></body></FictionBook>';
  }
}
