import 'dart:convert';
import 'dart:typed_data';
import 'package:archive/archive.dart';
import 'package:xml/xml.dart';
import 'package:markdown/markdown.dart' as md;
import 'package:html/dom.dart' as html_dom;
import 'package:html/parser.dart' as html_parser;
import 'package:image/image.dart' as img;

String _alphaListNumber(int value, int firstCodePoint) {
  if (value <= 0) return '$value';
  var current = value;
  final output = <int>[];
  while (current > 0) {
    current--;
    output.add(firstCodePoint + current % 26);
    current ~/= 26;
  }
  return String.fromCharCodes(output.reversed);
}

String _romanListNumber(int value) {
  if (value <= 0 || value > 3999) return '$value';
  const values = <int>[1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1];
  const numerals = <String>[
    'M', 'CM', 'D', 'CD', 'C', 'XC', 'L', 'XL', 'X', 'IX', 'V', 'IV', 'I',
  ];
  var remaining = value;
  final output = StringBuffer();
  for (var index = 0; index < values.length; index++) {
    while (remaining >= values[index]) {
      output.write(numerals[index]);
      remaining -= values[index];
    }
  }
  return output.toString();
}

String _orderedListMarker(int value, String type) {
  final label = switch (type) {
    'a' => _alphaListNumber(value, 0x61),
    'A' => _alphaListNumber(value, 0x41),
    'i' => _romanListNumber(value).toLowerCase(),
    'I' => _romanListNumber(value),
    _ => '$value',
  };
  return '$label. ';
}

class BookSection {
  const BookSection({required this.title, required this.paragraphs, this.level = 1});
  final String title;
  final List<String> paragraphs;
  final int level;
}

class BookAsset {
  const BookAsset({
    required this.id,
    required this.marker,
    required this.mediaType,
    required this.bytes,
    required this.altText,
  });

  final String id;
  final String marker;
  final String mediaType;
  final Uint8List bytes;
  final String altText;
}

class BookLink {
  const BookLink({required this.id, required this.marker, required this.href, required this.label});
  final String id;
  final String marker;
  final String href;
  final String label;
}

class BookContent {
  const BookContent({
    required this.title,
    required this.author,
    required this.paragraphs,
    this.language = 'ru',
    this.sections = const <BookSection>[],
    this.assets = const <BookAsset>[],
    this.links = const <BookLink>[],
    this.description = '',
    this.publisher = '',
    this.subjects = const <String>[],
    this.identifier = '',
    this.date = '',
    this.rights = '',
  });
  final String title;
  final String author;
  final List<String> paragraphs;
  final String language;
  final List<BookSection> sections;
  final List<BookAsset> assets;
  final List<BookLink> links;
  final String description;
  final String publisher;
  final List<String> subjects;
  final String identifier;
  final String date;
  final String rights;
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
  static const supportedOutputs = <String>{'txt', 'md', 'fb2', 'epub', 'docx', 'odt'};

  Future<ConvertedBook> convert({
    required String fileName,
    required Uint8List input,
    required String outputFormat,
    bool optimizeImages = false,
    int imageMaxSide = 0,
    bool grayscaleImages = false,
    bool atkinsonDither = true,
    int jpegQuality = 84,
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
    final outputBook = optimizeImages && (target == 'fb2' || target == 'epub')
        ? _processBookImages(
            book,
            maxSide: imageMaxSide,
            grayscale: grayscaleImages,
            atkinsonDither: atkinsonDither,
            jpegQuality: jpegQuality,
          )
        : book;
    final bytes = (isMarkdown && target == 'md') || (isEpub && target == 'epub' && !optimizeImages)
        ? Uint8List.fromList(input)
        : switch (target) {
            'fb2' => Uint8List.fromList(utf8.encode(_writeFb2(outputBook))),
            'md' => Uint8List.fromList(utf8.encode(_writeText(outputBook, markdown: true))),
            'epub' => _writeEpub(outputBook),
            'docx' => _writeDocx(_flattenLinksForOffice(outputBook)),
            'odt' => _writeOdt(_flattenLinksForOffice(outputBook)),
            _ => Uint8List.fromList(utf8.encode(_writeText(outputBook))),
          };
    return ConvertedBook(
      fileName: '${_stem(fileName)}.$target',
      bytes: bytes,
      mimeType: switch (target) {
        'fb2' => 'application/x-fictionbook+xml',
        'epub' => 'application/epub+zip',
        'docx' => 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'odt' => 'application/vnd.oasis.opendocument.text',
        'md' => 'text/markdown',
        _ => 'text/plain',
      },
    );
  }

  static const int _maxImagePixels = 16 * 1024 * 1024;

  bool _isAnimatedPng(Uint8List bytes) {
    // APNG uses the acTL chunk. Keep animated assets byte-for-byte intact:
    // decoding and re-encoding a single frame would silently destroy motion.
    for (var i = 8; i + 8 <= bytes.length;) {
      final length = (bytes[i] << 24) | (bytes[i + 1] << 16) |
          (bytes[i + 2] << 8) | bytes[i + 3];
      if (length < 0 || i + 12 + length > bytes.length) return false;
      final type = String.fromCharCodes(bytes.sublist(i + 4, i + 8));
      if (type == 'acTL') return true;
      i += 12 + length;
    }
    return false;
  }

  BookContent _processBookImages(
    BookContent book, {
    required int maxSide,
    required bool grayscale,
    required bool atkinsonDither,
    required int jpegQuality,
  }) {
    if (book.assets.isEmpty) return book;
    final assets = book.assets.map((asset) {
      final isPng = asset.mediaType == 'image/png';
      final isJpeg = asset.mediaType == 'image/jpeg';
      // Preserve animated GIF/WebP and APNG resources exactly as supplied.
      if ((!isPng && !isJpeg) || (isPng && _isAnimatedPng(asset.bytes))) {
        return asset;
      }
      final decoder = isPng
          ? img.PngDecoder(maxPixels: _maxImagePixels)
          : img.JpegDecoder(maxPixels: _maxImagePixels);
      var image = decoder.decode(asset.bytes);
      if (image == null) {
        throw FormatException('Не удалось декодировать изображение ${asset.id}.');
      }
      image = img.bakeOrientation(image);
      final shouldResize = maxSide > 0 &&
          (image.width > maxSide || image.height > maxSide);
      // Avoid rewriting PNG files when no visual transformation is requested;
      // this retains ancillary chunks and source metadata.
      if (isPng && !shouldResize && !grayscale) return asset;
      if (shouldResize) {
        final scale = maxSide / (image.width > image.height ? image.width : image.height);
        final width = (image.width * scale).round().clamp(1, maxSide).toInt();
        final height = (image.height * scale).round().clamp(1, maxSide).toInt();
        image = img.copyResize(
          image,
          width: width,
          height: height,
          interpolation: img.Interpolation.average,
        );
      }
      if (grayscale) {
        image = img.grayscale(image);
        if (atkinsonDither) {
          image = img.quantize(
            image,
            numberOfColors: 16,
            dither: img.DitherKernel.atkinson,
          );
        }
      }
      final processed = isJpeg
          ? img.encodeJpg(image, quality: jpegQuality.clamp(1, 100).toInt())
          : img.encodePng(image);
      return BookAsset(
        id: asset.id,
        marker: asset.marker,
        mediaType: asset.mediaType,
        bytes: processed,
        altText: asset.altText,
      );
    }).toList(growable: false);
    return BookContent(
      title: book.title,
      author: book.author,
      paragraphs: book.paragraphs,
      language: book.language,
      sections: book.sections,
      assets: assets,
      links: book.links,
      description: book.description,
      publisher: book.publisher,
      subjects: book.subjects,
      identifier: book.identifier,
      date: book.date,
      rights: book.rights,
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
  static const _maxEpubImageAssetsBytes = 64 * 1024 * 1024;
  static const _supportedRasterImageMediaTypes = <String>{
    'image/png',
    'image/jpeg',
    'image/gif',
    'image/webp',
  };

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
    // A fragment-only or query-only reference points to the current document.
    if (uri.path.isEmpty) {
      if (baseFile.isEmpty) {
        throw const FormatException('Ссылка EPUB не содержит пути к документу.');
      }
      return baseFile;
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

  /// Inspect ZIP central-directory declarations before the archive library
  /// inflates any member. Post-decode size checks alone are too late to stop
  /// a decompression bomb from exhausting the mobile process.
  void _preflightZipArchive(Uint8List bytes, String format) {
    const eocdSignature = 0x06054b50;
    const centralSignature = 0x02014b50;
    const maxCommentLength = 65535;
    if (bytes.length < 22) {
      throw FormatException('$format: ZIP-контейнер слишком короткий.');
    }
    final view = ByteData.sublistView(bytes);
    int u16(int offset) => view.getUint16(offset, Endian.little);
    int u32(int offset) => view.getUint32(offset, Endian.little);
    final firstCandidate = bytes.length > 22 + maxCommentLength
        ? bytes.length - 22 - maxCommentLength
        : 0;
    var endOffset = -1;
    for (var offset = bytes.length - 22; offset >= firstCandidate; offset--) {
      if (u32(offset) == eocdSignature &&
          offset + 22 + u16(offset + 20) == bytes.length) {
        endOffset = offset;
        break;
      }
    }
    if (endOffset < 0) {
      throw FormatException('$format: не найдена корректная ZIP End of Central Directory запись.');
    }
    final diskNumber = u16(endOffset + 4);
    final centralDisk = u16(endOffset + 6);
    final diskEntries = u16(endOffset + 8);
    final entryCount = u16(endOffset + 10);
    final centralSize = u32(endOffset + 12);
    final centralOffset = u32(endOffset + 16);
    if (diskNumber != 0 || centralDisk != 0 || diskEntries != entryCount) {
      throw FormatException('$format: многотомные ZIP-архивы не поддерживаются.');
    }
    if (entryCount == 0xFFFF || centralSize == 0xFFFFFFFF ||
        centralOffset == 0xFFFFFFFF) {
      throw FormatException('$format: ZIP64 не поддерживается ограниченным мобильным импортёром.');
    }
    if (entryCount == 0 || entryCount > _maxEpubEntries ||
        centralOffset + centralSize > endOffset ||
        centralOffset + centralSize < centralOffset) {
      throw FormatException('$format: некорректный размер или количество ZIP-записей.');
    }

    var cursor = centralOffset;
    var totalUncompressed = 0;
    final localRanges = <List<int>>[];
    final localOffsets = <int>{};
    for (var index = 0; index < entryCount; index++) {
      if (cursor + 46 > endOffset || u32(cursor) != centralSignature) {
        throw FormatException('$format: повреждённый ZIP central directory.');
      }
      final flags = u16(cursor + 8);
      final method = u16(cursor + 10);
      final crc32 = u32(cursor + 16);
      final compressedSize = u32(cursor + 20);
      final uncompressedSize = u32(cursor + 24);
      final nameLength = u16(cursor + 28);
      final extraLength = u16(cursor + 30);
      final commentLength = u16(cursor + 32);
      final startDisk = u16(cursor + 34);
      final localHeaderOffset = u32(cursor + 42);
      final recordEnd = cursor + 46 + nameLength + extraLength + commentLength;
      if (recordEnd > centralOffset + centralSize || recordEnd < cursor ||
          startDisk != 0 || localHeaderOffset >= centralOffset ||
          (flags & (0x0001 | 0x0040 | 0x2000)) != 0) {
        throw FormatException('$format: некорректная или зашифрованная ZIP-запись.');
      }
      if (compressedSize == 0xFFFFFFFF || uncompressedSize == 0xFFFFFFFF ||
          localHeaderOffset == 0xFFFFFFFF) {
        throw FormatException('$format: ZIP64-записи не поддерживаются.');
      }
      if (uncompressedSize > _maxEpubEntryBytes) {
        throw FormatException('$format: ZIP-запись превышает лимит распаковки 64 МиБ.');
      }
      totalUncompressed += uncompressedSize;
      if (totalUncompressed > _maxEpubTotalBytes) {
        throw FormatException('$format: заявленный распакованный размер превышает лимит 256 МиБ.');
      }

      // Validate the corresponding local record too: otherwise a crafted
      // central directory could point into another entry or make the decoder
      // read a payload outside the archive's data area.
      if (!localOffsets.add(localHeaderOffset) ||
          localHeaderOffset + 30 > centralOffset ||
          u32(localHeaderOffset) != 0x04034b50) {
        throw FormatException('$format: повреждённый или повторяющийся ZIP local header.');
      }
      final localFlags = u16(localHeaderOffset + 6);
      final localMethod = u16(localHeaderOffset + 8);
      final localCrc = u32(localHeaderOffset + 14);
      final localCompressedSize = u32(localHeaderOffset + 18);
      final localUncompressedSize = u32(localHeaderOffset + 22);
      final localNameLength = u16(localHeaderOffset + 26);
      final localExtraLength = u16(localHeaderOffset + 28);
      final localNameStart = localHeaderOffset + 30;
      final dataStart = localNameStart + localNameLength + localExtraLength;
      final dataEnd = dataStart + compressedSize;
      if (localFlags != flags || localMethod != method ||
          localNameLength != nameLength || dataStart > centralOffset ||
          dataEnd > centralOffset || dataEnd < dataStart) {
        throw FormatException('$format: ZIP local header не соответствует central directory.');
      }
      for (var nameIndex = 0; nameIndex < nameLength; nameIndex++) {
        if (bytes[localNameStart + nameIndex] != bytes[cursor + 46 + nameIndex]) {
          throw FormatException('$format: имя ZIP-записи не совпадает в local header и central directory.');
        }
      }
      final usesDataDescriptor = (flags & 0x0008) != 0;
      if (!usesDataDescriptor &&
          (localCrc != crc32 || localCompressedSize != compressedSize ||
              localUncompressedSize != uncompressedSize)) {
        throw FormatException('$format: размеры или CRC ZIP local header не совпадают.');
      }
      if (usesDataDescriptor &&
          ((localCrc != 0 && localCrc != crc32) ||
              (localCompressedSize != 0 && localCompressedSize != compressedSize) ||
              (localUncompressedSize != 0 && localUncompressedSize != uncompressedSize))) {
        throw FormatException('$format: ZIP data descriptor конфликтует с local header.');
      }

      var rangeEnd = dataEnd;
      if (usesDataDescriptor) {
        final hasSignature = dataEnd + 16 <= centralOffset &&
            u32(dataEnd) == 0x08074b50 &&
            u32(dataEnd + 4) == crc32 &&
            u32(dataEnd + 8) == compressedSize &&
            u32(dataEnd + 12) == uncompressedSize;
        final descriptorStart = hasSignature ? dataEnd + 4 : dataEnd;
        if (descriptorStart + 12 > centralOffset ||
            u32(descriptorStart) != crc32 ||
            u32(descriptorStart + 4) != compressedSize ||
            u32(descriptorStart + 8) != uncompressedSize) {
          throw FormatException('$format: повреждённый ZIP data descriptor.');
        }
        rangeEnd = descriptorStart + 12;
      }
      localRanges.add([localHeaderOffset, rangeEnd]);
      cursor = recordEnd;
    }
    if (cursor != centralOffset + centralSize) {
      throw FormatException('$format: размер ZIP central directory не совпадает с количеством записей.');
    }
    localRanges.sort((left, right) => left[0].compareTo(right[0]));
    for (var index = 1; index < localRanges.length; index++) {
      if (localRanges[index][0] < localRanges[index - 1][1]) {
        throw FormatException('$format: ZIP-записи перекрываются.');
      }
    }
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
    _preflightZipArchive(bytes, 'EPUB');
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
        if (element.name.local == localName && element.innerText.trim().isNotEmpty) {
          return element.innerText.trim();
        }
      }
      return '';
    }
    List<String> metadataValues(String localName) => metadataElement.descendants
        .whereType<XmlElement>()
        .where((element) => element.name.local == localName && element.innerText.trim().isNotEmpty)
        .map((element) => element.innerText.trim())
        .toList(growable: false);
    final metadataTitle = metadataValue('title');
    final author = metadataValue('creator');
    final language = metadataValue('language');
    final description = metadataValue('description');
    final publisher = metadataValue('publisher');
    final subjects = metadataValues('subject').toSet().toList(growable: false);
    final date = metadataValue('date');
    final rights = metadataValue('rights');
    final uniqueIdentifierId = opf.rootElement.getAttribute('unique-identifier') ?? '';
    var identifier = '';
    for (final element in metadataElement.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'identifier' &&
          (uniqueIdentifierId.isEmpty || element.getAttribute('id') == uniqueIdentifierId) &&
          element.innerText.trim().isNotEmpty) {
        identifier = element.innerText.trim();
        break;
      }
    }
    if (identifier.isEmpty) identifier = metadataValue('identifier');
    final items = <String, XmlElement>{};
    for (final item in manifestElement.childElements.where((element) => element.name.local == 'item')) {
      final id = item.getAttribute('id');
      if (id == null || id.isEmpty || items.containsKey(id)) {
        throw const FormatException('OPF EPUB содержит отсутствующий или повторяющийся ID manifest item.');
      }
      items[id] = item;
    }
    final imageManifestPaths = <String, String>{};
    for (final item in items.values) {
      final mediaType = (item.getAttribute('media-type') ?? '').toLowerCase();
      final href = item.getAttribute('href');
      if (!_supportedRasterImageMediaTypes.contains(mediaType) ||
          href == null || href.isEmpty) {
        continue;
      }
      try {
        imageManifestPaths[_resolveEpubPath(opfPath, href)] = mediaType;
      } on FormatException {
        // Unsafe or external image references are ignored; they are never fetched.
      }
    }
    String? navigationPath;
    for (final item in items.values) {
      final properties = (item.getAttribute('properties') ?? '').split(RegExp(r'\s+'));
      final href = item.getAttribute('href');
      if (properties.contains('nav') && href != null && href.isNotEmpty) {
        navigationPath = _resolveEpubPath(opfPath, href);
        break;
      }
    }
    final navigationLevels = <String, int>{};
    if (navigationPath != null && archive.find(navigationPath) != null) {
      final navigation = XmlDocument.parse(_epubText(archive, navigationPath));
      XmlElement? toc;
      for (final element in navigation.descendants.whereType<XmlElement>()) {
        if (element.name.local.toLowerCase() == 'nav') {
          final type = element.attributes.where((attribute) => attribute.name.local == 'type')
              .map((attribute) => attribute.value).join(' ');
          if (type.split(RegExp(r'\s+')).contains('toc') || element.getAttribute('id') == 'toc') {
            toc = element;
            break;
          }
        }
      }
      void collectNavigation(XmlElement list, int depth) {
        for (final item in list.childElements.where((element) => element.name.local.toLowerCase() == 'li')) {
          for (final anchor in item.childElements.where((element) => element.name.local.toLowerCase() == 'a')) {
            final href = anchor.getAttribute('href');
            if (href != null && href.isNotEmpty) {
              final uri = Uri.parse(href);
              // External TOC destinations are valid EPUB navigation entries, but
              // they do not map to a local spine document and must not abort import.
              if (!uri.hasScheme && !uri.hasAuthority) {
                final path = _resolveEpubPath(navigationPath!, href);
                navigationLevels.putIfAbsent(path, () => depth);
              }
            }
            break;
          }
          for (final child in item.childElements.where((element) => element.name.local.toLowerCase() == 'ol')) {
            collectNavigation(child, depth + 1);
          }
        }
      }
      if (toc != null) {
        for (final list in toc.childElements.where((element) => element.name.local.toLowerCase() == 'ol')) {
          collectNavigation(list, 1);
        }
      }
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
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsByPath = <String, BookAsset>{};
    var totalImageAssetBytes = 0;
    String? safeEpubHref(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) return null;
      final uri = Uri.tryParse(href);
      if (uri == null || !uri.hasScheme) return null;
      final scheme = uri.scheme.toLowerCase();
      if (scheme == 'http' || scheme == 'https') {
        if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
        return uri.toString();
      }
      if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
      return null;
    }

    String plainText(
      XmlNode node, {
      bool skipNestedLists = false,
      String? basePath,
    }) {
      if (node is XmlText) return node.value;
      if (node is! XmlElement) return '';
      final tag = node.name.local.toLowerCase();
      if (tag == 'script' || tag == 'style' || tag == 'noscript' || tag == 'nav') return '';
      if (tag == 'img') {
        final altText = node.getAttribute('alt')?.trim() ?? '';
        final source = node.getAttribute('src')?.trim() ?? '';
        if (source.isEmpty || basePath == null) return altText;
        String imagePath;
        try {
          imagePath = _resolveEpubPath(basePath, source);
        } on FormatException {
          return altText;
        }
        final mediaType = imageManifestPaths[imagePath];
        if (mediaType == null) return altText;
        final existing = assetsByPath[imagePath];
        if (existing != null) return existing.marker;
        final imageFile = archive.find(imagePath);
        if (imageFile == null || !imageFile.isFile || imageFile.isSymbolicLink ||
            imageFile.size <= 0 || imageFile.size > _maxEpubEntryBytes ||
            imageFile.size > _maxEpubImageAssetsBytes - totalImageAssetBytes) {
          return altText;
        }
        final decoded = imageFile.content;
        if (decoded.length != imageFile.size) {
          throw FormatException('Размер изображения EPUB не совпадает с ZIP-записью: $imagePath');
        }
        final id = 'epub-image-${(assets.length + 1).toString().padLeft(3, '0')}';
        final asset = BookAsset(
          id: id,
          marker: '\uE000EINKXT_ASSET:$id\uE001',
          mediaType: mediaType,
          bytes: Uint8List.fromList(decoded),
          altText: altText,
        );
        assets.add(asset);
        assetsByPath[imagePath] = asset;
        totalImageAssetBytes += decoded.length;
        imageFile.clear();
        return asset.marker;
      }
      if (tag == 'a') {
        final label = node.children
            .map((child) => plainText(child, skipNestedLists: skipNestedLists, basePath: basePath))
            .join();
        final href = safeEpubHref(node.getAttribute('href') ?? '');
        if (href == null || label.trim().isEmpty) return label;
        final id = 'epub-link-${(links.length + 1).toString().padLeft(3, '0')}';
        final link = BookLink(
          id: id,
          marker: '\\uE000EINKXT_LINK:$id\\uE001',
          href: href,
          label: label,
        );
        links.add(link);
        return link.marker;
      }
      if (tag == 'br') return '\n';
      if (skipNestedLists && (tag == 'ul' || tag == 'ol')) return '';
      return node.children
          .map((child) => plainText(child, skipNestedLists: skipNestedLists, basePath: basePath))
          .join();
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
      var sectionLevel = navigationLevels[chapterPath] ?? 1;
      var firstHeading = true;
      void collect(
        XmlNode node, {
        int listDepth = 0,
        bool orderedList = false,
        String orderedListType = '1',
        int itemIndex = 1,
      }) {
        if (node is! XmlElement) return;
        final tag = node.name.local.toLowerCase();
        if (tag == 'script' || tag == 'style' || tag == 'noscript' || tag == 'nav') return;
        if (const {'h1', 'h2'}.contains(tag) && firstHeading) {
          firstHeading = false;
          final heading = plainText(node, basePath: chapterPath).trim();
          if (heading.isNotEmpty) {
            if (!titleFound && tag == 'h1') {
              title = heading;
              titleFound = true;
            } else {
              sectionTitle = heading;
              if (!navigationLevels.containsKey(chapterPath)) {
                sectionLevel = int.parse(tag.substring(1));
              }
            }
          }
          return;
        }
        if (tag == 'ul' || tag == 'ol') {
          final items = node.childElements
              .where((element) => element.name.local == 'li')
              .toList(growable: false);
          final reversed = tag == 'ol' && node.getAttribute('reversed') != null;
          final listType = tag == 'ol' ? node.getAttribute('type') ?? '1' : '1';
          var index = int.tryParse(node.getAttribute('start') ?? '') ??
              (reversed ? items.length : 1);
          for (final child in items) {
            final explicitValue = tag == 'ol'
                ? int.tryParse(child.getAttribute('value') ?? '')
                : null;
            final itemNumber = explicitValue ?? index;
            collect(
              child,
              listDepth: listDepth + 1,
              orderedList: tag == 'ol',
              orderedListType: listType,
              itemIndex: itemNumber,
            );
            index = itemNumber + (reversed ? -1 : 1);
          }
          return;
        }
        if (tag == 'li') {
          final value = plainText(node, skipNestedLists: true, basePath: chapterPath).trim();
          if (value.isNotEmpty) {
            final indent = List<String>.filled(listDepth - 1, '    ').join();
            final marker = orderedList ? _orderedListMarker(itemIndex, orderedListType) : '- ';
            chapterParagraphs.add('$indent$marker$value');
          }
          for (final child in node.childElements.where(
            (element) => element.name.local == 'ul' || element.name.local == 'ol',
          )) {
            collect(child, listDepth: listDepth);
          }
          return;
        }
        if (const {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'pre', 'blockquote',
          'figcaption', 'dt', 'dd', 'caption'}.contains(tag)) {
          final value = plainText(node, basePath: chapterPath).trim();
          if (value.isNotEmpty) chapterParagraphs.add(value);
          return;
        }
        if (tag == 'tr') {
          final cells = node.childElements
              .where((child) => child.name.local == 'th' || child.name.local == 'td')
              .map((cell) => plainText(cell, basePath: chapterPath).trim()).toList(growable: false);
          if (cells.any((cell) => cell.isNotEmpty)) chapterParagraphs.add(cells.join(' | '));
          return;
        }
        if (tag == 'img') {
          final image = plainText(node, basePath: chapterPath).trim();
          if (image.isNotEmpty) chapterParagraphs.add(image);
          return;
        }
        for (final child in node.children) { collect(child, listDepth: listDepth); }
      }
      collect(body);
      paragraphs.addAll(chapterParagraphs);
      if (chapterParagraphs.isNotEmpty || sectionTitle.isNotEmpty) {
        sections.add(BookSection(title: sectionTitle, paragraphs: chapterParagraphs, level: sectionLevel));
      }
    }
    if (paragraphs.isEmpty) throw const FormatException('В EPUB не найден читаемый текст в документах spine.');
    final parsedPaths = <String>{
      'mimetype',
      'META-INF/container.xml',
      opfPath,
      ...readingOrder,
      ...assetsByPath.keys,
    };
    if (navigationPath != null) parsedPaths.add(navigationPath);
    // Verify CRCs for resources not needed by the text-only adapter too.
    // Each entry is released immediately to keep peak memory bounded.
    for (final entry in archive.files.where((file) => file.isFile && !parsedPaths.contains(file.name))) {
      final decoded = entry.content;
      if (decoded.length != entry.size) {
        throw FormatException('Размер распакованной ZIP-записи не совпадает с заголовком: ${entry.name}');
      }
      entry.clear();
    }
    return BookContent(
      title: title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }



  String _renderEpubBlocks(List<String> paragraphs, String Function(String) renderInline) {
    final output = StringBuffer();
    final listStack = <Map<String, dynamic>>[];
    final itemStack = <Map<String, dynamic>>[];

    int markerValue(String marker, String type) {
      if (type == '1') return int.tryParse(marker) ?? 1;
      if (type == 'a' || type == 'A') {
        var value = 0;
        for (final rune in marker.runes) {
          final digit = rune - (type == 'a' ? 0x60 : 0x40);
          if (digit < 1 || digit > 26) return 1;
          value = value * 26 + digit;
        }
        return value;
      }
      var rest = marker.toUpperCase();
      const values = <String, int>{
        'M': 1000, 'CM': 900, 'D': 500, 'CD': 400, 'C': 100,
        'XC': 90, 'L': 50, 'XL': 40, 'X': 10, 'IX': 9, 'V': 5, 'IV': 4, 'I': 1,
      };
      var total = 0;
      while (rest.isNotEmpty) {
        final key = values.keys.firstWhere((candidate) => rest.startsWith(candidate), orElse: () => '');
        if (key.isEmpty) return 1;
        total += values[key]!;
        rest = rest.substring(key.length);
      }
      return total;
    }

    String markerType(String marker) {
      if (RegExp(r'^\\d+').hasMatch(marker) && int.tryParse(marker) != null) return '1';
      if (RegExp(r'^[ivxlcdm]+').hasMatch(marker) && marker == marker.toLowerCase()) return 'i';
      if (RegExp(r'^[IVXLCDM]+').hasMatch(marker) && marker == marker.toUpperCase()) return 'I';
      return marker == marker.toLowerCase() ? 'a' : 'A';
    }

    String renderList(Map<String, dynamic> node) {
      final type = node['type'] as String;
      final ordered = type != '-';
      final tag = ordered ? 'ol' : 'ul';
      final typeAttribute = ordered && type != '1' ? ' type="' + type + '"' : '';
      final start = node['start'] as int;
      final startAttribute = ordered && start != 1 ? ' start="' + start.toString() + '"' : '';
      final items = (node['items'] as List<Map<String, dynamic>>).map((item) {
        final value = item['value'] as int;
        final expected = item['expected'] as int;
        final valueAttribute = ordered && value != expected ? ' value="' + value.toString() + '"' : '';
        final children = item['children'] as List<Map<String, dynamic>>;
        final nested = children.map(renderList).join();
        return '<li' + valueAttribute + '>' + renderInline(item['text'] as String) + nested + '</li>';
      }).join();
      return '<' + tag + typeAttribute + startAttribute + '>' + items + '</' + tag + '>';
    }

    void flushLists() {
      if (listStack.isNotEmpty) output.write(renderList(listStack.first));
      listStack.clear();
      itemStack.clear();
    }

    for (final paragraph in paragraphs) {
      final match = RegExp(r'^( *)([-*+]|[0-9]+|[A-Za-z]+)\\.').firstMatch(paragraph);
      if (match == null) {
        flushLists();
        output.write('<p>' + renderInline(paragraph).replaceAll('\\n', '<br />') + '</p>');
        continue;
      }
      final depth = (match.group(1)!.length / 4).floor();
      final marker = match.group(2)!;
      final remainder = paragraph.substring(match.end).trimLeft();
      final type = marker == '-' || marker == '*' || marker == '+' ? '-' : markerType(marker);
      final value = type == '-' ? 1 : markerValue(marker, type);

      if (depth == 0 && listStack.isNotEmpty && listStack.first['type'] != type) flushLists();
      if (listStack.isEmpty) {
        listStack.add(<String, dynamic>{'type': type, 'start': value, 'items': <Map<String, dynamic>>[]});
      }
      while (listStack.length > depth + 1) {
        listStack.removeLast();
        if (itemStack.isNotEmpty) itemStack.removeLast();
      }
      while (listStack.length < depth + 1) {
        if (itemStack.isEmpty) break;
        final child = <String, dynamic>{'type': type, 'start': value, 'items': <Map<String, dynamic>>[]};
        (itemStack.last['children'] as List<Map<String, dynamic>>).add(child);
        listStack.add(child);
      }
      if (listStack.isEmpty) {
        listStack.add(<String, dynamic>{'type': type, 'start': value, 'items': <Map<String, dynamic>>[]});
      }
      if (listStack.last['type'] != type) {
        flushLists();
        listStack.add(<String, dynamic>{'type': type, 'start': value, 'items': <Map<String, dynamic>>[]});
      }
      final items = listStack.last['items'] as List<Map<String, dynamic>>;
      final expected = items.isEmpty ? listStack.last['start'] as int : (items.last['expected'] as int) + 1;
      final item = <String, dynamic>{
        'text': remainder, 'value': value, 'expected': expected,
        'children': <Map<String, dynamic>>[],
      };
      items.add(item);
      if (itemStack.length > depth) itemStack.removeRange(depth, itemStack.length);
      if (itemStack.length == depth) {
        itemStack.add(item);
      } else {
        itemStack[depth] = item;
      }
    }
    flushLists();
    return output.toString();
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
    final identifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    final modified = DateTime.now().toUtc().toIso8601String();
    final creator = book.author.isEmpty ? '' : '<dc:creator>${_escapeXml(book.author)}</dc:creator>';
    final description = book.description.isEmpty
        ? ''
        : '<dc:description>${_escapeXml(book.description)}</dc:description>';
    final publisher = book.publisher.isEmpty
        ? ''
        : '<dc:publisher>${_escapeXml(book.publisher)}</dc:publisher>';
    final subjects = book.subjects.map((subject) =>
        '<dc:subject>${_escapeXml(subject)}</dc:subject>').join();
    final date = book.date.isEmpty ? '' : '<dc:date>${_escapeXml(book.date)}</dc:date>';
    final rights = book.rights.isEmpty ? '' : '<dc:rights>${_escapeXml(book.rights)}</dc:rights>';
    final sections = book.sections.isEmpty
        ? <BookSection>[BookSection(title: '', paragraphs: book.paragraphs)]
        : book.sections;
    const imageExtensions = <String, String>{
      'image/png': 'png',
      'image/jpeg': 'jpg',
      'image/gif': 'gif',
      'image/webp': 'webp',
    };
    final epubAssets = <BookAsset, String>{};
    final assetManifestItems = <String>[];
    for (final asset in book.assets) {
      final extension = imageExtensions[asset.mediaType];
      if (extension == null || asset.bytes.isEmpty) continue;
      final href = 'images/${asset.id}.$extension';
      epubAssets[asset] = href;
      assetManifestItems.add(
        '<item id="${_escapeXml(asset.id)}" href="$href" media-type="${_escapeXml(asset.mediaType)}"/>',
      );
      archive.add(ArchiveFile('EPUB/$href', asset.bytes.length, asset.bytes));
    }
    String renderEpubInline(String value) {
      final output = StringBuffer();
      var cursor = 0;
      while (cursor < value.length) {
        BookAsset? nextAsset;
        BookLink? nextLink;
        var nextIndex = -1;
        for (final asset in epubAssets.keys) {
          final index = value.indexOf(asset.marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextAsset = asset;
            nextLink = null;
          }
        }
        for (final link in book.links) {
          final index = value.indexOf(link.marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextAsset = null;
            nextLink = link;
          }
        }
        if (nextIndex < 0) {
          output.write(_escapeXml(value.substring(cursor)));
          break;
        }
        output.write(_escapeXml(value.substring(cursor, nextIndex)));
        if (nextAsset != null) {
          final href = epubAssets[nextAsset]!;
          output.write('<img src="../$href" alt="${_escapeXml(nextAsset.altText)}" />');
          cursor = nextIndex + nextAsset.marker.length;
        } else if (nextLink != null) {
          output.write('<a href="${_escapeXml(nextLink.href)}">${renderEpubInline(nextLink.label)}</a>');
          cursor = nextIndex + nextLink.marker.length;
        }
      }
      return output.toString();
    }

    final chapterItems = <String>[];
    final spineItems = <String>[];
    final navigationRoots = <Map<String, dynamic>>[];
    final navigationStack = <Map<String, dynamic>>[];
    for (var index = 0; index < sections.length; index++) {
      final section = sections[index];
      final number = (index + 1).toString().padLeft(3, '0');
      final id = 'chapter-$number';
      final href = 'text/$id.xhtml';
      final heading = section.title.isEmpty ? 'Chapter ${index + 1}' : section.title;
      chapterItems.add('<item id="$id" href="$href" media-type="application/xhtml+xml"/>');
      spineItems.add('<itemref idref="$id"/>');
      if (section.title.isNotEmpty) {
        final node = <String, dynamic>{
          'level': section.level.clamp(1, 9).toInt(),
          'href': href,
          'title': heading,
          'children': <Map<String, dynamic>>[],
        };
        while (navigationStack.isNotEmpty &&
            (navigationStack.last['level'] as int) >= (node['level'] as int)) {
          navigationStack.removeLast();
        }
        if (navigationStack.isEmpty) {
          navigationRoots.add(node);
        } else {
          (navigationStack.last['children'] as List<Map<String, dynamic>>).add(node);
        }
        navigationStack.add(node);
      }
      final blocks = _renderEpubBlocks(section.paragraphs, renderEpubInline);
      final headingLevel = section.level.clamp(1, 6);
      final chapterHeading = section.title.isEmpty ? '' : '<h$headingLevel>${renderEpubInline(section.title)}</h$headingLevel>';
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
        '<dc:title>${_escapeXml(book.title)}</dc:title>$creator$description$publisher$subjects$date$rights'
        '<dc:language>${_escapeXml(book.language.isEmpty ? 'und' : book.language)}</dc:language>'
        '<meta property="dcterms:modified">$modified</meta></metadata>'
        '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '${chapterItems.join()}${assetManifestItems.join()}<item id="style" href="style.css" media-type="text/css"/></manifest>'
        '<spine>${spineItems.join()}</spine></package>'));
    String renderNavigationNode(Map<String, dynamic> node) {
      final children = (node['children'] as List<Map<String, dynamic>>)
          .map(renderNavigationNode)
          .join();
      final nested = children.isEmpty ? '' : '<ol>$children</ol>';
      return '<li><a href="${node['href']}">${_escapeXml(node['title'] as String)}</a>$nested</li>';
    }
    final navigationItems = navigationRoots.map(renderNavigationNode).join();
    archive.add(ArchiveFile.string('EPUB/nav.xhtml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<head><title>Contents</title></head><body><nav epub:type="toc" id="toc">'
        '<h1>Contents</h1><ol>$navigationItems'
        '</ol></nav></body></html>'));
    archive.add(ArchiveFile.string('EPUB/style.css',
        'body { line-height: 1.5; margin: 5%; } p { text-indent: 1.2em; } h1 { text-align: center; } img { max-width: 100%; height: auto; }'));
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  Archive _decodeOfficeArchive(Uint8List bytes, String format) {
    if (bytes.isEmpty || bytes.length > _maxEpubInputBytes) {
      throw FormatException('$format: размер файла пуст или превышает лимит 128 МиБ.');
    }
    _preflightZipArchive(bytes, format);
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

  List<String> _splitMetadataSubjects(Iterable<String> values) => values
      .expand((value) => value.split(RegExp(r'[,;]')))
      .map((value) => value.trim())
      .where((value) => value.isNotEmpty)
      .toSet()
      .toList(growable: false);

  String _firstMetadataValue(Map<String, String> values, List<String> keys) {
    for (final key in keys) {
      final value = values[key]?.trim() ?? '';
      if (value.isNotEmpty) return value;
    }
    return '';
  }

  Map<String, String> _officeMetadataMap(Archive archive, String path) {
    final xml = _officeXml(archive, path, required: false);
    if (xml.isEmpty) return const <String, String>{};
    final document = XmlDocument.parse(xml);
    final values = <String, String>{};
    for (final element in document.descendants.whereType<XmlElement>()) {
      final value = element.innerText.trim();
      if (value.isEmpty) continue;
      final key = element.name.local;
      if (key == 'subject' || key == 'keyword') {
        final normalizedKey = key == 'keyword' ? 'keywords' : key;
        values.update(
          normalizedKey,
          (existing) => '$existing, $value',
          ifAbsent: () => value,
        );
      } else {
        values.putIfAbsent(key, () => value);
      }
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

  static const _officeImageTypes = <String, String>{
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'gif': 'image/gif',
    'webp': 'image/webp',
  };

  String? _officeImageMediaType(String path) {
    final dot = path.lastIndexOf('.');
    if (dot < 0 || dot == path.length - 1) return null;
    return _officeImageTypes[path.substring(dot + 1).toLowerCase()];
  }

  String? _officeImageExtension(String mediaType) => switch (mediaType) {
    'image/png' => 'png',
    'image/jpeg' => 'jpg',
    'image/gif' => 'gif',
    'image/webp' => 'webp',
    _ => null,
  };

  bool _officeImageSignatureMatches(Uint8List bytes, String mediaType) {
    switch (mediaType) {
      case 'image/png':
        const signature = <int>[0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A];
        if (bytes.length < signature.length) return false;
        for (var index = 0; index < signature.length; index++) {
          if (bytes[index] != signature[index]) return false;
        }
        return true;
      case 'image/jpeg':
        return bytes.length >= 3 &&
            bytes[0] == 0xFF && bytes[1] == 0xD8 && bytes[2] == 0xFF;
      case 'image/gif':
        if (bytes.length < 6) return false;
        final header = String.fromCharCodes(bytes.sublist(0, 6));
        return header == 'GIF87a' || header == 'GIF89a';
      case 'image/webp':
        if (bytes.length < 12) return false;
        return String.fromCharCodes(bytes.sublist(0, 4)) == 'RIFF' &&
            String.fromCharCodes(bytes.sublist(8, 12)) == 'WEBP';
      default:
        return false;
    }
  }

  List<int>? _officeRasterDimensions(Uint8List bytes, String mediaType) {
    int u16be(int offset) => (bytes[offset] << 8) | bytes[offset + 1];
    int u24le(int offset) =>
        bytes[offset] | (bytes[offset + 1] << 8) | (bytes[offset + 2] << 16);
    int u32be(int offset) =>
        (bytes[offset] << 24) | (bytes[offset + 1] << 16) |
        (bytes[offset + 2] << 8) | bytes[offset + 3];

    var width = 0;
    var height = 0;
    switch (mediaType) {
      case 'image/png':
        if (bytes.length >= 24 &&
            String.fromCharCodes(bytes.sublist(12, 16)) == 'IHDR') {
          width = u32be(16);
          height = u32be(20);
        }
      case 'image/jpeg':
        var offset = 2;
        const frameMarkers = <int>{
          0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
        };
        while (offset + 3 < bytes.length) {
          if (bytes[offset] != 0xFF) {
            offset++;
            continue;
          }
          while (offset < bytes.length && bytes[offset] == 0xFF) {
            offset++;
          }
          if (offset >= bytes.length) break;
          final marker = bytes[offset++];
          if (marker == 0xD8 || marker == 0xD9 || marker == 0x01 ||
              (marker >= 0xD0 && marker <= 0xD7)) {
            continue;
          }
          if (offset + 2 > bytes.length) break;
          final segmentLength = u16be(offset);
          if (segmentLength < 2 || offset + segmentLength > bytes.length) break;
          if (frameMarkers.contains(marker) && segmentLength >= 7) {
            height = u16be(offset + 3);
            width = u16be(offset + 5);
            break;
          }
          offset += segmentLength;
        }
      case 'image/gif':
        if (bytes.length >= 10) {
          width = bytes[6] | (bytes[7] << 8);
          height = bytes[8] | (bytes[9] << 8);
        }
      case 'image/webp':
        if (bytes.length >= 30) {
          final chunkType = String.fromCharCodes(bytes.sublist(12, 16));
          if (chunkType == 'VP8X') {
            width = u24le(24) + 1;
            height = u24le(27) + 1;
          } else if (chunkType == 'VP8L' && bytes[20] == 0x2F) {
            final packed = bytes[21] |
                (bytes[22] << 8) |
                (bytes[23] << 16) |
                (bytes[24] << 24);
            width = (packed & 0x3FFF) + 1;
            height = ((packed >> 14) & 0x3FFF) + 1;
          } else if (chunkType == 'VP8 ' &&
              bytes[23] == 0x9D && bytes[24] == 0x01 && bytes[25] == 0x2A) {
            width = (bytes[26] | (bytes[27] << 8)) & 0x3FFF;
            height = (bytes[28] | (bytes[29] << 8)) & 0x3FFF;
          }
        }
    }
    if (width <= 0 || height <= 0) return null;
    return <int>[width, height];
  }

  List<int> _officeImageExtent(BookAsset asset) {
    const maxWidth = 1440000; // 4 cm in EMUs.
    const maxHeight = 1080000; // 3 cm in EMUs.
    final dimensions = _officeRasterDimensions(asset.bytes, asset.mediaType);
    if (dimensions == null) return <int>[maxWidth, maxHeight];
    final width = dimensions[0];
    final height = dimensions[1];
    final scaleByWidth = maxWidth / width;
    final scaleByHeight = maxHeight / height;
    final scale = scaleByWidth < scaleByHeight ? scaleByWidth : scaleByHeight;
    return <int>[
      (width * scale).round().clamp(1, maxWidth).toInt(),
      (height * scale).round().clamp(1, maxHeight).toInt(),
    ];
  }

  BookAsset? _readOfficeImageAsset(
    Archive archive,
    String path, {
    required String assetId,
    required String altText,
    int alreadyImportedBytes = 0,
    String? expectedMediaType,
  }) {
    final mediaType = _officeImageMediaType(path);
    if (mediaType == null) return null;
    if (expectedMediaType != null && expectedMediaType.isNotEmpty &&
        expectedMediaType != mediaType) {
      throw FormatException('Office image media type does not match its file extension: $path');
    }
    final file = archive.find(path);
    if (file == null || !file.isFile) return null;
    if (file.isSymbolicLink) {
      throw FormatException('Office image references a symbolic link: $path');
    }
    if (file.size <= 0 || file.size > _maxEpubEntryBytes ||
        file.size > _maxEpubImageAssetsBytes - alreadyImportedBytes) {
      throw FormatException('Office image exceeds the supported image-resource limit: $path');
    }
    final bytes = file.content;
    if (bytes.length != file.size) {
      throw FormatException('Office image size does not match its ZIP directory entry: $path');
    }
    if (!_officeImageSignatureMatches(bytes, mediaType)) {
      throw FormatException('Office image bytes do not match the declared raster media type: $path');
    }
    if (_officeRasterDimensions(bytes, mediaType) == null) {
      throw FormatException('Office raster image has no valid dimensions: $path');
    }
    file.clear();
    return BookAsset(
      id: assetId,
      marker: '\uE000EINKXT_ASSET:$assetId\uE001',
      mediaType: mediaType,
      bytes: Uint8List.fromList(bytes),
      altText: altText,
    );
  }

  String _wordParagraphText(
    XmlNode node, {
    Map<String, BookAsset> imageRelationships = const <String, BookAsset>{},
  }) {
    if (node is! XmlElement) return '';
    final tag = node.name.local;
    if (tag == 'del' || tag == 'instrText' || tag == 'fldChar') return '';
    if (tag == 't' || tag == 'delText') return node.innerText;
    if (tag == 'tab') return '\t';
    if (tag == 'br' || tag == 'cr') return '\n';
    if (tag == 'drawing' || tag == 'pict') {
      String alt = '';
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr' || element.name.local == 'cNvPr') {
          final description = _officeAttribute(element, 'descr');
          final title = _officeAttribute(element, 'title');
          if (description.isNotEmpty) {
            alt = description;
            break;
          }
          if (alt.isEmpty && title.isNotEmpty) alt = title;
        }
      }
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local != 'blip' && element.name.local != 'imagedata') continue;
        final relationshipId = _officeAttribute(element, 'embed').isNotEmpty
            ? _officeAttribute(element, 'embed')
            : _officeAttribute(element, 'id');
        final asset = imageRelationships[relationshipId];
        if (asset != null) return asset.marker;
      }
      return alt.isEmpty ? '' : '[Изображение: $alt]';
    }
    return node.children
        .map((child) => _wordParagraphText(child, imageRelationships: imageRelationships))
        .join();
  }

  BookContent _parseDocx(Uint8List bytes, String fileName) {
    final archive = _decodeOfficeArchive(bytes, 'DOCX');
    final contentTypesDocument = XmlDocument.parse(_officeXml(archive, '[Content_Types].xml'));
    final defaultImageTypes = <String, String>{};
    final overrideImageTypes = <String, String>{};
    for (final entry in contentTypesDocument.descendants.whereType<XmlElement>()) {
      final contentType = _officeAttribute(entry, 'ContentType');
      if (!contentType.startsWith('image/')) continue;
      if (entry.name.local == 'Default') {
        final extension = _officeAttribute(entry, 'Extension').toLowerCase();
        if (extension.isNotEmpty) {
          final previous = defaultImageTypes[extension];
          if (previous != null && previous != contentType) {
            throw FormatException('DOCX declares conflicting content types for .$extension images.');
          }
          defaultImageTypes[extension] = contentType;
        }
      } else if (entry.name.local == 'Override') {
        var partName = _officeAttribute(entry, 'PartName');
        if (partName.startsWith('/')) partName = partName.substring(1);
        try {
          partName = Uri.decodeComponent(partName);
        } on FormatException {
          throw FormatException('DOCX declares an invalid image content-type part name: $partName');
        }
        if (partName.isNotEmpty) {
          final previous = overrideImageTypes[partName];
          if (previous != null && previous != contentType) {
            throw FormatException('DOCX declares conflicting content types for $partName.');
          }
          overrideImageTypes[partName] = contentType;
        }
      }
    }
    final document = XmlDocument.parse(_officeXml(archive, 'word/document.xml'));
    XmlElement? body;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'body') { body = element; break; }
    }
    if (body == null) throw const FormatException('DOCX не содержит w:body.');

    final imageAltByRelationship = <String, String>{};
    for (final drawing in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'drawing' || element.name.local == 'pict')) {
      var alt = '';
      for (final element in drawing.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr' || element.name.local == 'cNvPr') {
          final description = _officeAttribute(element, 'descr');
          final title = _officeAttribute(element, 'title');
          if (description.isNotEmpty) {
            alt = description;
            break;
          }
          if (alt.isEmpty && title.isNotEmpty) alt = title;
        }
      }
      if (alt.isEmpty) continue;
      for (final blip in drawing.descendants.whereType<XmlElement>()) {
        if (blip.name.local != 'blip' && blip.name.local != 'imagedata') continue;
        final relationshipId = _officeAttribute(blip, 'embed').isNotEmpty
            ? _officeAttribute(blip, 'embed')
            : _officeAttribute(blip, 'id');
        if (relationshipId.isNotEmpty) imageAltByRelationship[relationshipId] = alt;
      }
    }

    final assets = <BookAsset>[];
    final imageRelationships = <String, BookAsset>{};
    final imageAssetsByPath = <String, BookAsset>{};
    var totalImageBytes = 0;
    final relationshipXml = _officeXml(
      archive,
      'word/_rels/document.xml.rels',
      required: false,
    );
    if (relationshipXml.isNotEmpty) {
      final relationships = XmlDocument.parse(relationshipXml);
      final seenRelationshipIds = <String>{};
      for (final relationship in relationships.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'Relationship')) {
        final id = _officeAttribute(relationship, 'Id');
        if (id.isNotEmpty && !seenRelationshipIds.add(id)) {
          throw FormatException('DOCX contains duplicate relationship identifier: $id');
        }
        final type = _officeAttribute(relationship, 'Type');
        if (!type.endsWith('/image')) continue;
        final target = _officeAttribute(relationship, 'Target');
        final targetMode = _officeAttribute(relationship, 'TargetMode').toLowerCase();
        if (id.isEmpty || target.isEmpty || targetMode == 'external') continue;
        final uri = Uri.tryParse(target);
        if (uri != null && (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/'))) {
          continue;
        }
        final imagePath = _resolveEpubPath('word/document.xml', target);
        final inferredMediaType = _officeImageMediaType(imagePath);
        if (inferredMediaType == null) continue;
        final extension = imagePath.substring(imagePath.lastIndexOf('.') + 1).toLowerCase();
        final declaredMediaType = overrideImageTypes[imagePath] ?? defaultImageTypes[extension];
        if (declaredMediaType == null || declaredMediaType != inferredMediaType) {
          throw FormatException('DOCX content type does not match its embedded image part: $imagePath');
        }
        final asset = imageAssetsByPath[imagePath] ?? _readOfficeImageAsset(
          archive,
          imagePath,
          assetId: 'docx-image-${(assets.length + 1).toString().padLeft(3, '0')}',
          altText: imageAltByRelationship[id] ?? '',
          alreadyImportedBytes: totalImageBytes,
        );
        if (asset != null) {
          imageAssetsByPath[imagePath] = asset;
          imageRelationships[id] = asset;
          if (!assets.contains(asset)) {
            assets.add(asset);
            totalImageBytes += asset.bytes.length;
          }
        }
      }
    }

    final metadata = _officeMetadataMap(archive, 'docProps/core.xml');
    final customProperties = _officeXml(archive, 'docProps/custom.xml', required: false);
    if (customProperties.isNotEmpty) {
      final customDocument = XmlDocument.parse(customProperties);
      for (final property in customDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'property')) {
        final key = _officeAttribute(property, 'name').toLowerCase();
        final value = property.innerText.trim();
        if (key.isNotEmpty && value.isNotEmpty) metadata[key] = value;
      }
    }
    final title = metadata['title'] ?? '';
    final author = metadata['creator'] ?? '';
    final language = metadata['language']?.isNotEmpty == true
        ? metadata['language']!
        : _officeLanguage(archive, 'word/styles.xml');
    final description = metadata['description'] ?? '';
    final publisher = metadata['publisher'] ?? '';
    final subjects = _splitMetadataSubjects([
      metadata['subject'] ?? '',
      metadata['keywords'] ?? '',
    ]);
    final identifier = metadata['identifier'] ?? '';
    final date = _firstMetadataValue(metadata, ['created', 'date', 'modified']);
    final rights = metadata['rights'] ?? '';
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }
    for (final paragraph in body.descendants.whereType<XmlElement>().where((e) => e.name.local == 'p')) {
      final styleElements = paragraph.descendants.whereType<XmlElement>()
          .where((e) => e.name.local == 'pStyle').toList(growable: false);
      final style = styleElements.isEmpty ? '' : _officeAttribute(styleElements.first, 'val');
      final headingMatch = RegExp(r'^Heading\s*([1-9])$', caseSensitive: false).firstMatch(style);
      final isHeading = style.toLowerCase() == 'title' || headingMatch != null;
      final value = _wordParagraphText(
        paragraph,
        imageRelationships: imageRelationships,
      ).replaceAll('\u00a0', ' ').trim();
      if (isHeading) {
        flushSection();
        sectionTitle = value;
        sectionLevel = headingMatch == null ? 1 : int.parse(headingMatch.group(1)!);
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
    if (paragraphs.isEmpty && sections.isEmpty) {
      throw const FormatException('DOCX не содержит читаемых абзацев или заголовков.');
    }
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  String _odtParagraphText(
    XmlNode node, {
    Map<String, BookAsset> imageAssetsByHref = const <String, BookAsset>{},
  }) {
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
      case 'image':
        final href = _officeAttribute(node, 'href');
        return imageAssetsByHref[href]?.marker ?? '';
      case 'frame':
        for (final image in node.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'image')) {
          final href = _officeAttribute(image, 'href');
          final asset = imageAssetsByHref[href];
          if (asset != null) return asset.marker;
          for (final child in node.descendants.whereType<XmlElement>()) {
            if (child.name.local == 'title' || child.name.local == 'desc') {
              final alt = child.innerText.trim();
              if (alt.isNotEmpty) return '[Изображение: $alt]';
            }
          }
        }
        return '';
      default:
        return node.children
            .map((child) => _odtParagraphText(child, imageAssetsByHref: imageAssetsByHref))
            .join();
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
    final manifestXml = _officeXml(archive, 'META-INF/manifest.xml', required: false);
    final manifestMediaTypes = <String, String>{};
    if (manifestXml.isNotEmpty) {
      final manifestDocument = XmlDocument.parse(manifestXml);
      for (final entry in manifestDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'file-entry')) {
        final fullPath = _officeAttribute(entry, 'full-path');
        final mediaType = _officeAttribute(entry, 'media-type');
        if (fullPath.isNotEmpty && mediaType.isNotEmpty) {
          final previous = manifestMediaTypes[fullPath];
          if (previous != null && previous != mediaType) {
            throw FormatException('ODT manifest assigns conflicting media types to $fullPath.');
          }
          manifestMediaTypes[fullPath] = mediaType;
        }
      }
    }
    final document = XmlDocument.parse(_officeXml(archive, 'content.xml'));
    final imageAltByHref = <String, String>{};
    for (final frame in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'frame')) {
      XmlElement? image;
      for (final descendant in frame.descendants.whereType<XmlElement>()) {
        if (descendant.name.local == 'image') {
          image = descendant;
          break;
        }
      }
      if (image == null) continue;
      final href = _officeAttribute(image, 'href');
      if (href.isEmpty) continue;
      for (final description in frame.descendants.whereType<XmlElement>()) {
        if (description.name.local == 'title' || description.name.local == 'desc') {
          final alt = description.innerText.trim();
          if (alt.isNotEmpty) {
            imageAltByHref[href] = alt;
            break;
          }
        }
      }
    }
    final assets = <BookAsset>[];
    final imageAssetsByHref = <String, BookAsset>{};
    final pathAssets = <String, BookAsset>{};
    var totalImageBytes = 0;
    for (final image in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'image')) {
      final href = _officeAttribute(image, 'href');
      if (href.isEmpty || imageAssetsByHref.containsKey(href)) continue;
      final uri = Uri.tryParse(href);
      if (uri != null && (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/'))) {
        continue;
      }
      final imagePath = _resolveEpubPath('content.xml', href);
      final expectedMediaType = manifestMediaTypes[imagePath];
      final asset = pathAssets[imagePath] ?? _readOfficeImageAsset(
        archive,
        imagePath,
        assetId: 'odt-image-${(assets.length + 1).toString().padLeft(3, '0')}',
        altText: imageAltByHref[href] ?? '',
        alreadyImportedBytes: totalImageBytes,
        expectedMediaType: expectedMediaType,
      );
      if (asset != null) {
        pathAssets[imagePath] = asset;
        imageAssetsByHref[href] = asset;
        if (!assets.contains(asset)) {
          assets.add(asset);
          totalImageBytes += asset.bytes.length;
        }
      }
    }
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local != 'h' && element.name.local != 'p') continue;
      final value = _odtParagraphText(
        element,
        imageAssetsByHref: imageAssetsByHref,
      ).replaceAll('\u00a0', ' ').trim();
      if (value.isEmpty) continue;
      if (element.name.local == 'h') {
        flushSection();
        sectionTitle = value;
        final outlineLevel = int.tryParse(_officeAttribute(element, 'outline-level')) ?? 1;
        sectionLevel = outlineLevel.clamp(1, 9).toInt();
        sectionParagraphs = <String>[];
      } else {
        paragraphs.add(value);
        sectionParagraphs.add(value);
      }
    }
    flushSection();
    if (paragraphs.isEmpty && sections.isEmpty) {
      throw const FormatException('ODT не содержит читаемых абзацев или заголовков.');
    }
    final metadata = _officeMetadataMap(archive, 'meta.xml');
    final title = metadata['title'] ?? '';
    final author = metadata['initial-creator'] ?? '';
    final language = metadata['language'] ?? '';
    final description = metadata['description'] ?? '';
    final publisher = metadata['publisher'] ?? '';
    final subjects = _splitMetadataSubjects([
      metadata['subject'] ?? '',
      metadata['keywords'] ?? '',
    ]);
    final identifier = metadata['identifier'] ?? '';
    final date = _firstMetadataValue(metadata, ['date', 'creation-date', 'created']);
    final rights = metadata['rights'] ?? '';
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  BookContent _parseMarkdown(String text, String fileName) {
    final document = md.Document(extensionSet: md.ExtensionSet.gitHubFlavored);
    final nodes = document.parse(text);
    String plainText(md.Node node, {bool skipNestedLists = false}) {
      if (node is md.Element) {
        if (node.tag == 'img') return node.attributes['alt'] ?? '';
        if (node.tag == 'br') return '\\n';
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
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
      sectionTitle = '';
      sectionLevel = 1;
      sectionParagraphs = <String>[];
    }
    void collect(md.Node node) {
      if (node is! md.Element) return;
      final tag = node.tag;
      final headingMatch = RegExp(r'^h([1-6])$').firstMatch(tag);
      if (headingMatch != null) {
        final headingLevel = int.parse(headingMatch.group(1)!);
        final heading = plainText(node).trim();
        if (tag == 'h1' && !titleFound) {
          if (heading.isNotEmpty) {
            title = heading;
            titleFound = true;
          }
          return;
        }
        flushSection();
        sectionTitle = heading;
        sectionLevel = (headingLevel - 1).clamp(1, 5).toInt();
        return;
      }
      if (tag == 'li') {
        addParagraph(plainText(node, skipNestedLists: true).trim());
        for (final child in node.children ?? const <md.Node>[]) {
          if (child is md.Element && (child.tag == 'ul' || child.tag == 'ol')) {
            collect(child);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'pre') {
        final blockText = plainText(node);
        addParagraph((tag == 'pre' ? _decodeMarkdownEntities(blockText) : blockText).trim());
        return;
      }
      if (tag == 'tr') {
        final cells = (node.children ?? const <md.Node>[])
            .whereType<md.Element>()
            .where((child) => child.tag == 'th' || child.tag == 'td')
            .map((cell) => plainText(cell).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) addParagraph(cells.join(' | '));
        return;
      }
      for (final child in node.children ?? const <md.Node>[]) {
        collect(child);
      }
    }

    for (final node in nodes) {
      collect(node);
    }
    flushSection();
    return BookContent(title: title, author: '', paragraphs: paragraphs, sections: sections);
  }

  BookContent _parseHtml(String text, String fileName) {
    final document = html_parser.parse(text);
    final forbidden = <String>{
      'script', 'style', 'noscript', 'template', 'iframe', 'frame',
      'object', 'embed', 'svg', 'math', 'canvas',
    };
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsByDataUri = <String, BookAsset>{};
    var totalImageAssetBytes = 0;

    BookAsset? inlineDataImage(String source, String altText) {
      final cacheKey = '$source|$altText';
      final existing = assetsByDataUri[cacheKey];
      if (existing != null) return existing;
      final match = RegExp(
        r'^data:(image/(?:png|jpeg|gif|webp));base64,([A-Za-z0-9+/]*={0,2})$',
        caseSensitive: false,
      ).firstMatch(source);
      if (match == null) return null;
      final mediaType = match.group(1)!.toLowerCase();
      final encoded = match.group(2)!;
      if (encoded.isEmpty || encoded.length > ((_maxEpubEntryBytes * 4) ~/ 3) + 8) {
        return null;
      }
      late final Uint8List bytes;
      try {
        bytes = Uint8List.fromList(base64.decode(encoded));
      } on FormatException {
        return null;
      }
      if (bytes.isEmpty ||
          bytes.length > _maxEpubEntryBytes ||
          bytes.length > _maxEpubImageAssetsBytes - totalImageAssetBytes ||
          !_officeImageSignatureMatches(bytes, mediaType)) {
        return null;
      }
      final dimensions = _officeRasterDimensions(bytes, mediaType);
      if (dimensions == null || dimensions[0] * dimensions[1] > _maxImagePixels) {
        return null;
      }
      // A matching signature and plausible header are not sufficient: reject
      // truncated or otherwise undecodable payloads before retaining them.
      try {
        final decoded = img.decodeImage(bytes);
        if (decoded == null ||
            decoded.width != dimensions[0] ||
            decoded.height != dimensions[1]) {
          return null;
        }
      } on Object {
        return null;
      }
      final id = 'html-image-${(assets.length + 1).toString().padLeft(3, '0')}';
      final asset = BookAsset(
        id: id,
        marker: '\uE000EINKXT_ASSET:$id\uE001',
        mediaType: mediaType,
        bytes: bytes,
        altText: altText,
      );
      assets.add(asset);
      assetsByDataUri[cacheKey] = asset;
      totalImageAssetBytes += bytes.length;
      return asset;
    }

    String? safeHtmlHref(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) {
        return null;
      }
      final uri = Uri.tryParse(href);
      if (uri == null) return null;
      if (uri.hasScheme) {
        final scheme = uri.scheme.toLowerCase();
        if (scheme == 'http' || scheme == 'https') {
          if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
          return uri.toString();
        }
        if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
        return null;
      }
      return null;
    }

    String plainText(html_dom.Node node, {bool skipNestedLists = false, int depth = 0}) {
      if (depth > 256) {
        throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      }
      if (node is html_dom.Element) {
        final tag = node.localName?.toLowerCase() ?? '';
        if (forbidden.contains(tag)) return '';
        if (tag == 'img') {
          final altText = node.attributes['alt']?.trim() ?? '';
          final source = node.attributes['src']?.trim() ?? '';
          return inlineDataImage(source, altText)?.marker ?? altText;
        }
        if (tag == 'a') {
          final label = node.nodes
              .map((child) => plainText(child, skipNestedLists: skipNestedLists, depth: depth + 1))
              .join();
          final href = safeHtmlHref(node.attributes['href'] ?? '');
          if (href == null || label.trim().isEmpty) return label;
          final id = 'html-link-${(links.length + 1).toString().padLeft(3, '0')}';
          final link = BookLink(
            id: id,
            marker: '\\uE000EINKXT_LINK:$id\\uE001',
            href: href,
            label: label,
          );
          links.add(link);
          return link.marker;
        }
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
    if (language.isEmpty) language = metaContent('name', 'language');
    final description = [
      metaContent('name', 'description'),
      metaContent('name', 'dc.description'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final publisher = [
      metaContent('name', 'publisher'),
      metaContent('name', 'dc.publisher'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final subjects = _splitMetadataSubjects([
      metaContent('name', 'keywords'),
      metaContent('name', 'subject'),
      metaContent('name', 'dc.subject'),
    ]);
    final identifier = [
      metaContent('name', 'identifier'),
      metaContent('name', 'dc.identifier'),
      metaContent('property', 'dc:identifier'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final date = [
      metaContent('name', 'date'),
      metaContent('name', 'dc.date'),
      metaContent('name', 'dcterms.date'),
      metaContent('property', 'article:published_time'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final rights = [
      metaContent('name', 'rights'),
      metaContent('name', 'dc.rights'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }

    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }

    void collect(
      html_dom.Node node, {
      int depth = 0,
      int listDepth = 0,
      bool orderedList = false,
      String orderedListType = '1',
      int itemIndex = 1,
    }) {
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
        sectionLevel = int.parse(tag.substring(1));
        sectionParagraphs = <String>[];
        return;
      }
      if (tag == 'img') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'ul' || tag == 'ol') {
        final items = node.children
            .where((element) => element.localName == 'li')
            .toList(growable: false);
        final reversed = tag == 'ol' && node.attributes.containsKey('reversed');
        final listType = tag == 'ol' ? node.attributes['type'] ?? '1' : '1';
        var index = int.tryParse(node.attributes['start'] ?? '') ??
            (reversed ? items.length : 1);
        for (final child in items) {
          final explicitValue = tag == 'ol'
              ? int.tryParse(child.attributes['value'] ?? '')
              : null;
          final itemNumber = explicitValue ?? index;
          collect(
            child,
            depth: depth + 1,
            listDepth: listDepth + 1,
            orderedList: tag == 'ol',
            orderedListType: listType,
            itemIndex: itemNumber,
          );
          index = itemNumber + (reversed ? -1 : 1);
        }
        return;
      }
      if (tag == 'li') {
        final value = plainText(node, skipNestedLists: true, depth: depth).trim();
        if (value.isNotEmpty) {
          final indent = List<String>.filled(listDepth - 1, '    ').join();
          final marker = orderedList ? _orderedListMarker(itemIndex, orderedListType) : '- ';
          addParagraph('$indent$marker$value');
        }
        for (final child in node.children.where(
          (element) => element.localName == 'ul' || element.localName == 'ol',
        )) {
          collect(child, depth: depth + 1, listDepth: listDepth);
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
        collect(child, depth: depth + 1, listDepth: listDepth);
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
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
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
    XmlElement? publishInfo;
    XmlElement? documentInfo;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'publish-info') publishInfo ??= element;
      if (element.name.local == 'document-info') documentInfo ??= element;
    }
    final description = childText(titleInfo, 'annotation');
    final keywordText = childText(titleInfo, 'keywords');
    final subjects = keywordText
        .split(RegExp(r'[,;]'))
        .map((value) => value.trim())
        .where((value) => value.isNotEmpty)
        .toSet()
        .toList(growable: false);
    final publisher = childText(publishInfo, 'publisher');
    final identifier = childText(documentInfo, 'id').isNotEmpty
        ? childText(documentInfo, 'id')
        : childText(publishInfo, 'isbn');
    final date = childText(titleInfo, 'date');
    var rights = childText(titleInfo, 'copyright');
    if (rights.isEmpty) {
      for (final customInfo in titleInfo?.childElements ?? const <XmlElement>[]) {
        if (customInfo.name.local == 'custom-info' &&
            customInfo.getAttribute('info-type') == 'rights') {
          rights = customInfo.innerText.trim();
          break;
        }
      }
    }
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsById = <String, BookAsset>{};
    var totalImageAssetBytes = 0;
    for (final binary in document.descendants.whereType<XmlElement>()) {
      if (binary.name.local != 'binary') continue;
      final id = binary.getAttribute('id') ?? '';
      final mediaType = (binary.getAttribute('content-type') ?? '').toLowerCase();
      if (id.length > 80 ||
          !RegExp(r'^[A-Za-z_][A-Za-z0-9._-]*$').hasMatch(id) ||
          assetsById.containsKey(id) ||
          !_supportedRasterImageMediaTypes.contains(mediaType)) {
        continue;
      }
      final encoded = binary.innerText.replaceAll(RegExp(r'\s+'), '');
      if (encoded.isEmpty || encoded.length > ((_maxEpubEntryBytes * 4) ~/ 3) + 8) {
        throw const FormatException('FB2 image binary exceeds the supported size limit.');
      }
      try {
        final bytes = base64.decode(encoded);
        if (bytes.isEmpty || bytes.length > _maxEpubEntryBytes ||
            bytes.length > _maxEpubImageAssetsBytes - totalImageAssetBytes) {
          continue;
        }
        final assetId = 'fb2-image-${(assets.length + 1).toString().padLeft(3, '0')}';
        final asset = BookAsset(
          id: assetId,
          marker: '\uE000EINKXT_ASSET:$assetId\uE001',
          mediaType: mediaType,
          bytes: Uint8List.fromList(bytes),
          altText: '',
        );
        assets.add(asset);
        assetsById[id] = asset;
        totalImageAssetBytes += bytes.length;
      } on FormatException {
        throw const FormatException('FB2 contains an invalid image binary.');
      }
    }
    String? safeFb2Href(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) return null;
      final uri = Uri.tryParse(href);
      if (uri == null || !uri.hasScheme) return null;
      final scheme = uri.scheme.toLowerCase();
      if (scheme == 'http' || scheme == 'https') {
        if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
        return uri.toString();
      }
      if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
      return null;
    }

    String fb2Inline(XmlNode node) {
      if (node is XmlText) return node.value;
      if (node is! XmlElement) return '';
      if (node.name.local == 'image') {
        String href = '';
        for (final attribute in node.attributes) {
          if (attribute.name.local == 'href') {
            href = attribute.value;
            break;
          }
        }
        final id = href.startsWith('#') ? href.substring(1) : '';
        return assetsById[id]?.marker ?? '';
      }
      if (node.name.local == 'a') {
        final label = node.children.map(fb2Inline).join();
        var href = '';
        for (final attribute in node.attributes) {
          if (attribute.name.local == 'href') {
            href = attribute.value;
            break;
          }
        }
        final safeHref = safeFb2Href(href);
        if (safeHref == null || label.trim().isEmpty) return label;
        final id = 'fb2-link-${(links.length + 1).toString().padLeft(3, '0')}';
        final link = BookLink(
          id: id,
          marker: '\\uE000EINKXT_LINK:$id\\uE001',
          href: safeHref,
          label: label,
        );
        links.add(link);
        return link.marker;
      }
      return node.children.map(fb2Inline).join();
    }
    final body = mainBody ?? fallbackBody;
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    if (body != null) {
      void collectFb2Block(XmlElement element, List<String> destination) {
        if (element.name.local == 'section') return;
        if (element.name.local == 'image') {
          final image = fb2Inline(element);
          if (image.isNotEmpty) {
            destination.add(image);
            if (!identical(destination, paragraphs)) paragraphs.add(image);
          }
          return;
        }
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = fb2Inline(element).trim();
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

      void collectFb2Section(XmlElement section, {int level = 1}) {
        var sectionTitle = '';
        for (final child in section.childElements) {
          if (child.name.local == 'title' && sectionTitle.isEmpty) {
            sectionTitle = fb2Inline(child).trim();
            break;
          }
        }
        var sectionParagraphs = <String>[];
        var firstSegment = true;
        void flushSectionSegment() {
          if ((firstSegment && sectionTitle.isNotEmpty) || sectionParagraphs.isNotEmpty) {
            sections.add(BookSection(
              title: firstSegment ? sectionTitle : '',
              paragraphs: List<String>.unmodifiable(sectionParagraphs),
              level: level.clamp(1, 9).toInt(),
            ));
            firstSegment = false;
            sectionParagraphs = <String>[];
          }
        }

        for (final child in section.childElements) {
          if (child.name.local == 'title') continue;
          if (child.name.local == 'section') {
            // Preserve source reading order while retaining nesting depth.
            flushSectionSegment();
            collectFb2Section(child, level: level + 1);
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
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  String _replaceAssetMarkersWithAlt(String value, List<BookAsset> assets) {
    var result = value;
    for (final asset in assets) {
      result = result.replaceAll(asset.marker, asset.altText);
    }
    return result;
  }

  String _replaceLinkMarkersWithText(
    String value,
    List<BookLink> links,
    List<BookAsset> assets, {
    required bool markdown,
  }) {
    var result = value;
    for (final link in links) {
      final label = _replaceAssetMarkersWithAlt(link.label, assets);
      final replacement = markdown
          ? '[$label](<${link.href}>)'
          : '$label (${link.href})';
      result = result.replaceAll(link.marker, replacement);
    }
    return result;
  }

  BookContent _flattenLinksForOffice(BookContent book) {
    if (book.links.isEmpty) return book;
    String flatten(String value) => _replaceLinkMarkersWithText(
      value, book.links, book.assets, markdown: false,
    );
    return BookContent(
      title: book.title,
      author: book.author,
      paragraphs: book.paragraphs.map(flatten).toList(growable: false),
      language: book.language,
      sections: book.sections.map((section) => BookSection(
        title: flatten(section.title),
        paragraphs: section.paragraphs.map(flatten).toList(growable: false),
        level: section.level,
      )).toList(growable: false),
      assets: book.assets,
      description: book.description,
      publisher: book.publisher,
      subjects: book.subjects,
      identifier: book.identifier,
      date: book.date,
      rights: book.rights,
    );
  }

  String _renderFb2Inline(
    String value,
    List<BookAsset> assets, [
    List<BookLink> links = const <BookLink>[],
  ]) {
    final output = StringBuffer();
    var cursor = 0;
    while (cursor < value.length) {
      BookAsset? nextAsset;
      BookLink? nextLink;
      var nextIndex = -1;
      for (final asset in assets) {
        final index = value.indexOf(asset.marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextAsset = asset;
          nextLink = null;
        }
      }
      for (final link in links) {
        final index = value.indexOf(link.marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextAsset = null;
          nextLink = link;
        }
      }
      if (nextIndex < 0) {
        output.write(_escapeXml(value.substring(cursor)));
        break;
      }
      output.write(_escapeXml(value.substring(cursor, nextIndex)));
      if (nextAsset != null) {
        output.write('<image l:href="#${_escapeXml(nextAsset.id)}"/>');
        cursor = nextIndex + nextAsset.marker.length;
      } else if (nextLink != null) {
        output.write('<a l:href="${_escapeXml(nextLink.href)}">${_renderFb2Inline(nextLink.label, assets)}</a>');
        cursor = nextIndex + nextLink.marker.length;
      }
    }
    return output.toString();
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    String render(String value) => _replaceLinkMarkersWithText(
      _replaceAssetMarkersWithAlt(value, book.assets),
      book.links,
      book.assets,
      markdown: markdown,
    );
    if (book.sections.isEmpty) {
      final paragraphs = book.paragraphs.map(render).join('\n\n');
      return '$title$author$paragraphs\n';
    }
    final content = book.sections.map((section) {
      final heading = section.title.isEmpty
          ? ''
          : '${markdown ? '${List<String>.filled(section.level.clamp(1, 5).toInt() + 1, '#').join()} ' : ''}${render(section.title)}\n\n';
      final paragraphs = section.paragraphs.map(render).join('\n\n');
      return '$heading$paragraphs';
    }).where((value) => value.isNotEmpty).join('\n\n');
    return '$title$author$content\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    String renderHierarchy(List<BookSection> source) {
      final roots = <Map<String, dynamic>>[];
      final stack = <Map<String, dynamic>>[];

      for (final section in source) {
        final level = section.level.clamp(1, 9).toInt();

        // A titleless segment at an existing level is the continuation of
        // that section after one or more nested sections, not a new section.
        Map<String, dynamic>? continuation;
        if (section.title.isEmpty) {
          for (final candidate in stack.reversed) {
            if (candidate['level'] == level) {
              continuation = candidate;
              break;
            }
          }
        }
        if (continuation != null) {
          (continuation['items'] as List<dynamic>).addAll(
            section.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>'),
          );
          continue;
        }

        final heading = section.title.isEmpty
            ? ''
            : '<title><p>${_renderFb2Inline(section.title, book.assets, book.links)}</p></title>';
        final node = <String, dynamic>{
          'level': level,
          'items': <dynamic>[
            if (heading.isNotEmpty) heading,
            ...section.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>'),
          ],
        };
        while (stack.isNotEmpty && (stack.last['level'] as int) >= level) {
          stack.removeLast();
        }
        if (stack.isEmpty) {
          roots.add(node);
        } else {
          (stack.last['items'] as List<dynamic>).add(node);
        }
        stack.add(node);
      }

      String renderNode(Map<String, dynamic> node) {
        final content = (node['items'] as List<dynamic>).map((item) {
          return item is Map<String, dynamic> ? renderNode(item) : item as String;
        }).join();
        return '<section>$content</section>';
      }

      return roots.map(renderNode).join();
    }

    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>').join()}</section>'
        : renderHierarchy(book.sections);
    final binaries = book.assets.map((asset) =>
        '<binary id="${_escapeXml(asset.id)}" content-type="${_escapeXml(asset.mediaType)}">'
        '${base64.encode(asset.bytes)}</binary>').join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    final annotation = book.description.isEmpty
        ? ''
        : '<annotation><p>${_escapeXml(book.description)}</p></annotation>';
    final keywords = book.subjects.isEmpty
        ? ''
        : '<keywords>${_escapeXml(book.subjects.join(', '))}</keywords>';
    final date = book.date.isEmpty ? '' : '<date>${_escapeXml(book.date)}</date>';
    final copyright = book.rights.isEmpty
        ? ''
        : '<custom-info info-type="rights">${_escapeXml(book.rights)}</custom-info>';
    final publishInfo = book.publisher.isEmpty
        ? ''
        : '<publish-info><publisher>${_escapeXml(book.publisher)}</publisher></publish-info>';
    final documentIdentifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title>$annotation$keywords$date$copyright'
        '<lang>${_escapeXml(book.language)}</lang></title-info>$publishInfo'
        '<document-info><id>${_escapeXml(documentIdentifier)}</id><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body>$sections</body>$binaries</FictionBook>';
  }

  String _docxTextRuns(
    String value,
    Map<String, String> imageRelationshipIds,
    Map<String, BookAsset> imagesByMarker,
  ) {
    String renderPlainText(String text) {
      final lines = text.split('\n');
      return lines.asMap().entries.map((line) {
        final parts = line.value.split('\t');
        final content = parts.map((part) =>
            '<w:r><w:t xml:space="preserve">${_escapeXml(part)}</w:t></w:r>'
        ).join('<w:r><w:tab/></w:r>');
        return line.key == 0 ? content : '<w:r><w:br/></w:r>$content';
      }).join();
    }

    String renderImage(String marker, String relationshipId) {
      final asset = imagesByMarker[marker]!;
      final imageIndex = int.tryParse(relationshipId.replaceFirst('rIdImage', '')) ?? 1;
      final fileName = 'image-${imageIndex.toString().padLeft(3, '0')}';
      final extent = _officeImageExtent(asset);
      final width = extent[0];
      final height = extent[1];
      return '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
          '<wp:extent cx="$width" cy="$height"/>'
          '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
          '<wp:docPr id="$imageIndex" name="$fileName" descr="${_escapeXml(asset.altText)}"/>'
          '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
          '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
          '<pic:pic><pic:nvPicPr><pic:cNvPr id="$imageIndex" name="$fileName" descr="${_escapeXml(asset.altText)}"/>'
          '<pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="$relationshipId"/>'
          '<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
          '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="$width" cy="$height"/></a:xfrm>'
          '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
          '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>';
    }

    final output = StringBuffer();
    var cursor = 0;
    while (cursor < value.length) {
      String? nextMarker;
      var nextIndex = -1;
      for (final marker in imageRelationshipIds.keys) {
        final index = value.indexOf(marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextMarker = marker;
        }
      }
      if (nextMarker == null || nextIndex < 0) {
        output.write(renderPlainText(value.substring(cursor)));
        break;
      }
      output.write(renderPlainText(value.substring(cursor, nextIndex)));
      output.write(renderImage(nextMarker, imageRelationshipIds[nextMarker]!));
      cursor = nextIndex + nextMarker.length;
    }
    return output.toString();
  }

  Uint8List _writeDocx(BookContent book) {
    final imageRelationshipIds = <String, String>{};
    final imagesByMarker = <String, BookAsset>{};
    final imageParts = <String, BookAsset>{};
    final imageContentTypes = <String, String>{};
    for (final asset in book.assets) {
      final extension = _officeImageExtension(asset.mediaType);
      if (extension == null || asset.bytes.isEmpty) continue;
      final index = imageParts.length + 1;
      final fileName = 'image-${index.toString().padLeft(3, '0')}.$extension';
      final relationshipId = 'rIdImage$index';
      imageRelationshipIds[asset.marker] = relationshipId;
      imagesByMarker[asset.marker] = asset;
      imageParts[fileName] = asset;
      imageContentTypes[extension] = asset.mediaType;
    }
    String normalizeImageMarkers(String value) {
      var result = value;
      for (final asset in book.assets) {
        if (!imageRelationshipIds.containsKey(asset.marker)) {
          result = result.replaceAll(asset.marker, asset.altText);
        }
      }
      return result;
    }

    final body = StringBuffer();
    void addParagraph(String value, {String style = ''}) {
      final properties = style.isEmpty
          ? ''
          : '<w:pPr><w:pStyle w:val="${_escapeXml(style)}"/></w:pPr>';
      body.write('<w:p>$properties${_docxTextRuns(normalizeImageMarkers(value), imageRelationshipIds, imagesByMarker)}</w:p>');
    }

    if (book.sections.isEmpty) {
      for (final paragraph in book.paragraphs) {
        addParagraph(paragraph);
      }
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          addParagraph(section.title, style: 'Heading${section.level.clamp(1, 9)}');
        }
        for (final paragraph in section.paragraphs) {
          addParagraph(paragraph);
        }
      }
    }
    body.write('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>');

    final subjects = book.subjects.join(', ');
    final document = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<w:body>${body.toString()}</w:body></w:document>';
    final styles = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
      '<w:docDefaults><w:rPrDefault><w:rPr><w:lang w:val="${_escapeXml(book.language)}"/>'
      '</w:rPr></w:rPrDefault></w:docDefaults>'
      '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>',
    );
    for (var level = 1; level <= 9; level++) {
      styles.write('<w:style w:type="paragraph" w:styleId="Heading$level">'
          '<w:name w:val="heading $level"/><w:basedOn w:val="Normal"/>'
          '<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:outlineLvl w:val="${level - 1}"/></w:pPr>'
          '</w:style>');
    }
    styles.write('</w:styles>');
    final core = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<dc:title>${_escapeXml(book.title)}</dc:title>'
        '<dc:creator>${_escapeXml(book.author)}</dc:creator>'
        '<dc:subject>${_escapeXml(subjects)}</dc:subject>'
        '<cp:keywords>${_escapeXml(subjects)}</cp:keywords>'
        '<dc:description>${_escapeXml(book.description)}</dc:description>'
        '<dc:identifier>${_escapeXml(book.identifier)}</dc:identifier>'
        '<dc:language>${_escapeXml(book.language)}</dc:language>'
        '<dcterms:created xsi:type="dcterms:W3CDTF">${_escapeXml(book.date)}</dcterms:created>'
        '<dc:rights>${_escapeXml(book.rights)}</dc:rights>'
        '</cp:coreProperties>';
    final contentTypeDefaults = imageContentTypes.entries.map((entry) =>
        '<Default Extension="${entry.key}" ContentType="${entry.value}"/>').join();
    final archive = Archive();
    archive.add(ArchiveFile.string(
      '[Content_Types].xml',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '$contentTypeDefaults'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
      '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
      '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
      '</Types>',
    ));
    archive.add(ArchiveFile.string(
      '_rels/.rels',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
      '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
      '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/document.xml', document));
    final imageRelationships = imageParts.keys.toList(growable: false).asMap().entries.map((entry) {
      final relationshipId = 'rIdImage${entry.key + 1}';
      return '<Relationship Id="$relationshipId" '
          'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
          'Target="media/${entry.value}"/>';
    }).join();
    archive.add(ArchiveFile.string(
      'word/_rels/document.xml.rels',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
      '$imageRelationships'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/styles.xml', styles.toString()));
    archive.add(ArchiveFile.string('docProps/core.xml', core));
    archive.add(ArchiveFile.string(
      'docProps/custom.xml',
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
      'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
      '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="Publisher">'
      '<vt:lpwstr>${_escapeXml(book.publisher)}</vt:lpwstr></property>'
      '</Properties>',
    ));
    for (final entry in imageParts.entries) {
      archive.add(ArchiveFile('word/media/${entry.key}', entry.value.bytes.length, entry.value.bytes));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  String _odtTextContent(String value) {
    final runes = value.runes.toList(growable: false);
    final output = StringBuffer();
    for (var index = 0; index < runes.length;) {
      final rune = runes[index];
      if (rune == 10) {
        output.write('<text:line-break/>');
        index++;
      } else if (rune == 9) {
        output.write('<text:tab/>');
        index++;
      } else if (rune == 32) {
        var end = index + 1;
        while (end < runes.length && runes[end] == 32) {
          end++;
        }
        final count = end - index;
        output.write(count == 1 ? ' ' : '<text:s text:c="$count"/>');
        index = end;
      } else {
        output.write(_escapeXml(String.fromCharCode(rune)));
        index++;
      }
    }
    return output.toString();
  }

  Uint8List _writeOdt(BookContent book) {
    final imagePaths = <String, String>{};
    final imageParts = <String, BookAsset>{};
    final imageContentTypes = <String, String>{};
    for (final asset in book.assets) {
      final extension = _officeImageExtension(asset.mediaType);
      if (extension == null || asset.bytes.isEmpty) continue;
      final fileName = 'image-${(imageParts.length + 1).toString().padLeft(3, '0')}.$extension';
      final path = 'Pictures/$fileName';
      imagePaths[asset.marker] = path;
      imageParts[path] = asset;
      imageContentTypes[path] = asset.mediaType;
    }

    String renderInline(String value) {
      final output = StringBuffer();
      var cursor = 0;
      while (cursor < value.length) {
        String? nextMarker;
        var nextIndex = -1;
        for (final marker in imagePaths.keys) {
          final index = value.indexOf(marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextMarker = marker;
          }
        }
        if (nextMarker == null || nextIndex < 0) {
          output.write(_odtTextContent(_replaceAssetMarkersWithAlt(
            value.substring(cursor),
            book.assets.where((asset) => !imagePaths.containsKey(asset.marker)).toList(growable: false),
          )));
          break;
        }
        output.write(_odtTextContent(value.substring(cursor, nextIndex)));
        final asset = book.assets.firstWhere((candidate) => candidate.marker == nextMarker);
        final href = imagePaths[nextMarker]!;
        final extent = _officeImageExtent(asset);
        final widthCm = (extent[0] / 360000).toStringAsFixed(2);
        final heightCm = (extent[1] / 360000).toStringAsFixed(2);
        output.write('<draw:frame text:anchor-type="as-char" '
            'svg:width="${widthCm}cm" svg:height="${heightCm}cm">'
            '<svg:title>${_escapeXml(asset.altText)}</svg:title>'
            '<draw:image xlink:href="$href" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/>'
            '</draw:frame>');
        cursor = nextIndex + nextMarker.length;
      }
      return output.toString();
    }

    final content = StringBuffer();
    void addParagraph(String value, {int? headingLevel}) {
      final text = renderInline(value);
      if (headingLevel != null) {
        content.write('<text:h text:outline-level="${headingLevel.clamp(1, 10)}">$text</text:h>');
      } else {
        content.write('<text:p>$text</text:p>');
      }
    }

    if (book.sections.isEmpty) {
      for (final paragraph in book.paragraphs) {
        addParagraph(paragraph);
      }
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          addParagraph(section.title, headingLevel: section.level);
        }
        for (final paragraph in section.paragraphs) {
          addParagraph(paragraph);
        }
      }
    }
    final contentXml = '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'office:version="1.3">'
        '<office:automatic-styles/>'
        '<office:body><office:text>${content.toString()}</office:text></office:body>'
        '</office:document-content>';
    final meta = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<office:document-meta '
      'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
      'xmlns:dc="http://purl.org/dc/elements/1.1/" '
      'xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0" '
      'office:version="1.3"><office:meta>'
      '<dc:title>${_escapeXml(book.title)}</dc:title>'
      '<meta:initial-creator>${_escapeXml(book.author)}</meta:initial-creator>'
      '<dc:language>${_escapeXml(book.language)}</dc:language>'
      '<dc:description>${_escapeXml(book.description)}</dc:description>'
      '<dc:publisher>${_escapeXml(book.publisher)}</dc:publisher>'
      '<dc:subject>${_escapeXml(book.subjects.join(', '))}</dc:subject>',
    );
    for (final subject in book.subjects) {
      meta.write('<meta:keyword>${_escapeXml(subject)}</meta:keyword>');
    }
    meta.write('<dc:identifier>${_escapeXml(book.identifier)}</dc:identifier>'
        '<dc:date>${_escapeXml(book.date)}</dc:date>'
        '<dc:rights>${_escapeXml(book.rights)}</dc:rights>'
        '</office:meta></office:document-meta>');
    final manifestEntries = StringBuffer(
      '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
      '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
      '<manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/>',
    );
    for (final entry in imageContentTypes.entries) {
      manifestEntries.write(
        '<manifest:file-entry manifest:full-path="${entry.key}" manifest:media-type="${entry.value}"/>',
      );
    }
    final manifest = '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest '
        'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" '
        'manifest:version="1.3">${manifestEntries.toString()}</manifest:manifest>';
    final archive = Archive();
    final mime = utf8.encode('application/vnd.oasis.opendocument.text');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/manifest.xml', manifest));
    archive.add(ArchiveFile.string('content.xml', contentXml));
    archive.add(ArchiveFile.string('meta.xml', meta.toString()));
    for (final entry in imageParts.entries) {
      archive.add(ArchiveFile(entry.key, entry.value.bytes.length, entry.value.bytes));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

}
).hasMatch(marker)) return '1';
      if (RegExp(r'^[ivxlcdm]+
    final archive = Archive();
    final mime = utf8.encode('application/epub+zip');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/container.xml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/>'
        '</rootfiles></container>'));
    final identifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    final modified = DateTime.now().toUtc().toIso8601String();
    final creator = book.author.isEmpty ? '' : '<dc:creator>${_escapeXml(book.author)}</dc:creator>';
    final description = book.description.isEmpty
        ? ''
        : '<dc:description>${_escapeXml(book.description)}</dc:description>';
    final publisher = book.publisher.isEmpty
        ? ''
        : '<dc:publisher>${_escapeXml(book.publisher)}</dc:publisher>';
    final subjects = book.subjects.map((subject) =>
        '<dc:subject>${_escapeXml(subject)}</dc:subject>').join();
    final date = book.date.isEmpty ? '' : '<dc:date>${_escapeXml(book.date)}</dc:date>';
    final rights = book.rights.isEmpty ? '' : '<dc:rights>${_escapeXml(book.rights)}</dc:rights>';
    final sections = book.sections.isEmpty
        ? <BookSection>[BookSection(title: '', paragraphs: book.paragraphs)]
        : book.sections;
    const imageExtensions = <String, String>{
      'image/png': 'png',
      'image/jpeg': 'jpg',
      'image/gif': 'gif',
      'image/webp': 'webp',
    };
    final epubAssets = <BookAsset, String>{};
    final assetManifestItems = <String>[];
    for (final asset in book.assets) {
      final extension = imageExtensions[asset.mediaType];
      if (extension == null || asset.bytes.isEmpty) continue;
      final href = 'images/${asset.id}.$extension';
      epubAssets[asset] = href;
      assetManifestItems.add(
        '<item id="${_escapeXml(asset.id)}" href="$href" media-type="${_escapeXml(asset.mediaType)}"/>',
      );
      archive.add(ArchiveFile('EPUB/$href', asset.bytes.length, asset.bytes));
    }
    String renderEpubInline(String value) {
      final output = StringBuffer();
      var cursor = 0;
      while (cursor < value.length) {
        BookAsset? nextAsset;
        BookLink? nextLink;
        var nextIndex = -1;
        for (final asset in epubAssets.keys) {
          final index = value.indexOf(asset.marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextAsset = asset;
            nextLink = null;
          }
        }
        for (final link in book.links) {
          final index = value.indexOf(link.marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextAsset = null;
            nextLink = link;
          }
        }
        if (nextIndex < 0) {
          output.write(_escapeXml(value.substring(cursor)));
          break;
        }
        output.write(_escapeXml(value.substring(cursor, nextIndex)));
        if (nextAsset != null) {
          final href = epubAssets[nextAsset]!;
          output.write('<img src="../$href" alt="${_escapeXml(nextAsset.altText)}" />');
          cursor = nextIndex + nextAsset.marker.length;
        } else if (nextLink != null) {
          output.write('<a href="${_escapeXml(nextLink.href)}">${renderEpubInline(nextLink.label)}</a>');
          cursor = nextIndex + nextLink.marker.length;
        }
      }
      return output.toString();
    }

    final chapterItems = <String>[];
    final spineItems = <String>[];
    final navigationRoots = <Map<String, dynamic>>[];
    final navigationStack = <Map<String, dynamic>>[];
    for (var index = 0; index < sections.length; index++) {
      final section = sections[index];
      final number = (index + 1).toString().padLeft(3, '0');
      final id = 'chapter-$number';
      final href = 'text/$id.xhtml';
      final heading = section.title.isEmpty ? 'Chapter ${index + 1}' : section.title;
      chapterItems.add('<item id="$id" href="$href" media-type="application/xhtml+xml"/>');
      spineItems.add('<itemref idref="$id"/>');
      if (section.title.isNotEmpty) {
        final node = <String, dynamic>{
          'level': section.level.clamp(1, 9).toInt(),
          'href': href,
          'title': heading,
          'children': <Map<String, dynamic>>[],
        };
        while (navigationStack.isNotEmpty &&
            (navigationStack.last['level'] as int) >= (node['level'] as int)) {
          navigationStack.removeLast();
        }
        if (navigationStack.isEmpty) {
          navigationRoots.add(node);
        } else {
          (navigationStack.last['children'] as List<Map<String, dynamic>>).add(node);
        }
        navigationStack.add(node);
      }
      final blocks = _renderEpubBlocks(section.paragraphs, renderEpubInline);
      final headingLevel = section.level.clamp(1, 6);
      final chapterHeading = section.title.isEmpty ? '' : '<h$headingLevel>${renderEpubInline(section.title)}</h$headingLevel>';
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
        '<dc:title>${_escapeXml(book.title)}</dc:title>$creator$description$publisher$subjects$date$rights'
        '<dc:language>${_escapeXml(book.language.isEmpty ? 'und' : book.language)}</dc:language>'
        '<meta property="dcterms:modified">$modified</meta></metadata>'
        '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '${chapterItems.join()}${assetManifestItems.join()}<item id="style" href="style.css" media-type="text/css"/></manifest>'
        '<spine>${spineItems.join()}</spine></package>'));
    String renderNavigationNode(Map<String, dynamic> node) {
      final children = (node['children'] as List<Map<String, dynamic>>)
          .map(renderNavigationNode)
          .join();
      final nested = children.isEmpty ? '' : '<ol>$children</ol>';
      return '<li><a href="${node['href']}">${_escapeXml(node['title'] as String)}</a>$nested</li>';
    }
    final navigationItems = navigationRoots.map(renderNavigationNode).join();
    archive.add(ArchiveFile.string('EPUB/nav.xhtml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<head><title>Contents</title></head><body><nav epub:type="toc" id="toc">'
        '<h1>Contents</h1><ol>$navigationItems'
        '</ol></nav></body></html>'));
    archive.add(ArchiveFile.string('EPUB/style.css',
        'body { line-height: 1.5; margin: 5%; } p { text-indent: 1.2em; } h1 { text-align: center; } img { max-width: 100%; height: auto; }'));
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  Archive _decodeOfficeArchive(Uint8List bytes, String format) {
    if (bytes.isEmpty || bytes.length > _maxEpubInputBytes) {
      throw FormatException('$format: размер файла пуст или превышает лимит 128 МиБ.');
    }
    _preflightZipArchive(bytes, format);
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

  List<String> _splitMetadataSubjects(Iterable<String> values) => values
      .expand((value) => value.split(RegExp(r'[,;]')))
      .map((value) => value.trim())
      .where((value) => value.isNotEmpty)
      .toSet()
      .toList(growable: false);

  String _firstMetadataValue(Map<String, String> values, List<String> keys) {
    for (final key in keys) {
      final value = values[key]?.trim() ?? '';
      if (value.isNotEmpty) return value;
    }
    return '';
  }

  Map<String, String> _officeMetadataMap(Archive archive, String path) {
    final xml = _officeXml(archive, path, required: false);
    if (xml.isEmpty) return const <String, String>{};
    final document = XmlDocument.parse(xml);
    final values = <String, String>{};
    for (final element in document.descendants.whereType<XmlElement>()) {
      final value = element.innerText.trim();
      if (value.isEmpty) continue;
      final key = element.name.local;
      if (key == 'subject' || key == 'keyword') {
        final normalizedKey = key == 'keyword' ? 'keywords' : key;
        values.update(
          normalizedKey,
          (existing) => '$existing, $value',
          ifAbsent: () => value,
        );
      } else {
        values.putIfAbsent(key, () => value);
      }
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

  static const _officeImageTypes = <String, String>{
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'gif': 'image/gif',
    'webp': 'image/webp',
  };

  String? _officeImageMediaType(String path) {
    final dot = path.lastIndexOf('.');
    if (dot < 0 || dot == path.length - 1) return null;
    return _officeImageTypes[path.substring(dot + 1).toLowerCase()];
  }

  String? _officeImageExtension(String mediaType) => switch (mediaType) {
    'image/png' => 'png',
    'image/jpeg' => 'jpg',
    'image/gif' => 'gif',
    'image/webp' => 'webp',
    _ => null,
  };

  bool _officeImageSignatureMatches(Uint8List bytes, String mediaType) {
    switch (mediaType) {
      case 'image/png':
        const signature = <int>[0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A];
        if (bytes.length < signature.length) return false;
        for (var index = 0; index < signature.length; index++) {
          if (bytes[index] != signature[index]) return false;
        }
        return true;
      case 'image/jpeg':
        return bytes.length >= 3 &&
            bytes[0] == 0xFF && bytes[1] == 0xD8 && bytes[2] == 0xFF;
      case 'image/gif':
        if (bytes.length < 6) return false;
        final header = String.fromCharCodes(bytes.sublist(0, 6));
        return header == 'GIF87a' || header == 'GIF89a';
      case 'image/webp':
        if (bytes.length < 12) return false;
        return String.fromCharCodes(bytes.sublist(0, 4)) == 'RIFF' &&
            String.fromCharCodes(bytes.sublist(8, 12)) == 'WEBP';
      default:
        return false;
    }
  }

  List<int>? _officeRasterDimensions(Uint8List bytes, String mediaType) {
    int u16be(int offset) => (bytes[offset] << 8) | bytes[offset + 1];
    int u24le(int offset) =>
        bytes[offset] | (bytes[offset + 1] << 8) | (bytes[offset + 2] << 16);
    int u32be(int offset) =>
        (bytes[offset] << 24) | (bytes[offset + 1] << 16) |
        (bytes[offset + 2] << 8) | bytes[offset + 3];

    var width = 0;
    var height = 0;
    switch (mediaType) {
      case 'image/png':
        if (bytes.length >= 24 &&
            String.fromCharCodes(bytes.sublist(12, 16)) == 'IHDR') {
          width = u32be(16);
          height = u32be(20);
        }
      case 'image/jpeg':
        var offset = 2;
        const frameMarkers = <int>{
          0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
        };
        while (offset + 3 < bytes.length) {
          if (bytes[offset] != 0xFF) {
            offset++;
            continue;
          }
          while (offset < bytes.length && bytes[offset] == 0xFF) {
            offset++;
          }
          if (offset >= bytes.length) break;
          final marker = bytes[offset++];
          if (marker == 0xD8 || marker == 0xD9 || marker == 0x01 ||
              (marker >= 0xD0 && marker <= 0xD7)) {
            continue;
          }
          if (offset + 2 > bytes.length) break;
          final segmentLength = u16be(offset);
          if (segmentLength < 2 || offset + segmentLength > bytes.length) break;
          if (frameMarkers.contains(marker) && segmentLength >= 7) {
            height = u16be(offset + 3);
            width = u16be(offset + 5);
            break;
          }
          offset += segmentLength;
        }
      case 'image/gif':
        if (bytes.length >= 10) {
          width = bytes[6] | (bytes[7] << 8);
          height = bytes[8] | (bytes[9] << 8);
        }
      case 'image/webp':
        if (bytes.length >= 30) {
          final chunkType = String.fromCharCodes(bytes.sublist(12, 16));
          if (chunkType == 'VP8X') {
            width = u24le(24) + 1;
            height = u24le(27) + 1;
          } else if (chunkType == 'VP8L' && bytes[20] == 0x2F) {
            final packed = bytes[21] |
                (bytes[22] << 8) |
                (bytes[23] << 16) |
                (bytes[24] << 24);
            width = (packed & 0x3FFF) + 1;
            height = ((packed >> 14) & 0x3FFF) + 1;
          } else if (chunkType == 'VP8 ' &&
              bytes[23] == 0x9D && bytes[24] == 0x01 && bytes[25] == 0x2A) {
            width = (bytes[26] | (bytes[27] << 8)) & 0x3FFF;
            height = (bytes[28] | (bytes[29] << 8)) & 0x3FFF;
          }
        }
    }
    if (width <= 0 || height <= 0) return null;
    return <int>[width, height];
  }

  List<int> _officeImageExtent(BookAsset asset) {
    const maxWidth = 1440000; // 4 cm in EMUs.
    const maxHeight = 1080000; // 3 cm in EMUs.
    final dimensions = _officeRasterDimensions(asset.bytes, asset.mediaType);
    if (dimensions == null) return <int>[maxWidth, maxHeight];
    final width = dimensions[0];
    final height = dimensions[1];
    final scaleByWidth = maxWidth / width;
    final scaleByHeight = maxHeight / height;
    final scale = scaleByWidth < scaleByHeight ? scaleByWidth : scaleByHeight;
    return <int>[
      (width * scale).round().clamp(1, maxWidth).toInt(),
      (height * scale).round().clamp(1, maxHeight).toInt(),
    ];
  }

  BookAsset? _readOfficeImageAsset(
    Archive archive,
    String path, {
    required String assetId,
    required String altText,
    int alreadyImportedBytes = 0,
    String? expectedMediaType,
  }) {
    final mediaType = _officeImageMediaType(path);
    if (mediaType == null) return null;
    if (expectedMediaType != null && expectedMediaType.isNotEmpty &&
        expectedMediaType != mediaType) {
      throw FormatException('Office image media type does not match its file extension: $path');
    }
    final file = archive.find(path);
    if (file == null || !file.isFile) return null;
    if (file.isSymbolicLink) {
      throw FormatException('Office image references a symbolic link: $path');
    }
    if (file.size <= 0 || file.size > _maxEpubEntryBytes ||
        file.size > _maxEpubImageAssetsBytes - alreadyImportedBytes) {
      throw FormatException('Office image exceeds the supported image-resource limit: $path');
    }
    final bytes = file.content;
    if (bytes.length != file.size) {
      throw FormatException('Office image size does not match its ZIP directory entry: $path');
    }
    if (!_officeImageSignatureMatches(bytes, mediaType)) {
      throw FormatException('Office image bytes do not match the declared raster media type: $path');
    }
    if (_officeRasterDimensions(bytes, mediaType) == null) {
      throw FormatException('Office raster image has no valid dimensions: $path');
    }
    file.clear();
    return BookAsset(
      id: assetId,
      marker: '\uE000EINKXT_ASSET:$assetId\uE001',
      mediaType: mediaType,
      bytes: Uint8List.fromList(bytes),
      altText: altText,
    );
  }

  String _wordParagraphText(
    XmlNode node, {
    Map<String, BookAsset> imageRelationships = const <String, BookAsset>{},
  }) {
    if (node is! XmlElement) return '';
    final tag = node.name.local;
    if (tag == 'del' || tag == 'instrText' || tag == 'fldChar') return '';
    if (tag == 't' || tag == 'delText') return node.innerText;
    if (tag == 'tab') return '\t';
    if (tag == 'br' || tag == 'cr') return '\n';
    if (tag == 'drawing' || tag == 'pict') {
      String alt = '';
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr' || element.name.local == 'cNvPr') {
          final description = _officeAttribute(element, 'descr');
          final title = _officeAttribute(element, 'title');
          if (description.isNotEmpty) {
            alt = description;
            break;
          }
          if (alt.isEmpty && title.isNotEmpty) alt = title;
        }
      }
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local != 'blip' && element.name.local != 'imagedata') continue;
        final relationshipId = _officeAttribute(element, 'embed').isNotEmpty
            ? _officeAttribute(element, 'embed')
            : _officeAttribute(element, 'id');
        final asset = imageRelationships[relationshipId];
        if (asset != null) return asset.marker;
      }
      return alt.isEmpty ? '' : '[Изображение: $alt]';
    }
    return node.children
        .map((child) => _wordParagraphText(child, imageRelationships: imageRelationships))
        .join();
  }

  BookContent _parseDocx(Uint8List bytes, String fileName) {
    final archive = _decodeOfficeArchive(bytes, 'DOCX');
    final contentTypesDocument = XmlDocument.parse(_officeXml(archive, '[Content_Types].xml'));
    final defaultImageTypes = <String, String>{};
    final overrideImageTypes = <String, String>{};
    for (final entry in contentTypesDocument.descendants.whereType<XmlElement>()) {
      final contentType = _officeAttribute(entry, 'ContentType');
      if (!contentType.startsWith('image/')) continue;
      if (entry.name.local == 'Default') {
        final extension = _officeAttribute(entry, 'Extension').toLowerCase();
        if (extension.isNotEmpty) {
          final previous = defaultImageTypes[extension];
          if (previous != null && previous != contentType) {
            throw FormatException('DOCX declares conflicting content types for .$extension images.');
          }
          defaultImageTypes[extension] = contentType;
        }
      } else if (entry.name.local == 'Override') {
        var partName = _officeAttribute(entry, 'PartName');
        if (partName.startsWith('/')) partName = partName.substring(1);
        try {
          partName = Uri.decodeComponent(partName);
        } on FormatException {
          throw FormatException('DOCX declares an invalid image content-type part name: $partName');
        }
        if (partName.isNotEmpty) {
          final previous = overrideImageTypes[partName];
          if (previous != null && previous != contentType) {
            throw FormatException('DOCX declares conflicting content types for $partName.');
          }
          overrideImageTypes[partName] = contentType;
        }
      }
    }
    final document = XmlDocument.parse(_officeXml(archive, 'word/document.xml'));
    XmlElement? body;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'body') { body = element; break; }
    }
    if (body == null) throw const FormatException('DOCX не содержит w:body.');

    final imageAltByRelationship = <String, String>{};
    for (final drawing in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'drawing' || element.name.local == 'pict')) {
      var alt = '';
      for (final element in drawing.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr' || element.name.local == 'cNvPr') {
          final description = _officeAttribute(element, 'descr');
          final title = _officeAttribute(element, 'title');
          if (description.isNotEmpty) {
            alt = description;
            break;
          }
          if (alt.isEmpty && title.isNotEmpty) alt = title;
        }
      }
      if (alt.isEmpty) continue;
      for (final blip in drawing.descendants.whereType<XmlElement>()) {
        if (blip.name.local != 'blip' && blip.name.local != 'imagedata') continue;
        final relationshipId = _officeAttribute(blip, 'embed').isNotEmpty
            ? _officeAttribute(blip, 'embed')
            : _officeAttribute(blip, 'id');
        if (relationshipId.isNotEmpty) imageAltByRelationship[relationshipId] = alt;
      }
    }

    final assets = <BookAsset>[];
    final imageRelationships = <String, BookAsset>{};
    final imageAssetsByPath = <String, BookAsset>{};
    var totalImageBytes = 0;
    final relationshipXml = _officeXml(
      archive,
      'word/_rels/document.xml.rels',
      required: false,
    );
    if (relationshipXml.isNotEmpty) {
      final relationships = XmlDocument.parse(relationshipXml);
      final seenRelationshipIds = <String>{};
      for (final relationship in relationships.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'Relationship')) {
        final id = _officeAttribute(relationship, 'Id');
        if (id.isNotEmpty && !seenRelationshipIds.add(id)) {
          throw FormatException('DOCX contains duplicate relationship identifier: $id');
        }
        final type = _officeAttribute(relationship, 'Type');
        if (!type.endsWith('/image')) continue;
        final target = _officeAttribute(relationship, 'Target');
        final targetMode = _officeAttribute(relationship, 'TargetMode').toLowerCase();
        if (id.isEmpty || target.isEmpty || targetMode == 'external') continue;
        final uri = Uri.tryParse(target);
        if (uri != null && (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/'))) {
          continue;
        }
        final imagePath = _resolveEpubPath('word/document.xml', target);
        final inferredMediaType = _officeImageMediaType(imagePath);
        if (inferredMediaType == null) continue;
        final extension = imagePath.substring(imagePath.lastIndexOf('.') + 1).toLowerCase();
        final declaredMediaType = overrideImageTypes[imagePath] ?? defaultImageTypes[extension];
        if (declaredMediaType == null || declaredMediaType != inferredMediaType) {
          throw FormatException('DOCX content type does not match its embedded image part: $imagePath');
        }
        final asset = imageAssetsByPath[imagePath] ?? _readOfficeImageAsset(
          archive,
          imagePath,
          assetId: 'docx-image-${(assets.length + 1).toString().padLeft(3, '0')}',
          altText: imageAltByRelationship[id] ?? '',
          alreadyImportedBytes: totalImageBytes,
        );
        if (asset != null) {
          imageAssetsByPath[imagePath] = asset;
          imageRelationships[id] = asset;
          if (!assets.contains(asset)) {
            assets.add(asset);
            totalImageBytes += asset.bytes.length;
          }
        }
      }
    }

    final metadata = _officeMetadataMap(archive, 'docProps/core.xml');
    final customProperties = _officeXml(archive, 'docProps/custom.xml', required: false);
    if (customProperties.isNotEmpty) {
      final customDocument = XmlDocument.parse(customProperties);
      for (final property in customDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'property')) {
        final key = _officeAttribute(property, 'name').toLowerCase();
        final value = property.innerText.trim();
        if (key.isNotEmpty && value.isNotEmpty) metadata[key] = value;
      }
    }
    final title = metadata['title'] ?? '';
    final author = metadata['creator'] ?? '';
    final language = metadata['language']?.isNotEmpty == true
        ? metadata['language']!
        : _officeLanguage(archive, 'word/styles.xml');
    final description = metadata['description'] ?? '';
    final publisher = metadata['publisher'] ?? '';
    final subjects = _splitMetadataSubjects([
      metadata['subject'] ?? '',
      metadata['keywords'] ?? '',
    ]);
    final identifier = metadata['identifier'] ?? '';
    final date = _firstMetadataValue(metadata, ['created', 'date', 'modified']);
    final rights = metadata['rights'] ?? '';
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }
    for (final paragraph in body.descendants.whereType<XmlElement>().where((e) => e.name.local == 'p')) {
      final styleElements = paragraph.descendants.whereType<XmlElement>()
          .where((e) => e.name.local == 'pStyle').toList(growable: false);
      final style = styleElements.isEmpty ? '' : _officeAttribute(styleElements.first, 'val');
      final headingMatch = RegExp(r'^Heading\s*([1-9])$', caseSensitive: false).firstMatch(style);
      final isHeading = style.toLowerCase() == 'title' || headingMatch != null;
      final value = _wordParagraphText(
        paragraph,
        imageRelationships: imageRelationships,
      ).replaceAll('\u00a0', ' ').trim();
      if (isHeading) {
        flushSection();
        sectionTitle = value;
        sectionLevel = headingMatch == null ? 1 : int.parse(headingMatch.group(1)!);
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
    if (paragraphs.isEmpty && sections.isEmpty) {
      throw const FormatException('DOCX не содержит читаемых абзацев или заголовков.');
    }
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  String _odtParagraphText(
    XmlNode node, {
    Map<String, BookAsset> imageAssetsByHref = const <String, BookAsset>{},
  }) {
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
      case 'image':
        final href = _officeAttribute(node, 'href');
        return imageAssetsByHref[href]?.marker ?? '';
      case 'frame':
        for (final image in node.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'image')) {
          final href = _officeAttribute(image, 'href');
          final asset = imageAssetsByHref[href];
          if (asset != null) return asset.marker;
          for (final child in node.descendants.whereType<XmlElement>()) {
            if (child.name.local == 'title' || child.name.local == 'desc') {
              final alt = child.innerText.trim();
              if (alt.isNotEmpty) return '[Изображение: $alt]';
            }
          }
        }
        return '';
      default:
        return node.children
            .map((child) => _odtParagraphText(child, imageAssetsByHref: imageAssetsByHref))
            .join();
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
    final manifestXml = _officeXml(archive, 'META-INF/manifest.xml', required: false);
    final manifestMediaTypes = <String, String>{};
    if (manifestXml.isNotEmpty) {
      final manifestDocument = XmlDocument.parse(manifestXml);
      for (final entry in manifestDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'file-entry')) {
        final fullPath = _officeAttribute(entry, 'full-path');
        final mediaType = _officeAttribute(entry, 'media-type');
        if (fullPath.isNotEmpty && mediaType.isNotEmpty) {
          final previous = manifestMediaTypes[fullPath];
          if (previous != null && previous != mediaType) {
            throw FormatException('ODT manifest assigns conflicting media types to $fullPath.');
          }
          manifestMediaTypes[fullPath] = mediaType;
        }
      }
    }
    final document = XmlDocument.parse(_officeXml(archive, 'content.xml'));
    final imageAltByHref = <String, String>{};
    for (final frame in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'frame')) {
      XmlElement? image;
      for (final descendant in frame.descendants.whereType<XmlElement>()) {
        if (descendant.name.local == 'image') {
          image = descendant;
          break;
        }
      }
      if (image == null) continue;
      final href = _officeAttribute(image, 'href');
      if (href.isEmpty) continue;
      for (final description in frame.descendants.whereType<XmlElement>()) {
        if (description.name.local == 'title' || description.name.local == 'desc') {
          final alt = description.innerText.trim();
          if (alt.isNotEmpty) {
            imageAltByHref[href] = alt;
            break;
          }
        }
      }
    }
    final assets = <BookAsset>[];
    final imageAssetsByHref = <String, BookAsset>{};
    final pathAssets = <String, BookAsset>{};
    var totalImageBytes = 0;
    for (final image in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'image')) {
      final href = _officeAttribute(image, 'href');
      if (href.isEmpty || imageAssetsByHref.containsKey(href)) continue;
      final uri = Uri.tryParse(href);
      if (uri != null && (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/'))) {
        continue;
      }
      final imagePath = _resolveEpubPath('content.xml', href);
      final expectedMediaType = manifestMediaTypes[imagePath];
      final asset = pathAssets[imagePath] ?? _readOfficeImageAsset(
        archive,
        imagePath,
        assetId: 'odt-image-${(assets.length + 1).toString().padLeft(3, '0')}',
        altText: imageAltByHref[href] ?? '',
        alreadyImportedBytes: totalImageBytes,
        expectedMediaType: expectedMediaType,
      );
      if (asset != null) {
        pathAssets[imagePath] = asset;
        imageAssetsByHref[href] = asset;
        if (!assets.contains(asset)) {
          assets.add(asset);
          totalImageBytes += asset.bytes.length;
        }
      }
    }
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local != 'h' && element.name.local != 'p') continue;
      final value = _odtParagraphText(
        element,
        imageAssetsByHref: imageAssetsByHref,
      ).replaceAll('\u00a0', ' ').trim();
      if (value.isEmpty) continue;
      if (element.name.local == 'h') {
        flushSection();
        sectionTitle = value;
        final outlineLevel = int.tryParse(_officeAttribute(element, 'outline-level')) ?? 1;
        sectionLevel = outlineLevel.clamp(1, 9).toInt();
        sectionParagraphs = <String>[];
      } else {
        paragraphs.add(value);
        sectionParagraphs.add(value);
      }
    }
    flushSection();
    if (paragraphs.isEmpty && sections.isEmpty) {
      throw const FormatException('ODT не содержит читаемых абзацев или заголовков.');
    }
    final metadata = _officeMetadataMap(archive, 'meta.xml');
    final title = metadata['title'] ?? '';
    final author = metadata['initial-creator'] ?? '';
    final language = metadata['language'] ?? '';
    final description = metadata['description'] ?? '';
    final publisher = metadata['publisher'] ?? '';
    final subjects = _splitMetadataSubjects([
      metadata['subject'] ?? '',
      metadata['keywords'] ?? '',
    ]);
    final identifier = metadata['identifier'] ?? '';
    final date = _firstMetadataValue(metadata, ['date', 'creation-date', 'created']);
    final rights = metadata['rights'] ?? '';
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  BookContent _parseMarkdown(String text, String fileName) {
    final document = md.Document(extensionSet: md.ExtensionSet.gitHubFlavored);
    final nodes = document.parse(text);
    String plainText(md.Node node, {bool skipNestedLists = false}) {
      if (node is md.Element) {
        if (node.tag == 'img') return node.attributes['alt'] ?? '';
        if (node.tag == 'br') return '\\n';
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
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
      sectionTitle = '';
      sectionLevel = 1;
      sectionParagraphs = <String>[];
    }
    void collect(md.Node node) {
      if (node is! md.Element) return;
      final tag = node.tag;
      final headingMatch = RegExp(r'^h([1-6])$').firstMatch(tag);
      if (headingMatch != null) {
        final headingLevel = int.parse(headingMatch.group(1)!);
        final heading = plainText(node).trim();
        if (tag == 'h1' && !titleFound) {
          if (heading.isNotEmpty) {
            title = heading;
            titleFound = true;
          }
          return;
        }
        flushSection();
        sectionTitle = heading;
        sectionLevel = (headingLevel - 1).clamp(1, 5).toInt();
        return;
      }
      if (tag == 'li') {
        addParagraph(plainText(node, skipNestedLists: true).trim());
        for (final child in node.children ?? const <md.Node>[]) {
          if (child is md.Element && (child.tag == 'ul' || child.tag == 'ol')) {
            collect(child);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'pre') {
        final blockText = plainText(node);
        addParagraph((tag == 'pre' ? _decodeMarkdownEntities(blockText) : blockText).trim());
        return;
      }
      if (tag == 'tr') {
        final cells = (node.children ?? const <md.Node>[])
            .whereType<md.Element>()
            .where((child) => child.tag == 'th' || child.tag == 'td')
            .map((cell) => plainText(cell).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) addParagraph(cells.join(' | '));
        return;
      }
      for (final child in node.children ?? const <md.Node>[]) {
        collect(child);
      }
    }

    for (final node in nodes) {
      collect(node);
    }
    flushSection();
    return BookContent(title: title, author: '', paragraphs: paragraphs, sections: sections);
  }

  BookContent _parseHtml(String text, String fileName) {
    final document = html_parser.parse(text);
    final forbidden = <String>{
      'script', 'style', 'noscript', 'template', 'iframe', 'frame',
      'object', 'embed', 'svg', 'math', 'canvas',
    };
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsByDataUri = <String, BookAsset>{};
    var totalImageAssetBytes = 0;

    BookAsset? inlineDataImage(String source, String altText) {
      final cacheKey = '$source|$altText';
      final existing = assetsByDataUri[cacheKey];
      if (existing != null) return existing;
      final match = RegExp(
        r'^data:(image/(?:png|jpeg|gif|webp));base64,([A-Za-z0-9+/]*={0,2})$',
        caseSensitive: false,
      ).firstMatch(source);
      if (match == null) return null;
      final mediaType = match.group(1)!.toLowerCase();
      final encoded = match.group(2)!;
      if (encoded.isEmpty || encoded.length > ((_maxEpubEntryBytes * 4) ~/ 3) + 8) {
        return null;
      }
      late final Uint8List bytes;
      try {
        bytes = Uint8List.fromList(base64.decode(encoded));
      } on FormatException {
        return null;
      }
      if (bytes.isEmpty ||
          bytes.length > _maxEpubEntryBytes ||
          bytes.length > _maxEpubImageAssetsBytes - totalImageAssetBytes ||
          !_officeImageSignatureMatches(bytes, mediaType)) {
        return null;
      }
      final dimensions = _officeRasterDimensions(bytes, mediaType);
      if (dimensions == null || dimensions[0] * dimensions[1] > _maxImagePixels) {
        return null;
      }
      // A matching signature and plausible header are not sufficient: reject
      // truncated or otherwise undecodable payloads before retaining them.
      try {
        final decoded = img.decodeImage(bytes);
        if (decoded == null ||
            decoded.width != dimensions[0] ||
            decoded.height != dimensions[1]) {
          return null;
        }
      } on Object {
        return null;
      }
      final id = 'html-image-${(assets.length + 1).toString().padLeft(3, '0')}';
      final asset = BookAsset(
        id: id,
        marker: '\uE000EINKXT_ASSET:$id\uE001',
        mediaType: mediaType,
        bytes: bytes,
        altText: altText,
      );
      assets.add(asset);
      assetsByDataUri[cacheKey] = asset;
      totalImageAssetBytes += bytes.length;
      return asset;
    }

    String? safeHtmlHref(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) {
        return null;
      }
      final uri = Uri.tryParse(href);
      if (uri == null) return null;
      if (uri.hasScheme) {
        final scheme = uri.scheme.toLowerCase();
        if (scheme == 'http' || scheme == 'https') {
          if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
          return uri.toString();
        }
        if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
        return null;
      }
      return null;
    }

    String plainText(html_dom.Node node, {bool skipNestedLists = false, int depth = 0}) {
      if (depth > 256) {
        throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      }
      if (node is html_dom.Element) {
        final tag = node.localName?.toLowerCase() ?? '';
        if (forbidden.contains(tag)) return '';
        if (tag == 'img') {
          final altText = node.attributes['alt']?.trim() ?? '';
          final source = node.attributes['src']?.trim() ?? '';
          return inlineDataImage(source, altText)?.marker ?? altText;
        }
        if (tag == 'a') {
          final label = node.nodes
              .map((child) => plainText(child, skipNestedLists: skipNestedLists, depth: depth + 1))
              .join();
          final href = safeHtmlHref(node.attributes['href'] ?? '');
          if (href == null || label.trim().isEmpty) return label;
          final id = 'html-link-${(links.length + 1).toString().padLeft(3, '0')}';
          final link = BookLink(
            id: id,
            marker: '\\uE000EINKXT_LINK:$id\\uE001',
            href: href,
            label: label,
          );
          links.add(link);
          return link.marker;
        }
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
    if (language.isEmpty) language = metaContent('name', 'language');
    final description = [
      metaContent('name', 'description'),
      metaContent('name', 'dc.description'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final publisher = [
      metaContent('name', 'publisher'),
      metaContent('name', 'dc.publisher'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final subjects = _splitMetadataSubjects([
      metaContent('name', 'keywords'),
      metaContent('name', 'subject'),
      metaContent('name', 'dc.subject'),
    ]);
    final identifier = [
      metaContent('name', 'identifier'),
      metaContent('name', 'dc.identifier'),
      metaContent('property', 'dc:identifier'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final date = [
      metaContent('name', 'date'),
      metaContent('name', 'dc.date'),
      metaContent('name', 'dcterms.date'),
      metaContent('property', 'article:published_time'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final rights = [
      metaContent('name', 'rights'),
      metaContent('name', 'dc.rights'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }

    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }

    void collect(
      html_dom.Node node, {
      int depth = 0,
      int listDepth = 0,
      bool orderedList = false,
      String orderedListType = '1',
      int itemIndex = 1,
    }) {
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
        sectionLevel = int.parse(tag.substring(1));
        sectionParagraphs = <String>[];
        return;
      }
      if (tag == 'img') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'ul' || tag == 'ol') {
        final items = node.children
            .where((element) => element.localName == 'li')
            .toList(growable: false);
        final reversed = tag == 'ol' && node.attributes.containsKey('reversed');
        final listType = tag == 'ol' ? node.attributes['type'] ?? '1' : '1';
        var index = int.tryParse(node.attributes['start'] ?? '') ??
            (reversed ? items.length : 1);
        for (final child in items) {
          final explicitValue = tag == 'ol'
              ? int.tryParse(child.attributes['value'] ?? '')
              : null;
          final itemNumber = explicitValue ?? index;
          collect(
            child,
            depth: depth + 1,
            listDepth: listDepth + 1,
            orderedList: tag == 'ol',
            orderedListType: listType,
            itemIndex: itemNumber,
          );
          index = itemNumber + (reversed ? -1 : 1);
        }
        return;
      }
      if (tag == 'li') {
        final value = plainText(node, skipNestedLists: true, depth: depth).trim();
        if (value.isNotEmpty) {
          final indent = List<String>.filled(listDepth - 1, '    ').join();
          final marker = orderedList ? _orderedListMarker(itemIndex, orderedListType) : '- ';
          addParagraph('$indent$marker$value');
        }
        for (final child in node.children.where(
          (element) => element.localName == 'ul' || element.localName == 'ol',
        )) {
          collect(child, depth: depth + 1, listDepth: listDepth);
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
        collect(child, depth: depth + 1, listDepth: listDepth);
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
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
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
    XmlElement? publishInfo;
    XmlElement? documentInfo;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'publish-info') publishInfo ??= element;
      if (element.name.local == 'document-info') documentInfo ??= element;
    }
    final description = childText(titleInfo, 'annotation');
    final keywordText = childText(titleInfo, 'keywords');
    final subjects = keywordText
        .split(RegExp(r'[,;]'))
        .map((value) => value.trim())
        .where((value) => value.isNotEmpty)
        .toSet()
        .toList(growable: false);
    final publisher = childText(publishInfo, 'publisher');
    final identifier = childText(documentInfo, 'id').isNotEmpty
        ? childText(documentInfo, 'id')
        : childText(publishInfo, 'isbn');
    final date = childText(titleInfo, 'date');
    var rights = childText(titleInfo, 'copyright');
    if (rights.isEmpty) {
      for (final customInfo in titleInfo?.childElements ?? const <XmlElement>[]) {
        if (customInfo.name.local == 'custom-info' &&
            customInfo.getAttribute('info-type') == 'rights') {
          rights = customInfo.innerText.trim();
          break;
        }
      }
    }
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsById = <String, BookAsset>{};
    var totalImageAssetBytes = 0;
    for (final binary in document.descendants.whereType<XmlElement>()) {
      if (binary.name.local != 'binary') continue;
      final id = binary.getAttribute('id') ?? '';
      final mediaType = (binary.getAttribute('content-type') ?? '').toLowerCase();
      if (id.length > 80 ||
          !RegExp(r'^[A-Za-z_][A-Za-z0-9._-]*$').hasMatch(id) ||
          assetsById.containsKey(id) ||
          !_supportedRasterImageMediaTypes.contains(mediaType)) {
        continue;
      }
      final encoded = binary.innerText.replaceAll(RegExp(r'\s+'), '');
      if (encoded.isEmpty || encoded.length > ((_maxEpubEntryBytes * 4) ~/ 3) + 8) {
        throw const FormatException('FB2 image binary exceeds the supported size limit.');
      }
      try {
        final bytes = base64.decode(encoded);
        if (bytes.isEmpty || bytes.length > _maxEpubEntryBytes ||
            bytes.length > _maxEpubImageAssetsBytes - totalImageAssetBytes) {
          continue;
        }
        final assetId = 'fb2-image-${(assets.length + 1).toString().padLeft(3, '0')}';
        final asset = BookAsset(
          id: assetId,
          marker: '\uE000EINKXT_ASSET:$assetId\uE001',
          mediaType: mediaType,
          bytes: Uint8List.fromList(bytes),
          altText: '',
        );
        assets.add(asset);
        assetsById[id] = asset;
        totalImageAssetBytes += bytes.length;
      } on FormatException {
        throw const FormatException('FB2 contains an invalid image binary.');
      }
    }
    String? safeFb2Href(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) return null;
      final uri = Uri.tryParse(href);
      if (uri == null || !uri.hasScheme) return null;
      final scheme = uri.scheme.toLowerCase();
      if (scheme == 'http' || scheme == 'https') {
        if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
        return uri.toString();
      }
      if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
      return null;
    }

    String fb2Inline(XmlNode node) {
      if (node is XmlText) return node.value;
      if (node is! XmlElement) return '';
      if (node.name.local == 'image') {
        String href = '';
        for (final attribute in node.attributes) {
          if (attribute.name.local == 'href') {
            href = attribute.value;
            break;
          }
        }
        final id = href.startsWith('#') ? href.substring(1) : '';
        return assetsById[id]?.marker ?? '';
      }
      if (node.name.local == 'a') {
        final label = node.children.map(fb2Inline).join();
        var href = '';
        for (final attribute in node.attributes) {
          if (attribute.name.local == 'href') {
            href = attribute.value;
            break;
          }
        }
        final safeHref = safeFb2Href(href);
        if (safeHref == null || label.trim().isEmpty) return label;
        final id = 'fb2-link-${(links.length + 1).toString().padLeft(3, '0')}';
        final link = BookLink(
          id: id,
          marker: '\\uE000EINKXT_LINK:$id\\uE001',
          href: safeHref,
          label: label,
        );
        links.add(link);
        return link.marker;
      }
      return node.children.map(fb2Inline).join();
    }
    final body = mainBody ?? fallbackBody;
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    if (body != null) {
      void collectFb2Block(XmlElement element, List<String> destination) {
        if (element.name.local == 'section') return;
        if (element.name.local == 'image') {
          final image = fb2Inline(element);
          if (image.isNotEmpty) {
            destination.add(image);
            if (!identical(destination, paragraphs)) paragraphs.add(image);
          }
          return;
        }
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = fb2Inline(element).trim();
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

      void collectFb2Section(XmlElement section, {int level = 1}) {
        var sectionTitle = '';
        for (final child in section.childElements) {
          if (child.name.local == 'title' && sectionTitle.isEmpty) {
            sectionTitle = fb2Inline(child).trim();
            break;
          }
        }
        var sectionParagraphs = <String>[];
        var firstSegment = true;
        void flushSectionSegment() {
          if ((firstSegment && sectionTitle.isNotEmpty) || sectionParagraphs.isNotEmpty) {
            sections.add(BookSection(
              title: firstSegment ? sectionTitle : '',
              paragraphs: List<String>.unmodifiable(sectionParagraphs),
              level: level.clamp(1, 9).toInt(),
            ));
            firstSegment = false;
            sectionParagraphs = <String>[];
          }
        }

        for (final child in section.childElements) {
          if (child.name.local == 'title') continue;
          if (child.name.local == 'section') {
            // Preserve source reading order while retaining nesting depth.
            flushSectionSegment();
            collectFb2Section(child, level: level + 1);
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
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  String _replaceAssetMarkersWithAlt(String value, List<BookAsset> assets) {
    var result = value;
    for (final asset in assets) {
      result = result.replaceAll(asset.marker, asset.altText);
    }
    return result;
  }

  String _replaceLinkMarkersWithText(
    String value,
    List<BookLink> links,
    List<BookAsset> assets, {
    required bool markdown,
  }) {
    var result = value;
    for (final link in links) {
      final label = _replaceAssetMarkersWithAlt(link.label, assets);
      final replacement = markdown
          ? '[$label](<${link.href}>)'
          : '$label (${link.href})';
      result = result.replaceAll(link.marker, replacement);
    }
    return result;
  }

  BookContent _flattenLinksForOffice(BookContent book) {
    if (book.links.isEmpty) return book;
    String flatten(String value) => _replaceLinkMarkersWithText(
      value, book.links, book.assets, markdown: false,
    );
    return BookContent(
      title: book.title,
      author: book.author,
      paragraphs: book.paragraphs.map(flatten).toList(growable: false),
      language: book.language,
      sections: book.sections.map((section) => BookSection(
        title: flatten(section.title),
        paragraphs: section.paragraphs.map(flatten).toList(growable: false),
        level: section.level,
      )).toList(growable: false),
      assets: book.assets,
      description: book.description,
      publisher: book.publisher,
      subjects: book.subjects,
      identifier: book.identifier,
      date: book.date,
      rights: book.rights,
    );
  }

  String _renderFb2Inline(
    String value,
    List<BookAsset> assets, [
    List<BookLink> links = const <BookLink>[],
  ]) {
    final output = StringBuffer();
    var cursor = 0;
    while (cursor < value.length) {
      BookAsset? nextAsset;
      BookLink? nextLink;
      var nextIndex = -1;
      for (final asset in assets) {
        final index = value.indexOf(asset.marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextAsset = asset;
          nextLink = null;
        }
      }
      for (final link in links) {
        final index = value.indexOf(link.marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextAsset = null;
          nextLink = link;
        }
      }
      if (nextIndex < 0) {
        output.write(_escapeXml(value.substring(cursor)));
        break;
      }
      output.write(_escapeXml(value.substring(cursor, nextIndex)));
      if (nextAsset != null) {
        output.write('<image l:href="#${_escapeXml(nextAsset.id)}"/>');
        cursor = nextIndex + nextAsset.marker.length;
      } else if (nextLink != null) {
        output.write('<a l:href="${_escapeXml(nextLink.href)}">${_renderFb2Inline(nextLink.label, assets)}</a>');
        cursor = nextIndex + nextLink.marker.length;
      }
    }
    return output.toString();
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    String render(String value) => _replaceLinkMarkersWithText(
      _replaceAssetMarkersWithAlt(value, book.assets),
      book.links,
      book.assets,
      markdown: markdown,
    );
    if (book.sections.isEmpty) {
      final paragraphs = book.paragraphs.map(render).join('\n\n');
      return '$title$author$paragraphs\n';
    }
    final content = book.sections.map((section) {
      final heading = section.title.isEmpty
          ? ''
          : '${markdown ? '${List<String>.filled(section.level.clamp(1, 5).toInt() + 1, '#').join()} ' : ''}${render(section.title)}\n\n';
      final paragraphs = section.paragraphs.map(render).join('\n\n');
      return '$heading$paragraphs';
    }).where((value) => value.isNotEmpty).join('\n\n');
    return '$title$author$content\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    String renderHierarchy(List<BookSection> source) {
      final roots = <Map<String, dynamic>>[];
      final stack = <Map<String, dynamic>>[];

      for (final section in source) {
        final level = section.level.clamp(1, 9).toInt();

        // A titleless segment at an existing level is the continuation of
        // that section after one or more nested sections, not a new section.
        Map<String, dynamic>? continuation;
        if (section.title.isEmpty) {
          for (final candidate in stack.reversed) {
            if (candidate['level'] == level) {
              continuation = candidate;
              break;
            }
          }
        }
        if (continuation != null) {
          (continuation['items'] as List<dynamic>).addAll(
            section.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>'),
          );
          continue;
        }

        final heading = section.title.isEmpty
            ? ''
            : '<title><p>${_renderFb2Inline(section.title, book.assets, book.links)}</p></title>';
        final node = <String, dynamic>{
          'level': level,
          'items': <dynamic>[
            if (heading.isNotEmpty) heading,
            ...section.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>'),
          ],
        };
        while (stack.isNotEmpty && (stack.last['level'] as int) >= level) {
          stack.removeLast();
        }
        if (stack.isEmpty) {
          roots.add(node);
        } else {
          (stack.last['items'] as List<dynamic>).add(node);
        }
        stack.add(node);
      }

      String renderNode(Map<String, dynamic> node) {
        final content = (node['items'] as List<dynamic>).map((item) {
          return item is Map<String, dynamic> ? renderNode(item) : item as String;
        }).join();
        return '<section>$content</section>';
      }

      return roots.map(renderNode).join();
    }

    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>').join()}</section>'
        : renderHierarchy(book.sections);
    final binaries = book.assets.map((asset) =>
        '<binary id="${_escapeXml(asset.id)}" content-type="${_escapeXml(asset.mediaType)}">'
        '${base64.encode(asset.bytes)}</binary>').join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    final annotation = book.description.isEmpty
        ? ''
        : '<annotation><p>${_escapeXml(book.description)}</p></annotation>';
    final keywords = book.subjects.isEmpty
        ? ''
        : '<keywords>${_escapeXml(book.subjects.join(', '))}</keywords>';
    final date = book.date.isEmpty ? '' : '<date>${_escapeXml(book.date)}</date>';
    final copyright = book.rights.isEmpty
        ? ''
        : '<custom-info info-type="rights">${_escapeXml(book.rights)}</custom-info>';
    final publishInfo = book.publisher.isEmpty
        ? ''
        : '<publish-info><publisher>${_escapeXml(book.publisher)}</publisher></publish-info>';
    final documentIdentifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title>$annotation$keywords$date$copyright'
        '<lang>${_escapeXml(book.language)}</lang></title-info>$publishInfo'
        '<document-info><id>${_escapeXml(documentIdentifier)}</id><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body>$sections</body>$binaries</FictionBook>';
  }

  String _docxTextRuns(
    String value,
    Map<String, String> imageRelationshipIds,
    Map<String, BookAsset> imagesByMarker,
  ) {
    String renderPlainText(String text) {
      final lines = text.split('\n');
      return lines.asMap().entries.map((line) {
        final parts = line.value.split('\t');
        final content = parts.map((part) =>
            '<w:r><w:t xml:space="preserve">${_escapeXml(part)}</w:t></w:r>'
        ).join('<w:r><w:tab/></w:r>');
        return line.key == 0 ? content : '<w:r><w:br/></w:r>$content';
      }).join();
    }

    String renderImage(String marker, String relationshipId) {
      final asset = imagesByMarker[marker]!;
      final imageIndex = int.tryParse(relationshipId.replaceFirst('rIdImage', '')) ?? 1;
      final fileName = 'image-${imageIndex.toString().padLeft(3, '0')}';
      final extent = _officeImageExtent(asset);
      final width = extent[0];
      final height = extent[1];
      return '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
          '<wp:extent cx="$width" cy="$height"/>'
          '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
          '<wp:docPr id="$imageIndex" name="$fileName" descr="${_escapeXml(asset.altText)}"/>'
          '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
          '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
          '<pic:pic><pic:nvPicPr><pic:cNvPr id="$imageIndex" name="$fileName" descr="${_escapeXml(asset.altText)}"/>'
          '<pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="$relationshipId"/>'
          '<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
          '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="$width" cy="$height"/></a:xfrm>'
          '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
          '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>';
    }

    final output = StringBuffer();
    var cursor = 0;
    while (cursor < value.length) {
      String? nextMarker;
      var nextIndex = -1;
      for (final marker in imageRelationshipIds.keys) {
        final index = value.indexOf(marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextMarker = marker;
        }
      }
      if (nextMarker == null || nextIndex < 0) {
        output.write(renderPlainText(value.substring(cursor)));
        break;
      }
      output.write(renderPlainText(value.substring(cursor, nextIndex)));
      output.write(renderImage(nextMarker, imageRelationshipIds[nextMarker]!));
      cursor = nextIndex + nextMarker.length;
    }
    return output.toString();
  }

  Uint8List _writeDocx(BookContent book) {
    final imageRelationshipIds = <String, String>{};
    final imagesByMarker = <String, BookAsset>{};
    final imageParts = <String, BookAsset>{};
    final imageContentTypes = <String, String>{};
    for (final asset in book.assets) {
      final extension = _officeImageExtension(asset.mediaType);
      if (extension == null || asset.bytes.isEmpty) continue;
      final index = imageParts.length + 1;
      final fileName = 'image-${index.toString().padLeft(3, '0')}.$extension';
      final relationshipId = 'rIdImage$index';
      imageRelationshipIds[asset.marker] = relationshipId;
      imagesByMarker[asset.marker] = asset;
      imageParts[fileName] = asset;
      imageContentTypes[extension] = asset.mediaType;
    }
    String normalizeImageMarkers(String value) {
      var result = value;
      for (final asset in book.assets) {
        if (!imageRelationshipIds.containsKey(asset.marker)) {
          result = result.replaceAll(asset.marker, asset.altText);
        }
      }
      return result;
    }

    final body = StringBuffer();
    void addParagraph(String value, {String style = ''}) {
      final properties = style.isEmpty
          ? ''
          : '<w:pPr><w:pStyle w:val="${_escapeXml(style)}"/></w:pPr>';
      body.write('<w:p>$properties${_docxTextRuns(normalizeImageMarkers(value), imageRelationshipIds, imagesByMarker)}</w:p>');
    }

    if (book.sections.isEmpty) {
      for (final paragraph in book.paragraphs) {
        addParagraph(paragraph);
      }
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          addParagraph(section.title, style: 'Heading${section.level.clamp(1, 9)}');
        }
        for (final paragraph in section.paragraphs) {
          addParagraph(paragraph);
        }
      }
    }
    body.write('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>');

    final subjects = book.subjects.join(', ');
    final document = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<w:body>${body.toString()}</w:body></w:document>';
    final styles = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
      '<w:docDefaults><w:rPrDefault><w:rPr><w:lang w:val="${_escapeXml(book.language)}"/>'
      '</w:rPr></w:rPrDefault></w:docDefaults>'
      '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>',
    );
    for (var level = 1; level <= 9; level++) {
      styles.write('<w:style w:type="paragraph" w:styleId="Heading$level">'
          '<w:name w:val="heading $level"/><w:basedOn w:val="Normal"/>'
          '<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:outlineLvl w:val="${level - 1}"/></w:pPr>'
          '</w:style>');
    }
    styles.write('</w:styles>');
    final core = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<dc:title>${_escapeXml(book.title)}</dc:title>'
        '<dc:creator>${_escapeXml(book.author)}</dc:creator>'
        '<dc:subject>${_escapeXml(subjects)}</dc:subject>'
        '<cp:keywords>${_escapeXml(subjects)}</cp:keywords>'
        '<dc:description>${_escapeXml(book.description)}</dc:description>'
        '<dc:identifier>${_escapeXml(book.identifier)}</dc:identifier>'
        '<dc:language>${_escapeXml(book.language)}</dc:language>'
        '<dcterms:created xsi:type="dcterms:W3CDTF">${_escapeXml(book.date)}</dcterms:created>'
        '<dc:rights>${_escapeXml(book.rights)}</dc:rights>'
        '</cp:coreProperties>';
    final contentTypeDefaults = imageContentTypes.entries.map((entry) =>
        '<Default Extension="${entry.key}" ContentType="${entry.value}"/>').join();
    final archive = Archive();
    archive.add(ArchiveFile.string(
      '[Content_Types].xml',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '$contentTypeDefaults'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
      '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
      '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
      '</Types>',
    ));
    archive.add(ArchiveFile.string(
      '_rels/.rels',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
      '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
      '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/document.xml', document));
    final imageRelationships = imageParts.keys.toList(growable: false).asMap().entries.map((entry) {
      final relationshipId = 'rIdImage${entry.key + 1}';
      return '<Relationship Id="$relationshipId" '
          'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
          'Target="media/${entry.value}"/>';
    }).join();
    archive.add(ArchiveFile.string(
      'word/_rels/document.xml.rels',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
      '$imageRelationships'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/styles.xml', styles.toString()));
    archive.add(ArchiveFile.string('docProps/core.xml', core));
    archive.add(ArchiveFile.string(
      'docProps/custom.xml',
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
      'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
      '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="Publisher">'
      '<vt:lpwstr>${_escapeXml(book.publisher)}</vt:lpwstr></property>'
      '</Properties>',
    ));
    for (final entry in imageParts.entries) {
      archive.add(ArchiveFile('word/media/${entry.key}', entry.value.bytes.length, entry.value.bytes));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  String _odtTextContent(String value) {
    final runes = value.runes.toList(growable: false);
    final output = StringBuffer();
    for (var index = 0; index < runes.length;) {
      final rune = runes[index];
      if (rune == 10) {
        output.write('<text:line-break/>');
        index++;
      } else if (rune == 9) {
        output.write('<text:tab/>');
        index++;
      } else if (rune == 32) {
        var end = index + 1;
        while (end < runes.length && runes[end] == 32) {
          end++;
        }
        final count = end - index;
        output.write(count == 1 ? ' ' : '<text:s text:c="$count"/>');
        index = end;
      } else {
        output.write(_escapeXml(String.fromCharCode(rune)));
        index++;
      }
    }
    return output.toString();
  }

  Uint8List _writeOdt(BookContent book) {
    final imagePaths = <String, String>{};
    final imageParts = <String, BookAsset>{};
    final imageContentTypes = <String, String>{};
    for (final asset in book.assets) {
      final extension = _officeImageExtension(asset.mediaType);
      if (extension == null || asset.bytes.isEmpty) continue;
      final fileName = 'image-${(imageParts.length + 1).toString().padLeft(3, '0')}.$extension';
      final path = 'Pictures/$fileName';
      imagePaths[asset.marker] = path;
      imageParts[path] = asset;
      imageContentTypes[path] = asset.mediaType;
    }

    String renderInline(String value) {
      final output = StringBuffer();
      var cursor = 0;
      while (cursor < value.length) {
        String? nextMarker;
        var nextIndex = -1;
        for (final marker in imagePaths.keys) {
          final index = value.indexOf(marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextMarker = marker;
          }
        }
        if (nextMarker == null || nextIndex < 0) {
          output.write(_odtTextContent(_replaceAssetMarkersWithAlt(
            value.substring(cursor),
            book.assets.where((asset) => !imagePaths.containsKey(asset.marker)).toList(growable: false),
          )));
          break;
        }
        output.write(_odtTextContent(value.substring(cursor, nextIndex)));
        final asset = book.assets.firstWhere((candidate) => candidate.marker == nextMarker);
        final href = imagePaths[nextMarker]!;
        final extent = _officeImageExtent(asset);
        final widthCm = (extent[0] / 360000).toStringAsFixed(2);
        final heightCm = (extent[1] / 360000).toStringAsFixed(2);
        output.write('<draw:frame text:anchor-type="as-char" '
            'svg:width="${widthCm}cm" svg:height="${heightCm}cm">'
            '<svg:title>${_escapeXml(asset.altText)}</svg:title>'
            '<draw:image xlink:href="$href" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/>'
            '</draw:frame>');
        cursor = nextIndex + nextMarker.length;
      }
      return output.toString();
    }

    final content = StringBuffer();
    void addParagraph(String value, {int? headingLevel}) {
      final text = renderInline(value);
      if (headingLevel != null) {
        content.write('<text:h text:outline-level="${headingLevel.clamp(1, 10)}">$text</text:h>');
      } else {
        content.write('<text:p>$text</text:p>');
      }
    }

    if (book.sections.isEmpty) {
      for (final paragraph in book.paragraphs) {
        addParagraph(paragraph);
      }
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          addParagraph(section.title, headingLevel: section.level);
        }
        for (final paragraph in section.paragraphs) {
          addParagraph(paragraph);
        }
      }
    }
    final contentXml = '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'office:version="1.3">'
        '<office:automatic-styles/>'
        '<office:body><office:text>${content.toString()}</office:text></office:body>'
        '</office:document-content>';
    final meta = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<office:document-meta '
      'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
      'xmlns:dc="http://purl.org/dc/elements/1.1/" '
      'xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0" '
      'office:version="1.3"><office:meta>'
      '<dc:title>${_escapeXml(book.title)}</dc:title>'
      '<meta:initial-creator>${_escapeXml(book.author)}</meta:initial-creator>'
      '<dc:language>${_escapeXml(book.language)}</dc:language>'
      '<dc:description>${_escapeXml(book.description)}</dc:description>'
      '<dc:publisher>${_escapeXml(book.publisher)}</dc:publisher>'
      '<dc:subject>${_escapeXml(book.subjects.join(', '))}</dc:subject>',
    );
    for (final subject in book.subjects) {
      meta.write('<meta:keyword>${_escapeXml(subject)}</meta:keyword>');
    }
    meta.write('<dc:identifier>${_escapeXml(book.identifier)}</dc:identifier>'
        '<dc:date>${_escapeXml(book.date)}</dc:date>'
        '<dc:rights>${_escapeXml(book.rights)}</dc:rights>'
        '</office:meta></office:document-meta>');
    final manifestEntries = StringBuffer(
      '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
      '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
      '<manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/>',
    );
    for (final entry in imageContentTypes.entries) {
      manifestEntries.write(
        '<manifest:file-entry manifest:full-path="${entry.key}" manifest:media-type="${entry.value}"/>',
      );
    }
    final manifest = '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest '
        'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" '
        'manifest:version="1.3">${manifestEntries.toString()}</manifest:manifest>';
    final archive = Archive();
    final mime = utf8.encode('application/vnd.oasis.opendocument.text');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/manifest.xml', manifest));
    archive.add(ArchiveFile.string('content.xml', contentXml));
    archive.add(ArchiveFile.string('meta.xml', meta.toString()));
    for (final entry in imageParts.entries) {
      archive.add(ArchiveFile(entry.key, entry.value.bytes.length, entry.value.bytes));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

}
).hasMatch(marker)) return 'i';
      if (RegExp(r'^[IVXLCDM]+
    final archive = Archive();
    final mime = utf8.encode('application/epub+zip');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/container.xml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/>'
        '</rootfiles></container>'));
    final identifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    final modified = DateTime.now().toUtc().toIso8601String();
    final creator = book.author.isEmpty ? '' : '<dc:creator>${_escapeXml(book.author)}</dc:creator>';
    final description = book.description.isEmpty
        ? ''
        : '<dc:description>${_escapeXml(book.description)}</dc:description>';
    final publisher = book.publisher.isEmpty
        ? ''
        : '<dc:publisher>${_escapeXml(book.publisher)}</dc:publisher>';
    final subjects = book.subjects.map((subject) =>
        '<dc:subject>${_escapeXml(subject)}</dc:subject>').join();
    final date = book.date.isEmpty ? '' : '<dc:date>${_escapeXml(book.date)}</dc:date>';
    final rights = book.rights.isEmpty ? '' : '<dc:rights>${_escapeXml(book.rights)}</dc:rights>';
    final sections = book.sections.isEmpty
        ? <BookSection>[BookSection(title: '', paragraphs: book.paragraphs)]
        : book.sections;
    const imageExtensions = <String, String>{
      'image/png': 'png',
      'image/jpeg': 'jpg',
      'image/gif': 'gif',
      'image/webp': 'webp',
    };
    final epubAssets = <BookAsset, String>{};
    final assetManifestItems = <String>[];
    for (final asset in book.assets) {
      final extension = imageExtensions[asset.mediaType];
      if (extension == null || asset.bytes.isEmpty) continue;
      final href = 'images/${asset.id}.$extension';
      epubAssets[asset] = href;
      assetManifestItems.add(
        '<item id="${_escapeXml(asset.id)}" href="$href" media-type="${_escapeXml(asset.mediaType)}"/>',
      );
      archive.add(ArchiveFile('EPUB/$href', asset.bytes.length, asset.bytes));
    }
    String renderEpubInline(String value) {
      final output = StringBuffer();
      var cursor = 0;
      while (cursor < value.length) {
        BookAsset? nextAsset;
        BookLink? nextLink;
        var nextIndex = -1;
        for (final asset in epubAssets.keys) {
          final index = value.indexOf(asset.marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextAsset = asset;
            nextLink = null;
          }
        }
        for (final link in book.links) {
          final index = value.indexOf(link.marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextAsset = null;
            nextLink = link;
          }
        }
        if (nextIndex < 0) {
          output.write(_escapeXml(value.substring(cursor)));
          break;
        }
        output.write(_escapeXml(value.substring(cursor, nextIndex)));
        if (nextAsset != null) {
          final href = epubAssets[nextAsset]!;
          output.write('<img src="../$href" alt="${_escapeXml(nextAsset.altText)}" />');
          cursor = nextIndex + nextAsset.marker.length;
        } else if (nextLink != null) {
          output.write('<a href="${_escapeXml(nextLink.href)}">${renderEpubInline(nextLink.label)}</a>');
          cursor = nextIndex + nextLink.marker.length;
        }
      }
      return output.toString();
    }

    final chapterItems = <String>[];
    final spineItems = <String>[];
    final navigationRoots = <Map<String, dynamic>>[];
    final navigationStack = <Map<String, dynamic>>[];
    for (var index = 0; index < sections.length; index++) {
      final section = sections[index];
      final number = (index + 1).toString().padLeft(3, '0');
      final id = 'chapter-$number';
      final href = 'text/$id.xhtml';
      final heading = section.title.isEmpty ? 'Chapter ${index + 1}' : section.title;
      chapterItems.add('<item id="$id" href="$href" media-type="application/xhtml+xml"/>');
      spineItems.add('<itemref idref="$id"/>');
      if (section.title.isNotEmpty) {
        final node = <String, dynamic>{
          'level': section.level.clamp(1, 9).toInt(),
          'href': href,
          'title': heading,
          'children': <Map<String, dynamic>>[],
        };
        while (navigationStack.isNotEmpty &&
            (navigationStack.last['level'] as int) >= (node['level'] as int)) {
          navigationStack.removeLast();
        }
        if (navigationStack.isEmpty) {
          navigationRoots.add(node);
        } else {
          (navigationStack.last['children'] as List<Map<String, dynamic>>).add(node);
        }
        navigationStack.add(node);
      }
      final blocks = section.paragraphs.map((value) =>
          '<p>${renderEpubInline(value).replaceAll('\n', '<br />')}</p>').join();
      final headingLevel = section.level.clamp(1, 6);
      final chapterHeading = section.title.isEmpty ? '' : '<h$headingLevel>${renderEpubInline(section.title)}</h$headingLevel>';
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
        '<dc:title>${_escapeXml(book.title)}</dc:title>$creator$description$publisher$subjects$date$rights'
        '<dc:language>${_escapeXml(book.language.isEmpty ? 'und' : book.language)}</dc:language>'
        '<meta property="dcterms:modified">$modified</meta></metadata>'
        '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '${chapterItems.join()}${assetManifestItems.join()}<item id="style" href="style.css" media-type="text/css"/></manifest>'
        '<spine>${spineItems.join()}</spine></package>'));
    String renderNavigationNode(Map<String, dynamic> node) {
      final children = (node['children'] as List<Map<String, dynamic>>)
          .map(renderNavigationNode)
          .join();
      final nested = children.isEmpty ? '' : '<ol>$children</ol>';
      return '<li><a href="${node['href']}">${_escapeXml(node['title'] as String)}</a>$nested</li>';
    }
    final navigationItems = navigationRoots.map(renderNavigationNode).join();
    archive.add(ArchiveFile.string('EPUB/nav.xhtml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<head><title>Contents</title></head><body><nav epub:type="toc" id="toc">'
        '<h1>Contents</h1><ol>$navigationItems'
        '</ol></nav></body></html>'));
    archive.add(ArchiveFile.string('EPUB/style.css',
        'body { line-height: 1.5; margin: 5%; } p { text-indent: 1.2em; } h1 { text-align: center; } img { max-width: 100%; height: auto; }'));
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  Archive _decodeOfficeArchive(Uint8List bytes, String format) {
    if (bytes.isEmpty || bytes.length > _maxEpubInputBytes) {
      throw FormatException('$format: размер файла пуст или превышает лимит 128 МиБ.');
    }
    _preflightZipArchive(bytes, format);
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

  List<String> _splitMetadataSubjects(Iterable<String> values) => values
      .expand((value) => value.split(RegExp(r'[,;]')))
      .map((value) => value.trim())
      .where((value) => value.isNotEmpty)
      .toSet()
      .toList(growable: false);

  String _firstMetadataValue(Map<String, String> values, List<String> keys) {
    for (final key in keys) {
      final value = values[key]?.trim() ?? '';
      if (value.isNotEmpty) return value;
    }
    return '';
  }

  Map<String, String> _officeMetadataMap(Archive archive, String path) {
    final xml = _officeXml(archive, path, required: false);
    if (xml.isEmpty) return const <String, String>{};
    final document = XmlDocument.parse(xml);
    final values = <String, String>{};
    for (final element in document.descendants.whereType<XmlElement>()) {
      final value = element.innerText.trim();
      if (value.isEmpty) continue;
      final key = element.name.local;
      if (key == 'subject' || key == 'keyword') {
        final normalizedKey = key == 'keyword' ? 'keywords' : key;
        values.update(
          normalizedKey,
          (existing) => '$existing, $value',
          ifAbsent: () => value,
        );
      } else {
        values.putIfAbsent(key, () => value);
      }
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

  static const _officeImageTypes = <String, String>{
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'gif': 'image/gif',
    'webp': 'image/webp',
  };

  String? _officeImageMediaType(String path) {
    final dot = path.lastIndexOf('.');
    if (dot < 0 || dot == path.length - 1) return null;
    return _officeImageTypes[path.substring(dot + 1).toLowerCase()];
  }

  String? _officeImageExtension(String mediaType) => switch (mediaType) {
    'image/png' => 'png',
    'image/jpeg' => 'jpg',
    'image/gif' => 'gif',
    'image/webp' => 'webp',
    _ => null,
  };

  bool _officeImageSignatureMatches(Uint8List bytes, String mediaType) {
    switch (mediaType) {
      case 'image/png':
        const signature = <int>[0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A];
        if (bytes.length < signature.length) return false;
        for (var index = 0; index < signature.length; index++) {
          if (bytes[index] != signature[index]) return false;
        }
        return true;
      case 'image/jpeg':
        return bytes.length >= 3 &&
            bytes[0] == 0xFF && bytes[1] == 0xD8 && bytes[2] == 0xFF;
      case 'image/gif':
        if (bytes.length < 6) return false;
        final header = String.fromCharCodes(bytes.sublist(0, 6));
        return header == 'GIF87a' || header == 'GIF89a';
      case 'image/webp':
        if (bytes.length < 12) return false;
        return String.fromCharCodes(bytes.sublist(0, 4)) == 'RIFF' &&
            String.fromCharCodes(bytes.sublist(8, 12)) == 'WEBP';
      default:
        return false;
    }
  }

  List<int>? _officeRasterDimensions(Uint8List bytes, String mediaType) {
    int u16be(int offset) => (bytes[offset] << 8) | bytes[offset + 1];
    int u24le(int offset) =>
        bytes[offset] | (bytes[offset + 1] << 8) | (bytes[offset + 2] << 16);
    int u32be(int offset) =>
        (bytes[offset] << 24) | (bytes[offset + 1] << 16) |
        (bytes[offset + 2] << 8) | bytes[offset + 3];

    var width = 0;
    var height = 0;
    switch (mediaType) {
      case 'image/png':
        if (bytes.length >= 24 &&
            String.fromCharCodes(bytes.sublist(12, 16)) == 'IHDR') {
          width = u32be(16);
          height = u32be(20);
        }
      case 'image/jpeg':
        var offset = 2;
        const frameMarkers = <int>{
          0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
        };
        while (offset + 3 < bytes.length) {
          if (bytes[offset] != 0xFF) {
            offset++;
            continue;
          }
          while (offset < bytes.length && bytes[offset] == 0xFF) {
            offset++;
          }
          if (offset >= bytes.length) break;
          final marker = bytes[offset++];
          if (marker == 0xD8 || marker == 0xD9 || marker == 0x01 ||
              (marker >= 0xD0 && marker <= 0xD7)) {
            continue;
          }
          if (offset + 2 > bytes.length) break;
          final segmentLength = u16be(offset);
          if (segmentLength < 2 || offset + segmentLength > bytes.length) break;
          if (frameMarkers.contains(marker) && segmentLength >= 7) {
            height = u16be(offset + 3);
            width = u16be(offset + 5);
            break;
          }
          offset += segmentLength;
        }
      case 'image/gif':
        if (bytes.length >= 10) {
          width = bytes[6] | (bytes[7] << 8);
          height = bytes[8] | (bytes[9] << 8);
        }
      case 'image/webp':
        if (bytes.length >= 30) {
          final chunkType = String.fromCharCodes(bytes.sublist(12, 16));
          if (chunkType == 'VP8X') {
            width = u24le(24) + 1;
            height = u24le(27) + 1;
          } else if (chunkType == 'VP8L' && bytes[20] == 0x2F) {
            final packed = bytes[21] |
                (bytes[22] << 8) |
                (bytes[23] << 16) |
                (bytes[24] << 24);
            width = (packed & 0x3FFF) + 1;
            height = ((packed >> 14) & 0x3FFF) + 1;
          } else if (chunkType == 'VP8 ' &&
              bytes[23] == 0x9D && bytes[24] == 0x01 && bytes[25] == 0x2A) {
            width = (bytes[26] | (bytes[27] << 8)) & 0x3FFF;
            height = (bytes[28] | (bytes[29] << 8)) & 0x3FFF;
          }
        }
    }
    if (width <= 0 || height <= 0) return null;
    return <int>[width, height];
  }

  List<int> _officeImageExtent(BookAsset asset) {
    const maxWidth = 1440000; // 4 cm in EMUs.
    const maxHeight = 1080000; // 3 cm in EMUs.
    final dimensions = _officeRasterDimensions(asset.bytes, asset.mediaType);
    if (dimensions == null) return <int>[maxWidth, maxHeight];
    final width = dimensions[0];
    final height = dimensions[1];
    final scaleByWidth = maxWidth / width;
    final scaleByHeight = maxHeight / height;
    final scale = scaleByWidth < scaleByHeight ? scaleByWidth : scaleByHeight;
    return <int>[
      (width * scale).round().clamp(1, maxWidth).toInt(),
      (height * scale).round().clamp(1, maxHeight).toInt(),
    ];
  }

  BookAsset? _readOfficeImageAsset(
    Archive archive,
    String path, {
    required String assetId,
    required String altText,
    int alreadyImportedBytes = 0,
    String? expectedMediaType,
  }) {
    final mediaType = _officeImageMediaType(path);
    if (mediaType == null) return null;
    if (expectedMediaType != null && expectedMediaType.isNotEmpty &&
        expectedMediaType != mediaType) {
      throw FormatException('Office image media type does not match its file extension: $path');
    }
    final file = archive.find(path);
    if (file == null || !file.isFile) return null;
    if (file.isSymbolicLink) {
      throw FormatException('Office image references a symbolic link: $path');
    }
    if (file.size <= 0 || file.size > _maxEpubEntryBytes ||
        file.size > _maxEpubImageAssetsBytes - alreadyImportedBytes) {
      throw FormatException('Office image exceeds the supported image-resource limit: $path');
    }
    final bytes = file.content;
    if (bytes.length != file.size) {
      throw FormatException('Office image size does not match its ZIP directory entry: $path');
    }
    if (!_officeImageSignatureMatches(bytes, mediaType)) {
      throw FormatException('Office image bytes do not match the declared raster media type: $path');
    }
    if (_officeRasterDimensions(bytes, mediaType) == null) {
      throw FormatException('Office raster image has no valid dimensions: $path');
    }
    file.clear();
    return BookAsset(
      id: assetId,
      marker: '\uE000EINKXT_ASSET:$assetId\uE001',
      mediaType: mediaType,
      bytes: Uint8List.fromList(bytes),
      altText: altText,
    );
  }

  String _wordParagraphText(
    XmlNode node, {
    Map<String, BookAsset> imageRelationships = const <String, BookAsset>{},
  }) {
    if (node is! XmlElement) return '';
    final tag = node.name.local;
    if (tag == 'del' || tag == 'instrText' || tag == 'fldChar') return '';
    if (tag == 't' || tag == 'delText') return node.innerText;
    if (tag == 'tab') return '\t';
    if (tag == 'br' || tag == 'cr') return '\n';
    if (tag == 'drawing' || tag == 'pict') {
      String alt = '';
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr' || element.name.local == 'cNvPr') {
          final description = _officeAttribute(element, 'descr');
          final title = _officeAttribute(element, 'title');
          if (description.isNotEmpty) {
            alt = description;
            break;
          }
          if (alt.isEmpty && title.isNotEmpty) alt = title;
        }
      }
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local != 'blip' && element.name.local != 'imagedata') continue;
        final relationshipId = _officeAttribute(element, 'embed').isNotEmpty
            ? _officeAttribute(element, 'embed')
            : _officeAttribute(element, 'id');
        final asset = imageRelationships[relationshipId];
        if (asset != null) return asset.marker;
      }
      return alt.isEmpty ? '' : '[Изображение: $alt]';
    }
    return node.children
        .map((child) => _wordParagraphText(child, imageRelationships: imageRelationships))
        .join();
  }

  BookContent _parseDocx(Uint8List bytes, String fileName) {
    final archive = _decodeOfficeArchive(bytes, 'DOCX');
    final contentTypesDocument = XmlDocument.parse(_officeXml(archive, '[Content_Types].xml'));
    final defaultImageTypes = <String, String>{};
    final overrideImageTypes = <String, String>{};
    for (final entry in contentTypesDocument.descendants.whereType<XmlElement>()) {
      final contentType = _officeAttribute(entry, 'ContentType');
      if (!contentType.startsWith('image/')) continue;
      if (entry.name.local == 'Default') {
        final extension = _officeAttribute(entry, 'Extension').toLowerCase();
        if (extension.isNotEmpty) {
          final previous = defaultImageTypes[extension];
          if (previous != null && previous != contentType) {
            throw FormatException('DOCX declares conflicting content types for .$extension images.');
          }
          defaultImageTypes[extension] = contentType;
        }
      } else if (entry.name.local == 'Override') {
        var partName = _officeAttribute(entry, 'PartName');
        if (partName.startsWith('/')) partName = partName.substring(1);
        try {
          partName = Uri.decodeComponent(partName);
        } on FormatException {
          throw FormatException('DOCX declares an invalid image content-type part name: $partName');
        }
        if (partName.isNotEmpty) {
          final previous = overrideImageTypes[partName];
          if (previous != null && previous != contentType) {
            throw FormatException('DOCX declares conflicting content types for $partName.');
          }
          overrideImageTypes[partName] = contentType;
        }
      }
    }
    final document = XmlDocument.parse(_officeXml(archive, 'word/document.xml'));
    XmlElement? body;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'body') { body = element; break; }
    }
    if (body == null) throw const FormatException('DOCX не содержит w:body.');

    final imageAltByRelationship = <String, String>{};
    for (final drawing in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'drawing' || element.name.local == 'pict')) {
      var alt = '';
      for (final element in drawing.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr' || element.name.local == 'cNvPr') {
          final description = _officeAttribute(element, 'descr');
          final title = _officeAttribute(element, 'title');
          if (description.isNotEmpty) {
            alt = description;
            break;
          }
          if (alt.isEmpty && title.isNotEmpty) alt = title;
        }
      }
      if (alt.isEmpty) continue;
      for (final blip in drawing.descendants.whereType<XmlElement>()) {
        if (blip.name.local != 'blip' && blip.name.local != 'imagedata') continue;
        final relationshipId = _officeAttribute(blip, 'embed').isNotEmpty
            ? _officeAttribute(blip, 'embed')
            : _officeAttribute(blip, 'id');
        if (relationshipId.isNotEmpty) imageAltByRelationship[relationshipId] = alt;
      }
    }

    final assets = <BookAsset>[];
    final imageRelationships = <String, BookAsset>{};
    final imageAssetsByPath = <String, BookAsset>{};
    var totalImageBytes = 0;
    final relationshipXml = _officeXml(
      archive,
      'word/_rels/document.xml.rels',
      required: false,
    );
    if (relationshipXml.isNotEmpty) {
      final relationships = XmlDocument.parse(relationshipXml);
      final seenRelationshipIds = <String>{};
      for (final relationship in relationships.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'Relationship')) {
        final id = _officeAttribute(relationship, 'Id');
        if (id.isNotEmpty && !seenRelationshipIds.add(id)) {
          throw FormatException('DOCX contains duplicate relationship identifier: $id');
        }
        final type = _officeAttribute(relationship, 'Type');
        if (!type.endsWith('/image')) continue;
        final target = _officeAttribute(relationship, 'Target');
        final targetMode = _officeAttribute(relationship, 'TargetMode').toLowerCase();
        if (id.isEmpty || target.isEmpty || targetMode == 'external') continue;
        final uri = Uri.tryParse(target);
        if (uri != null && (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/'))) {
          continue;
        }
        final imagePath = _resolveEpubPath('word/document.xml', target);
        final inferredMediaType = _officeImageMediaType(imagePath);
        if (inferredMediaType == null) continue;
        final extension = imagePath.substring(imagePath.lastIndexOf('.') + 1).toLowerCase();
        final declaredMediaType = overrideImageTypes[imagePath] ?? defaultImageTypes[extension];
        if (declaredMediaType == null || declaredMediaType != inferredMediaType) {
          throw FormatException('DOCX content type does not match its embedded image part: $imagePath');
        }
        final asset = imageAssetsByPath[imagePath] ?? _readOfficeImageAsset(
          archive,
          imagePath,
          assetId: 'docx-image-${(assets.length + 1).toString().padLeft(3, '0')}',
          altText: imageAltByRelationship[id] ?? '',
          alreadyImportedBytes: totalImageBytes,
        );
        if (asset != null) {
          imageAssetsByPath[imagePath] = asset;
          imageRelationships[id] = asset;
          if (!assets.contains(asset)) {
            assets.add(asset);
            totalImageBytes += asset.bytes.length;
          }
        }
      }
    }

    final metadata = _officeMetadataMap(archive, 'docProps/core.xml');
    final customProperties = _officeXml(archive, 'docProps/custom.xml', required: false);
    if (customProperties.isNotEmpty) {
      final customDocument = XmlDocument.parse(customProperties);
      for (final property in customDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'property')) {
        final key = _officeAttribute(property, 'name').toLowerCase();
        final value = property.innerText.trim();
        if (key.isNotEmpty && value.isNotEmpty) metadata[key] = value;
      }
    }
    final title = metadata['title'] ?? '';
    final author = metadata['creator'] ?? '';
    final language = metadata['language']?.isNotEmpty == true
        ? metadata['language']!
        : _officeLanguage(archive, 'word/styles.xml');
    final description = metadata['description'] ?? '';
    final publisher = metadata['publisher'] ?? '';
    final subjects = _splitMetadataSubjects([
      metadata['subject'] ?? '',
      metadata['keywords'] ?? '',
    ]);
    final identifier = metadata['identifier'] ?? '';
    final date = _firstMetadataValue(metadata, ['created', 'date', 'modified']);
    final rights = metadata['rights'] ?? '';
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }
    for (final paragraph in body.descendants.whereType<XmlElement>().where((e) => e.name.local == 'p')) {
      final styleElements = paragraph.descendants.whereType<XmlElement>()
          .where((e) => e.name.local == 'pStyle').toList(growable: false);
      final style = styleElements.isEmpty ? '' : _officeAttribute(styleElements.first, 'val');
      final headingMatch = RegExp(r'^Heading\s*([1-9])$', caseSensitive: false).firstMatch(style);
      final isHeading = style.toLowerCase() == 'title' || headingMatch != null;
      final value = _wordParagraphText(
        paragraph,
        imageRelationships: imageRelationships,
      ).replaceAll('\u00a0', ' ').trim();
      if (isHeading) {
        flushSection();
        sectionTitle = value;
        sectionLevel = headingMatch == null ? 1 : int.parse(headingMatch.group(1)!);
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
    if (paragraphs.isEmpty && sections.isEmpty) {
      throw const FormatException('DOCX не содержит читаемых абзацев или заголовков.');
    }
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  String _odtParagraphText(
    XmlNode node, {
    Map<String, BookAsset> imageAssetsByHref = const <String, BookAsset>{},
  }) {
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
      case 'image':
        final href = _officeAttribute(node, 'href');
        return imageAssetsByHref[href]?.marker ?? '';
      case 'frame':
        for (final image in node.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'image')) {
          final href = _officeAttribute(image, 'href');
          final asset = imageAssetsByHref[href];
          if (asset != null) return asset.marker;
          for (final child in node.descendants.whereType<XmlElement>()) {
            if (child.name.local == 'title' || child.name.local == 'desc') {
              final alt = child.innerText.trim();
              if (alt.isNotEmpty) return '[Изображение: $alt]';
            }
          }
        }
        return '';
      default:
        return node.children
            .map((child) => _odtParagraphText(child, imageAssetsByHref: imageAssetsByHref))
            .join();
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
    final manifestXml = _officeXml(archive, 'META-INF/manifest.xml', required: false);
    final manifestMediaTypes = <String, String>{};
    if (manifestXml.isNotEmpty) {
      final manifestDocument = XmlDocument.parse(manifestXml);
      for (final entry in manifestDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'file-entry')) {
        final fullPath = _officeAttribute(entry, 'full-path');
        final mediaType = _officeAttribute(entry, 'media-type');
        if (fullPath.isNotEmpty && mediaType.isNotEmpty) {
          final previous = manifestMediaTypes[fullPath];
          if (previous != null && previous != mediaType) {
            throw FormatException('ODT manifest assigns conflicting media types to $fullPath.');
          }
          manifestMediaTypes[fullPath] = mediaType;
        }
      }
    }
    final document = XmlDocument.parse(_officeXml(archive, 'content.xml'));
    final imageAltByHref = <String, String>{};
    for (final frame in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'frame')) {
      XmlElement? image;
      for (final descendant in frame.descendants.whereType<XmlElement>()) {
        if (descendant.name.local == 'image') {
          image = descendant;
          break;
        }
      }
      if (image == null) continue;
      final href = _officeAttribute(image, 'href');
      if (href.isEmpty) continue;
      for (final description in frame.descendants.whereType<XmlElement>()) {
        if (description.name.local == 'title' || description.name.local == 'desc') {
          final alt = description.innerText.trim();
          if (alt.isNotEmpty) {
            imageAltByHref[href] = alt;
            break;
          }
        }
      }
    }
    final assets = <BookAsset>[];
    final imageAssetsByHref = <String, BookAsset>{};
    final pathAssets = <String, BookAsset>{};
    var totalImageBytes = 0;
    for (final image in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'image')) {
      final href = _officeAttribute(image, 'href');
      if (href.isEmpty || imageAssetsByHref.containsKey(href)) continue;
      final uri = Uri.tryParse(href);
      if (uri != null && (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/'))) {
        continue;
      }
      final imagePath = _resolveEpubPath('content.xml', href);
      final expectedMediaType = manifestMediaTypes[imagePath];
      final asset = pathAssets[imagePath] ?? _readOfficeImageAsset(
        archive,
        imagePath,
        assetId: 'odt-image-${(assets.length + 1).toString().padLeft(3, '0')}',
        altText: imageAltByHref[href] ?? '',
        alreadyImportedBytes: totalImageBytes,
        expectedMediaType: expectedMediaType,
      );
      if (asset != null) {
        pathAssets[imagePath] = asset;
        imageAssetsByHref[href] = asset;
        if (!assets.contains(asset)) {
          assets.add(asset);
          totalImageBytes += asset.bytes.length;
        }
      }
    }
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local != 'h' && element.name.local != 'p') continue;
      final value = _odtParagraphText(
        element,
        imageAssetsByHref: imageAssetsByHref,
      ).replaceAll('\u00a0', ' ').trim();
      if (value.isEmpty) continue;
      if (element.name.local == 'h') {
        flushSection();
        sectionTitle = value;
        final outlineLevel = int.tryParse(_officeAttribute(element, 'outline-level')) ?? 1;
        sectionLevel = outlineLevel.clamp(1, 9).toInt();
        sectionParagraphs = <String>[];
      } else {
        paragraphs.add(value);
        sectionParagraphs.add(value);
      }
    }
    flushSection();
    if (paragraphs.isEmpty && sections.isEmpty) {
      throw const FormatException('ODT не содержит читаемых абзацев или заголовков.');
    }
    final metadata = _officeMetadataMap(archive, 'meta.xml');
    final title = metadata['title'] ?? '';
    final author = metadata['initial-creator'] ?? '';
    final language = metadata['language'] ?? '';
    final description = metadata['description'] ?? '';
    final publisher = metadata['publisher'] ?? '';
    final subjects = _splitMetadataSubjects([
      metadata['subject'] ?? '',
      metadata['keywords'] ?? '',
    ]);
    final identifier = metadata['identifier'] ?? '';
    final date = _firstMetadataValue(metadata, ['date', 'creation-date', 'created']);
    final rights = metadata['rights'] ?? '';
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  BookContent _parseMarkdown(String text, String fileName) {
    final document = md.Document(extensionSet: md.ExtensionSet.gitHubFlavored);
    final nodes = document.parse(text);
    String plainText(md.Node node, {bool skipNestedLists = false}) {
      if (node is md.Element) {
        if (node.tag == 'img') return node.attributes['alt'] ?? '';
        if (node.tag == 'br') return '\\n';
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
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
      sectionTitle = '';
      sectionLevel = 1;
      sectionParagraphs = <String>[];
    }
    void collect(md.Node node) {
      if (node is! md.Element) return;
      final tag = node.tag;
      final headingMatch = RegExp(r'^h([1-6])$').firstMatch(tag);
      if (headingMatch != null) {
        final headingLevel = int.parse(headingMatch.group(1)!);
        final heading = plainText(node).trim();
        if (tag == 'h1' && !titleFound) {
          if (heading.isNotEmpty) {
            title = heading;
            titleFound = true;
          }
          return;
        }
        flushSection();
        sectionTitle = heading;
        sectionLevel = (headingLevel - 1).clamp(1, 5).toInt();
        return;
      }
      if (tag == 'li') {
        addParagraph(plainText(node, skipNestedLists: true).trim());
        for (final child in node.children ?? const <md.Node>[]) {
          if (child is md.Element && (child.tag == 'ul' || child.tag == 'ol')) {
            collect(child);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'pre') {
        final blockText = plainText(node);
        addParagraph((tag == 'pre' ? _decodeMarkdownEntities(blockText) : blockText).trim());
        return;
      }
      if (tag == 'tr') {
        final cells = (node.children ?? const <md.Node>[])
            .whereType<md.Element>()
            .where((child) => child.tag == 'th' || child.tag == 'td')
            .map((cell) => plainText(cell).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) addParagraph(cells.join(' | '));
        return;
      }
      for (final child in node.children ?? const <md.Node>[]) {
        collect(child);
      }
    }

    for (final node in nodes) {
      collect(node);
    }
    flushSection();
    return BookContent(title: title, author: '', paragraphs: paragraphs, sections: sections);
  }

  BookContent _parseHtml(String text, String fileName) {
    final document = html_parser.parse(text);
    final forbidden = <String>{
      'script', 'style', 'noscript', 'template', 'iframe', 'frame',
      'object', 'embed', 'svg', 'math', 'canvas',
    };
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsByDataUri = <String, BookAsset>{};
    var totalImageAssetBytes = 0;

    BookAsset? inlineDataImage(String source, String altText) {
      final cacheKey = '$source|$altText';
      final existing = assetsByDataUri[cacheKey];
      if (existing != null) return existing;
      final match = RegExp(
        r'^data:(image/(?:png|jpeg|gif|webp));base64,([A-Za-z0-9+/]*={0,2})$',
        caseSensitive: false,
      ).firstMatch(source);
      if (match == null) return null;
      final mediaType = match.group(1)!.toLowerCase();
      final encoded = match.group(2)!;
      if (encoded.isEmpty || encoded.length > ((_maxEpubEntryBytes * 4) ~/ 3) + 8) {
        return null;
      }
      late final Uint8List bytes;
      try {
        bytes = Uint8List.fromList(base64.decode(encoded));
      } on FormatException {
        return null;
      }
      if (bytes.isEmpty ||
          bytes.length > _maxEpubEntryBytes ||
          bytes.length > _maxEpubImageAssetsBytes - totalImageAssetBytes ||
          !_officeImageSignatureMatches(bytes, mediaType)) {
        return null;
      }
      final dimensions = _officeRasterDimensions(bytes, mediaType);
      if (dimensions == null || dimensions[0] * dimensions[1] > _maxImagePixels) {
        return null;
      }
      // A matching signature and plausible header are not sufficient: reject
      // truncated or otherwise undecodable payloads before retaining them.
      try {
        final decoded = img.decodeImage(bytes);
        if (decoded == null ||
            decoded.width != dimensions[0] ||
            decoded.height != dimensions[1]) {
          return null;
        }
      } on Object {
        return null;
      }
      final id = 'html-image-${(assets.length + 1).toString().padLeft(3, '0')}';
      final asset = BookAsset(
        id: id,
        marker: '\uE000EINKXT_ASSET:$id\uE001',
        mediaType: mediaType,
        bytes: bytes,
        altText: altText,
      );
      assets.add(asset);
      assetsByDataUri[cacheKey] = asset;
      totalImageAssetBytes += bytes.length;
      return asset;
    }

    String? safeHtmlHref(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) {
        return null;
      }
      final uri = Uri.tryParse(href);
      if (uri == null) return null;
      if (uri.hasScheme) {
        final scheme = uri.scheme.toLowerCase();
        if (scheme == 'http' || scheme == 'https') {
          if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
          return uri.toString();
        }
        if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
        return null;
      }
      return null;
    }

    String plainText(html_dom.Node node, {bool skipNestedLists = false, int depth = 0}) {
      if (depth > 256) {
        throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      }
      if (node is html_dom.Element) {
        final tag = node.localName?.toLowerCase() ?? '';
        if (forbidden.contains(tag)) return '';
        if (tag == 'img') {
          final altText = node.attributes['alt']?.trim() ?? '';
          final source = node.attributes['src']?.trim() ?? '';
          return inlineDataImage(source, altText)?.marker ?? altText;
        }
        if (tag == 'a') {
          final label = node.nodes
              .map((child) => plainText(child, skipNestedLists: skipNestedLists, depth: depth + 1))
              .join();
          final href = safeHtmlHref(node.attributes['href'] ?? '');
          if (href == null || label.trim().isEmpty) return label;
          final id = 'html-link-${(links.length + 1).toString().padLeft(3, '0')}';
          final link = BookLink(
            id: id,
            marker: '\\uE000EINKXT_LINK:$id\\uE001',
            href: href,
            label: label,
          );
          links.add(link);
          return link.marker;
        }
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
    if (language.isEmpty) language = metaContent('name', 'language');
    final description = [
      metaContent('name', 'description'),
      metaContent('name', 'dc.description'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final publisher = [
      metaContent('name', 'publisher'),
      metaContent('name', 'dc.publisher'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final subjects = _splitMetadataSubjects([
      metaContent('name', 'keywords'),
      metaContent('name', 'subject'),
      metaContent('name', 'dc.subject'),
    ]);
    final identifier = [
      metaContent('name', 'identifier'),
      metaContent('name', 'dc.identifier'),
      metaContent('property', 'dc:identifier'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final date = [
      metaContent('name', 'date'),
      metaContent('name', 'dc.date'),
      metaContent('name', 'dcterms.date'),
      metaContent('property', 'article:published_time'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final rights = [
      metaContent('name', 'rights'),
      metaContent('name', 'dc.rights'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }

    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }

    void collect(
      html_dom.Node node, {
      int depth = 0,
      int listDepth = 0,
      bool orderedList = false,
      String orderedListType = '1',
      int itemIndex = 1,
    }) {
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
        sectionLevel = int.parse(tag.substring(1));
        sectionParagraphs = <String>[];
        return;
      }
      if (tag == 'img') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'ul' || tag == 'ol') {
        final items = node.children
            .where((element) => element.localName == 'li')
            .toList(growable: false);
        final reversed = tag == 'ol' && node.attributes.containsKey('reversed');
        final listType = tag == 'ol' ? node.attributes['type'] ?? '1' : '1';
        var index = int.tryParse(node.attributes['start'] ?? '') ??
            (reversed ? items.length : 1);
        for (final child in items) {
          final explicitValue = tag == 'ol'
              ? int.tryParse(child.attributes['value'] ?? '')
              : null;
          final itemNumber = explicitValue ?? index;
          collect(
            child,
            depth: depth + 1,
            listDepth: listDepth + 1,
            orderedList: tag == 'ol',
            orderedListType: listType,
            itemIndex: itemNumber,
          );
          index = itemNumber + (reversed ? -1 : 1);
        }
        return;
      }
      if (tag == 'li') {
        final value = plainText(node, skipNestedLists: true, depth: depth).trim();
        if (value.isNotEmpty) {
          final indent = List<String>.filled(listDepth - 1, '    ').join();
          final marker = orderedList ? _orderedListMarker(itemIndex, orderedListType) : '- ';
          addParagraph('$indent$marker$value');
        }
        for (final child in node.children.where(
          (element) => element.localName == 'ul' || element.localName == 'ol',
        )) {
          collect(child, depth: depth + 1, listDepth: listDepth);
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
        collect(child, depth: depth + 1, listDepth: listDepth);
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
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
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
    XmlElement? publishInfo;
    XmlElement? documentInfo;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'publish-info') publishInfo ??= element;
      if (element.name.local == 'document-info') documentInfo ??= element;
    }
    final description = childText(titleInfo, 'annotation');
    final keywordText = childText(titleInfo, 'keywords');
    final subjects = keywordText
        .split(RegExp(r'[,;]'))
        .map((value) => value.trim())
        .where((value) => value.isNotEmpty)
        .toSet()
        .toList(growable: false);
    final publisher = childText(publishInfo, 'publisher');
    final identifier = childText(documentInfo, 'id').isNotEmpty
        ? childText(documentInfo, 'id')
        : childText(publishInfo, 'isbn');
    final date = childText(titleInfo, 'date');
    var rights = childText(titleInfo, 'copyright');
    if (rights.isEmpty) {
      for (final customInfo in titleInfo?.childElements ?? const <XmlElement>[]) {
        if (customInfo.name.local == 'custom-info' &&
            customInfo.getAttribute('info-type') == 'rights') {
          rights = customInfo.innerText.trim();
          break;
        }
      }
    }
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsById = <String, BookAsset>{};
    var totalImageAssetBytes = 0;
    for (final binary in document.descendants.whereType<XmlElement>()) {
      if (binary.name.local != 'binary') continue;
      final id = binary.getAttribute('id') ?? '';
      final mediaType = (binary.getAttribute('content-type') ?? '').toLowerCase();
      if (id.length > 80 ||
          !RegExp(r'^[A-Za-z_][A-Za-z0-9._-]*$').hasMatch(id) ||
          assetsById.containsKey(id) ||
          !_supportedRasterImageMediaTypes.contains(mediaType)) {
        continue;
      }
      final encoded = binary.innerText.replaceAll(RegExp(r'\s+'), '');
      if (encoded.isEmpty || encoded.length > ((_maxEpubEntryBytes * 4) ~/ 3) + 8) {
        throw const FormatException('FB2 image binary exceeds the supported size limit.');
      }
      try {
        final bytes = base64.decode(encoded);
        if (bytes.isEmpty || bytes.length > _maxEpubEntryBytes ||
            bytes.length > _maxEpubImageAssetsBytes - totalImageAssetBytes) {
          continue;
        }
        final assetId = 'fb2-image-${(assets.length + 1).toString().padLeft(3, '0')}';
        final asset = BookAsset(
          id: assetId,
          marker: '\uE000EINKXT_ASSET:$assetId\uE001',
          mediaType: mediaType,
          bytes: Uint8List.fromList(bytes),
          altText: '',
        );
        assets.add(asset);
        assetsById[id] = asset;
        totalImageAssetBytes += bytes.length;
      } on FormatException {
        throw const FormatException('FB2 contains an invalid image binary.');
      }
    }
    String? safeFb2Href(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) return null;
      final uri = Uri.tryParse(href);
      if (uri == null || !uri.hasScheme) return null;
      final scheme = uri.scheme.toLowerCase();
      if (scheme == 'http' || scheme == 'https') {
        if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
        return uri.toString();
      }
      if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
      return null;
    }

    String fb2Inline(XmlNode node) {
      if (node is XmlText) return node.value;
      if (node is! XmlElement) return '';
      if (node.name.local == 'image') {
        String href = '';
        for (final attribute in node.attributes) {
          if (attribute.name.local == 'href') {
            href = attribute.value;
            break;
          }
        }
        final id = href.startsWith('#') ? href.substring(1) : '';
        return assetsById[id]?.marker ?? '';
      }
      if (node.name.local == 'a') {
        final label = node.children.map(fb2Inline).join();
        var href = '';
        for (final attribute in node.attributes) {
          if (attribute.name.local == 'href') {
            href = attribute.value;
            break;
          }
        }
        final safeHref = safeFb2Href(href);
        if (safeHref == null || label.trim().isEmpty) return label;
        final id = 'fb2-link-${(links.length + 1).toString().padLeft(3, '0')}';
        final link = BookLink(
          id: id,
          marker: '\\uE000EINKXT_LINK:$id\\uE001',
          href: safeHref,
          label: label,
        );
        links.add(link);
        return link.marker;
      }
      return node.children.map(fb2Inline).join();
    }
    final body = mainBody ?? fallbackBody;
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    if (body != null) {
      void collectFb2Block(XmlElement element, List<String> destination) {
        if (element.name.local == 'section') return;
        if (element.name.local == 'image') {
          final image = fb2Inline(element);
          if (image.isNotEmpty) {
            destination.add(image);
            if (!identical(destination, paragraphs)) paragraphs.add(image);
          }
          return;
        }
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = fb2Inline(element).trim();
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

      void collectFb2Section(XmlElement section, {int level = 1}) {
        var sectionTitle = '';
        for (final child in section.childElements) {
          if (child.name.local == 'title' && sectionTitle.isEmpty) {
            sectionTitle = fb2Inline(child).trim();
            break;
          }
        }
        var sectionParagraphs = <String>[];
        var firstSegment = true;
        void flushSectionSegment() {
          if ((firstSegment && sectionTitle.isNotEmpty) || sectionParagraphs.isNotEmpty) {
            sections.add(BookSection(
              title: firstSegment ? sectionTitle : '',
              paragraphs: List<String>.unmodifiable(sectionParagraphs),
              level: level.clamp(1, 9).toInt(),
            ));
            firstSegment = false;
            sectionParagraphs = <String>[];
          }
        }

        for (final child in section.childElements) {
          if (child.name.local == 'title') continue;
          if (child.name.local == 'section') {
            // Preserve source reading order while retaining nesting depth.
            flushSectionSegment();
            collectFb2Section(child, level: level + 1);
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
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  String _replaceAssetMarkersWithAlt(String value, List<BookAsset> assets) {
    var result = value;
    for (final asset in assets) {
      result = result.replaceAll(asset.marker, asset.altText);
    }
    return result;
  }

  String _replaceLinkMarkersWithText(
    String value,
    List<BookLink> links,
    List<BookAsset> assets, {
    required bool markdown,
  }) {
    var result = value;
    for (final link in links) {
      final label = _replaceAssetMarkersWithAlt(link.label, assets);
      final replacement = markdown
          ? '[$label](<${link.href}>)'
          : '$label (${link.href})';
      result = result.replaceAll(link.marker, replacement);
    }
    return result;
  }

  BookContent _flattenLinksForOffice(BookContent book) {
    if (book.links.isEmpty) return book;
    String flatten(String value) => _replaceLinkMarkersWithText(
      value, book.links, book.assets, markdown: false,
    );
    return BookContent(
      title: book.title,
      author: book.author,
      paragraphs: book.paragraphs.map(flatten).toList(growable: false),
      language: book.language,
      sections: book.sections.map((section) => BookSection(
        title: flatten(section.title),
        paragraphs: section.paragraphs.map(flatten).toList(growable: false),
        level: section.level,
      )).toList(growable: false),
      assets: book.assets,
      description: book.description,
      publisher: book.publisher,
      subjects: book.subjects,
      identifier: book.identifier,
      date: book.date,
      rights: book.rights,
    );
  }

  String _renderFb2Inline(
    String value,
    List<BookAsset> assets, [
    List<BookLink> links = const <BookLink>[],
  ]) {
    final output = StringBuffer();
    var cursor = 0;
    while (cursor < value.length) {
      BookAsset? nextAsset;
      BookLink? nextLink;
      var nextIndex = -1;
      for (final asset in assets) {
        final index = value.indexOf(asset.marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextAsset = asset;
          nextLink = null;
        }
      }
      for (final link in links) {
        final index = value.indexOf(link.marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextAsset = null;
          nextLink = link;
        }
      }
      if (nextIndex < 0) {
        output.write(_escapeXml(value.substring(cursor)));
        break;
      }
      output.write(_escapeXml(value.substring(cursor, nextIndex)));
      if (nextAsset != null) {
        output.write('<image l:href="#${_escapeXml(nextAsset.id)}"/>');
        cursor = nextIndex + nextAsset.marker.length;
      } else if (nextLink != null) {
        output.write('<a l:href="${_escapeXml(nextLink.href)}">${_renderFb2Inline(nextLink.label, assets)}</a>');
        cursor = nextIndex + nextLink.marker.length;
      }
    }
    return output.toString();
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    String render(String value) => _replaceLinkMarkersWithText(
      _replaceAssetMarkersWithAlt(value, book.assets),
      book.links,
      book.assets,
      markdown: markdown,
    );
    if (book.sections.isEmpty) {
      final paragraphs = book.paragraphs.map(render).join('\n\n');
      return '$title$author$paragraphs\n';
    }
    final content = book.sections.map((section) {
      final heading = section.title.isEmpty
          ? ''
          : '${markdown ? '${List<String>.filled(section.level.clamp(1, 5).toInt() + 1, '#').join()} ' : ''}${render(section.title)}\n\n';
      final paragraphs = section.paragraphs.map(render).join('\n\n');
      return '$heading$paragraphs';
    }).where((value) => value.isNotEmpty).join('\n\n');
    return '$title$author$content\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    String renderHierarchy(List<BookSection> source) {
      final roots = <Map<String, dynamic>>[];
      final stack = <Map<String, dynamic>>[];

      for (final section in source) {
        final level = section.level.clamp(1, 9).toInt();

        // A titleless segment at an existing level is the continuation of
        // that section after one or more nested sections, not a new section.
        Map<String, dynamic>? continuation;
        if (section.title.isEmpty) {
          for (final candidate in stack.reversed) {
            if (candidate['level'] == level) {
              continuation = candidate;
              break;
            }
          }
        }
        if (continuation != null) {
          (continuation['items'] as List<dynamic>).addAll(
            section.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>'),
          );
          continue;
        }

        final heading = section.title.isEmpty
            ? ''
            : '<title><p>${_renderFb2Inline(section.title, book.assets, book.links)}</p></title>';
        final node = <String, dynamic>{
          'level': level,
          'items': <dynamic>[
            if (heading.isNotEmpty) heading,
            ...section.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>'),
          ],
        };
        while (stack.isNotEmpty && (stack.last['level'] as int) >= level) {
          stack.removeLast();
        }
        if (stack.isEmpty) {
          roots.add(node);
        } else {
          (stack.last['items'] as List<dynamic>).add(node);
        }
        stack.add(node);
      }

      String renderNode(Map<String, dynamic> node) {
        final content = (node['items'] as List<dynamic>).map((item) {
          return item is Map<String, dynamic> ? renderNode(item) : item as String;
        }).join();
        return '<section>$content</section>';
      }

      return roots.map(renderNode).join();
    }

    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>').join()}</section>'
        : renderHierarchy(book.sections);
    final binaries = book.assets.map((asset) =>
        '<binary id="${_escapeXml(asset.id)}" content-type="${_escapeXml(asset.mediaType)}">'
        '${base64.encode(asset.bytes)}</binary>').join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    final annotation = book.description.isEmpty
        ? ''
        : '<annotation><p>${_escapeXml(book.description)}</p></annotation>';
    final keywords = book.subjects.isEmpty
        ? ''
        : '<keywords>${_escapeXml(book.subjects.join(', '))}</keywords>';
    final date = book.date.isEmpty ? '' : '<date>${_escapeXml(book.date)}</date>';
    final copyright = book.rights.isEmpty
        ? ''
        : '<custom-info info-type="rights">${_escapeXml(book.rights)}</custom-info>';
    final publishInfo = book.publisher.isEmpty
        ? ''
        : '<publish-info><publisher>${_escapeXml(book.publisher)}</publisher></publish-info>';
    final documentIdentifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title>$annotation$keywords$date$copyright'
        '<lang>${_escapeXml(book.language)}</lang></title-info>$publishInfo'
        '<document-info><id>${_escapeXml(documentIdentifier)}</id><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body>$sections</body>$binaries</FictionBook>';
  }

  String _docxTextRuns(
    String value,
    Map<String, String> imageRelationshipIds,
    Map<String, BookAsset> imagesByMarker,
  ) {
    String renderPlainText(String text) {
      final lines = text.split('\n');
      return lines.asMap().entries.map((line) {
        final parts = line.value.split('\t');
        final content = parts.map((part) =>
            '<w:r><w:t xml:space="preserve">${_escapeXml(part)}</w:t></w:r>'
        ).join('<w:r><w:tab/></w:r>');
        return line.key == 0 ? content : '<w:r><w:br/></w:r>$content';
      }).join();
    }

    String renderImage(String marker, String relationshipId) {
      final asset = imagesByMarker[marker]!;
      final imageIndex = int.tryParse(relationshipId.replaceFirst('rIdImage', '')) ?? 1;
      final fileName = 'image-${imageIndex.toString().padLeft(3, '0')}';
      final extent = _officeImageExtent(asset);
      final width = extent[0];
      final height = extent[1];
      return '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
          '<wp:extent cx="$width" cy="$height"/>'
          '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
          '<wp:docPr id="$imageIndex" name="$fileName" descr="${_escapeXml(asset.altText)}"/>'
          '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
          '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
          '<pic:pic><pic:nvPicPr><pic:cNvPr id="$imageIndex" name="$fileName" descr="${_escapeXml(asset.altText)}"/>'
          '<pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="$relationshipId"/>'
          '<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
          '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="$width" cy="$height"/></a:xfrm>'
          '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
          '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>';
    }

    final output = StringBuffer();
    var cursor = 0;
    while (cursor < value.length) {
      String? nextMarker;
      var nextIndex = -1;
      for (final marker in imageRelationshipIds.keys) {
        final index = value.indexOf(marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextMarker = marker;
        }
      }
      if (nextMarker == null || nextIndex < 0) {
        output.write(renderPlainText(value.substring(cursor)));
        break;
      }
      output.write(renderPlainText(value.substring(cursor, nextIndex)));
      output.write(renderImage(nextMarker, imageRelationshipIds[nextMarker]!));
      cursor = nextIndex + nextMarker.length;
    }
    return output.toString();
  }

  Uint8List _writeDocx(BookContent book) {
    final imageRelationshipIds = <String, String>{};
    final imagesByMarker = <String, BookAsset>{};
    final imageParts = <String, BookAsset>{};
    final imageContentTypes = <String, String>{};
    for (final asset in book.assets) {
      final extension = _officeImageExtension(asset.mediaType);
      if (extension == null || asset.bytes.isEmpty) continue;
      final index = imageParts.length + 1;
      final fileName = 'image-${index.toString().padLeft(3, '0')}.$extension';
      final relationshipId = 'rIdImage$index';
      imageRelationshipIds[asset.marker] = relationshipId;
      imagesByMarker[asset.marker] = asset;
      imageParts[fileName] = asset;
      imageContentTypes[extension] = asset.mediaType;
    }
    String normalizeImageMarkers(String value) {
      var result = value;
      for (final asset in book.assets) {
        if (!imageRelationshipIds.containsKey(asset.marker)) {
          result = result.replaceAll(asset.marker, asset.altText);
        }
      }
      return result;
    }

    final body = StringBuffer();
    void addParagraph(String value, {String style = ''}) {
      final properties = style.isEmpty
          ? ''
          : '<w:pPr><w:pStyle w:val="${_escapeXml(style)}"/></w:pPr>';
      body.write('<w:p>$properties${_docxTextRuns(normalizeImageMarkers(value), imageRelationshipIds, imagesByMarker)}</w:p>');
    }

    if (book.sections.isEmpty) {
      for (final paragraph in book.paragraphs) {
        addParagraph(paragraph);
      }
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          addParagraph(section.title, style: 'Heading${section.level.clamp(1, 9)}');
        }
        for (final paragraph in section.paragraphs) {
          addParagraph(paragraph);
        }
      }
    }
    body.write('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>');

    final subjects = book.subjects.join(', ');
    final document = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<w:body>${body.toString()}</w:body></w:document>';
    final styles = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
      '<w:docDefaults><w:rPrDefault><w:rPr><w:lang w:val="${_escapeXml(book.language)}"/>'
      '</w:rPr></w:rPrDefault></w:docDefaults>'
      '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>',
    );
    for (var level = 1; level <= 9; level++) {
      styles.write('<w:style w:type="paragraph" w:styleId="Heading$level">'
          '<w:name w:val="heading $level"/><w:basedOn w:val="Normal"/>'
          '<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:outlineLvl w:val="${level - 1}"/></w:pPr>'
          '</w:style>');
    }
    styles.write('</w:styles>');
    final core = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<dc:title>${_escapeXml(book.title)}</dc:title>'
        '<dc:creator>${_escapeXml(book.author)}</dc:creator>'
        '<dc:subject>${_escapeXml(subjects)}</dc:subject>'
        '<cp:keywords>${_escapeXml(subjects)}</cp:keywords>'
        '<dc:description>${_escapeXml(book.description)}</dc:description>'
        '<dc:identifier>${_escapeXml(book.identifier)}</dc:identifier>'
        '<dc:language>${_escapeXml(book.language)}</dc:language>'
        '<dcterms:created xsi:type="dcterms:W3CDTF">${_escapeXml(book.date)}</dcterms:created>'
        '<dc:rights>${_escapeXml(book.rights)}</dc:rights>'
        '</cp:coreProperties>';
    final contentTypeDefaults = imageContentTypes.entries.map((entry) =>
        '<Default Extension="${entry.key}" ContentType="${entry.value}"/>').join();
    final archive = Archive();
    archive.add(ArchiveFile.string(
      '[Content_Types].xml',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '$contentTypeDefaults'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
      '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
      '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
      '</Types>',
    ));
    archive.add(ArchiveFile.string(
      '_rels/.rels',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
      '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
      '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/document.xml', document));
    final imageRelationships = imageParts.keys.toList(growable: false).asMap().entries.map((entry) {
      final relationshipId = 'rIdImage${entry.key + 1}';
      return '<Relationship Id="$relationshipId" '
          'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
          'Target="media/${entry.value}"/>';
    }).join();
    archive.add(ArchiveFile.string(
      'word/_rels/document.xml.rels',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
      '$imageRelationships'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/styles.xml', styles.toString()));
    archive.add(ArchiveFile.string('docProps/core.xml', core));
    archive.add(ArchiveFile.string(
      'docProps/custom.xml',
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
      'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
      '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="Publisher">'
      '<vt:lpwstr>${_escapeXml(book.publisher)}</vt:lpwstr></property>'
      '</Properties>',
    ));
    for (final entry in imageParts.entries) {
      archive.add(ArchiveFile('word/media/${entry.key}', entry.value.bytes.length, entry.value.bytes));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  String _odtTextContent(String value) {
    final runes = value.runes.toList(growable: false);
    final output = StringBuffer();
    for (var index = 0; index < runes.length;) {
      final rune = runes[index];
      if (rune == 10) {
        output.write('<text:line-break/>');
        index++;
      } else if (rune == 9) {
        output.write('<text:tab/>');
        index++;
      } else if (rune == 32) {
        var end = index + 1;
        while (end < runes.length && runes[end] == 32) {
          end++;
        }
        final count = end - index;
        output.write(count == 1 ? ' ' : '<text:s text:c="$count"/>');
        index = end;
      } else {
        output.write(_escapeXml(String.fromCharCode(rune)));
        index++;
      }
    }
    return output.toString();
  }

  Uint8List _writeOdt(BookContent book) {
    final imagePaths = <String, String>{};
    final imageParts = <String, BookAsset>{};
    final imageContentTypes = <String, String>{};
    for (final asset in book.assets) {
      final extension = _officeImageExtension(asset.mediaType);
      if (extension == null || asset.bytes.isEmpty) continue;
      final fileName = 'image-${(imageParts.length + 1).toString().padLeft(3, '0')}.$extension';
      final path = 'Pictures/$fileName';
      imagePaths[asset.marker] = path;
      imageParts[path] = asset;
      imageContentTypes[path] = asset.mediaType;
    }

    String renderInline(String value) {
      final output = StringBuffer();
      var cursor = 0;
      while (cursor < value.length) {
        String? nextMarker;
        var nextIndex = -1;
        for (final marker in imagePaths.keys) {
          final index = value.indexOf(marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextMarker = marker;
          }
        }
        if (nextMarker == null || nextIndex < 0) {
          output.write(_odtTextContent(_replaceAssetMarkersWithAlt(
            value.substring(cursor),
            book.assets.where((asset) => !imagePaths.containsKey(asset.marker)).toList(growable: false),
          )));
          break;
        }
        output.write(_odtTextContent(value.substring(cursor, nextIndex)));
        final asset = book.assets.firstWhere((candidate) => candidate.marker == nextMarker);
        final href = imagePaths[nextMarker]!;
        final extent = _officeImageExtent(asset);
        final widthCm = (extent[0] / 360000).toStringAsFixed(2);
        final heightCm = (extent[1] / 360000).toStringAsFixed(2);
        output.write('<draw:frame text:anchor-type="as-char" '
            'svg:width="${widthCm}cm" svg:height="${heightCm}cm">'
            '<svg:title>${_escapeXml(asset.altText)}</svg:title>'
            '<draw:image xlink:href="$href" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/>'
            '</draw:frame>');
        cursor = nextIndex + nextMarker.length;
      }
      return output.toString();
    }

    final content = StringBuffer();
    void addParagraph(String value, {int? headingLevel}) {
      final text = renderInline(value);
      if (headingLevel != null) {
        content.write('<text:h text:outline-level="${headingLevel.clamp(1, 10)}">$text</text:h>');
      } else {
        content.write('<text:p>$text</text:p>');
      }
    }

    if (book.sections.isEmpty) {
      for (final paragraph in book.paragraphs) {
        addParagraph(paragraph);
      }
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          addParagraph(section.title, headingLevel: section.level);
        }
        for (final paragraph in section.paragraphs) {
          addParagraph(paragraph);
        }
      }
    }
    final contentXml = '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'office:version="1.3">'
        '<office:automatic-styles/>'
        '<office:body><office:text>${content.toString()}</office:text></office:body>'
        '</office:document-content>';
    final meta = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<office:document-meta '
      'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
      'xmlns:dc="http://purl.org/dc/elements/1.1/" '
      'xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0" '
      'office:version="1.3"><office:meta>'
      '<dc:title>${_escapeXml(book.title)}</dc:title>'
      '<meta:initial-creator>${_escapeXml(book.author)}</meta:initial-creator>'
      '<dc:language>${_escapeXml(book.language)}</dc:language>'
      '<dc:description>${_escapeXml(book.description)}</dc:description>'
      '<dc:publisher>${_escapeXml(book.publisher)}</dc:publisher>'
      '<dc:subject>${_escapeXml(book.subjects.join(', '))}</dc:subject>',
    );
    for (final subject in book.subjects) {
      meta.write('<meta:keyword>${_escapeXml(subject)}</meta:keyword>');
    }
    meta.write('<dc:identifier>${_escapeXml(book.identifier)}</dc:identifier>'
        '<dc:date>${_escapeXml(book.date)}</dc:date>'
        '<dc:rights>${_escapeXml(book.rights)}</dc:rights>'
        '</office:meta></office:document-meta>');
    final manifestEntries = StringBuffer(
      '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
      '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
      '<manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/>',
    );
    for (final entry in imageContentTypes.entries) {
      manifestEntries.write(
        '<manifest:file-entry manifest:full-path="${entry.key}" manifest:media-type="${entry.value}"/>',
      );
    }
    final manifest = '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest '
        'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" '
        'manifest:version="1.3">${manifestEntries.toString()}</manifest:manifest>';
    final archive = Archive();
    final mime = utf8.encode('application/vnd.oasis.opendocument.text');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/manifest.xml', manifest));
    archive.add(ArchiveFile.string('content.xml', contentXml));
    archive.add(ArchiveFile.string('meta.xml', meta.toString()));
    for (final entry in imageParts.entries) {
      archive.add(ArchiveFile(entry.key, entry.value.bytes.length, entry.value.bytes));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

}
).hasMatch(marker)) return 'I';
      return marker == marker.toLowerCase() ? 'a' : 'A';
    }

    String renderList(Map<String, dynamic> node) {
      final type = node['type'] as String;
      final ordered = type != '-';
      final tag = ordered ? 'ol' : 'ul';
      final typeAttribute = ordered && type != '1' ? ' type="$type"' : '';
      final start = node['start'] as int;
      final startAttribute = ordered && start != 1 ? ' start="$start"' : '';
      final items = (node['items'] as List<Map<String, dynamic>>).map((item) {
        final value = item['value'] as int;
        final expected = item['expected'] as int;
        final valueAttribute = ordered && value != expected ? ' value="$value"' : '';
        final children = item['children'] as List<Map<String, dynamic>>;
        final nested = children.map(renderList).join();
        return '<li$valueAttribute>${renderInline(item['text'] as String)}$nested</li>';
      }).join();
      return '<$tag$typeAttribute$startAttribute>$items</$tag>';
    }

    void flushLists() {
      if (listStack.isNotEmpty) output.write(renderList(listStack.first));
      listStack.clear();
      itemStack.clear();
    }

    for (final paragraph in paragraphs) {
      final match = RegExp(r'^( *)([-*+]|[0-9]+|[A-Za-z]+)\\.\\s+(.*)
    final archive = Archive();
    final mime = utf8.encode('application/epub+zip');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/container.xml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/>'
        '</rootfiles></container>'));
    final identifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    final modified = DateTime.now().toUtc().toIso8601String();
    final creator = book.author.isEmpty ? '' : '<dc:creator>${_escapeXml(book.author)}</dc:creator>';
    final description = book.description.isEmpty
        ? ''
        : '<dc:description>${_escapeXml(book.description)}</dc:description>';
    final publisher = book.publisher.isEmpty
        ? ''
        : '<dc:publisher>${_escapeXml(book.publisher)}</dc:publisher>';
    final subjects = book.subjects.map((subject) =>
        '<dc:subject>${_escapeXml(subject)}</dc:subject>').join();
    final date = book.date.isEmpty ? '' : '<dc:date>${_escapeXml(book.date)}</dc:date>';
    final rights = book.rights.isEmpty ? '' : '<dc:rights>${_escapeXml(book.rights)}</dc:rights>';
    final sections = book.sections.isEmpty
        ? <BookSection>[BookSection(title: '', paragraphs: book.paragraphs)]
        : book.sections;
    const imageExtensions = <String, String>{
      'image/png': 'png',
      'image/jpeg': 'jpg',
      'image/gif': 'gif',
      'image/webp': 'webp',
    };
    final epubAssets = <BookAsset, String>{};
    final assetManifestItems = <String>[];
    for (final asset in book.assets) {
      final extension = imageExtensions[asset.mediaType];
      if (extension == null || asset.bytes.isEmpty) continue;
      final href = 'images/${asset.id}.$extension';
      epubAssets[asset] = href;
      assetManifestItems.add(
        '<item id="${_escapeXml(asset.id)}" href="$href" media-type="${_escapeXml(asset.mediaType)}"/>',
      );
      archive.add(ArchiveFile('EPUB/$href', asset.bytes.length, asset.bytes));
    }
    String renderEpubInline(String value) {
      final output = StringBuffer();
      var cursor = 0;
      while (cursor < value.length) {
        BookAsset? nextAsset;
        BookLink? nextLink;
        var nextIndex = -1;
        for (final asset in epubAssets.keys) {
          final index = value.indexOf(asset.marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextAsset = asset;
            nextLink = null;
          }
        }
        for (final link in book.links) {
          final index = value.indexOf(link.marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextAsset = null;
            nextLink = link;
          }
        }
        if (nextIndex < 0) {
          output.write(_escapeXml(value.substring(cursor)));
          break;
        }
        output.write(_escapeXml(value.substring(cursor, nextIndex)));
        if (nextAsset != null) {
          final href = epubAssets[nextAsset]!;
          output.write('<img src="../$href" alt="${_escapeXml(nextAsset.altText)}" />');
          cursor = nextIndex + nextAsset.marker.length;
        } else if (nextLink != null) {
          output.write('<a href="${_escapeXml(nextLink.href)}">${renderEpubInline(nextLink.label)}</a>');
          cursor = nextIndex + nextLink.marker.length;
        }
      }
      return output.toString();
    }

    final chapterItems = <String>[];
    final spineItems = <String>[];
    final navigationRoots = <Map<String, dynamic>>[];
    final navigationStack = <Map<String, dynamic>>[];
    for (var index = 0; index < sections.length; index++) {
      final section = sections[index];
      final number = (index + 1).toString().padLeft(3, '0');
      final id = 'chapter-$number';
      final href = 'text/$id.xhtml';
      final heading = section.title.isEmpty ? 'Chapter ${index + 1}' : section.title;
      chapterItems.add('<item id="$id" href="$href" media-type="application/xhtml+xml"/>');
      spineItems.add('<itemref idref="$id"/>');
      if (section.title.isNotEmpty) {
        final node = <String, dynamic>{
          'level': section.level.clamp(1, 9).toInt(),
          'href': href,
          'title': heading,
          'children': <Map<String, dynamic>>[],
        };
        while (navigationStack.isNotEmpty &&
            (navigationStack.last['level'] as int) >= (node['level'] as int)) {
          navigationStack.removeLast();
        }
        if (navigationStack.isEmpty) {
          navigationRoots.add(node);
        } else {
          (navigationStack.last['children'] as List<Map<String, dynamic>>).add(node);
        }
        navigationStack.add(node);
      }
      final blocks = section.paragraphs.map((value) =>
          '<p>${renderEpubInline(value).replaceAll('\n', '<br />')}</p>').join();
      final headingLevel = section.level.clamp(1, 6);
      final chapterHeading = section.title.isEmpty ? '' : '<h$headingLevel>${renderEpubInline(section.title)}</h$headingLevel>';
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
        '<dc:title>${_escapeXml(book.title)}</dc:title>$creator$description$publisher$subjects$date$rights'
        '<dc:language>${_escapeXml(book.language.isEmpty ? 'und' : book.language)}</dc:language>'
        '<meta property="dcterms:modified">$modified</meta></metadata>'
        '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '${chapterItems.join()}${assetManifestItems.join()}<item id="style" href="style.css" media-type="text/css"/></manifest>'
        '<spine>${spineItems.join()}</spine></package>'));
    String renderNavigationNode(Map<String, dynamic> node) {
      final children = (node['children'] as List<Map<String, dynamic>>)
          .map(renderNavigationNode)
          .join();
      final nested = children.isEmpty ? '' : '<ol>$children</ol>';
      return '<li><a href="${node['href']}">${_escapeXml(node['title'] as String)}</a>$nested</li>';
    }
    final navigationItems = navigationRoots.map(renderNavigationNode).join();
    archive.add(ArchiveFile.string('EPUB/nav.xhtml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<head><title>Contents</title></head><body><nav epub:type="toc" id="toc">'
        '<h1>Contents</h1><ol>$navigationItems'
        '</ol></nav></body></html>'));
    archive.add(ArchiveFile.string('EPUB/style.css',
        'body { line-height: 1.5; margin: 5%; } p { text-indent: 1.2em; } h1 { text-align: center; } img { max-width: 100%; height: auto; }'));
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  Archive _decodeOfficeArchive(Uint8List bytes, String format) {
    if (bytes.isEmpty || bytes.length > _maxEpubInputBytes) {
      throw FormatException('$format: размер файла пуст или превышает лимит 128 МиБ.');
    }
    _preflightZipArchive(bytes, format);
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

  List<String> _splitMetadataSubjects(Iterable<String> values) => values
      .expand((value) => value.split(RegExp(r'[,;]')))
      .map((value) => value.trim())
      .where((value) => value.isNotEmpty)
      .toSet()
      .toList(growable: false);

  String _firstMetadataValue(Map<String, String> values, List<String> keys) {
    for (final key in keys) {
      final value = values[key]?.trim() ?? '';
      if (value.isNotEmpty) return value;
    }
    return '';
  }

  Map<String, String> _officeMetadataMap(Archive archive, String path) {
    final xml = _officeXml(archive, path, required: false);
    if (xml.isEmpty) return const <String, String>{};
    final document = XmlDocument.parse(xml);
    final values = <String, String>{};
    for (final element in document.descendants.whereType<XmlElement>()) {
      final value = element.innerText.trim();
      if (value.isEmpty) continue;
      final key = element.name.local;
      if (key == 'subject' || key == 'keyword') {
        final normalizedKey = key == 'keyword' ? 'keywords' : key;
        values.update(
          normalizedKey,
          (existing) => '$existing, $value',
          ifAbsent: () => value,
        );
      } else {
        values.putIfAbsent(key, () => value);
      }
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

  static const _officeImageTypes = <String, String>{
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'gif': 'image/gif',
    'webp': 'image/webp',
  };

  String? _officeImageMediaType(String path) {
    final dot = path.lastIndexOf('.');
    if (dot < 0 || dot == path.length - 1) return null;
    return _officeImageTypes[path.substring(dot + 1).toLowerCase()];
  }

  String? _officeImageExtension(String mediaType) => switch (mediaType) {
    'image/png' => 'png',
    'image/jpeg' => 'jpg',
    'image/gif' => 'gif',
    'image/webp' => 'webp',
    _ => null,
  };

  bool _officeImageSignatureMatches(Uint8List bytes, String mediaType) {
    switch (mediaType) {
      case 'image/png':
        const signature = <int>[0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A];
        if (bytes.length < signature.length) return false;
        for (var index = 0; index < signature.length; index++) {
          if (bytes[index] != signature[index]) return false;
        }
        return true;
      case 'image/jpeg':
        return bytes.length >= 3 &&
            bytes[0] == 0xFF && bytes[1] == 0xD8 && bytes[2] == 0xFF;
      case 'image/gif':
        if (bytes.length < 6) return false;
        final header = String.fromCharCodes(bytes.sublist(0, 6));
        return header == 'GIF87a' || header == 'GIF89a';
      case 'image/webp':
        if (bytes.length < 12) return false;
        return String.fromCharCodes(bytes.sublist(0, 4)) == 'RIFF' &&
            String.fromCharCodes(bytes.sublist(8, 12)) == 'WEBP';
      default:
        return false;
    }
  }

  List<int>? _officeRasterDimensions(Uint8List bytes, String mediaType) {
    int u16be(int offset) => (bytes[offset] << 8) | bytes[offset + 1];
    int u24le(int offset) =>
        bytes[offset] | (bytes[offset + 1] << 8) | (bytes[offset + 2] << 16);
    int u32be(int offset) =>
        (bytes[offset] << 24) | (bytes[offset + 1] << 16) |
        (bytes[offset + 2] << 8) | bytes[offset + 3];

    var width = 0;
    var height = 0;
    switch (mediaType) {
      case 'image/png':
        if (bytes.length >= 24 &&
            String.fromCharCodes(bytes.sublist(12, 16)) == 'IHDR') {
          width = u32be(16);
          height = u32be(20);
        }
      case 'image/jpeg':
        var offset = 2;
        const frameMarkers = <int>{
          0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
        };
        while (offset + 3 < bytes.length) {
          if (bytes[offset] != 0xFF) {
            offset++;
            continue;
          }
          while (offset < bytes.length && bytes[offset] == 0xFF) {
            offset++;
          }
          if (offset >= bytes.length) break;
          final marker = bytes[offset++];
          if (marker == 0xD8 || marker == 0xD9 || marker == 0x01 ||
              (marker >= 0xD0 && marker <= 0xD7)) {
            continue;
          }
          if (offset + 2 > bytes.length) break;
          final segmentLength = u16be(offset);
          if (segmentLength < 2 || offset + segmentLength > bytes.length) break;
          if (frameMarkers.contains(marker) && segmentLength >= 7) {
            height = u16be(offset + 3);
            width = u16be(offset + 5);
            break;
          }
          offset += segmentLength;
        }
      case 'image/gif':
        if (bytes.length >= 10) {
          width = bytes[6] | (bytes[7] << 8);
          height = bytes[8] | (bytes[9] << 8);
        }
      case 'image/webp':
        if (bytes.length >= 30) {
          final chunkType = String.fromCharCodes(bytes.sublist(12, 16));
          if (chunkType == 'VP8X') {
            width = u24le(24) + 1;
            height = u24le(27) + 1;
          } else if (chunkType == 'VP8L' && bytes[20] == 0x2F) {
            final packed = bytes[21] |
                (bytes[22] << 8) |
                (bytes[23] << 16) |
                (bytes[24] << 24);
            width = (packed & 0x3FFF) + 1;
            height = ((packed >> 14) & 0x3FFF) + 1;
          } else if (chunkType == 'VP8 ' &&
              bytes[23] == 0x9D && bytes[24] == 0x01 && bytes[25] == 0x2A) {
            width = (bytes[26] | (bytes[27] << 8)) & 0x3FFF;
            height = (bytes[28] | (bytes[29] << 8)) & 0x3FFF;
          }
        }
    }
    if (width <= 0 || height <= 0) return null;
    return <int>[width, height];
  }

  List<int> _officeImageExtent(BookAsset asset) {
    const maxWidth = 1440000; // 4 cm in EMUs.
    const maxHeight = 1080000; // 3 cm in EMUs.
    final dimensions = _officeRasterDimensions(asset.bytes, asset.mediaType);
    if (dimensions == null) return <int>[maxWidth, maxHeight];
    final width = dimensions[0];
    final height = dimensions[1];
    final scaleByWidth = maxWidth / width;
    final scaleByHeight = maxHeight / height;
    final scale = scaleByWidth < scaleByHeight ? scaleByWidth : scaleByHeight;
    return <int>[
      (width * scale).round().clamp(1, maxWidth).toInt(),
      (height * scale).round().clamp(1, maxHeight).toInt(),
    ];
  }

  BookAsset? _readOfficeImageAsset(
    Archive archive,
    String path, {
    required String assetId,
    required String altText,
    int alreadyImportedBytes = 0,
    String? expectedMediaType,
  }) {
    final mediaType = _officeImageMediaType(path);
    if (mediaType == null) return null;
    if (expectedMediaType != null && expectedMediaType.isNotEmpty &&
        expectedMediaType != mediaType) {
      throw FormatException('Office image media type does not match its file extension: $path');
    }
    final file = archive.find(path);
    if (file == null || !file.isFile) return null;
    if (file.isSymbolicLink) {
      throw FormatException('Office image references a symbolic link: $path');
    }
    if (file.size <= 0 || file.size > _maxEpubEntryBytes ||
        file.size > _maxEpubImageAssetsBytes - alreadyImportedBytes) {
      throw FormatException('Office image exceeds the supported image-resource limit: $path');
    }
    final bytes = file.content;
    if (bytes.length != file.size) {
      throw FormatException('Office image size does not match its ZIP directory entry: $path');
    }
    if (!_officeImageSignatureMatches(bytes, mediaType)) {
      throw FormatException('Office image bytes do not match the declared raster media type: $path');
    }
    if (_officeRasterDimensions(bytes, mediaType) == null) {
      throw FormatException('Office raster image has no valid dimensions: $path');
    }
    file.clear();
    return BookAsset(
      id: assetId,
      marker: '\uE000EINKXT_ASSET:$assetId\uE001',
      mediaType: mediaType,
      bytes: Uint8List.fromList(bytes),
      altText: altText,
    );
  }

  String _wordParagraphText(
    XmlNode node, {
    Map<String, BookAsset> imageRelationships = const <String, BookAsset>{},
  }) {
    if (node is! XmlElement) return '';
    final tag = node.name.local;
    if (tag == 'del' || tag == 'instrText' || tag == 'fldChar') return '';
    if (tag == 't' || tag == 'delText') return node.innerText;
    if (tag == 'tab') return '\t';
    if (tag == 'br' || tag == 'cr') return '\n';
    if (tag == 'drawing' || tag == 'pict') {
      String alt = '';
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr' || element.name.local == 'cNvPr') {
          final description = _officeAttribute(element, 'descr');
          final title = _officeAttribute(element, 'title');
          if (description.isNotEmpty) {
            alt = description;
            break;
          }
          if (alt.isEmpty && title.isNotEmpty) alt = title;
        }
      }
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local != 'blip' && element.name.local != 'imagedata') continue;
        final relationshipId = _officeAttribute(element, 'embed').isNotEmpty
            ? _officeAttribute(element, 'embed')
            : _officeAttribute(element, 'id');
        final asset = imageRelationships[relationshipId];
        if (asset != null) return asset.marker;
      }
      return alt.isEmpty ? '' : '[Изображение: $alt]';
    }
    return node.children
        .map((child) => _wordParagraphText(child, imageRelationships: imageRelationships))
        .join();
  }

  BookContent _parseDocx(Uint8List bytes, String fileName) {
    final archive = _decodeOfficeArchive(bytes, 'DOCX');
    final contentTypesDocument = XmlDocument.parse(_officeXml(archive, '[Content_Types].xml'));
    final defaultImageTypes = <String, String>{};
    final overrideImageTypes = <String, String>{};
    for (final entry in contentTypesDocument.descendants.whereType<XmlElement>()) {
      final contentType = _officeAttribute(entry, 'ContentType');
      if (!contentType.startsWith('image/')) continue;
      if (entry.name.local == 'Default') {
        final extension = _officeAttribute(entry, 'Extension').toLowerCase();
        if (extension.isNotEmpty) {
          final previous = defaultImageTypes[extension];
          if (previous != null && previous != contentType) {
            throw FormatException('DOCX declares conflicting content types for .$extension images.');
          }
          defaultImageTypes[extension] = contentType;
        }
      } else if (entry.name.local == 'Override') {
        var partName = _officeAttribute(entry, 'PartName');
        if (partName.startsWith('/')) partName = partName.substring(1);
        try {
          partName = Uri.decodeComponent(partName);
        } on FormatException {
          throw FormatException('DOCX declares an invalid image content-type part name: $partName');
        }
        if (partName.isNotEmpty) {
          final previous = overrideImageTypes[partName];
          if (previous != null && previous != contentType) {
            throw FormatException('DOCX declares conflicting content types for $partName.');
          }
          overrideImageTypes[partName] = contentType;
        }
      }
    }
    final document = XmlDocument.parse(_officeXml(archive, 'word/document.xml'));
    XmlElement? body;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'body') { body = element; break; }
    }
    if (body == null) throw const FormatException('DOCX не содержит w:body.');

    final imageAltByRelationship = <String, String>{};
    for (final drawing in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'drawing' || element.name.local == 'pict')) {
      var alt = '';
      for (final element in drawing.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr' || element.name.local == 'cNvPr') {
          final description = _officeAttribute(element, 'descr');
          final title = _officeAttribute(element, 'title');
          if (description.isNotEmpty) {
            alt = description;
            break;
          }
          if (alt.isEmpty && title.isNotEmpty) alt = title;
        }
      }
      if (alt.isEmpty) continue;
      for (final blip in drawing.descendants.whereType<XmlElement>()) {
        if (blip.name.local != 'blip' && blip.name.local != 'imagedata') continue;
        final relationshipId = _officeAttribute(blip, 'embed').isNotEmpty
            ? _officeAttribute(blip, 'embed')
            : _officeAttribute(blip, 'id');
        if (relationshipId.isNotEmpty) imageAltByRelationship[relationshipId] = alt;
      }
    }

    final assets = <BookAsset>[];
    final imageRelationships = <String, BookAsset>{};
    final imageAssetsByPath = <String, BookAsset>{};
    var totalImageBytes = 0;
    final relationshipXml = _officeXml(
      archive,
      'word/_rels/document.xml.rels',
      required: false,
    );
    if (relationshipXml.isNotEmpty) {
      final relationships = XmlDocument.parse(relationshipXml);
      final seenRelationshipIds = <String>{};
      for (final relationship in relationships.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'Relationship')) {
        final id = _officeAttribute(relationship, 'Id');
        if (id.isNotEmpty && !seenRelationshipIds.add(id)) {
          throw FormatException('DOCX contains duplicate relationship identifier: $id');
        }
        final type = _officeAttribute(relationship, 'Type');
        if (!type.endsWith('/image')) continue;
        final target = _officeAttribute(relationship, 'Target');
        final targetMode = _officeAttribute(relationship, 'TargetMode').toLowerCase();
        if (id.isEmpty || target.isEmpty || targetMode == 'external') continue;
        final uri = Uri.tryParse(target);
        if (uri != null && (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/'))) {
          continue;
        }
        final imagePath = _resolveEpubPath('word/document.xml', target);
        final inferredMediaType = _officeImageMediaType(imagePath);
        if (inferredMediaType == null) continue;
        final extension = imagePath.substring(imagePath.lastIndexOf('.') + 1).toLowerCase();
        final declaredMediaType = overrideImageTypes[imagePath] ?? defaultImageTypes[extension];
        if (declaredMediaType == null || declaredMediaType != inferredMediaType) {
          throw FormatException('DOCX content type does not match its embedded image part: $imagePath');
        }
        final asset = imageAssetsByPath[imagePath] ?? _readOfficeImageAsset(
          archive,
          imagePath,
          assetId: 'docx-image-${(assets.length + 1).toString().padLeft(3, '0')}',
          altText: imageAltByRelationship[id] ?? '',
          alreadyImportedBytes: totalImageBytes,
        );
        if (asset != null) {
          imageAssetsByPath[imagePath] = asset;
          imageRelationships[id] = asset;
          if (!assets.contains(asset)) {
            assets.add(asset);
            totalImageBytes += asset.bytes.length;
          }
        }
      }
    }

    final metadata = _officeMetadataMap(archive, 'docProps/core.xml');
    final customProperties = _officeXml(archive, 'docProps/custom.xml', required: false);
    if (customProperties.isNotEmpty) {
      final customDocument = XmlDocument.parse(customProperties);
      for (final property in customDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'property')) {
        final key = _officeAttribute(property, 'name').toLowerCase();
        final value = property.innerText.trim();
        if (key.isNotEmpty && value.isNotEmpty) metadata[key] = value;
      }
    }
    final title = metadata['title'] ?? '';
    final author = metadata['creator'] ?? '';
    final language = metadata['language']?.isNotEmpty == true
        ? metadata['language']!
        : _officeLanguage(archive, 'word/styles.xml');
    final description = metadata['description'] ?? '';
    final publisher = metadata['publisher'] ?? '';
    final subjects = _splitMetadataSubjects([
      metadata['subject'] ?? '',
      metadata['keywords'] ?? '',
    ]);
    final identifier = metadata['identifier'] ?? '';
    final date = _firstMetadataValue(metadata, ['created', 'date', 'modified']);
    final rights = metadata['rights'] ?? '';
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }
    for (final paragraph in body.descendants.whereType<XmlElement>().where((e) => e.name.local == 'p')) {
      final styleElements = paragraph.descendants.whereType<XmlElement>()
          .where((e) => e.name.local == 'pStyle').toList(growable: false);
      final style = styleElements.isEmpty ? '' : _officeAttribute(styleElements.first, 'val');
      final headingMatch = RegExp(r'^Heading\s*([1-9])$', caseSensitive: false).firstMatch(style);
      final isHeading = style.toLowerCase() == 'title' || headingMatch != null;
      final value = _wordParagraphText(
        paragraph,
        imageRelationships: imageRelationships,
      ).replaceAll('\u00a0', ' ').trim();
      if (isHeading) {
        flushSection();
        sectionTitle = value;
        sectionLevel = headingMatch == null ? 1 : int.parse(headingMatch.group(1)!);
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
    if (paragraphs.isEmpty && sections.isEmpty) {
      throw const FormatException('DOCX не содержит читаемых абзацев или заголовков.');
    }
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  String _odtParagraphText(
    XmlNode node, {
    Map<String, BookAsset> imageAssetsByHref = const <String, BookAsset>{},
  }) {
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
      case 'image':
        final href = _officeAttribute(node, 'href');
        return imageAssetsByHref[href]?.marker ?? '';
      case 'frame':
        for (final image in node.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'image')) {
          final href = _officeAttribute(image, 'href');
          final asset = imageAssetsByHref[href];
          if (asset != null) return asset.marker;
          for (final child in node.descendants.whereType<XmlElement>()) {
            if (child.name.local == 'title' || child.name.local == 'desc') {
              final alt = child.innerText.trim();
              if (alt.isNotEmpty) return '[Изображение: $alt]';
            }
          }
        }
        return '';
      default:
        return node.children
            .map((child) => _odtParagraphText(child, imageAssetsByHref: imageAssetsByHref))
            .join();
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
    final manifestXml = _officeXml(archive, 'META-INF/manifest.xml', required: false);
    final manifestMediaTypes = <String, String>{};
    if (manifestXml.isNotEmpty) {
      final manifestDocument = XmlDocument.parse(manifestXml);
      for (final entry in manifestDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'file-entry')) {
        final fullPath = _officeAttribute(entry, 'full-path');
        final mediaType = _officeAttribute(entry, 'media-type');
        if (fullPath.isNotEmpty && mediaType.isNotEmpty) {
          final previous = manifestMediaTypes[fullPath];
          if (previous != null && previous != mediaType) {
            throw FormatException('ODT manifest assigns conflicting media types to $fullPath.');
          }
          manifestMediaTypes[fullPath] = mediaType;
        }
      }
    }
    final document = XmlDocument.parse(_officeXml(archive, 'content.xml'));
    final imageAltByHref = <String, String>{};
    for (final frame in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'frame')) {
      XmlElement? image;
      for (final descendant in frame.descendants.whereType<XmlElement>()) {
        if (descendant.name.local == 'image') {
          image = descendant;
          break;
        }
      }
      if (image == null) continue;
      final href = _officeAttribute(image, 'href');
      if (href.isEmpty) continue;
      for (final description in frame.descendants.whereType<XmlElement>()) {
        if (description.name.local == 'title' || description.name.local == 'desc') {
          final alt = description.innerText.trim();
          if (alt.isNotEmpty) {
            imageAltByHref[href] = alt;
            break;
          }
        }
      }
    }
    final assets = <BookAsset>[];
    final imageAssetsByHref = <String, BookAsset>{};
    final pathAssets = <String, BookAsset>{};
    var totalImageBytes = 0;
    for (final image in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'image')) {
      final href = _officeAttribute(image, 'href');
      if (href.isEmpty || imageAssetsByHref.containsKey(href)) continue;
      final uri = Uri.tryParse(href);
      if (uri != null && (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/'))) {
        continue;
      }
      final imagePath = _resolveEpubPath('content.xml', href);
      final expectedMediaType = manifestMediaTypes[imagePath];
      final asset = pathAssets[imagePath] ?? _readOfficeImageAsset(
        archive,
        imagePath,
        assetId: 'odt-image-${(assets.length + 1).toString().padLeft(3, '0')}',
        altText: imageAltByHref[href] ?? '',
        alreadyImportedBytes: totalImageBytes,
        expectedMediaType: expectedMediaType,
      );
      if (asset != null) {
        pathAssets[imagePath] = asset;
        imageAssetsByHref[href] = asset;
        if (!assets.contains(asset)) {
          assets.add(asset);
          totalImageBytes += asset.bytes.length;
        }
      }
    }
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local != 'h' && element.name.local != 'p') continue;
      final value = _odtParagraphText(
        element,
        imageAssetsByHref: imageAssetsByHref,
      ).replaceAll('\u00a0', ' ').trim();
      if (value.isEmpty) continue;
      if (element.name.local == 'h') {
        flushSection();
        sectionTitle = value;
        final outlineLevel = int.tryParse(_officeAttribute(element, 'outline-level')) ?? 1;
        sectionLevel = outlineLevel.clamp(1, 9).toInt();
        sectionParagraphs = <String>[];
      } else {
        paragraphs.add(value);
        sectionParagraphs.add(value);
      }
    }
    flushSection();
    if (paragraphs.isEmpty && sections.isEmpty) {
      throw const FormatException('ODT не содержит читаемых абзацев или заголовков.');
    }
    final metadata = _officeMetadataMap(archive, 'meta.xml');
    final title = metadata['title'] ?? '';
    final author = metadata['initial-creator'] ?? '';
    final language = metadata['language'] ?? '';
    final description = metadata['description'] ?? '';
    final publisher = metadata['publisher'] ?? '';
    final subjects = _splitMetadataSubjects([
      metadata['subject'] ?? '',
      metadata['keywords'] ?? '',
    ]);
    final identifier = metadata['identifier'] ?? '';
    final date = _firstMetadataValue(metadata, ['date', 'creation-date', 'created']);
    final rights = metadata['rights'] ?? '';
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  BookContent _parseMarkdown(String text, String fileName) {
    final document = md.Document(extensionSet: md.ExtensionSet.gitHubFlavored);
    final nodes = document.parse(text);
    String plainText(md.Node node, {bool skipNestedLists = false}) {
      if (node is md.Element) {
        if (node.tag == 'img') return node.attributes['alt'] ?? '';
        if (node.tag == 'br') return '\\n';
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
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
      sectionTitle = '';
      sectionLevel = 1;
      sectionParagraphs = <String>[];
    }
    void collect(md.Node node) {
      if (node is! md.Element) return;
      final tag = node.tag;
      final headingMatch = RegExp(r'^h([1-6])$').firstMatch(tag);
      if (headingMatch != null) {
        final headingLevel = int.parse(headingMatch.group(1)!);
        final heading = plainText(node).trim();
        if (tag == 'h1' && !titleFound) {
          if (heading.isNotEmpty) {
            title = heading;
            titleFound = true;
          }
          return;
        }
        flushSection();
        sectionTitle = heading;
        sectionLevel = (headingLevel - 1).clamp(1, 5).toInt();
        return;
      }
      if (tag == 'li') {
        addParagraph(plainText(node, skipNestedLists: true).trim());
        for (final child in node.children ?? const <md.Node>[]) {
          if (child is md.Element && (child.tag == 'ul' || child.tag == 'ol')) {
            collect(child);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'pre') {
        final blockText = plainText(node);
        addParagraph((tag == 'pre' ? _decodeMarkdownEntities(blockText) : blockText).trim());
        return;
      }
      if (tag == 'tr') {
        final cells = (node.children ?? const <md.Node>[])
            .whereType<md.Element>()
            .where((child) => child.tag == 'th' || child.tag == 'td')
            .map((cell) => plainText(cell).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) addParagraph(cells.join(' | '));
        return;
      }
      for (final child in node.children ?? const <md.Node>[]) {
        collect(child);
      }
    }

    for (final node in nodes) {
      collect(node);
    }
    flushSection();
    return BookContent(title: title, author: '', paragraphs: paragraphs, sections: sections);
  }

  BookContent _parseHtml(String text, String fileName) {
    final document = html_parser.parse(text);
    final forbidden = <String>{
      'script', 'style', 'noscript', 'template', 'iframe', 'frame',
      'object', 'embed', 'svg', 'math', 'canvas',
    };
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsByDataUri = <String, BookAsset>{};
    var totalImageAssetBytes = 0;

    BookAsset? inlineDataImage(String source, String altText) {
      final cacheKey = '$source|$altText';
      final existing = assetsByDataUri[cacheKey];
      if (existing != null) return existing;
      final match = RegExp(
        r'^data:(image/(?:png|jpeg|gif|webp));base64,([A-Za-z0-9+/]*={0,2})$',
        caseSensitive: false,
      ).firstMatch(source);
      if (match == null) return null;
      final mediaType = match.group(1)!.toLowerCase();
      final encoded = match.group(2)!;
      if (encoded.isEmpty || encoded.length > ((_maxEpubEntryBytes * 4) ~/ 3) + 8) {
        return null;
      }
      late final Uint8List bytes;
      try {
        bytes = Uint8List.fromList(base64.decode(encoded));
      } on FormatException {
        return null;
      }
      if (bytes.isEmpty ||
          bytes.length > _maxEpubEntryBytes ||
          bytes.length > _maxEpubImageAssetsBytes - totalImageAssetBytes ||
          !_officeImageSignatureMatches(bytes, mediaType)) {
        return null;
      }
      final dimensions = _officeRasterDimensions(bytes, mediaType);
      if (dimensions == null || dimensions[0] * dimensions[1] > _maxImagePixels) {
        return null;
      }
      // A matching signature and plausible header are not sufficient: reject
      // truncated or otherwise undecodable payloads before retaining them.
      try {
        final decoded = img.decodeImage(bytes);
        if (decoded == null ||
            decoded.width != dimensions[0] ||
            decoded.height != dimensions[1]) {
          return null;
        }
      } on Object {
        return null;
      }
      final id = 'html-image-${(assets.length + 1).toString().padLeft(3, '0')}';
      final asset = BookAsset(
        id: id,
        marker: '\uE000EINKXT_ASSET:$id\uE001',
        mediaType: mediaType,
        bytes: bytes,
        altText: altText,
      );
      assets.add(asset);
      assetsByDataUri[cacheKey] = asset;
      totalImageAssetBytes += bytes.length;
      return asset;
    }

    String? safeHtmlHref(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) {
        return null;
      }
      final uri = Uri.tryParse(href);
      if (uri == null) return null;
      if (uri.hasScheme) {
        final scheme = uri.scheme.toLowerCase();
        if (scheme == 'http' || scheme == 'https') {
          if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
          return uri.toString();
        }
        if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
        return null;
      }
      return null;
    }

    String plainText(html_dom.Node node, {bool skipNestedLists = false, int depth = 0}) {
      if (depth > 256) {
        throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      }
      if (node is html_dom.Element) {
        final tag = node.localName?.toLowerCase() ?? '';
        if (forbidden.contains(tag)) return '';
        if (tag == 'img') {
          final altText = node.attributes['alt']?.trim() ?? '';
          final source = node.attributes['src']?.trim() ?? '';
          return inlineDataImage(source, altText)?.marker ?? altText;
        }
        if (tag == 'a') {
          final label = node.nodes
              .map((child) => plainText(child, skipNestedLists: skipNestedLists, depth: depth + 1))
              .join();
          final href = safeHtmlHref(node.attributes['href'] ?? '');
          if (href == null || label.trim().isEmpty) return label;
          final id = 'html-link-${(links.length + 1).toString().padLeft(3, '0')}';
          final link = BookLink(
            id: id,
            marker: '\\uE000EINKXT_LINK:$id\\uE001',
            href: href,
            label: label,
          );
          links.add(link);
          return link.marker;
        }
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
    if (language.isEmpty) language = metaContent('name', 'language');
    final description = [
      metaContent('name', 'description'),
      metaContent('name', 'dc.description'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final publisher = [
      metaContent('name', 'publisher'),
      metaContent('name', 'dc.publisher'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final subjects = _splitMetadataSubjects([
      metaContent('name', 'keywords'),
      metaContent('name', 'subject'),
      metaContent('name', 'dc.subject'),
    ]);
    final identifier = [
      metaContent('name', 'identifier'),
      metaContent('name', 'dc.identifier'),
      metaContent('property', 'dc:identifier'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final date = [
      metaContent('name', 'date'),
      metaContent('name', 'dc.date'),
      metaContent('name', 'dcterms.date'),
      metaContent('property', 'article:published_time'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final rights = [
      metaContent('name', 'rights'),
      metaContent('name', 'dc.rights'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }

    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }

    void collect(
      html_dom.Node node, {
      int depth = 0,
      int listDepth = 0,
      bool orderedList = false,
      String orderedListType = '1',
      int itemIndex = 1,
    }) {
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
        sectionLevel = int.parse(tag.substring(1));
        sectionParagraphs = <String>[];
        return;
      }
      if (tag == 'img') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'ul' || tag == 'ol') {
        final items = node.children
            .where((element) => element.localName == 'li')
            .toList(growable: false);
        final reversed = tag == 'ol' && node.attributes.containsKey('reversed');
        final listType = tag == 'ol' ? node.attributes['type'] ?? '1' : '1';
        var index = int.tryParse(node.attributes['start'] ?? '') ??
            (reversed ? items.length : 1);
        for (final child in items) {
          final explicitValue = tag == 'ol'
              ? int.tryParse(child.attributes['value'] ?? '')
              : null;
          final itemNumber = explicitValue ?? index;
          collect(
            child,
            depth: depth + 1,
            listDepth: listDepth + 1,
            orderedList: tag == 'ol',
            orderedListType: listType,
            itemIndex: itemNumber,
          );
          index = itemNumber + (reversed ? -1 : 1);
        }
        return;
      }
      if (tag == 'li') {
        final value = plainText(node, skipNestedLists: true, depth: depth).trim();
        if (value.isNotEmpty) {
          final indent = List<String>.filled(listDepth - 1, '    ').join();
          final marker = orderedList ? _orderedListMarker(itemIndex, orderedListType) : '- ';
          addParagraph('$indent$marker$value');
        }
        for (final child in node.children.where(
          (element) => element.localName == 'ul' || element.localName == 'ol',
        )) {
          collect(child, depth: depth + 1, listDepth: listDepth);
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
        collect(child, depth: depth + 1, listDepth: listDepth);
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
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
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
    XmlElement? publishInfo;
    XmlElement? documentInfo;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'publish-info') publishInfo ??= element;
      if (element.name.local == 'document-info') documentInfo ??= element;
    }
    final description = childText(titleInfo, 'annotation');
    final keywordText = childText(titleInfo, 'keywords');
    final subjects = keywordText
        .split(RegExp(r'[,;]'))
        .map((value) => value.trim())
        .where((value) => value.isNotEmpty)
        .toSet()
        .toList(growable: false);
    final publisher = childText(publishInfo, 'publisher');
    final identifier = childText(documentInfo, 'id').isNotEmpty
        ? childText(documentInfo, 'id')
        : childText(publishInfo, 'isbn');
    final date = childText(titleInfo, 'date');
    var rights = childText(titleInfo, 'copyright');
    if (rights.isEmpty) {
      for (final customInfo in titleInfo?.childElements ?? const <XmlElement>[]) {
        if (customInfo.name.local == 'custom-info' &&
            customInfo.getAttribute('info-type') == 'rights') {
          rights = customInfo.innerText.trim();
          break;
        }
      }
    }
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsById = <String, BookAsset>{};
    var totalImageAssetBytes = 0;
    for (final binary in document.descendants.whereType<XmlElement>()) {
      if (binary.name.local != 'binary') continue;
      final id = binary.getAttribute('id') ?? '';
      final mediaType = (binary.getAttribute('content-type') ?? '').toLowerCase();
      if (id.length > 80 ||
          !RegExp(r'^[A-Za-z_][A-Za-z0-9._-]*$').hasMatch(id) ||
          assetsById.containsKey(id) ||
          !_supportedRasterImageMediaTypes.contains(mediaType)) {
        continue;
      }
      final encoded = binary.innerText.replaceAll(RegExp(r'\s+'), '');
      if (encoded.isEmpty || encoded.length > ((_maxEpubEntryBytes * 4) ~/ 3) + 8) {
        throw const FormatException('FB2 image binary exceeds the supported size limit.');
      }
      try {
        final bytes = base64.decode(encoded);
        if (bytes.isEmpty || bytes.length > _maxEpubEntryBytes ||
            bytes.length > _maxEpubImageAssetsBytes - totalImageAssetBytes) {
          continue;
        }
        final assetId = 'fb2-image-${(assets.length + 1).toString().padLeft(3, '0')}';
        final asset = BookAsset(
          id: assetId,
          marker: '\uE000EINKXT_ASSET:$assetId\uE001',
          mediaType: mediaType,
          bytes: Uint8List.fromList(bytes),
          altText: '',
        );
        assets.add(asset);
        assetsById[id] = asset;
        totalImageAssetBytes += bytes.length;
      } on FormatException {
        throw const FormatException('FB2 contains an invalid image binary.');
      }
    }
    String? safeFb2Href(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) return null;
      final uri = Uri.tryParse(href);
      if (uri == null || !uri.hasScheme) return null;
      final scheme = uri.scheme.toLowerCase();
      if (scheme == 'http' || scheme == 'https') {
        if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
        return uri.toString();
      }
      if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
      return null;
    }

    String fb2Inline(XmlNode node) {
      if (node is XmlText) return node.value;
      if (node is! XmlElement) return '';
      if (node.name.local == 'image') {
        String href = '';
        for (final attribute in node.attributes) {
          if (attribute.name.local == 'href') {
            href = attribute.value;
            break;
          }
        }
        final id = href.startsWith('#') ? href.substring(1) : '';
        return assetsById[id]?.marker ?? '';
      }
      if (node.name.local == 'a') {
        final label = node.children.map(fb2Inline).join();
        var href = '';
        for (final attribute in node.attributes) {
          if (attribute.name.local == 'href') {
            href = attribute.value;
            break;
          }
        }
        final safeHref = safeFb2Href(href);
        if (safeHref == null || label.trim().isEmpty) return label;
        final id = 'fb2-link-${(links.length + 1).toString().padLeft(3, '0')}';
        final link = BookLink(
          id: id,
          marker: '\\uE000EINKXT_LINK:$id\\uE001',
          href: safeHref,
          label: label,
        );
        links.add(link);
        return link.marker;
      }
      return node.children.map(fb2Inline).join();
    }
    final body = mainBody ?? fallbackBody;
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    if (body != null) {
      void collectFb2Block(XmlElement element, List<String> destination) {
        if (element.name.local == 'section') return;
        if (element.name.local == 'image') {
          final image = fb2Inline(element);
          if (image.isNotEmpty) {
            destination.add(image);
            if (!identical(destination, paragraphs)) paragraphs.add(image);
          }
          return;
        }
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = fb2Inline(element).trim();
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

      void collectFb2Section(XmlElement section, {int level = 1}) {
        var sectionTitle = '';
        for (final child in section.childElements) {
          if (child.name.local == 'title' && sectionTitle.isEmpty) {
            sectionTitle = fb2Inline(child).trim();
            break;
          }
        }
        var sectionParagraphs = <String>[];
        var firstSegment = true;
        void flushSectionSegment() {
          if ((firstSegment && sectionTitle.isNotEmpty) || sectionParagraphs.isNotEmpty) {
            sections.add(BookSection(
              title: firstSegment ? sectionTitle : '',
              paragraphs: List<String>.unmodifiable(sectionParagraphs),
              level: level.clamp(1, 9).toInt(),
            ));
            firstSegment = false;
            sectionParagraphs = <String>[];
          }
        }

        for (final child in section.childElements) {
          if (child.name.local == 'title') continue;
          if (child.name.local == 'section') {
            // Preserve source reading order while retaining nesting depth.
            flushSectionSegment();
            collectFb2Section(child, level: level + 1);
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
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  String _replaceAssetMarkersWithAlt(String value, List<BookAsset> assets) {
    var result = value;
    for (final asset in assets) {
      result = result.replaceAll(asset.marker, asset.altText);
    }
    return result;
  }

  String _replaceLinkMarkersWithText(
    String value,
    List<BookLink> links,
    List<BookAsset> assets, {
    required bool markdown,
  }) {
    var result = value;
    for (final link in links) {
      final label = _replaceAssetMarkersWithAlt(link.label, assets);
      final replacement = markdown
          ? '[$label](<${link.href}>)'
          : '$label (${link.href})';
      result = result.replaceAll(link.marker, replacement);
    }
    return result;
  }

  BookContent _flattenLinksForOffice(BookContent book) {
    if (book.links.isEmpty) return book;
    String flatten(String value) => _replaceLinkMarkersWithText(
      value, book.links, book.assets, markdown: false,
    );
    return BookContent(
      title: book.title,
      author: book.author,
      paragraphs: book.paragraphs.map(flatten).toList(growable: false),
      language: book.language,
      sections: book.sections.map((section) => BookSection(
        title: flatten(section.title),
        paragraphs: section.paragraphs.map(flatten).toList(growable: false),
        level: section.level,
      )).toList(growable: false),
      assets: book.assets,
      description: book.description,
      publisher: book.publisher,
      subjects: book.subjects,
      identifier: book.identifier,
      date: book.date,
      rights: book.rights,
    );
  }

  String _renderFb2Inline(
    String value,
    List<BookAsset> assets, [
    List<BookLink> links = const <BookLink>[],
  ]) {
    final output = StringBuffer();
    var cursor = 0;
    while (cursor < value.length) {
      BookAsset? nextAsset;
      BookLink? nextLink;
      var nextIndex = -1;
      for (final asset in assets) {
        final index = value.indexOf(asset.marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextAsset = asset;
          nextLink = null;
        }
      }
      for (final link in links) {
        final index = value.indexOf(link.marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextAsset = null;
          nextLink = link;
        }
      }
      if (nextIndex < 0) {
        output.write(_escapeXml(value.substring(cursor)));
        break;
      }
      output.write(_escapeXml(value.substring(cursor, nextIndex)));
      if (nextAsset != null) {
        output.write('<image l:href="#${_escapeXml(nextAsset.id)}"/>');
        cursor = nextIndex + nextAsset.marker.length;
      } else if (nextLink != null) {
        output.write('<a l:href="${_escapeXml(nextLink.href)}">${_renderFb2Inline(nextLink.label, assets)}</a>');
        cursor = nextIndex + nextLink.marker.length;
      }
    }
    return output.toString();
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    String render(String value) => _replaceLinkMarkersWithText(
      _replaceAssetMarkersWithAlt(value, book.assets),
      book.links,
      book.assets,
      markdown: markdown,
    );
    if (book.sections.isEmpty) {
      final paragraphs = book.paragraphs.map(render).join('\n\n');
      return '$title$author$paragraphs\n';
    }
    final content = book.sections.map((section) {
      final heading = section.title.isEmpty
          ? ''
          : '${markdown ? '${List<String>.filled(section.level.clamp(1, 5).toInt() + 1, '#').join()} ' : ''}${render(section.title)}\n\n';
      final paragraphs = section.paragraphs.map(render).join('\n\n');
      return '$heading$paragraphs';
    }).where((value) => value.isNotEmpty).join('\n\n');
    return '$title$author$content\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    String renderHierarchy(List<BookSection> source) {
      final roots = <Map<String, dynamic>>[];
      final stack = <Map<String, dynamic>>[];

      for (final section in source) {
        final level = section.level.clamp(1, 9).toInt();

        // A titleless segment at an existing level is the continuation of
        // that section after one or more nested sections, not a new section.
        Map<String, dynamic>? continuation;
        if (section.title.isEmpty) {
          for (final candidate in stack.reversed) {
            if (candidate['level'] == level) {
              continuation = candidate;
              break;
            }
          }
        }
        if (continuation != null) {
          (continuation['items'] as List<dynamic>).addAll(
            section.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>'),
          );
          continue;
        }

        final heading = section.title.isEmpty
            ? ''
            : '<title><p>${_renderFb2Inline(section.title, book.assets, book.links)}</p></title>';
        final node = <String, dynamic>{
          'level': level,
          'items': <dynamic>[
            if (heading.isNotEmpty) heading,
            ...section.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>'),
          ],
        };
        while (stack.isNotEmpty && (stack.last['level'] as int) >= level) {
          stack.removeLast();
        }
        if (stack.isEmpty) {
          roots.add(node);
        } else {
          (stack.last['items'] as List<dynamic>).add(node);
        }
        stack.add(node);
      }

      String renderNode(Map<String, dynamic> node) {
        final content = (node['items'] as List<dynamic>).map((item) {
          return item is Map<String, dynamic> ? renderNode(item) : item as String;
        }).join();
        return '<section>$content</section>';
      }

      return roots.map(renderNode).join();
    }

    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>').join()}</section>'
        : renderHierarchy(book.sections);
    final binaries = book.assets.map((asset) =>
        '<binary id="${_escapeXml(asset.id)}" content-type="${_escapeXml(asset.mediaType)}">'
        '${base64.encode(asset.bytes)}</binary>').join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    final annotation = book.description.isEmpty
        ? ''
        : '<annotation><p>${_escapeXml(book.description)}</p></annotation>';
    final keywords = book.subjects.isEmpty
        ? ''
        : '<keywords>${_escapeXml(book.subjects.join(', '))}</keywords>';
    final date = book.date.isEmpty ? '' : '<date>${_escapeXml(book.date)}</date>';
    final copyright = book.rights.isEmpty
        ? ''
        : '<custom-info info-type="rights">${_escapeXml(book.rights)}</custom-info>';
    final publishInfo = book.publisher.isEmpty
        ? ''
        : '<publish-info><publisher>${_escapeXml(book.publisher)}</publisher></publish-info>';
    final documentIdentifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title>$annotation$keywords$date$copyright'
        '<lang>${_escapeXml(book.language)}</lang></title-info>$publishInfo'
        '<document-info><id>${_escapeXml(documentIdentifier)}</id><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body>$sections</body>$binaries</FictionBook>';
  }

  String _docxTextRuns(
    String value,
    Map<String, String> imageRelationshipIds,
    Map<String, BookAsset> imagesByMarker,
  ) {
    String renderPlainText(String text) {
      final lines = text.split('\n');
      return lines.asMap().entries.map((line) {
        final parts = line.value.split('\t');
        final content = parts.map((part) =>
            '<w:r><w:t xml:space="preserve">${_escapeXml(part)}</w:t></w:r>'
        ).join('<w:r><w:tab/></w:r>');
        return line.key == 0 ? content : '<w:r><w:br/></w:r>$content';
      }).join();
    }

    String renderImage(String marker, String relationshipId) {
      final asset = imagesByMarker[marker]!;
      final imageIndex = int.tryParse(relationshipId.replaceFirst('rIdImage', '')) ?? 1;
      final fileName = 'image-${imageIndex.toString().padLeft(3, '0')}';
      final extent = _officeImageExtent(asset);
      final width = extent[0];
      final height = extent[1];
      return '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
          '<wp:extent cx="$width" cy="$height"/>'
          '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
          '<wp:docPr id="$imageIndex" name="$fileName" descr="${_escapeXml(asset.altText)}"/>'
          '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
          '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
          '<pic:pic><pic:nvPicPr><pic:cNvPr id="$imageIndex" name="$fileName" descr="${_escapeXml(asset.altText)}"/>'
          '<pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="$relationshipId"/>'
          '<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
          '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="$width" cy="$height"/></a:xfrm>'
          '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
          '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>';
    }

    final output = StringBuffer();
    var cursor = 0;
    while (cursor < value.length) {
      String? nextMarker;
      var nextIndex = -1;
      for (final marker in imageRelationshipIds.keys) {
        final index = value.indexOf(marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextMarker = marker;
        }
      }
      if (nextMarker == null || nextIndex < 0) {
        output.write(renderPlainText(value.substring(cursor)));
        break;
      }
      output.write(renderPlainText(value.substring(cursor, nextIndex)));
      output.write(renderImage(nextMarker, imageRelationshipIds[nextMarker]!));
      cursor = nextIndex + nextMarker.length;
    }
    return output.toString();
  }

  Uint8List _writeDocx(BookContent book) {
    final imageRelationshipIds = <String, String>{};
    final imagesByMarker = <String, BookAsset>{};
    final imageParts = <String, BookAsset>{};
    final imageContentTypes = <String, String>{};
    for (final asset in book.assets) {
      final extension = _officeImageExtension(asset.mediaType);
      if (extension == null || asset.bytes.isEmpty) continue;
      final index = imageParts.length + 1;
      final fileName = 'image-${index.toString().padLeft(3, '0')}.$extension';
      final relationshipId = 'rIdImage$index';
      imageRelationshipIds[asset.marker] = relationshipId;
      imagesByMarker[asset.marker] = asset;
      imageParts[fileName] = asset;
      imageContentTypes[extension] = asset.mediaType;
    }
    String normalizeImageMarkers(String value) {
      var result = value;
      for (final asset in book.assets) {
        if (!imageRelationshipIds.containsKey(asset.marker)) {
          result = result.replaceAll(asset.marker, asset.altText);
        }
      }
      return result;
    }

    final body = StringBuffer();
    void addParagraph(String value, {String style = ''}) {
      final properties = style.isEmpty
          ? ''
          : '<w:pPr><w:pStyle w:val="${_escapeXml(style)}"/></w:pPr>';
      body.write('<w:p>$properties${_docxTextRuns(normalizeImageMarkers(value), imageRelationshipIds, imagesByMarker)}</w:p>');
    }

    if (book.sections.isEmpty) {
      for (final paragraph in book.paragraphs) {
        addParagraph(paragraph);
      }
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          addParagraph(section.title, style: 'Heading${section.level.clamp(1, 9)}');
        }
        for (final paragraph in section.paragraphs) {
          addParagraph(paragraph);
        }
      }
    }
    body.write('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>');

    final subjects = book.subjects.join(', ');
    final document = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<w:body>${body.toString()}</w:body></w:document>';
    final styles = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
      '<w:docDefaults><w:rPrDefault><w:rPr><w:lang w:val="${_escapeXml(book.language)}"/>'
      '</w:rPr></w:rPrDefault></w:docDefaults>'
      '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>',
    );
    for (var level = 1; level <= 9; level++) {
      styles.write('<w:style w:type="paragraph" w:styleId="Heading$level">'
          '<w:name w:val="heading $level"/><w:basedOn w:val="Normal"/>'
          '<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:outlineLvl w:val="${level - 1}"/></w:pPr>'
          '</w:style>');
    }
    styles.write('</w:styles>');
    final core = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<dc:title>${_escapeXml(book.title)}</dc:title>'
        '<dc:creator>${_escapeXml(book.author)}</dc:creator>'
        '<dc:subject>${_escapeXml(subjects)}</dc:subject>'
        '<cp:keywords>${_escapeXml(subjects)}</cp:keywords>'
        '<dc:description>${_escapeXml(book.description)}</dc:description>'
        '<dc:identifier>${_escapeXml(book.identifier)}</dc:identifier>'
        '<dc:language>${_escapeXml(book.language)}</dc:language>'
        '<dcterms:created xsi:type="dcterms:W3CDTF">${_escapeXml(book.date)}</dcterms:created>'
        '<dc:rights>${_escapeXml(book.rights)}</dc:rights>'
        '</cp:coreProperties>';
    final contentTypeDefaults = imageContentTypes.entries.map((entry) =>
        '<Default Extension="${entry.key}" ContentType="${entry.value}"/>').join();
    final archive = Archive();
    archive.add(ArchiveFile.string(
      '[Content_Types].xml',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '$contentTypeDefaults'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
      '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
      '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
      '</Types>',
    ));
    archive.add(ArchiveFile.string(
      '_rels/.rels',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
      '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
      '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/document.xml', document));
    final imageRelationships = imageParts.keys.toList(growable: false).asMap().entries.map((entry) {
      final relationshipId = 'rIdImage${entry.key + 1}';
      return '<Relationship Id="$relationshipId" '
          'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
          'Target="media/${entry.value}"/>';
    }).join();
    archive.add(ArchiveFile.string(
      'word/_rels/document.xml.rels',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
      '$imageRelationships'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/styles.xml', styles.toString()));
    archive.add(ArchiveFile.string('docProps/core.xml', core));
    archive.add(ArchiveFile.string(
      'docProps/custom.xml',
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
      'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
      '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="Publisher">'
      '<vt:lpwstr>${_escapeXml(book.publisher)}</vt:lpwstr></property>'
      '</Properties>',
    ));
    for (final entry in imageParts.entries) {
      archive.add(ArchiveFile('word/media/${entry.key}', entry.value.bytes.length, entry.value.bytes));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  String _odtTextContent(String value) {
    final runes = value.runes.toList(growable: false);
    final output = StringBuffer();
    for (var index = 0; index < runes.length;) {
      final rune = runes[index];
      if (rune == 10) {
        output.write('<text:line-break/>');
        index++;
      } else if (rune == 9) {
        output.write('<text:tab/>');
        index++;
      } else if (rune == 32) {
        var end = index + 1;
        while (end < runes.length && runes[end] == 32) {
          end++;
        }
        final count = end - index;
        output.write(count == 1 ? ' ' : '<text:s text:c="$count"/>');
        index = end;
      } else {
        output.write(_escapeXml(String.fromCharCode(rune)));
        index++;
      }
    }
    return output.toString();
  }

  Uint8List _writeOdt(BookContent book) {
    final imagePaths = <String, String>{};
    final imageParts = <String, BookAsset>{};
    final imageContentTypes = <String, String>{};
    for (final asset in book.assets) {
      final extension = _officeImageExtension(asset.mediaType);
      if (extension == null || asset.bytes.isEmpty) continue;
      final fileName = 'image-${(imageParts.length + 1).toString().padLeft(3, '0')}.$extension';
      final path = 'Pictures/$fileName';
      imagePaths[asset.marker] = path;
      imageParts[path] = asset;
      imageContentTypes[path] = asset.mediaType;
    }

    String renderInline(String value) {
      final output = StringBuffer();
      var cursor = 0;
      while (cursor < value.length) {
        String? nextMarker;
        var nextIndex = -1;
        for (final marker in imagePaths.keys) {
          final index = value.indexOf(marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextMarker = marker;
          }
        }
        if (nextMarker == null || nextIndex < 0) {
          output.write(_odtTextContent(_replaceAssetMarkersWithAlt(
            value.substring(cursor),
            book.assets.where((asset) => !imagePaths.containsKey(asset.marker)).toList(growable: false),
          )));
          break;
        }
        output.write(_odtTextContent(value.substring(cursor, nextIndex)));
        final asset = book.assets.firstWhere((candidate) => candidate.marker == nextMarker);
        final href = imagePaths[nextMarker]!;
        final extent = _officeImageExtent(asset);
        final widthCm = (extent[0] / 360000).toStringAsFixed(2);
        final heightCm = (extent[1] / 360000).toStringAsFixed(2);
        output.write('<draw:frame text:anchor-type="as-char" '
            'svg:width="${widthCm}cm" svg:height="${heightCm}cm">'
            '<svg:title>${_escapeXml(asset.altText)}</svg:title>'
            '<draw:image xlink:href="$href" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/>'
            '</draw:frame>');
        cursor = nextIndex + nextMarker.length;
      }
      return output.toString();
    }

    final content = StringBuffer();
    void addParagraph(String value, {int? headingLevel}) {
      final text = renderInline(value);
      if (headingLevel != null) {
        content.write('<text:h text:outline-level="${headingLevel.clamp(1, 10)}">$text</text:h>');
      } else {
        content.write('<text:p>$text</text:p>');
      }
    }

    if (book.sections.isEmpty) {
      for (final paragraph in book.paragraphs) {
        addParagraph(paragraph);
      }
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          addParagraph(section.title, headingLevel: section.level);
        }
        for (final paragraph in section.paragraphs) {
          addParagraph(paragraph);
        }
      }
    }
    final contentXml = '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'office:version="1.3">'
        '<office:automatic-styles/>'
        '<office:body><office:text>${content.toString()}</office:text></office:body>'
        '</office:document-content>';
    final meta = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<office:document-meta '
      'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
      'xmlns:dc="http://purl.org/dc/elements/1.1/" '
      'xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0" '
      'office:version="1.3"><office:meta>'
      '<dc:title>${_escapeXml(book.title)}</dc:title>'
      '<meta:initial-creator>${_escapeXml(book.author)}</meta:initial-creator>'
      '<dc:language>${_escapeXml(book.language)}</dc:language>'
      '<dc:description>${_escapeXml(book.description)}</dc:description>'
      '<dc:publisher>${_escapeXml(book.publisher)}</dc:publisher>'
      '<dc:subject>${_escapeXml(book.subjects.join(', '))}</dc:subject>',
    );
    for (final subject in book.subjects) {
      meta.write('<meta:keyword>${_escapeXml(subject)}</meta:keyword>');
    }
    meta.write('<dc:identifier>${_escapeXml(book.identifier)}</dc:identifier>'
        '<dc:date>${_escapeXml(book.date)}</dc:date>'
        '<dc:rights>${_escapeXml(book.rights)}</dc:rights>'
        '</office:meta></office:document-meta>');
    final manifestEntries = StringBuffer(
      '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
      '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
      '<manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/>',
    );
    for (final entry in imageContentTypes.entries) {
      manifestEntries.write(
        '<manifest:file-entry manifest:full-path="${entry.key}" manifest:media-type="${entry.value}"/>',
      );
    }
    final manifest = '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest '
        'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" '
        'manifest:version="1.3">${manifestEntries.toString()}</manifest:manifest>';
    final archive = Archive();
    final mime = utf8.encode('application/vnd.oasis.opendocument.text');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/manifest.xml', manifest));
    archive.add(ArchiveFile.string('content.xml', contentXml));
    archive.add(ArchiveFile.string('meta.xml', meta.toString()));
    for (final entry in imageParts.entries) {
      archive.add(ArchiveFile(entry.key, entry.value.bytes.length, entry.value.bytes));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

}
).firstMatch(paragraph);
      if (match == null) {
        flushLists();
        output.write('<p>${renderInline(paragraph).replaceAll('\\n', '<br />')}</p>');
        continue;
      }
      final depth = (match.group(1)!.length / 4).floor();
      final marker = match.group(2)!;
      final text = match.group(3)!;
      final type = '-*+'.contains(marker) ? '-' : markerType(marker);
      final value = type == '-' ? 1 : markerValue(marker, type);

      if (depth == 0 && listStack.isNotEmpty && listStack.first['type'] != type) flushLists();
      if (listStack.isEmpty) {
        listStack.add(<String, dynamic>{'type': type, 'start': value, 'items': <Map<String, dynamic>>[]});
      }
      while (listStack.length > depth + 1) {
        listStack.removeLast();
        if (itemStack.isNotEmpty) itemStack.removeLast();
      }
      while (listStack.length < depth + 1) {
        if (itemStack.isEmpty) break;
        final child = <String, dynamic>{'type': type, 'start': value, 'items': <Map<String, dynamic>>[]};
        (itemStack.last['children'] as List<Map<String, dynamic>>).add(child);
        listStack.add(child);
      }
      if (listStack.isEmpty) {
        listStack.add(<String, dynamic>{'type': type, 'start': value, 'items': <Map<String, dynamic>>[]});
      }
      if (listStack.last['type'] != type) {
        flushLists();
        listStack.add(<String, dynamic>{'type': type, 'start': value, 'items': <Map<String, dynamic>>[]});
      }
      final items = listStack.last['items'] as List<Map<String, dynamic>>;
      final expected = items.isEmpty ? listStack.last['start'] as int : (items.last['expected'] as int) + 1;
      final item = <String, dynamic>{
        'text': text, 'value': value, 'expected': expected,
        'children': <Map<String, dynamic>>[],
      };
      items.add(item);
      if (itemStack.length > depth) itemStack.removeRange(depth, itemStack.length);
      if (itemStack.length == depth) {
        itemStack.add(item);
      } else {
        itemStack[depth] = item;
      }
    }
    flushLists();
    return output.toString();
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
    final identifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    final modified = DateTime.now().toUtc().toIso8601String();
    final creator = book.author.isEmpty ? '' : '<dc:creator>${_escapeXml(book.author)}</dc:creator>';
    final description = book.description.isEmpty
        ? ''
        : '<dc:description>${_escapeXml(book.description)}</dc:description>';
    final publisher = book.publisher.isEmpty
        ? ''
        : '<dc:publisher>${_escapeXml(book.publisher)}</dc:publisher>';
    final subjects = book.subjects.map((subject) =>
        '<dc:subject>${_escapeXml(subject)}</dc:subject>').join();
    final date = book.date.isEmpty ? '' : '<dc:date>${_escapeXml(book.date)}</dc:date>';
    final rights = book.rights.isEmpty ? '' : '<dc:rights>${_escapeXml(book.rights)}</dc:rights>';
    final sections = book.sections.isEmpty
        ? <BookSection>[BookSection(title: '', paragraphs: book.paragraphs)]
        : book.sections;
    const imageExtensions = <String, String>{
      'image/png': 'png',
      'image/jpeg': 'jpg',
      'image/gif': 'gif',
      'image/webp': 'webp',
    };
    final epubAssets = <BookAsset, String>{};
    final assetManifestItems = <String>[];
    for (final asset in book.assets) {
      final extension = imageExtensions[asset.mediaType];
      if (extension == null || asset.bytes.isEmpty) continue;
      final href = 'images/${asset.id}.$extension';
      epubAssets[asset] = href;
      assetManifestItems.add(
        '<item id="${_escapeXml(asset.id)}" href="$href" media-type="${_escapeXml(asset.mediaType)}"/>',
      );
      archive.add(ArchiveFile('EPUB/$href', asset.bytes.length, asset.bytes));
    }
    String renderEpubInline(String value) {
      final output = StringBuffer();
      var cursor = 0;
      while (cursor < value.length) {
        BookAsset? nextAsset;
        BookLink? nextLink;
        var nextIndex = -1;
        for (final asset in epubAssets.keys) {
          final index = value.indexOf(asset.marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextAsset = asset;
            nextLink = null;
          }
        }
        for (final link in book.links) {
          final index = value.indexOf(link.marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextAsset = null;
            nextLink = link;
          }
        }
        if (nextIndex < 0) {
          output.write(_escapeXml(value.substring(cursor)));
          break;
        }
        output.write(_escapeXml(value.substring(cursor, nextIndex)));
        if (nextAsset != null) {
          final href = epubAssets[nextAsset]!;
          output.write('<img src="../$href" alt="${_escapeXml(nextAsset.altText)}" />');
          cursor = nextIndex + nextAsset.marker.length;
        } else if (nextLink != null) {
          output.write('<a href="${_escapeXml(nextLink.href)}">${renderEpubInline(nextLink.label)}</a>');
          cursor = nextIndex + nextLink.marker.length;
        }
      }
      return output.toString();
    }

    final chapterItems = <String>[];
    final spineItems = <String>[];
    final navigationRoots = <Map<String, dynamic>>[];
    final navigationStack = <Map<String, dynamic>>[];
    for (var index = 0; index < sections.length; index++) {
      final section = sections[index];
      final number = (index + 1).toString().padLeft(3, '0');
      final id = 'chapter-$number';
      final href = 'text/$id.xhtml';
      final heading = section.title.isEmpty ? 'Chapter ${index + 1}' : section.title;
      chapterItems.add('<item id="$id" href="$href" media-type="application/xhtml+xml"/>');
      spineItems.add('<itemref idref="$id"/>');
      if (section.title.isNotEmpty) {
        final node = <String, dynamic>{
          'level': section.level.clamp(1, 9).toInt(),
          'href': href,
          'title': heading,
          'children': <Map<String, dynamic>>[],
        };
        while (navigationStack.isNotEmpty &&
            (navigationStack.last['level'] as int) >= (node['level'] as int)) {
          navigationStack.removeLast();
        }
        if (navigationStack.isEmpty) {
          navigationRoots.add(node);
        } else {
          (navigationStack.last['children'] as List<Map<String, dynamic>>).add(node);
        }
        navigationStack.add(node);
      }
      final blocks = section.paragraphs.map((value) =>
          '<p>${renderEpubInline(value).replaceAll('\n', '<br />')}</p>').join();
      final headingLevel = section.level.clamp(1, 6);
      final chapterHeading = section.title.isEmpty ? '' : '<h$headingLevel>${renderEpubInline(section.title)}</h$headingLevel>';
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
        '<dc:title>${_escapeXml(book.title)}</dc:title>$creator$description$publisher$subjects$date$rights'
        '<dc:language>${_escapeXml(book.language.isEmpty ? 'und' : book.language)}</dc:language>'
        '<meta property="dcterms:modified">$modified</meta></metadata>'
        '<manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
        '${chapterItems.join()}${assetManifestItems.join()}<item id="style" href="style.css" media-type="text/css"/></manifest>'
        '<spine>${spineItems.join()}</spine></package>'));
    String renderNavigationNode(Map<String, dynamic> node) {
      final children = (node['children'] as List<Map<String, dynamic>>)
          .map(renderNavigationNode)
          .join();
      final nested = children.isEmpty ? '' : '<ol>$children</ol>';
      return '<li><a href="${node['href']}">${_escapeXml(node['title'] as String)}</a>$nested</li>';
    }
    final navigationItems = navigationRoots.map(renderNavigationNode).join();
    archive.add(ArchiveFile.string('EPUB/nav.xhtml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
        '<head><title>Contents</title></head><body><nav epub:type="toc" id="toc">'
        '<h1>Contents</h1><ol>$navigationItems'
        '</ol></nav></body></html>'));
    archive.add(ArchiveFile.string('EPUB/style.css',
        'body { line-height: 1.5; margin: 5%; } p { text-indent: 1.2em; } h1 { text-align: center; } img { max-width: 100%; height: auto; }'));
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  Archive _decodeOfficeArchive(Uint8List bytes, String format) {
    if (bytes.isEmpty || bytes.length > _maxEpubInputBytes) {
      throw FormatException('$format: размер файла пуст или превышает лимит 128 МиБ.');
    }
    _preflightZipArchive(bytes, format);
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

  List<String> _splitMetadataSubjects(Iterable<String> values) => values
      .expand((value) => value.split(RegExp(r'[,;]')))
      .map((value) => value.trim())
      .where((value) => value.isNotEmpty)
      .toSet()
      .toList(growable: false);

  String _firstMetadataValue(Map<String, String> values, List<String> keys) {
    for (final key in keys) {
      final value = values[key]?.trim() ?? '';
      if (value.isNotEmpty) return value;
    }
    return '';
  }

  Map<String, String> _officeMetadataMap(Archive archive, String path) {
    final xml = _officeXml(archive, path, required: false);
    if (xml.isEmpty) return const <String, String>{};
    final document = XmlDocument.parse(xml);
    final values = <String, String>{};
    for (final element in document.descendants.whereType<XmlElement>()) {
      final value = element.innerText.trim();
      if (value.isEmpty) continue;
      final key = element.name.local;
      if (key == 'subject' || key == 'keyword') {
        final normalizedKey = key == 'keyword' ? 'keywords' : key;
        values.update(
          normalizedKey,
          (existing) => '$existing, $value',
          ifAbsent: () => value,
        );
      } else {
        values.putIfAbsent(key, () => value);
      }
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

  static const _officeImageTypes = <String, String>{
    'png': 'image/png',
    'jpg': 'image/jpeg',
    'jpeg': 'image/jpeg',
    'gif': 'image/gif',
    'webp': 'image/webp',
  };

  String? _officeImageMediaType(String path) {
    final dot = path.lastIndexOf('.');
    if (dot < 0 || dot == path.length - 1) return null;
    return _officeImageTypes[path.substring(dot + 1).toLowerCase()];
  }

  String? _officeImageExtension(String mediaType) => switch (mediaType) {
    'image/png' => 'png',
    'image/jpeg' => 'jpg',
    'image/gif' => 'gif',
    'image/webp' => 'webp',
    _ => null,
  };

  bool _officeImageSignatureMatches(Uint8List bytes, String mediaType) {
    switch (mediaType) {
      case 'image/png':
        const signature = <int>[0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A];
        if (bytes.length < signature.length) return false;
        for (var index = 0; index < signature.length; index++) {
          if (bytes[index] != signature[index]) return false;
        }
        return true;
      case 'image/jpeg':
        return bytes.length >= 3 &&
            bytes[0] == 0xFF && bytes[1] == 0xD8 && bytes[2] == 0xFF;
      case 'image/gif':
        if (bytes.length < 6) return false;
        final header = String.fromCharCodes(bytes.sublist(0, 6));
        return header == 'GIF87a' || header == 'GIF89a';
      case 'image/webp':
        if (bytes.length < 12) return false;
        return String.fromCharCodes(bytes.sublist(0, 4)) == 'RIFF' &&
            String.fromCharCodes(bytes.sublist(8, 12)) == 'WEBP';
      default:
        return false;
    }
  }

  List<int>? _officeRasterDimensions(Uint8List bytes, String mediaType) {
    int u16be(int offset) => (bytes[offset] << 8) | bytes[offset + 1];
    int u24le(int offset) =>
        bytes[offset] | (bytes[offset + 1] << 8) | (bytes[offset + 2] << 16);
    int u32be(int offset) =>
        (bytes[offset] << 24) | (bytes[offset + 1] << 16) |
        (bytes[offset + 2] << 8) | bytes[offset + 3];

    var width = 0;
    var height = 0;
    switch (mediaType) {
      case 'image/png':
        if (bytes.length >= 24 &&
            String.fromCharCodes(bytes.sublist(12, 16)) == 'IHDR') {
          width = u32be(16);
          height = u32be(20);
        }
      case 'image/jpeg':
        var offset = 2;
        const frameMarkers = <int>{
          0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
        };
        while (offset + 3 < bytes.length) {
          if (bytes[offset] != 0xFF) {
            offset++;
            continue;
          }
          while (offset < bytes.length && bytes[offset] == 0xFF) {
            offset++;
          }
          if (offset >= bytes.length) break;
          final marker = bytes[offset++];
          if (marker == 0xD8 || marker == 0xD9 || marker == 0x01 ||
              (marker >= 0xD0 && marker <= 0xD7)) {
            continue;
          }
          if (offset + 2 > bytes.length) break;
          final segmentLength = u16be(offset);
          if (segmentLength < 2 || offset + segmentLength > bytes.length) break;
          if (frameMarkers.contains(marker) && segmentLength >= 7) {
            height = u16be(offset + 3);
            width = u16be(offset + 5);
            break;
          }
          offset += segmentLength;
        }
      case 'image/gif':
        if (bytes.length >= 10) {
          width = bytes[6] | (bytes[7] << 8);
          height = bytes[8] | (bytes[9] << 8);
        }
      case 'image/webp':
        if (bytes.length >= 30) {
          final chunkType = String.fromCharCodes(bytes.sublist(12, 16));
          if (chunkType == 'VP8X') {
            width = u24le(24) + 1;
            height = u24le(27) + 1;
          } else if (chunkType == 'VP8L' && bytes[20] == 0x2F) {
            final packed = bytes[21] |
                (bytes[22] << 8) |
                (bytes[23] << 16) |
                (bytes[24] << 24);
            width = (packed & 0x3FFF) + 1;
            height = ((packed >> 14) & 0x3FFF) + 1;
          } else if (chunkType == 'VP8 ' &&
              bytes[23] == 0x9D && bytes[24] == 0x01 && bytes[25] == 0x2A) {
            width = (bytes[26] | (bytes[27] << 8)) & 0x3FFF;
            height = (bytes[28] | (bytes[29] << 8)) & 0x3FFF;
          }
        }
    }
    if (width <= 0 || height <= 0) return null;
    return <int>[width, height];
  }

  List<int> _officeImageExtent(BookAsset asset) {
    const maxWidth = 1440000; // 4 cm in EMUs.
    const maxHeight = 1080000; // 3 cm in EMUs.
    final dimensions = _officeRasterDimensions(asset.bytes, asset.mediaType);
    if (dimensions == null) return <int>[maxWidth, maxHeight];
    final width = dimensions[0];
    final height = dimensions[1];
    final scaleByWidth = maxWidth / width;
    final scaleByHeight = maxHeight / height;
    final scale = scaleByWidth < scaleByHeight ? scaleByWidth : scaleByHeight;
    return <int>[
      (width * scale).round().clamp(1, maxWidth).toInt(),
      (height * scale).round().clamp(1, maxHeight).toInt(),
    ];
  }

  BookAsset? _readOfficeImageAsset(
    Archive archive,
    String path, {
    required String assetId,
    required String altText,
    int alreadyImportedBytes = 0,
    String? expectedMediaType,
  }) {
    final mediaType = _officeImageMediaType(path);
    if (mediaType == null) return null;
    if (expectedMediaType != null && expectedMediaType.isNotEmpty &&
        expectedMediaType != mediaType) {
      throw FormatException('Office image media type does not match its file extension: $path');
    }
    final file = archive.find(path);
    if (file == null || !file.isFile) return null;
    if (file.isSymbolicLink) {
      throw FormatException('Office image references a symbolic link: $path');
    }
    if (file.size <= 0 || file.size > _maxEpubEntryBytes ||
        file.size > _maxEpubImageAssetsBytes - alreadyImportedBytes) {
      throw FormatException('Office image exceeds the supported image-resource limit: $path');
    }
    final bytes = file.content;
    if (bytes.length != file.size) {
      throw FormatException('Office image size does not match its ZIP directory entry: $path');
    }
    if (!_officeImageSignatureMatches(bytes, mediaType)) {
      throw FormatException('Office image bytes do not match the declared raster media type: $path');
    }
    if (_officeRasterDimensions(bytes, mediaType) == null) {
      throw FormatException('Office raster image has no valid dimensions: $path');
    }
    file.clear();
    return BookAsset(
      id: assetId,
      marker: '\uE000EINKXT_ASSET:$assetId\uE001',
      mediaType: mediaType,
      bytes: Uint8List.fromList(bytes),
      altText: altText,
    );
  }

  String _wordParagraphText(
    XmlNode node, {
    Map<String, BookAsset> imageRelationships = const <String, BookAsset>{},
  }) {
    if (node is! XmlElement) return '';
    final tag = node.name.local;
    if (tag == 'del' || tag == 'instrText' || tag == 'fldChar') return '';
    if (tag == 't' || tag == 'delText') return node.innerText;
    if (tag == 'tab') return '\t';
    if (tag == 'br' || tag == 'cr') return '\n';
    if (tag == 'drawing' || tag == 'pict') {
      String alt = '';
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr' || element.name.local == 'cNvPr') {
          final description = _officeAttribute(element, 'descr');
          final title = _officeAttribute(element, 'title');
          if (description.isNotEmpty) {
            alt = description;
            break;
          }
          if (alt.isEmpty && title.isNotEmpty) alt = title;
        }
      }
      for (final element in node.descendants.whereType<XmlElement>()) {
        if (element.name.local != 'blip' && element.name.local != 'imagedata') continue;
        final relationshipId = _officeAttribute(element, 'embed').isNotEmpty
            ? _officeAttribute(element, 'embed')
            : _officeAttribute(element, 'id');
        final asset = imageRelationships[relationshipId];
        if (asset != null) return asset.marker;
      }
      return alt.isEmpty ? '' : '[Изображение: $alt]';
    }
    return node.children
        .map((child) => _wordParagraphText(child, imageRelationships: imageRelationships))
        .join();
  }

  BookContent _parseDocx(Uint8List bytes, String fileName) {
    final archive = _decodeOfficeArchive(bytes, 'DOCX');
    final contentTypesDocument = XmlDocument.parse(_officeXml(archive, '[Content_Types].xml'));
    final defaultImageTypes = <String, String>{};
    final overrideImageTypes = <String, String>{};
    for (final entry in contentTypesDocument.descendants.whereType<XmlElement>()) {
      final contentType = _officeAttribute(entry, 'ContentType');
      if (!contentType.startsWith('image/')) continue;
      if (entry.name.local == 'Default') {
        final extension = _officeAttribute(entry, 'Extension').toLowerCase();
        if (extension.isNotEmpty) {
          final previous = defaultImageTypes[extension];
          if (previous != null && previous != contentType) {
            throw FormatException('DOCX declares conflicting content types for .$extension images.');
          }
          defaultImageTypes[extension] = contentType;
        }
      } else if (entry.name.local == 'Override') {
        var partName = _officeAttribute(entry, 'PartName');
        if (partName.startsWith('/')) partName = partName.substring(1);
        try {
          partName = Uri.decodeComponent(partName);
        } on FormatException {
          throw FormatException('DOCX declares an invalid image content-type part name: $partName');
        }
        if (partName.isNotEmpty) {
          final previous = overrideImageTypes[partName];
          if (previous != null && previous != contentType) {
            throw FormatException('DOCX declares conflicting content types for $partName.');
          }
          overrideImageTypes[partName] = contentType;
        }
      }
    }
    final document = XmlDocument.parse(_officeXml(archive, 'word/document.xml'));
    XmlElement? body;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'body') { body = element; break; }
    }
    if (body == null) throw const FormatException('DOCX не содержит w:body.');

    final imageAltByRelationship = <String, String>{};
    for (final drawing in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'drawing' || element.name.local == 'pict')) {
      var alt = '';
      for (final element in drawing.descendants.whereType<XmlElement>()) {
        if (element.name.local == 'docPr' || element.name.local == 'cNvPr') {
          final description = _officeAttribute(element, 'descr');
          final title = _officeAttribute(element, 'title');
          if (description.isNotEmpty) {
            alt = description;
            break;
          }
          if (alt.isEmpty && title.isNotEmpty) alt = title;
        }
      }
      if (alt.isEmpty) continue;
      for (final blip in drawing.descendants.whereType<XmlElement>()) {
        if (blip.name.local != 'blip' && blip.name.local != 'imagedata') continue;
        final relationshipId = _officeAttribute(blip, 'embed').isNotEmpty
            ? _officeAttribute(blip, 'embed')
            : _officeAttribute(blip, 'id');
        if (relationshipId.isNotEmpty) imageAltByRelationship[relationshipId] = alt;
      }
    }

    final assets = <BookAsset>[];
    final imageRelationships = <String, BookAsset>{};
    final imageAssetsByPath = <String, BookAsset>{};
    var totalImageBytes = 0;
    final relationshipXml = _officeXml(
      archive,
      'word/_rels/document.xml.rels',
      required: false,
    );
    if (relationshipXml.isNotEmpty) {
      final relationships = XmlDocument.parse(relationshipXml);
      final seenRelationshipIds = <String>{};
      for (final relationship in relationships.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'Relationship')) {
        final id = _officeAttribute(relationship, 'Id');
        if (id.isNotEmpty && !seenRelationshipIds.add(id)) {
          throw FormatException('DOCX contains duplicate relationship identifier: $id');
        }
        final type = _officeAttribute(relationship, 'Type');
        if (!type.endsWith('/image')) continue;
        final target = _officeAttribute(relationship, 'Target');
        final targetMode = _officeAttribute(relationship, 'TargetMode').toLowerCase();
        if (id.isEmpty || target.isEmpty || targetMode == 'external') continue;
        final uri = Uri.tryParse(target);
        if (uri != null && (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/'))) {
          continue;
        }
        final imagePath = _resolveEpubPath('word/document.xml', target);
        final inferredMediaType = _officeImageMediaType(imagePath);
        if (inferredMediaType == null) continue;
        final extension = imagePath.substring(imagePath.lastIndexOf('.') + 1).toLowerCase();
        final declaredMediaType = overrideImageTypes[imagePath] ?? defaultImageTypes[extension];
        if (declaredMediaType == null || declaredMediaType != inferredMediaType) {
          throw FormatException('DOCX content type does not match its embedded image part: $imagePath');
        }
        final asset = imageAssetsByPath[imagePath] ?? _readOfficeImageAsset(
          archive,
          imagePath,
          assetId: 'docx-image-${(assets.length + 1).toString().padLeft(3, '0')}',
          altText: imageAltByRelationship[id] ?? '',
          alreadyImportedBytes: totalImageBytes,
        );
        if (asset != null) {
          imageAssetsByPath[imagePath] = asset;
          imageRelationships[id] = asset;
          if (!assets.contains(asset)) {
            assets.add(asset);
            totalImageBytes += asset.bytes.length;
          }
        }
      }
    }

    final metadata = _officeMetadataMap(archive, 'docProps/core.xml');
    final customProperties = _officeXml(archive, 'docProps/custom.xml', required: false);
    if (customProperties.isNotEmpty) {
      final customDocument = XmlDocument.parse(customProperties);
      for (final property in customDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'property')) {
        final key = _officeAttribute(property, 'name').toLowerCase();
        final value = property.innerText.trim();
        if (key.isNotEmpty && value.isNotEmpty) metadata[key] = value;
      }
    }
    final title = metadata['title'] ?? '';
    final author = metadata['creator'] ?? '';
    final language = metadata['language']?.isNotEmpty == true
        ? metadata['language']!
        : _officeLanguage(archive, 'word/styles.xml');
    final description = metadata['description'] ?? '';
    final publisher = metadata['publisher'] ?? '';
    final subjects = _splitMetadataSubjects([
      metadata['subject'] ?? '',
      metadata['keywords'] ?? '',
    ]);
    final identifier = metadata['identifier'] ?? '';
    final date = _firstMetadataValue(metadata, ['created', 'date', 'modified']);
    final rights = metadata['rights'] ?? '';
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }
    for (final paragraph in body.descendants.whereType<XmlElement>().where((e) => e.name.local == 'p')) {
      final styleElements = paragraph.descendants.whereType<XmlElement>()
          .where((e) => e.name.local == 'pStyle').toList(growable: false);
      final style = styleElements.isEmpty ? '' : _officeAttribute(styleElements.first, 'val');
      final headingMatch = RegExp(r'^Heading\s*([1-9])$', caseSensitive: false).firstMatch(style);
      final isHeading = style.toLowerCase() == 'title' || headingMatch != null;
      final value = _wordParagraphText(
        paragraph,
        imageRelationships: imageRelationships,
      ).replaceAll('\u00a0', ' ').trim();
      if (isHeading) {
        flushSection();
        sectionTitle = value;
        sectionLevel = headingMatch == null ? 1 : int.parse(headingMatch.group(1)!);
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
    if (paragraphs.isEmpty && sections.isEmpty) {
      throw const FormatException('DOCX не содержит читаемых абзацев или заголовков.');
    }
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  String _odtParagraphText(
    XmlNode node, {
    Map<String, BookAsset> imageAssetsByHref = const <String, BookAsset>{},
  }) {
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
      case 'image':
        final href = _officeAttribute(node, 'href');
        return imageAssetsByHref[href]?.marker ?? '';
      case 'frame':
        for (final image in node.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'image')) {
          final href = _officeAttribute(image, 'href');
          final asset = imageAssetsByHref[href];
          if (asset != null) return asset.marker;
          for (final child in node.descendants.whereType<XmlElement>()) {
            if (child.name.local == 'title' || child.name.local == 'desc') {
              final alt = child.innerText.trim();
              if (alt.isNotEmpty) return '[Изображение: $alt]';
            }
          }
        }
        return '';
      default:
        return node.children
            .map((child) => _odtParagraphText(child, imageAssetsByHref: imageAssetsByHref))
            .join();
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
    final manifestXml = _officeXml(archive, 'META-INF/manifest.xml', required: false);
    final manifestMediaTypes = <String, String>{};
    if (manifestXml.isNotEmpty) {
      final manifestDocument = XmlDocument.parse(manifestXml);
      for (final entry in manifestDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'file-entry')) {
        final fullPath = _officeAttribute(entry, 'full-path');
        final mediaType = _officeAttribute(entry, 'media-type');
        if (fullPath.isNotEmpty && mediaType.isNotEmpty) {
          final previous = manifestMediaTypes[fullPath];
          if (previous != null && previous != mediaType) {
            throw FormatException('ODT manifest assigns conflicting media types to $fullPath.');
          }
          manifestMediaTypes[fullPath] = mediaType;
        }
      }
    }
    final document = XmlDocument.parse(_officeXml(archive, 'content.xml'));
    final imageAltByHref = <String, String>{};
    for (final frame in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'frame')) {
      XmlElement? image;
      for (final descendant in frame.descendants.whereType<XmlElement>()) {
        if (descendant.name.local == 'image') {
          image = descendant;
          break;
        }
      }
      if (image == null) continue;
      final href = _officeAttribute(image, 'href');
      if (href.isEmpty) continue;
      for (final description in frame.descendants.whereType<XmlElement>()) {
        if (description.name.local == 'title' || description.name.local == 'desc') {
          final alt = description.innerText.trim();
          if (alt.isNotEmpty) {
            imageAltByHref[href] = alt;
            break;
          }
        }
      }
    }
    final assets = <BookAsset>[];
    final imageAssetsByHref = <String, BookAsset>{};
    final pathAssets = <String, BookAsset>{};
    var totalImageBytes = 0;
    for (final image in document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'image')) {
      final href = _officeAttribute(image, 'href');
      if (href.isEmpty || imageAssetsByHref.containsKey(href)) continue;
      final uri = Uri.tryParse(href);
      if (uri != null && (uri.hasScheme || uri.hasAuthority || uri.path.startsWith('/'))) {
        continue;
      }
      final imagePath = _resolveEpubPath('content.xml', href);
      final expectedMediaType = manifestMediaTypes[imagePath];
      final asset = pathAssets[imagePath] ?? _readOfficeImageAsset(
        archive,
        imagePath,
        assetId: 'odt-image-${(assets.length + 1).toString().padLeft(3, '0')}',
        altText: imageAltByHref[href] ?? '',
        alreadyImportedBytes: totalImageBytes,
        expectedMediaType: expectedMediaType,
      );
      if (asset != null) {
        pathAssets[imagePath] = asset;
        imageAssetsByHref[href] = asset;
        if (!assets.contains(asset)) {
          assets.add(asset);
          totalImageBytes += asset.bytes.length;
        }
      }
    }
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local != 'h' && element.name.local != 'p') continue;
      final value = _odtParagraphText(
        element,
        imageAssetsByHref: imageAssetsByHref,
      ).replaceAll('\u00a0', ' ').trim();
      if (value.isEmpty) continue;
      if (element.name.local == 'h') {
        flushSection();
        sectionTitle = value;
        final outlineLevel = int.tryParse(_officeAttribute(element, 'outline-level')) ?? 1;
        sectionLevel = outlineLevel.clamp(1, 9).toInt();
        sectionParagraphs = <String>[];
      } else {
        paragraphs.add(value);
        sectionParagraphs.add(value);
      }
    }
    flushSection();
    if (paragraphs.isEmpty && sections.isEmpty) {
      throw const FormatException('ODT не содержит читаемых абзацев или заголовков.');
    }
    final metadata = _officeMetadataMap(archive, 'meta.xml');
    final title = metadata['title'] ?? '';
    final author = metadata['initial-creator'] ?? '';
    final language = metadata['language'] ?? '';
    final description = metadata['description'] ?? '';
    final publisher = metadata['publisher'] ?? '';
    final subjects = _splitMetadataSubjects([
      metadata['subject'] ?? '',
      metadata['keywords'] ?? '',
    ]);
    final identifier = metadata['identifier'] ?? '';
    final date = _firstMetadataValue(metadata, ['date', 'creation-date', 'created']);
    final rights = metadata['rights'] ?? '';
    return BookContent(
      title: title.isEmpty ? _stem(fileName) : title,
      author: author,
      paragraphs: paragraphs,
      language: language.isEmpty ? 'und' : language,
      sections: sections,
      assets: assets,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  BookContent _parseMarkdown(String text, String fileName) {
    final document = md.Document(extensionSet: md.ExtensionSet.gitHubFlavored);
    final nodes = document.parse(text);
    String plainText(md.Node node, {bool skipNestedLists = false}) {
      if (node is md.Element) {
        if (node.tag == 'img') return node.attributes['alt'] ?? '';
        if (node.tag == 'br') return '\\n';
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
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }
    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
      sectionTitle = '';
      sectionLevel = 1;
      sectionParagraphs = <String>[];
    }
    void collect(md.Node node) {
      if (node is! md.Element) return;
      final tag = node.tag;
      final headingMatch = RegExp(r'^h([1-6])$').firstMatch(tag);
      if (headingMatch != null) {
        final headingLevel = int.parse(headingMatch.group(1)!);
        final heading = plainText(node).trim();
        if (tag == 'h1' && !titleFound) {
          if (heading.isNotEmpty) {
            title = heading;
            titleFound = true;
          }
          return;
        }
        flushSection();
        sectionTitle = heading;
        sectionLevel = (headingLevel - 1).clamp(1, 5).toInt();
        return;
      }
      if (tag == 'li') {
        addParagraph(plainText(node, skipNestedLists: true).trim());
        for (final child in node.children ?? const <md.Node>[]) {
          if (child is md.Element && (child.tag == 'ul' || child.tag == 'ol')) {
            collect(child);
          }
        }
        return;
      }
      if (tag == 'p' || tag == 'pre') {
        final blockText = plainText(node);
        addParagraph((tag == 'pre' ? _decodeMarkdownEntities(blockText) : blockText).trim());
        return;
      }
      if (tag == 'tr') {
        final cells = (node.children ?? const <md.Node>[])
            .whereType<md.Element>()
            .where((child) => child.tag == 'th' || child.tag == 'td')
            .map((cell) => plainText(cell).trim())
            .toList(growable: false);
        if (cells.any((cell) => cell.isNotEmpty)) addParagraph(cells.join(' | '));
        return;
      }
      for (final child in node.children ?? const <md.Node>[]) {
        collect(child);
      }
    }

    for (final node in nodes) {
      collect(node);
    }
    flushSection();
    return BookContent(title: title, author: '', paragraphs: paragraphs, sections: sections);
  }

  BookContent _parseHtml(String text, String fileName) {
    final document = html_parser.parse(text);
    final forbidden = <String>{
      'script', 'style', 'noscript', 'template', 'iframe', 'frame',
      'object', 'embed', 'svg', 'math', 'canvas',
    };
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsByDataUri = <String, BookAsset>{};
    var totalImageAssetBytes = 0;

    BookAsset? inlineDataImage(String source, String altText) {
      final cacheKey = '$source|$altText';
      final existing = assetsByDataUri[cacheKey];
      if (existing != null) return existing;
      final match = RegExp(
        r'^data:(image/(?:png|jpeg|gif|webp));base64,([A-Za-z0-9+/]*={0,2})$',
        caseSensitive: false,
      ).firstMatch(source);
      if (match == null) return null;
      final mediaType = match.group(1)!.toLowerCase();
      final encoded = match.group(2)!;
      if (encoded.isEmpty || encoded.length > ((_maxEpubEntryBytes * 4) ~/ 3) + 8) {
        return null;
      }
      late final Uint8List bytes;
      try {
        bytes = Uint8List.fromList(base64.decode(encoded));
      } on FormatException {
        return null;
      }
      if (bytes.isEmpty ||
          bytes.length > _maxEpubEntryBytes ||
          bytes.length > _maxEpubImageAssetsBytes - totalImageAssetBytes ||
          !_officeImageSignatureMatches(bytes, mediaType)) {
        return null;
      }
      final dimensions = _officeRasterDimensions(bytes, mediaType);
      if (dimensions == null || dimensions[0] * dimensions[1] > _maxImagePixels) {
        return null;
      }
      // A matching signature and plausible header are not sufficient: reject
      // truncated or otherwise undecodable payloads before retaining them.
      try {
        final decoded = img.decodeImage(bytes);
        if (decoded == null ||
            decoded.width != dimensions[0] ||
            decoded.height != dimensions[1]) {
          return null;
        }
      } on Object {
        return null;
      }
      final id = 'html-image-${(assets.length + 1).toString().padLeft(3, '0')}';
      final asset = BookAsset(
        id: id,
        marker: '\uE000EINKXT_ASSET:$id\uE001',
        mediaType: mediaType,
        bytes: bytes,
        altText: altText,
      );
      assets.add(asset);
      assetsByDataUri[cacheKey] = asset;
      totalImageAssetBytes += bytes.length;
      return asset;
    }

    String? safeHtmlHref(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) {
        return null;
      }
      final uri = Uri.tryParse(href);
      if (uri == null) return null;
      if (uri.hasScheme) {
        final scheme = uri.scheme.toLowerCase();
        if (scheme == 'http' || scheme == 'https') {
          if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
          return uri.toString();
        }
        if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
        return null;
      }
      return null;
    }

    String plainText(html_dom.Node node, {bool skipNestedLists = false, int depth = 0}) {
      if (depth > 256) {
        throw const FormatException('HTML/XHTML nesting exceeds the 256-level safety limit.');
      }
      if (node is html_dom.Element) {
        final tag = node.localName?.toLowerCase() ?? '';
        if (forbidden.contains(tag)) return '';
        if (tag == 'img') {
          final altText = node.attributes['alt']?.trim() ?? '';
          final source = node.attributes['src']?.trim() ?? '';
          return inlineDataImage(source, altText)?.marker ?? altText;
        }
        if (tag == 'a') {
          final label = node.nodes
              .map((child) => plainText(child, skipNestedLists: skipNestedLists, depth: depth + 1))
              .join();
          final href = safeHtmlHref(node.attributes['href'] ?? '');
          if (href == null || label.trim().isEmpty) return label;
          final id = 'html-link-${(links.length + 1).toString().padLeft(3, '0')}';
          final link = BookLink(
            id: id,
            marker: '\\uE000EINKXT_LINK:$id\\uE001',
            href: href,
            label: label,
          );
          links.add(link);
          return link.marker;
        }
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
    if (language.isEmpty) language = metaContent('name', 'language');
    final description = [
      metaContent('name', 'description'),
      metaContent('name', 'dc.description'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final publisher = [
      metaContent('name', 'publisher'),
      metaContent('name', 'dc.publisher'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final subjects = _splitMetadataSubjects([
      metaContent('name', 'keywords'),
      metaContent('name', 'subject'),
      metaContent('name', 'dc.subject'),
    ]);
    final identifier = [
      metaContent('name', 'identifier'),
      metaContent('name', 'dc.identifier'),
      metaContent('property', 'dc:identifier'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final date = [
      metaContent('name', 'date'),
      metaContent('name', 'dc.date'),
      metaContent('name', 'dcterms.date'),
      metaContent('property', 'article:published_time'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final rights = [
      metaContent('name', 'rights'),
      metaContent('name', 'dc.rights'),
    ].firstWhere((value) => value.isNotEmpty, orElse: () => '');
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
        ));
      }
    }

    void addParagraph(String value) {
      if (value.isEmpty) return;
      paragraphs.add(value);
      sectionParagraphs.add(value);
    }

    void collect(
      html_dom.Node node, {
      int depth = 0,
      int listDepth = 0,
      bool orderedList = false,
      String orderedListType = '1',
      int itemIndex = 1,
    }) {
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
        sectionLevel = int.parse(tag.substring(1));
        sectionParagraphs = <String>[];
        return;
      }
      if (tag == 'img') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'ul' || tag == 'ol') {
        final items = node.children
            .where((element) => element.localName == 'li')
            .toList(growable: false);
        final reversed = tag == 'ol' && node.attributes.containsKey('reversed');
        final listType = tag == 'ol' ? node.attributes['type'] ?? '1' : '1';
        var index = int.tryParse(node.attributes['start'] ?? '') ??
            (reversed ? items.length : 1);
        for (final child in items) {
          final explicitValue = tag == 'ol'
              ? int.tryParse(child.attributes['value'] ?? '')
              : null;
          final itemNumber = explicitValue ?? index;
          collect(
            child,
            depth: depth + 1,
            listDepth: listDepth + 1,
            orderedList: tag == 'ol',
            orderedListType: listType,
            itemIndex: itemNumber,
          );
          index = itemNumber + (reversed ? -1 : 1);
        }
        return;
      }
      if (tag == 'li') {
        final value = plainText(node, skipNestedLists: true, depth: depth).trim();
        if (value.isNotEmpty) {
          final indent = List<String>.filled(listDepth - 1, '    ').join();
          final marker = orderedList ? _orderedListMarker(itemIndex, orderedListType) : '- ';
          addParagraph('$indent$marker$value');
        }
        for (final child in node.children.where(
          (element) => element.localName == 'ul' || element.localName == 'ol',
        )) {
          collect(child, depth: depth + 1, listDepth: listDepth);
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
        collect(child, depth: depth + 1, listDepth: listDepth);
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
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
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
    XmlElement? publishInfo;
    XmlElement? documentInfo;
    for (final element in document.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'publish-info') publishInfo ??= element;
      if (element.name.local == 'document-info') documentInfo ??= element;
    }
    final description = childText(titleInfo, 'annotation');
    final keywordText = childText(titleInfo, 'keywords');
    final subjects = keywordText
        .split(RegExp(r'[,;]'))
        .map((value) => value.trim())
        .where((value) => value.isNotEmpty)
        .toSet()
        .toList(growable: false);
    final publisher = childText(publishInfo, 'publisher');
    final identifier = childText(documentInfo, 'id').isNotEmpty
        ? childText(documentInfo, 'id')
        : childText(publishInfo, 'isbn');
    final date = childText(titleInfo, 'date');
    var rights = childText(titleInfo, 'copyright');
    if (rights.isEmpty) {
      for (final customInfo in titleInfo?.childElements ?? const <XmlElement>[]) {
        if (customInfo.name.local == 'custom-info' &&
            customInfo.getAttribute('info-type') == 'rights') {
          rights = customInfo.innerText.trim();
          break;
        }
      }
    }
    final assets = <BookAsset>[];
    final links = <BookLink>[];
    final assetsById = <String, BookAsset>{};
    var totalImageAssetBytes = 0;
    for (final binary in document.descendants.whereType<XmlElement>()) {
      if (binary.name.local != 'binary') continue;
      final id = binary.getAttribute('id') ?? '';
      final mediaType = (binary.getAttribute('content-type') ?? '').toLowerCase();
      if (id.length > 80 ||
          !RegExp(r'^[A-Za-z_][A-Za-z0-9._-]*$').hasMatch(id) ||
          assetsById.containsKey(id) ||
          !_supportedRasterImageMediaTypes.contains(mediaType)) {
        continue;
      }
      final encoded = binary.innerText.replaceAll(RegExp(r'\s+'), '');
      if (encoded.isEmpty || encoded.length > ((_maxEpubEntryBytes * 4) ~/ 3) + 8) {
        throw const FormatException('FB2 image binary exceeds the supported size limit.');
      }
      try {
        final bytes = base64.decode(encoded);
        if (bytes.isEmpty || bytes.length > _maxEpubEntryBytes ||
            bytes.length > _maxEpubImageAssetsBytes - totalImageAssetBytes) {
          continue;
        }
        final assetId = 'fb2-image-${(assets.length + 1).toString().padLeft(3, '0')}';
        final asset = BookAsset(
          id: assetId,
          marker: '\uE000EINKXT_ASSET:$assetId\uE001',
          mediaType: mediaType,
          bytes: Uint8List.fromList(bytes),
          altText: '',
        );
        assets.add(asset);
        assetsById[id] = asset;
        totalImageAssetBytes += bytes.length;
      } on FormatException {
        throw const FormatException('FB2 contains an invalid image binary.');
      }
    }
    String? safeFb2Href(String rawHref) {
      final href = rawHref.trim();
      if (href.isEmpty || href.length > 2048 || RegExp(r'[\x00-\x20\x7f]').hasMatch(href)) return null;
      final uri = Uri.tryParse(href);
      if (uri == null || !uri.hasScheme) return null;
      final scheme = uri.scheme.toLowerCase();
      if (scheme == 'http' || scheme == 'https') {
        if (uri.host.isEmpty || uri.userInfo.isNotEmpty) return null;
        return uri.toString();
      }
      if (scheme == 'mailto' && uri.path.isNotEmpty) return uri.toString();
      return null;
    }

    String fb2Inline(XmlNode node) {
      if (node is XmlText) return node.value;
      if (node is! XmlElement) return '';
      if (node.name.local == 'image') {
        String href = '';
        for (final attribute in node.attributes) {
          if (attribute.name.local == 'href') {
            href = attribute.value;
            break;
          }
        }
        final id = href.startsWith('#') ? href.substring(1) : '';
        return assetsById[id]?.marker ?? '';
      }
      if (node.name.local == 'a') {
        final label = node.children.map(fb2Inline).join();
        var href = '';
        for (final attribute in node.attributes) {
          if (attribute.name.local == 'href') {
            href = attribute.value;
            break;
          }
        }
        final safeHref = safeFb2Href(href);
        if (safeHref == null || label.trim().isEmpty) return label;
        final id = 'fb2-link-${(links.length + 1).toString().padLeft(3, '0')}';
        final link = BookLink(
          id: id,
          marker: '\\uE000EINKXT_LINK:$id\\uE001',
          href: safeHref,
          label: label,
        );
        links.add(link);
        return link.marker;
      }
      return node.children.map(fb2Inline).join();
    }
    final body = mainBody ?? fallbackBody;
    final paragraphs = <String>[];
    final sections = <BookSection>[];
    if (body != null) {
      void collectFb2Block(XmlElement element, List<String> destination) {
        if (element.name.local == 'section') return;
        if (element.name.local == 'image') {
          final image = fb2Inline(element);
          if (image.isNotEmpty) {
            destination.add(image);
            if (!identical(destination, paragraphs)) paragraphs.add(image);
          }
          return;
        }
        if (const {'p', 'subtitle', 'text-author', 'v'}.contains(element.name.local)) {
          final value = fb2Inline(element).trim();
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

      void collectFb2Section(XmlElement section, {int level = 1}) {
        var sectionTitle = '';
        for (final child in section.childElements) {
          if (child.name.local == 'title' && sectionTitle.isEmpty) {
            sectionTitle = fb2Inline(child).trim();
            break;
          }
        }
        var sectionParagraphs = <String>[];
        var firstSegment = true;
        void flushSectionSegment() {
          if ((firstSegment && sectionTitle.isNotEmpty) || sectionParagraphs.isNotEmpty) {
            sections.add(BookSection(
              title: firstSegment ? sectionTitle : '',
              paragraphs: List<String>.unmodifiable(sectionParagraphs),
              level: level.clamp(1, 9).toInt(),
            ));
            firstSegment = false;
            sectionParagraphs = <String>[];
          }
        }

        for (final child in section.childElements) {
          if (child.name.local == 'title') continue;
          if (child.name.local == 'section') {
            // Preserve source reading order while retaining nesting depth.
            flushSectionSegment();
            collectFb2Section(child, level: level + 1);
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
      assets: assets,
      links: links,
      description: description,
      publisher: publisher,
      subjects: subjects,
      identifier: identifier,
      date: date,
      rights: rights,
    );
  }

  String _replaceAssetMarkersWithAlt(String value, List<BookAsset> assets) {
    var result = value;
    for (final asset in assets) {
      result = result.replaceAll(asset.marker, asset.altText);
    }
    return result;
  }

  String _replaceLinkMarkersWithText(
    String value,
    List<BookLink> links,
    List<BookAsset> assets, {
    required bool markdown,
  }) {
    var result = value;
    for (final link in links) {
      final label = _replaceAssetMarkersWithAlt(link.label, assets);
      final replacement = markdown
          ? '[$label](<${link.href}>)'
          : '$label (${link.href})';
      result = result.replaceAll(link.marker, replacement);
    }
    return result;
  }

  BookContent _flattenLinksForOffice(BookContent book) {
    if (book.links.isEmpty) return book;
    String flatten(String value) => _replaceLinkMarkersWithText(
      value, book.links, book.assets, markdown: false,
    );
    return BookContent(
      title: book.title,
      author: book.author,
      paragraphs: book.paragraphs.map(flatten).toList(growable: false),
      language: book.language,
      sections: book.sections.map((section) => BookSection(
        title: flatten(section.title),
        paragraphs: section.paragraphs.map(flatten).toList(growable: false),
        level: section.level,
      )).toList(growable: false),
      assets: book.assets,
      description: book.description,
      publisher: book.publisher,
      subjects: book.subjects,
      identifier: book.identifier,
      date: book.date,
      rights: book.rights,
    );
  }

  String _renderFb2Inline(
    String value,
    List<BookAsset> assets, [
    List<BookLink> links = const <BookLink>[],
  ]) {
    final output = StringBuffer();
    var cursor = 0;
    while (cursor < value.length) {
      BookAsset? nextAsset;
      BookLink? nextLink;
      var nextIndex = -1;
      for (final asset in assets) {
        final index = value.indexOf(asset.marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextAsset = asset;
          nextLink = null;
        }
      }
      for (final link in links) {
        final index = value.indexOf(link.marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextAsset = null;
          nextLink = link;
        }
      }
      if (nextIndex < 0) {
        output.write(_escapeXml(value.substring(cursor)));
        break;
      }
      output.write(_escapeXml(value.substring(cursor, nextIndex)));
      if (nextAsset != null) {
        output.write('<image l:href="#${_escapeXml(nextAsset.id)}"/>');
        cursor = nextIndex + nextAsset.marker.length;
      } else if (nextLink != null) {
        output.write('<a l:href="${_escapeXml(nextLink.href)}">${_renderFb2Inline(nextLink.label, assets)}</a>');
        cursor = nextIndex + nextLink.marker.length;
      }
    }
    return output.toString();
  }

  String _writeText(BookContent book, {bool markdown = false}) {
    final title = markdown ? '# ${book.title}\n\n' : '';
    final author = book.author.isEmpty
        ? ''
        : '${markdown ? '*Автор: ' : 'Автор: '}${book.author}${markdown ? '*' : ''}\n\n';
    String render(String value) => _replaceLinkMarkersWithText(
      _replaceAssetMarkersWithAlt(value, book.assets),
      book.links,
      book.assets,
      markdown: markdown,
    );
    if (book.sections.isEmpty) {
      final paragraphs = book.paragraphs.map(render).join('\n\n');
      return '$title$author$paragraphs\n';
    }
    final content = book.sections.map((section) {
      final heading = section.title.isEmpty
          ? ''
          : '${markdown ? '${List<String>.filled(section.level.clamp(1, 5).toInt() + 1, '#').join()} ' : ''}${render(section.title)}\n\n';
      final paragraphs = section.paragraphs.map(render).join('\n\n');
      return '$heading$paragraphs';
    }).where((value) => value.isNotEmpty).join('\n\n');
    return '$title$author$content\n';
  }

  String _escapeXml(String value) => value
      .replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;').replaceAll("'", '&apos;');

  String _writeFb2(BookContent book) {
    String renderHierarchy(List<BookSection> source) {
      final roots = <Map<String, dynamic>>[];
      final stack = <Map<String, dynamic>>[];

      for (final section in source) {
        final level = section.level.clamp(1, 9).toInt();

        // A titleless segment at an existing level is the continuation of
        // that section after one or more nested sections, not a new section.
        Map<String, dynamic>? continuation;
        if (section.title.isEmpty) {
          for (final candidate in stack.reversed) {
            if (candidate['level'] == level) {
              continuation = candidate;
              break;
            }
          }
        }
        if (continuation != null) {
          (continuation['items'] as List<dynamic>).addAll(
            section.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>'),
          );
          continue;
        }

        final heading = section.title.isEmpty
            ? ''
            : '<title><p>${_renderFb2Inline(section.title, book.assets, book.links)}</p></title>';
        final node = <String, dynamic>{
          'level': level,
          'items': <dynamic>[
            if (heading.isNotEmpty) heading,
            ...section.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>'),
          ],
        };
        while (stack.isNotEmpty && (stack.last['level'] as int) >= level) {
          stack.removeLast();
        }
        if (stack.isEmpty) {
          roots.add(node);
        } else {
          (stack.last['items'] as List<dynamic>).add(node);
        }
        stack.add(node);
      }

      String renderNode(Map<String, dynamic> node) {
        final content = (node['items'] as List<dynamic>).map((item) {
          return item is Map<String, dynamic> ? renderNode(item) : item as String;
        }).join();
        return '<section>$content</section>';
      }

      return roots.map(renderNode).join();
    }

    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map((value) => '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>').join()}</section>'
        : renderHierarchy(book.sections);
    final binaries = book.assets.map((asset) =>
        '<binary id="${_escapeXml(asset.id)}" content-type="${_escapeXml(asset.mediaType)}">'
        '${base64.encode(asset.bytes)}</binary>').join();
    final authorParts = book.author.trim().split(RegExp(r'\s+'));
    final author = book.author.isEmpty ? '' :
        '<author><first-name>${_escapeXml(authorParts.first)}</first-name>'
        '<last-name>${_escapeXml(authorParts.length < 2 ? '' : authorParts.skip(1).join(' '))}</last-name></author>';
    final annotation = book.description.isEmpty
        ? ''
        : '<annotation><p>${_escapeXml(book.description)}</p></annotation>';
    final keywords = book.subjects.isEmpty
        ? ''
        : '<keywords>${_escapeXml(book.subjects.join(', '))}</keywords>';
    final date = book.date.isEmpty ? '' : '<date>${_escapeXml(book.date)}</date>';
    final copyright = book.rights.isEmpty
        ? ''
        : '<custom-info info-type="rights">${_escapeXml(book.rights)}</custom-info>';
    final publishInfo = book.publisher.isEmpty
        ? ''
        : '<publish-info><publisher>${_escapeXml(book.publisher)}</publisher></publish-info>';
    final documentIdentifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title>$annotation$keywords$date$copyright'
        '<lang>${_escapeXml(book.language)}</lang></title-info>$publishInfo'
        '<document-info><id>${_escapeXml(documentIdentifier)}</id><program-used>EInkXT Flutter</program-used></document-info></description>'
        '<body>$sections</body>$binaries</FictionBook>';
  }

  String _docxTextRuns(
    String value,
    Map<String, String> imageRelationshipIds,
    Map<String, BookAsset> imagesByMarker,
  ) {
    String renderPlainText(String text) {
      final lines = text.split('\n');
      return lines.asMap().entries.map((line) {
        final parts = line.value.split('\t');
        final content = parts.map((part) =>
            '<w:r><w:t xml:space="preserve">${_escapeXml(part)}</w:t></w:r>'
        ).join('<w:r><w:tab/></w:r>');
        return line.key == 0 ? content : '<w:r><w:br/></w:r>$content';
      }).join();
    }

    String renderImage(String marker, String relationshipId) {
      final asset = imagesByMarker[marker]!;
      final imageIndex = int.tryParse(relationshipId.replaceFirst('rIdImage', '')) ?? 1;
      final fileName = 'image-${imageIndex.toString().padLeft(3, '0')}';
      final extent = _officeImageExtent(asset);
      final width = extent[0];
      final height = extent[1];
      return '<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
          '<wp:extent cx="$width" cy="$height"/>'
          '<wp:effectExtent l="0" t="0" r="0" b="0"/>'
          '<wp:docPr id="$imageIndex" name="$fileName" descr="${_escapeXml(asset.altText)}"/>'
          '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
          '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
          '<pic:pic><pic:nvPicPr><pic:cNvPr id="$imageIndex" name="$fileName" descr="${_escapeXml(asset.altText)}"/>'
          '<pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="$relationshipId"/>'
          '<a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
          '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="$width" cy="$height"/></a:xfrm>'
          '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
          '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>';
    }

    final output = StringBuffer();
    var cursor = 0;
    while (cursor < value.length) {
      String? nextMarker;
      var nextIndex = -1;
      for (final marker in imageRelationshipIds.keys) {
        final index = value.indexOf(marker, cursor);
        if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
          nextIndex = index;
          nextMarker = marker;
        }
      }
      if (nextMarker == null || nextIndex < 0) {
        output.write(renderPlainText(value.substring(cursor)));
        break;
      }
      output.write(renderPlainText(value.substring(cursor, nextIndex)));
      output.write(renderImage(nextMarker, imageRelationshipIds[nextMarker]!));
      cursor = nextIndex + nextMarker.length;
    }
    return output.toString();
  }

  Uint8List _writeDocx(BookContent book) {
    final imageRelationshipIds = <String, String>{};
    final imagesByMarker = <String, BookAsset>{};
    final imageParts = <String, BookAsset>{};
    final imageContentTypes = <String, String>{};
    for (final asset in book.assets) {
      final extension = _officeImageExtension(asset.mediaType);
      if (extension == null || asset.bytes.isEmpty) continue;
      final index = imageParts.length + 1;
      final fileName = 'image-${index.toString().padLeft(3, '0')}.$extension';
      final relationshipId = 'rIdImage$index';
      imageRelationshipIds[asset.marker] = relationshipId;
      imagesByMarker[asset.marker] = asset;
      imageParts[fileName] = asset;
      imageContentTypes[extension] = asset.mediaType;
    }
    String normalizeImageMarkers(String value) {
      var result = value;
      for (final asset in book.assets) {
        if (!imageRelationshipIds.containsKey(asset.marker)) {
          result = result.replaceAll(asset.marker, asset.altText);
        }
      }
      return result;
    }

    final body = StringBuffer();
    void addParagraph(String value, {String style = ''}) {
      final properties = style.isEmpty
          ? ''
          : '<w:pPr><w:pStyle w:val="${_escapeXml(style)}"/></w:pPr>';
      body.write('<w:p>$properties${_docxTextRuns(normalizeImageMarkers(value), imageRelationshipIds, imagesByMarker)}</w:p>');
    }

    if (book.sections.isEmpty) {
      for (final paragraph in book.paragraphs) {
        addParagraph(paragraph);
      }
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          addParagraph(section.title, style: 'Heading${section.level.clamp(1, 9)}');
        }
        for (final paragraph in section.paragraphs) {
          addParagraph(paragraph);
        }
      }
    }
    body.write('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>');

    final subjects = book.subjects.join(', ');
    final document = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        '<w:body>${body.toString()}</w:body></w:document>';
    final styles = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
      '<w:docDefaults><w:rPrDefault><w:rPr><w:lang w:val="${_escapeXml(book.language)}"/>'
      '</w:rPr></w:rPrDefault></w:docDefaults>'
      '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>',
    );
    for (var level = 1; level <= 9; level++) {
      styles.write('<w:style w:type="paragraph" w:styleId="Heading$level">'
          '<w:name w:val="heading $level"/><w:basedOn w:val="Normal"/>'
          '<w:next w:val="Normal"/><w:qFormat/><w:pPr><w:outlineLvl w:val="${level - 1}"/></w:pPr>'
          '</w:style>');
    }
    styles.write('</w:styles>');
    final core = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<dc:title>${_escapeXml(book.title)}</dc:title>'
        '<dc:creator>${_escapeXml(book.author)}</dc:creator>'
        '<dc:subject>${_escapeXml(subjects)}</dc:subject>'
        '<cp:keywords>${_escapeXml(subjects)}</cp:keywords>'
        '<dc:description>${_escapeXml(book.description)}</dc:description>'
        '<dc:identifier>${_escapeXml(book.identifier)}</dc:identifier>'
        '<dc:language>${_escapeXml(book.language)}</dc:language>'
        '<dcterms:created xsi:type="dcterms:W3CDTF">${_escapeXml(book.date)}</dcterms:created>'
        '<dc:rights>${_escapeXml(book.rights)}</dc:rights>'
        '</cp:coreProperties>';
    final contentTypeDefaults = imageContentTypes.entries.map((entry) =>
        '<Default Extension="${entry.key}" ContentType="${entry.value}"/>').join();
    final archive = Archive();
    archive.add(ArchiveFile.string(
      '[Content_Types].xml',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '$contentTypeDefaults'
      '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
      '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
      '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
      '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
      '</Types>',
    ));
    archive.add(ArchiveFile.string(
      '_rels/.rels',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
      '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
      '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/document.xml', document));
    final imageRelationships = imageParts.keys.toList(growable: false).asMap().entries.map((entry) {
      final relationshipId = 'rIdImage${entry.key + 1}';
      return '<Relationship Id="$relationshipId" '
          'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
          'Target="media/${entry.value}"/>';
    }).join();
    archive.add(ArchiveFile.string(
      'word/_rels/document.xml.rels',
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
      '$imageRelationships'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/styles.xml', styles.toString()));
    archive.add(ArchiveFile.string('docProps/core.xml', core));
    archive.add(ArchiveFile.string(
      'docProps/custom.xml',
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
      'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
      '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="Publisher">'
      '<vt:lpwstr>${_escapeXml(book.publisher)}</vt:lpwstr></property>'
      '</Properties>',
    ));
    for (final entry in imageParts.entries) {
      archive.add(ArchiveFile('word/media/${entry.key}', entry.value.bytes.length, entry.value.bytes));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  String _odtTextContent(String value) {
    final runes = value.runes.toList(growable: false);
    final output = StringBuffer();
    for (var index = 0; index < runes.length;) {
      final rune = runes[index];
      if (rune == 10) {
        output.write('<text:line-break/>');
        index++;
      } else if (rune == 9) {
        output.write('<text:tab/>');
        index++;
      } else if (rune == 32) {
        var end = index + 1;
        while (end < runes.length && runes[end] == 32) {
          end++;
        }
        final count = end - index;
        output.write(count == 1 ? ' ' : '<text:s text:c="$count"/>');
        index = end;
      } else {
        output.write(_escapeXml(String.fromCharCode(rune)));
        index++;
      }
    }
    return output.toString();
  }

  Uint8List _writeOdt(BookContent book) {
    final imagePaths = <String, String>{};
    final imageParts = <String, BookAsset>{};
    final imageContentTypes = <String, String>{};
    for (final asset in book.assets) {
      final extension = _officeImageExtension(asset.mediaType);
      if (extension == null || asset.bytes.isEmpty) continue;
      final fileName = 'image-${(imageParts.length + 1).toString().padLeft(3, '0')}.$extension';
      final path = 'Pictures/$fileName';
      imagePaths[asset.marker] = path;
      imageParts[path] = asset;
      imageContentTypes[path] = asset.mediaType;
    }

    String renderInline(String value) {
      final output = StringBuffer();
      var cursor = 0;
      while (cursor < value.length) {
        String? nextMarker;
        var nextIndex = -1;
        for (final marker in imagePaths.keys) {
          final index = value.indexOf(marker, cursor);
          if (index >= 0 && (nextIndex < 0 || index < nextIndex)) {
            nextIndex = index;
            nextMarker = marker;
          }
        }
        if (nextMarker == null || nextIndex < 0) {
          output.write(_odtTextContent(_replaceAssetMarkersWithAlt(
            value.substring(cursor),
            book.assets.where((asset) => !imagePaths.containsKey(asset.marker)).toList(growable: false),
          )));
          break;
        }
        output.write(_odtTextContent(value.substring(cursor, nextIndex)));
        final asset = book.assets.firstWhere((candidate) => candidate.marker == nextMarker);
        final href = imagePaths[nextMarker]!;
        final extent = _officeImageExtent(asset);
        final widthCm = (extent[0] / 360000).toStringAsFixed(2);
        final heightCm = (extent[1] / 360000).toStringAsFixed(2);
        output.write('<draw:frame text:anchor-type="as-char" '
            'svg:width="${widthCm}cm" svg:height="${heightCm}cm">'
            '<svg:title>${_escapeXml(asset.altText)}</svg:title>'
            '<draw:image xlink:href="$href" xlink:type="simple" xlink:show="embed" xlink:actuate="onLoad"/>'
            '</draw:frame>');
        cursor = nextIndex + nextMarker.length;
      }
      return output.toString();
    }

    final content = StringBuffer();
    void addParagraph(String value, {int? headingLevel}) {
      final text = renderInline(value);
      if (headingLevel != null) {
        content.write('<text:h text:outline-level="${headingLevel.clamp(1, 10)}">$text</text:h>');
      } else {
        content.write('<text:p>$text</text:p>');
      }
    }

    if (book.sections.isEmpty) {
      for (final paragraph in book.paragraphs) {
        addParagraph(paragraph);
      }
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          addParagraph(section.title, headingLevel: section.level);
        }
        for (final paragraph in section.paragraphs) {
          addParagraph(paragraph);
        }
      }
    }
    final contentXml = '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'office:version="1.3">'
        '<office:automatic-styles/>'
        '<office:body><office:text>${content.toString()}</office:text></office:body>'
        '</office:document-content>';
    final meta = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<office:document-meta '
      'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
      'xmlns:dc="http://purl.org/dc/elements/1.1/" '
      'xmlns:meta="urn:oasis:names:tc:opendocument:xmlns:meta:1.0" '
      'office:version="1.3"><office:meta>'
      '<dc:title>${_escapeXml(book.title)}</dc:title>'
      '<meta:initial-creator>${_escapeXml(book.author)}</meta:initial-creator>'
      '<dc:language>${_escapeXml(book.language)}</dc:language>'
      '<dc:description>${_escapeXml(book.description)}</dc:description>'
      '<dc:publisher>${_escapeXml(book.publisher)}</dc:publisher>'
      '<dc:subject>${_escapeXml(book.subjects.join(', '))}</dc:subject>',
    );
    for (final subject in book.subjects) {
      meta.write('<meta:keyword>${_escapeXml(subject)}</meta:keyword>');
    }
    meta.write('<dc:identifier>${_escapeXml(book.identifier)}</dc:identifier>'
        '<dc:date>${_escapeXml(book.date)}</dc:date>'
        '<dc:rights>${_escapeXml(book.rights)}</dc:rights>'
        '</office:meta></office:document-meta>');
    final manifestEntries = StringBuffer(
      '<manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/>'
      '<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>'
      '<manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/>',
    );
    for (final entry in imageContentTypes.entries) {
      manifestEntries.write(
        '<manifest:file-entry manifest:full-path="${entry.key}" manifest:media-type="${entry.value}"/>',
      );
    }
    final manifest = '<?xml version="1.0" encoding="UTF-8"?>'
        '<manifest:manifest '
        'xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" '
        'manifest:version="1.3">${manifestEntries.toString()}</manifest:manifest>';
    final archive = Archive();
    final mime = utf8.encode('application/vnd.oasis.opendocument.text');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/manifest.xml', manifest));
    archive.add(ArchiveFile.string('content.xml', contentXml));
    archive.add(ArchiveFile.string('meta.xml', meta.toString()));
    for (final entry in imageParts.entries) {
      archive.add(ArchiveFile(entry.key, entry.value.bytes.length, entry.value.bytes));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

}
