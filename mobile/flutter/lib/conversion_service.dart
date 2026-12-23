import 'dart:convert';
import 'dart:isolate';
import 'dart:typed_data';
import 'package:archive/archive.dart';
import 'package:xml/xml.dart';
import 'package:markdown/markdown.dart' as md;
import 'package:html/dom.dart' as html_dom;
import 'package:html/parser.dart' as html_parser;
import 'package:image/image.dart' as img;

import 'epub_metadata.dart';
import 'raster_tone.dart';

Map<String, Object?> _auditEpubInIsolate(String fileName, Uint8List input) =>
    const ConversionService()._auditEpubSync(fileName, input);

ConvertedBook _repairEpubInIsolate(
  String fileName,
  Uint8List input,
  List<Map<String, Object?>> approvals,
) => const ConversionService()._repairEpubSync(fileName, input, approvals);

Map<String, Object?> _analyzeStructureInIsolate(
  String fileName,
  Uint8List input,
  int targetKb,
  int longSectionThresholdWords,
) => const ConversionService()._analyzeStructureSync(
  fileName,
  input,
  targetKb,
  longSectionThresholdWords,
);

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

int _officeListValue(String label, String type) {
  if (type == '1') return int.tryParse(label) ?? 1;
  if (type == 'a' || type == 'A') {
    var value = 0;
    for (final rune in label.toLowerCase().runes) {
      if (rune < 0x61 || rune > 0x7a) return 1;
      value = value * 26 + rune - 0x60;
    }
    return value < 1 ? 1 : value;
  }
  if (type == 'i' || type == 'I') {
    const values = <String, int>{
      'i': 1, 'v': 5, 'x': 10, 'l': 50, 'c': 100, 'd': 500, 'm': 1000,
    };
    final normalized = label.toLowerCase();
    var total = 0;
    for (var index = 0; index < normalized.length; index++) {
      final current = values[normalized[index]];
      if (current == null) return 1;
      final next = index + 1 < normalized.length ? values[normalized[index + 1]] ?? 0 : 0;
      total += current < next ? -current : current;
    }
    return total < 1 ? 1 : total;
  }
  return 1;
}

({int depth, String type, String content, int value})? _parseOfficeListParagraph(
  String paragraph,
  String? explicitType,
) {
  final match = RegExp(r'^((?: {4})*)(- |([0-9]+|[A-Za-z]+)\. )(.*)$', dotAll: true)
      .firstMatch(paragraph);
  if (match == null) return null;
  final depth = (match.group(1)!.length ~/ 4).clamp(0, 8).toInt();
  final marker = match.group(2)!;
  if (marker == '- ') {
    return (depth: depth, type: 'bullet', content: match.group(4)!, value: 1);
  }
  final label = match.group(3)!;
  final type = const {'1', 'a', 'A', 'i', 'I'}.contains(explicitType)
      ? explicitType!
      : RegExp(r'^[0-9]+$').hasMatch(label) ? '1' : 'a';
  return (
    depth: depth,
    type: type,
    content: match.group(4)!,
    value: _officeListValue(label, type),
  );
}

class _OfficeListItem {
  _OfficeListItem(this.content, this.value);
  final String content;
  final int value;
  final children = <_OfficeListGroup>[];
}

class _OfficeListGroup {
  _OfficeListGroup(this.type);
  final String type;
  final items = <_OfficeListItem>[];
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

String _officeListTypeForFormat(String format) => switch (format) {
  'decimal' || 'decimalZero' || '1' => '1',
  'lowerLetter' || 'a' => 'a',
  'upperLetter' || 'A' => 'A',
  'lowerRoman' || 'i' => 'i',
  'upperRoman' || 'I' => 'I',
  'bullet' => 'bullet',
  _ => '1',
};

String _officeFormattedNumber(int value, String format) => switch (format) {
  'lowerLetter' => _alphaListNumber(value, 0x61),
  'upperLetter' => _alphaListNumber(value, 0x41),
  'lowerRoman' => _romanListNumber(value).toLowerCase(),
  'upperRoman' => _romanListNumber(value),
  'decimalZero' => value.toString().padLeft(2, '0'),
  _ => '$value',
};

class _OfficeNumberingLevel {
  const _OfficeNumberingLevel({
    required this.format,
    required this.start,
    required this.marker,
  });
  final String format;
  final int start;
  final String marker;
}

class BookSection {
  const BookSection({
    required this.title,
    required this.paragraphs,
    this.level = 1,
    this.listTypes = const <int, String>{},
  });
  final String title;
  final List<String> paragraphs;
  final int level;
  /// Explicit ordered-list types keyed by paragraph index (for ambiguous markers such as "i").
  final Map<int, String> listTypes;
}

class BookAsset {
  const BookAsset({
    required this.id,
    required this.marker,
    required this.mediaType,
    required this.bytes,
    required this.altText,
    this.sourcePath,
    this.isCover = false,
    this.remoteIndex,
    this.previewable = true,
  });

  final String id;
  final String marker;
  final String mediaType;
  final Uint8List bytes;
  final String altText;
  final String? sourcePath;
  final bool isCover;
  final int? remoteIndex;
  final bool previewable;
  String get optimizationKey => sourcePath?.isNotEmpty == true
      ? sourcePath!
      : isCover
          ? '@cover'
          : id;

  BookAsset copyWith({String? id, String? marker, bool? isCover}) => BookAsset(
    id: id ?? this.id,
    marker: marker ?? this.marker,
    mediaType: mediaType,
    bytes: bytes,
    altText: altText,
    sourcePath: sourcePath,
    isCover: isCover ?? this.isCover,
    remoteIndex: remoteIndex,
    previewable: previewable,
  );
}

class BookImagePreview {
  const BookImagePreview({this.originalSize, this.original, this.processed, this.processedSize});

  final (int, int)? originalSize;
  final BookAsset? original;
  final BookAsset? processed;
  final (int, int)? processedSize;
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
    this.epubMetadata,
    this.series = '',
    this.seriesIndex = '',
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
  final EpubSourceMetadata? epubMetadata;
  final String series;
  final String seriesIndex;
}

class ConvertedBook {
  const ConvertedBook({required this.fileName, required this.bytes, required this.mimeType});
  final String fileName;
  final Uint8List bytes;
  final String mimeType;
}

class ConversionService {
  const ConversionService();

  /// Audits EPUB package and manifest resources locally, without a server.
  /// Includes package, resource, navigation and footnote checks without a server.
  Future<Map<String, Object?>> auditEpub({
    required String fileName,
    required Uint8List input,
  }) => Isolate.run(() => _auditEpubInIsolate(fileName, input));


  /// Applies only currently audited unique resource suggestions and explicitly
  /// approved ambiguous candidates. The original archive is never modified.
  Future<ConvertedBook> repairEpub({
    required String fileName,
    required Uint8List input,
    List<Map<String, Object?>> approvals = const <Map<String, Object?>>[],
  }) => Isolate.run(() => _repairEpubInIsolate(fileName, input, approvals));

  /// Builds an EPUB with one intact rendered PDF page and its extracted/OCR text per section.
  Future<ConvertedBook> convertPdfPagesToEpub({
    required String sourceFileName,
    required String title,
    required List<Object?> pages,
    String pageLabel = 'Page',
    bool epub2 = false,
    Map<String, Object> metadataEdits = const {},
    Map<String, Object> coverOverride = const {},
  }) => Isolate.run(() {
    if (pages.isEmpty || pages.length > 1000) {
      throw const FormatException('PDF-to-EPUB output must contain between 1 and 1,000 pages.');
    }
    final sections = <BookSection>[];
    final assets = <BookAsset>[];
    var totalImageBytes = 0;
    var totalTextChars = 0;
    for (var index = 0; index < pages.length; index++) {
      final rawPage = pages[index];
      if (rawPage is! Map) throw const FormatException('PDF page data is invalid.');
      final rawImage = rawPage['image'];
      final image = rawImage is Uint8List
          ? rawImage
          : rawImage is List<int>
              ? Uint8List.fromList(rawImage)
              : null;
      if (image == null || image.isEmpty || image.length > 32 * 1024 * 1024) {
        throw const FormatException('A rendered PDF page image is missing or exceeds 32 MiB.');
      }
      if (image.length < 4 || image[0] != 0xff || image[1] != 0xd8 ||
          image[image.length - 2] != 0xff || image[image.length - 1] != 0xd9) {
        throw const FormatException('A rendered PDF page is not a valid JPEG image.');
      }
      totalImageBytes += image.length;
      if (totalImageBytes > 64 * 1024 * 1024) {
        throw const FormatException('Rendered PDF pages exceed the 64 MiB EPUB image limit.');
      }
      final rawText = rawPage['text'];
      if (rawText is! String) throw const FormatException('PDF page text is invalid.');
      final text = rawText;
      totalTextChars += text.length;
      if (totalTextChars > 16 * 1024 * 1024) {
        throw const FormatException('PDF text exceeds the 16 Mi-character processing limit.');
      }
      final number = (index + 1).toString().padLeft(4, '0');
      final marker = '\uFFF0einkxt-pdf-page-$number\uFFF1';
      assets.add(BookAsset(
        id: 'pdf-page-$number',
        marker: marker,
        mediaType: 'image/jpeg',
        bytes: image,
        altText: '$pageLabel ${index + 1}',
      ));
      final paragraphs = <String>[marker];
      for (final paragraph in text.split(RegExp(r'\n\s*\n'))) {
        final cleaned = paragraph.trim();
        if (cleaned.isNotEmpty) paragraphs.add(cleaned);
      }
      sections.add(BookSection(title: '$pageLabel ${index + 1}', paragraphs: paragraphs));
    }
    final safeTitle = title.trim().isEmpty ? 'PDF document' : title.trim();
    final book = _applyCoverOverride(BookContent(
      title: safeTitle,
      author: '',
      paragraphs: const [],
      language: 'und',
      sections: sections,
      assets: assets,
    ), coverOverride);
    final edits = validateMetadataEdits(metadataEdits);
    final bytes = _writeEpub(book, epub2: epub2, edits: edits);
    final stem = sourceFileName.replaceFirst(RegExp(r'\.pdf$', caseSensitive: false), '');
    return ConvertedBook(
      fileName: '${stem.isEmpty ? 'document' : stem}.epub',
      bytes: bytes,
      mimeType: 'application/epub+zip',
    );
  });

  ConvertedBook _repairEpubSync(
    String fileName,
    Uint8List input,
    List<Map<String, Object?>> approvals,
  ) {
    final report = _auditEpubSync(fileName, input);
    final repairs = <Map<String, Object?>>[
      ...((report['unique_repairs'] as List?) ?? const []).whereType<Map<String, Object?>>(),
    ];
    final ambiguous = ((report['ambiguous_repairs'] as List?) ?? const [])
        .whereType<Map<String, Object?>>().toList();
    for (final approval in approvals) {
      final matches = ambiguous.where((item) =>
        item['source'] == approval['source'] &&
        item['target'] == approval['target'] &&
        item['kind'] == approval['kind'] &&
        (item['attribute'] ?? '') == (approval['attribute'] ?? '')).toList();
      final issue = matches.isEmpty ? null : matches.first;
      if (issue == null) {
        throw const FormatException('Предложение исправления устарело или неизвестно.');
      }
      final candidates = (issue['candidates'] as List?)?.map((value) => value.toString()).toSet() ?? <String>{};
      final candidate = approval['candidate']?.toString() ?? '';
      if (!candidates.contains(candidate)) {
        throw const FormatException('Выбранный ресурс отсутствует в списке проверенных кандидатов.');
      }
      final uri = Uri.parse(issue['target']?.toString() ?? '');
      final suffix = '${uri.hasQuery ? '?${uri.query}' : ''}${uri.hasFragment ? '#${uri.fragment}' : ''}';
      final source = issue['source']!.toString();
      final sourceParts = source.split('/')..removeLast();
      final targetParts = candidate.split('/');
      var common = 0;
      while (common < sourceParts.length && common < targetParts.length &&
          sourceParts[common] == targetParts[common]) { common++; }
      final replacement = [
        ...List<String>.filled(sourceParts.length - common, '..'),
        ...targetParts.skip(common),
      ].join('/') + suffix;
      repairs.add({...issue, 'replacement': replacement});
    }
    if (repairs.isEmpty) throw const FormatException('Нет одобренных исправлений ресурсов EPUB.');

    _preflightZipArchive(input, 'EPUB');
    final archive = ZipDecoder().decodeBytes(input, verify: true, throwOnError: true);
    final updates = <String, Uint8List>{};
    int changedReferences = 0;

    String replaceCss(String css, String target, String replacement) {
      final urlPattern = RegExp(r'''url\(\s*(['"]?)(.*?)\1\s*\)''', caseSensitive: false);
      final importPattern = RegExp(r'''(@import\s+(?:url\(\s*)?['"]?)([^'")\s;]+)''', caseSensitive: false);
      var output = css.replaceAllMapped(urlPattern, (match) {
        if ((match.group(2) ?? '').trim() != target) return match[0]!;
        changedReferences++;
        final quote = match.group(1) ?? '';
        return 'url($quote$replacement$quote)';
      });
      output = output.replaceAllMapped(importPattern, (match) {
        if (match.group(2) != target) return match[0]!;
        changedReferences++;
        return '${match.group(1) ?? ''}$replacement';
      });
      return output;
    }

    for (final issue in repairs) {
      final source = issue['source']?.toString() ?? '';
      final sourceEntries = archive.files.where((entry) => entry.name == source && entry.isFile).toList();
      final raw = sourceEntries.isEmpty ? null : sourceEntries.first;
      if (raw == null) throw FormatException('Файл EPUB для исправления отсутствует: $source');
      final sourceBytes = updates[source] ?? raw.content;
      final target = issue['target']?.toString() ?? '';
      final replacement = issue['replacement']?.toString() ?? '';
      final kind = issue['kind']?.toString() ?? '';
      if (kind == 'css') {
        final css = utf8.decode(sourceBytes, allowMalformed: false);
        final updated = replaceCss(css, target, replacement);
        if (updated != css) updates[source] = Uint8List.fromList(utf8.encode(updated));
      } else {
        final document = XmlDocument.parse(utf8.decode(sourceBytes, allowMalformed: false));
        final attributeName = issue['attribute']?.toString() ?? '';
        final beforeIssueChanges = changedReferences;
        for (final element in document.descendants.whereType<XmlElement>()) {
          for (final attribute in element.attributes.toList()) {
            if (attribute.name.toString() != attributeName) continue;
            final value = attribute.value;
            String updated = value;
            if (kind == 'inline-css') {
              updated = replaceCss(value, target, replacement);
            } else if (kind == 'srcset') {
              final tokens = value.split(',');
              updated = tokens.map((token) {
                final leading = token.substring(0, token.length - token.trimLeft().length);
                final trimmed = token.trim();
                if (trimmed.isEmpty) return token;
                final pieces = trimmed.split(RegExp(r'\s+'));
                if (pieces.first != target) return token;
                pieces[0] = replacement;
                changedReferences++;
                return leading + pieces.join(' ');
              }).join(',');
            } else if (kind == 'content' || kind == 'manifest-resource') {
              final trimmed = value.trim();
              if (trimmed == target) {
                final leading = value.substring(0, value.length - value.trimLeft().length);
                final trailing = value.substring(value.trimRight().length);
                updated = leading + replacement + trailing;
                changedReferences++;
              }
            }
            if (updated != value) {
              element.setAttribute(
                attribute.name.local,
                updated,
                namespaceUri: attribute.name.namespaceUri,
              );
            }
          }
        }
        final encoded = utf8.encode(document.toXmlString(pretty: false));
        if (changedReferences > beforeIssueChanges) updates[source] = Uint8List.fromList(encoded);
      }
    }
    if (changedReferences == 0 || updates.isEmpty) {
      throw const FormatException('Проверенные ссылки не изменились; EPUB не был изменён.');
    }

    final rebuilt = Archive();
    final mimeEntries = archive.files.where((entry) => entry.name == 'mimetype' && entry.isFile).toList();
    final mime = mimeEntries.isEmpty ? null : mimeEntries.first;
    if (mime == null) throw const FormatException('В EPUB отсутствует mimetype.');
    rebuilt.addFile(ArchiveFile.noCompress('mimetype', mime.content.length, mime.content));
    for (final entry in archive.files.where((item) => item.name != 'mimetype')) {
      final bytes = updates[entry.name];
      if (bytes != null) {
        rebuilt.addFile(ArchiveFile(entry.name, bytes.length, bytes));
      } else {
        rebuilt.addFile(entry);
      }
    }
    final output = Uint8List.fromList(ZipEncoder().encodeBytes(rebuilt));
    return ConvertedBook(
      fileName: fileName,
      bytes: output,
      mimeType: 'application/epub+zip',
    );
  }

  Map<String, Object?> _auditEpubSync(String fileName, Uint8List input) {
    if (input.isEmpty || input.length > _maxEpubInputBytes) {
      throw const FormatException('Размер EPUB пуст или превышает лимит 128 МиБ.');
    }
    _preflightZipArchive(input, 'EPUB');
    final archive = ZipDecoder().decodeBytes(input, verify: true, throwOnError: true);
    if (archive.isEmpty || archive.length > _maxEpubEntries) {
      throw const FormatException('EPUB содержит недопустимое количество ZIP-записей.');
    }
    final files = <String, ArchiveFile>{};
    var totalSize = 0;
    for (final entry in archive.files) {
      _validateArchiveEntryName(entry.name);
      if (files.containsKey(entry.name)) throw FormatException('Повторяющаяся ZIP-запись: ${entry.name}');
      if (entry.isSymbolicLink || entry.size < 0 || entry.size > _maxEpubEntryBytes) {
        throw FormatException('Недопустимая ZIP-запись EPUB: ${entry.name}');
      }
      totalSize += entry.size;
      if (totalSize > _maxEpubTotalBytes) throw const FormatException('Распакованный EPUB превышает лимит 256 МиБ.');
      files[entry.name] = entry;
    }
    final mime = files['mimetype'];
    if (mime == null || mime.isCompressed ||
        utf8.decode(mime.content, allowMalformed: false) != 'application/epub+zip') {
      throw const FormatException('EPUB содержит неверную или сжатую запись mimetype.');
    }
    String readPart(String path) {
      final file = files[path];
      if (file == null || !file.isFile) throw FormatException('В EPUB отсутствует обязательный файл: $path');
      final bytes = file.content;
      if (bytes.length != file.size) throw FormatException('Повреждённая ZIP-запись EPUB: $path');
      return utf8.decode(bytes, allowMalformed: false);
    }
    final container = XmlDocument.parse(readPart('META-INF/container.xml'));
    final rootfile = container.descendants.whereType<XmlElement>().firstWhere(
      (e) => e.name.local == 'rootfile' && e.getAttribute('media-type') == 'application/oebps-package+xml',
      orElse: () => throw const FormatException('В EPUB не найден OPF rootfile.'),
    );
    final opfPath = _resolveEpubPath('', rootfile.getAttribute('full-path') ?? '');
    final opf = XmlDocument.parse(readPart(opfPath));
    XmlElement? manifest;
    XmlElement? spine;
    for (final element in opf.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'manifest') manifest ??= element;
      if (element.name.local == 'spine') spine ??= element;
    }
    if (manifest == null || spine == null) throw const FormatException('OPF не содержит manifest или spine.');
    final ids = <String>{};
    final missing = <Map<String, Object?>>[];
    final missingManifestResources = <Map<String, Object?>>[];
    final warnings = <String>[];
    final contentDocuments = <String>{};
    for (final item in manifest.childElements.where((e) => e.name.local == 'item')) {
      final id = item.getAttribute('id') ?? '';
      final href = item.getAttribute('href') ?? '';
      if (id.isEmpty || !ids.add(id) || href.isEmpty) {
        warnings.add('Некорректный или повторяющийся элемент manifest.');
        continue;
      }
      if ((item.getAttribute('properties') ?? '').split(RegExp(r'\s+')).contains('remote-resources')) continue;
      try {
        final uri = Uri.parse(href);
        if (uri.hasScheme || uri.hasAuthority) continue;
        final target = _resolveEpubPath(opfPath, href);
        final mediaType = (item.getAttribute('media-type') ?? '').toLowerCase();
        if (RegExp(r'(?:html|xml|ncx)').hasMatch(mediaType)) contentDocuments.add(target);
        final resource = files[target];
        if (resource == null || !resource.isFile) {
          missingManifestResources.add({'source': opfPath, 'target': href, 'resolved_target': target,
            'kind': 'manifest-resource', 'attribute': 'href', 'candidates': <String>[]});
        }
      } on FormatException catch (_) {
        warnings.add('Небезопасная ссылка manifest "$href".');
      }
    }
    final checkedResources = <Map<String, Object?>>[];
    final uniqueRepairs = <Map<String, Object?>>[];
    final ambiguousRepairs = <Map<String, Object?>>[];
    final resourceIssueKeys = <String>{};
    final archivePaths = files.entries.where((entry) => entry.value.isFile).map((entry) => entry.key).toList(growable: false);
    int resourceChecks = 0;

    String relativePath(String source, String target) {
      final sourceParts = source.split('/')..removeLast();
      final targetParts = target.split('/');
      var common = 0;
      while (common < sourceParts.length && common < targetParts.length &&
          sourceParts[common] == targetParts[common]) {
        common++;
      }
      return [
        ...List<String>.filled(sourceParts.length - common, '..'),
        ...targetParts.skip(common),
      ].join('/');
    }

    void inspectReference(String source, String target, String kind, {String? attribute}) {
      final href = target.trim();
      if (href.isEmpty) return;
      try {
        final uri = Uri.parse(href);
        if (uri.hasScheme || uri.hasAuthority || href.startsWith('//')) return;
        final resolved = _resolveEpubPath(source, href);
        resourceChecks++;
        final resource = files[resolved];
        if (resource != null && resource.isFile) return;
        final key = '$source\\u0000$kind\\u0000${attribute ?? ''}\\u0000$href';
        if (!resourceIssueKeys.add(key)) return;
        checkedResources.add({
          'source': source,
          'target': href,
          'resolved_target': resolved,
          'kind': kind,
          'attribute': ?attribute,
        });
      } on FormatException catch (_) {
        warnings.add('Небезопасная ссылка на ресурс "$href" в "$source".');
      }
    }

    List<String> srcsetUrls(String value) {
      final urls = <String>[];
      var index = 0;
      while (index < value.length) {
        while (index < value.length &&
            (value[index].trim().isEmpty || value[index] == ',')) {
          index++;
        }
        if (index >= value.length) break;
        final start = index;
        final isDataUrl = value.substring(index).toLowerCase().startsWith('data:');
        while (index < value.length &&
            value[index].trim().isNotEmpty &&
            (isDataUrl || value[index] != ',')) {
          index++;
        }
        final url = value.substring(start, index).trim();
        if (url.isNotEmpty) urls.add(url);
        while (index < value.length && value[index] != ',') {
          index++;
        }
        if (index < value.length) index++;
      }
      return urls;
    }

    final cssUrlPattern = RegExp(r'''url\(\s*(['"]?)(.*?)\1\s*\)''', caseSensitive: false);
    final cssImportPattern = RegExp(r'''@import\s+(?:url\(\s*)?['"]?([^'")\s;]+)''', caseSensitive: false);
    for (final path in contentDocuments) {
      final file = files[path];
      if (file == null || !file.isFile) continue;
      try {
        final document = XmlDocument.parse(utf8.decode(file.content, allowMalformed: false));
        for (final element in document.descendants.whereType<XmlElement>()) {
          for (final attribute in element.attributes) {
            final name = attribute.name.local.toLowerCase();
            final value = attribute.value;
            if (name == 'style') {
              for (final match in cssUrlPattern.allMatches(value)) {
                inspectReference(path, match.group(2) ?? '', 'inline-css', attribute: attribute.name.toString());
              }
              for (final match in cssImportPattern.allMatches(value)) {
                inspectReference(path, match.group(1) ?? '', 'inline-css', attribute: attribute.name.toString());
              }
            } else if (name == 'srcset') {
              for (final href in srcsetUrls(value)) {
                inspectReference(path, href, 'srcset', attribute: attribute.name.toString());
              }
            } else if (const {'src', 'href', 'poster', 'data'}.contains(name)) {
              inspectReference(path, value, 'content', attribute: attribute.name.toString());
            }
          }
        }
      } catch (_) {
        warnings.add('Не удалось проверить ресурсы XML "$path".');
      }
    }
    for (final item in manifest.childElements.where((e) => e.name.local == 'item')) {
      String path;
      try {
        path = _resolveEpubPath(opfPath, item.getAttribute('href') ?? '');
      } catch (error) {
        continue;
      }
      final mediaType = (item.getAttribute('media-type') ?? '').toLowerCase();
      if (mediaType != 'text/css') continue;
      final file = files[path];
      if (file == null || !file.isFile) continue;
      try {
        final css = utf8.decode(file.content, allowMalformed: false);
        for (final match in cssUrlPattern.allMatches(css)) {
          inspectReference(path, match.group(2) ?? '', 'css');
        }
        for (final match in cssImportPattern.allMatches(css)) {
          inspectReference(path, match.group(1) ?? '', 'css');
        }
      } catch (_) {
        warnings.add('Не удалось проверить CSS "$path".');
      }
    }
    final repairableResourceIssues = <Map<String, Object?>>[
      ...checkedResources,
      ...missingManifestResources,
    ];
    for (final issue in repairableResourceIssues) {
      final resolved = issue['resolved_target']?.toString() ?? '';
      final basename = resolved.split('/').last.toLowerCase();
      final candidates = archivePaths.where((path) => path != issue['source'] && path.split('/').last.toLowerCase() == basename).toList();
      final uri = Uri.parse(issue['target']?.toString() ?? '');
      final suffix = '${uri.hasQuery ? '?${uri.query}' : ''}${uri.hasFragment ? '#${uri.fragment}' : ''}';
      if (candidates.length == 1) {
        uniqueRepairs.add({
          ...issue,
          'replacement': relativePath(issue['source']!.toString(), candidates.single) + suffix,
        });
      } else if (candidates.length > 1) {
        ambiguousRepairs.add({...issue, 'candidates': candidates});
      }
    }
    missing.addAll(checkedResources);

    final missingSpine = <String>[];
    for (final itemref in spine.childElements.where((e) => e.name.local == 'itemref')) {
      final idref = itemref.getAttribute('idref') ?? '';
      if (!ids.contains(idref)) missingSpine.add(idref);
    }

    final documents = <String, XmlDocument>{};
    final documentIds = <String, Set<String>>{};
    final documentIdCounts = <String, Map<String, int>>{};
    final duplicateIds = <Map<String, Object?>>[];
    final missingFragments = <Map<String, Object?>>[];
    final navigationIssues = <Map<String, Object?>>[];
    final localFragmentLinks = <({String source, String target, String? noterefId})>[];
    final noteIds = <String>{};
    final noterefTargets = <String, Set<String>>{};
    final backlinksByNote = <String, Set<String>>{};
    final missingBacklinks = <String>{};
    final brokenBacklinks = <Map<String, String>>[];
    var internalLinks = 0;
    var footnotes = 0;
    var noteBacklinks = 0;
    for (final path in contentDocuments) {
      final file = files[path];
      if (file == null || !file.isFile) continue;
      try {
        final document = XmlDocument.parse(utf8.decode(file.content, allowMalformed: false));
        documents[path] = document;
        final counts = <String, int>{};
        for (final element in document.descendants.whereType<XmlElement>()) {
          final id = element.getAttribute('id');
          final legacyName = element.name.local.toLowerCase() == 'a'
              ? element.getAttribute('name')
              : null;
          final identifiers = <String>{
            if (id != null && id.isNotEmpty) id,
            if (legacyName != null && legacyName.isNotEmpty) legacyName,
          };
          for (final identifier in identifiers) {
            counts.update(identifier, (count) => count + 1, ifAbsent: () => 1);
          }
        }
        documentIds[path] = counts.keys.toSet();
        documentIdCounts[path] = counts;
        for (final entry in counts.entries.where((entry) => entry.value > 1)) {
          duplicateIds.add({'source': path, 'id': entry.key, 'count': entry.value});
        }
      } catch (_) {
        warnings.add('Не удалось разобрать XML-ресурс "$path".');
      }
    }
    for (final entry in documents.entries) {
      final path = entry.key;
      void visit(XmlElement element, String location, String? parentNote) {
        String attribute(String name) {
          for (final item in element.attributes) {
            if (item.name.local.toLowerCase() == name) return item.value;
          }
          return '';
        }
        final id = attribute('id');
        final relTokens = attribute('rel').toLowerCase().split(RegExp(r'\s+')).where((v) => v.isNotEmpty).toSet();
        final typeTokens = attribute('type').toLowerCase().split(RegExp(r'\s+')).where((v) => v.isNotEmpty).toSet();
        final isNote = typeTokens.intersection({'footnote', 'endnote'}).isNotEmpty ||
            relTokens.intersection({'footnote', 'endnote'}).isNotEmpty;
        final isNoteref = typeTokens.contains('noteref') || relTokens.contains('noteref');
        final isBacklink = typeTokens.contains('backlink') || relTokens.contains('backlink');
        final noteContext = isNote && id.isNotEmpty ? id : parentNote;
        if (isNote) {
          footnotes++;
          if (id.isNotEmpty) noteIds.add(id);
        }
        final href = attribute('href').trim();
        if (href.isNotEmpty) {
          try {
            final uri = Uri.parse(href);
            if (!uri.hasScheme && !uri.hasAuthority && !href.startsWith('//')) {
              internalLinks++;
              final targetPath = uri.path.isEmpty ? path : _resolveEpubPath(path, href);
              if (uri.path.isEmpty && uri.fragment.isNotEmpty) {
                final fragment = Uri.decodeComponent(uri.fragment);
                localFragmentLinks.add((source: path, target: fragment, noterefId: isNoteref ? id : null));
                if (isNoteref) noterefTargets.putIfAbsent(fragment, () => <String>{}).add(id);
                if (isBacklink) {
                  if (noteContext != null) {
                    backlinksByNote.putIfAbsent(noteContext, () => <String>{}).add(fragment);
                    noteBacklinks++;
                  } else {
                    brokenBacklinks.add({'source': location, 'target': fragment});
                    navigationIssues.add({'kind': 'broken-backlink', 'source': location, 'target': fragment,
                      'message': 'Обратная ссылка на сноску находится вне её контейнера.'});
                  }
                }
              } else {
                final targetFile = files[targetPath];
                if (targetFile == null || !targetFile.isFile) {
                  navigationIssues.add({'kind': 'broken-link', 'source': path, 'target': href,
                    'message': 'Внутренняя ссылка указывает на отсутствующий файл.'});
                } else if (uri.fragment.isNotEmpty && documentIds.containsKey(targetPath) &&
                    !(documentIds[targetPath]?.contains(Uri.decodeComponent(uri.fragment)) ?? false)) {
                  final fragment = Uri.decodeComponent(uri.fragment);
                  final issue = {'source': path, 'target': href, 'resolved_target': targetPath,
                    'fragment': fragment};
                  missingFragments.add(issue);
                  navigationIssues.add({'kind': 'missing-fragment', 'source': path, 'target': href,
                    'message': 'Целевой фрагмент не найден в документе.'});
                }
              }
            }
          } on FormatException catch (_) {
            navigationIssues.add({'kind': 'invalid-link', 'source': path, 'target': href,
              'message': 'Некорректная ссылка EPUB.'});
          }
        }
        for (var index = 0; index < element.childElements.length; index++) {
          final child = element.childElements.elementAt(index);
          visit(child, '$location/${child.name.local}[$index]', noteContext);
        }
      }
      visit(entry.value.rootElement, '$path/${entry.value.rootElement.name.local}', null);
    }
    for (final link in localFragmentLinks) {
      if (!(documentIds[link.source]?.contains(link.target) ?? false)) {
        final issue = {'source': link.source, 'target': '#${link.target}',
          'resolved_target': link.source, 'fragment': link.target};
        missingFragments.add(issue);
        navigationIssues.add({'kind': 'missing-fragment', 'source': link.source, 'target': '#${link.target}',
          'message': 'Внутренняя ссылка не найдена: #${link.target}'});
      } else {
        final count = documentIdCounts[link.source]?[link.target] ?? 0;
        if (count > 1) {
          navigationIssues.add({'kind': 'ambiguous-fragment', 'source': link.source, 'target': link.target,
            'message': 'Внутренняя ссылка ведёт к неоднозначному ID.'});
        }
        if (link.noterefId != null && !noteIds.contains(link.target)) {
          navigationIssues.add({'kind': 'noteref-target', 'source': link.source, 'target': link.target,
            'message': 'Ссылка-примечание ведёт не к распознанной сноске.'});
        }
      }
    }
    final orphanFootnotes = noteIds.difference(noterefTargets.keys.toSet());
    for (final noteId in orphanFootnotes) {
      navigationIssues.add({'kind': 'orphan-footnote', 'source': '', 'target': noteId,
        'message': 'Сноска не имеет входящей ссылки noteref: #$noteId'});
    }
    for (final noteId in noteIds.intersection(noterefTargets.keys.toSet())) {
      final expected = noterefTargets[noteId]!.where((id) => id.isNotEmpty).toSet();
      final actual = backlinksByNote[noteId] ?? <String>{};
      if (!actual.containsAll(expected)) missingBacklinks.add(noteId);
      for (final target in actual.difference(expected)) {
        brokenBacklinks.add({'source': noteId, 'target': target});
        navigationIssues.add({'kind': 'broken-backlink', 'source': noteId, 'target': target,
          'message': 'Обратная ссылка не соответствует ссылке noteref.'});
      }
    }
    final navigationHealthy = missingFragments.isEmpty && duplicateIds.isEmpty && navigationIssues.isEmpty;
    return {
      'file': fileName,
      'analysis_mode': 'offline_flutter',
      'offline_scope': 'ZIP integrity, package structure, manifest resource existence, spine references, internal link targets, duplicate IDs, legacy anchor names, fragment targets, footnote references and backlinks. Resource-path repairs are available offline for unique matches and explicitly approved ambiguous candidates; other repair types may require the native server.',
      'missing': missing,
      'missing_manifest': missingManifestResources,
      'missing_spine': missingSpine,
      'checked': resourceChecks,
      'unique_repairs': uniqueRepairs,
      'ambiguous_repairs': ambiguousRepairs,
      'navigation': {
        'healthy': navigationHealthy,
        'internal_links': internalLinks,
        'footnotes': footnotes,
        'note_backlinks': noteBacklinks,
        'issues': navigationIssues,
        'missing_fragments': missingFragments,
        'duplicate_ids': duplicateIds,
        'orphan_footnotes': orphanFootnotes.toList()..sort(),
        'missing_backlinks': missingBacklinks.toList()..sort(),
        'broken_backlinks': brokenBacklinks,
        'offline_scope': 'Internal links, duplicate IDs, legacy anchor names, fragment targets, footnote references and backlinks are checked. Automatic repair requires the native server.',
      },
      'warnings': warnings,
      'healthy': missing.isEmpty && missingManifestResources.isEmpty && missingSpine.isEmpty && warnings.isEmpty && navigationHealthy,
    };
  }

  /// Builds a read-only local structure report for formats handled by the
  /// offline Flutter engine. Parsing runs in a worker isolate.
  Future<Map<String, Object?>> analyzeStructure({
    required String fileName,
    required Uint8List input,
    int targetKb = 30,
    int longSectionThresholdWords = 8000,
  }) => Isolate.run(() => _analyzeStructureInIsolate(
    fileName,
    input,
    targetKb.clamp(1, 5000).toInt(),
    longSectionThresholdWords.clamp(100, 100000).toInt(),
  ));
  static const String _horizontalRuleMarker = '\uE000EINKXT_HORIZONTAL_RULE\uE001';
  static const String _preformattedMarker = '\uE000EINKXT_PREFORMATTED\uE001';
  static const String _preformattedLanguageSeparator = '\uE000EINKXT_CODE_LANGUAGE\uE001';

  String _normalizeCodeLanguage(String? value) {
    final candidate = (value ?? '').trim().replaceFirst(
      RegExp(r'^(?:language|lang)-', caseSensitive: false),
      '',
    );
    return RegExp(r'^[A-Za-z0-9_+#.-]{1,32}$').hasMatch(candidate)
        ? candidate
        : '';
  }

  String _codeLanguageFromAttributes(Map<Object?, String?> attributes) {
    final classes = (attributes['class'] ?? '').split(RegExp(r'\s+'));
    for (final token in classes) {
      final lower = token.toLowerCase();
      if (lower.startsWith('language-') || lower.startsWith('lang-')) {
        final language = _normalizeCodeLanguage(token);
        if (language.isNotEmpty) return language;
      }
    }
    return _normalizeCodeLanguage(
      attributes['data-language'] ?? attributes['data-lang'] ?? attributes['lang'],
    );
  }

  String _htmlCodeLanguage(html_dom.Element pre) {
    final ownLanguage = _codeLanguageFromAttributes({
      'class': pre.attributes['class'],
      'data-language': pre.attributes['data-language'],
      'data-lang': pre.attributes['data-lang'],
    });
    if (ownLanguage.isNotEmpty) return ownLanguage;
    final code = pre.querySelector('code');
    return code == null ? '' : _codeLanguageFromAttributes(code.attributes);
  }

  String _markdownCodeLanguage(md.Element pre) {
    final ownLanguage = _codeLanguageFromAttributes({
      'class': pre.attributes['class'],
      'data-language': pre.attributes['data-language'],
      'data-lang': pre.attributes['data-lang'],
    });
    if (ownLanguage.isNotEmpty) return ownLanguage;
    for (final child in pre.children ?? const <md.Node>[]) {
      if (child is md.Element && child.tag == 'code') {
        final language = _codeLanguageFromAttributes(child.attributes);
        if (language.isNotEmpty) return language;
      }
    }
    return '';
  }

  String _xmlCodeLanguage(XmlElement pre) {
    final ownLanguage = _codeLanguageFromAttributes({
      'class': pre.getAttribute('class'),
      'data-language': pre.getAttribute('data-language'),
      'data-lang': pre.getAttribute('data-lang'),
    });
    if (ownLanguage.isNotEmpty) return ownLanguage;
    for (final code in pre.descendants.whereType<XmlElement>()) {
      if (code.name.local.toLowerCase() != 'code') continue;
      final language = _codeLanguageFromAttributes({
        'class': code.getAttribute('class'),
        'data-language': code.getAttribute('data-language'),
        'data-lang': code.getAttribute('data-lang'),
        'lang': code.getAttribute('lang'),
      });
      if (language.isNotEmpty) return language;
    }
    return '';
  }

  String _makePreformattedBlock(String code, {String language = ''}) =>
      '$_preformattedMarker$language$_preformattedLanguageSeparator$code';

  String _preformattedCode(String value) {
    final separator = value.indexOf(
      _preformattedLanguageSeparator,
      _preformattedMarker.length,
    );
    return separator < 0
        ? value.substring(_preformattedMarker.length)
        : value.substring(separator + _preformattedLanguageSeparator.length);
  }

  String _preformattedLanguage(String value) {
    final separator = value.indexOf(
      _preformattedLanguageSeparator,
      _preformattedMarker.length,
    );
    return separator < 0
        ? ''
        : _normalizeCodeLanguage(value.substring(_preformattedMarker.length, separator));
  }
  bool _isPreformattedOfficeStyle(String? value) {
    final style = (value ?? '').toLowerCase().replaceAll(
      RegExp(r'[^a-z0-9]'),
      '',
    );
    return const {
      'code',
      'codeblock',
      'sourcecode',
      'sourcecodeblock',
      'preformatted',
      'preformattedtext',
      'htmlpreformatted',
      'verbatim',
      'plaintext',
      'computertext',
    }.contains(style);
  }

  static const supportedInputs = <String>{'txt', 'md', 'markdown', 'fb2', 'fb2zip', 'fb3', 'fb3zip', 'epub', 'kepub', 'docx', 'odt', 'rtf', 'html', 'htm', 'xhtml'};
  static const supportedOutputs = <String>{'txt', 'md', 'html', 'fb2', 'fb2zip', 'fb3', 'fb3zip', 'epub', 'epub2', 'kepub', 'docx', 'odt', 'rtf'};

  Map<String, Object?> _analyzeStructureSync(
    String fileName,
    Uint8List input,
    int targetKb,
    int longSectionThresholdWords,
  ) {
    final extension = _extension(fileName);
    if (!supportedInputs.contains(extension)) {
      throw FormatException('Офлайн-анализ структуры не поддерживает .$extension. Подключите нативный сервер.');
    }
    if (input.isEmpty) throw const FormatException('Файл пуст.');
    final isEpub = extension == 'epub' || extension == 'kepub';
    final isFb3 = extension == 'fb3' || extension == 'fb3zip';
    final isFb2Zip = extension == 'fb2zip';
    final isOffice = extension == 'docx' || extension == 'odt';
    final isRtf = extension == 'rtf';
    final isMarkdown = extension == 'md' || extension == 'markdown';
    final isHtml = extension == 'html' || extension == 'htm' || extension == 'xhtml';
    if ((isHtml || isRtf) && input.length > 32 * 1024 * 1024) {
      throw const FormatException('Документ превышает безопасный лимит офлайн-анализа 32 МиБ.');
    }
    final decoded = isFb3 || isFb2Zip || isEpub || isOffice ? null : _decode(input);
    final book = isFb3
        ? _parseFb3(input, fileName)
        : isFb2Zip
            ? _parseFb2Zip(input, fileName)
            : isEpub
            ? _parseEpub(input, fileName)
            : extension == 'docx'
                ? _parseDocx(input, fileName)
                : extension == 'odt'
                    ? _parseOdt(input, fileName)
                    : isRtf
                        ? _parseRtf(decoded!, fileName)
                        : extension == 'fb2'
                            ? _parseFb2(decoded!, fileName)
                            : isHtml
                                ? _parseHtml(decoded!, fileName)
                                : isMarkdown
                                    ? _parseMarkdown(decoded!, fileName)
                                    : _parseText(decoded!, fileName);

    final minimumLevel = book.sections.isEmpty
        ? null
        : book.sections.map((section) => section.level).reduce((a, b) => a < b ? a : b);
    final topLevelCount = minimumLevel == null
        ? 0
        : book.sections.where((section) => section.level == minimumLevel).length;
    final entries = <Map<String, Object?>>[];
    var missingHeadingCount = 0;
    var detectedTextHeadingCount = 0;
    if (book.sections.isNotEmpty) {
      for (var index = 0; index < book.sections.length; index++) {
        final section = book.sections[index];
        final title = section.title.trim();
        final text = section.paragraphs.join('\n');
        final words = _countWords(text);
        final bytes = utf8.encode(text).length;
        if (title.isEmpty) missingHeadingCount++;
        entries.add({
          'source_section_index': index,
          'title': title.isEmpty ? 'Раздел ${index + 1} (без заголовка)' : title,
          'estimated_text_bytes': bytes,
          'estimated_kb': double.parse((bytes / 1024).toStringAsFixed(1)),
          'words': words,
          'paragraphs': section.paragraphs.length,
          'exceeds_target': bytes > targetKb * 1024,
          'exceeds_long_section_threshold': words > longSectionThresholdWords,
          'level': section.level,
        });
      }
    } else {
      final paragraphs = book.paragraphs;
      final headingPattern = RegExp(
        r'^(?:#{1,6}\s+.+|(?:глава|chapter|часть|part)\s+(?:[0-9ivxlcdm]+|[а-яё]+).*)$',
        caseSensitive: false,
        unicode: true,
      );
      final groups = <({String title, List<String> paragraphs})>[];
      var currentTitle = book.title.trim().isEmpty ? 'Основной текст' : book.title.trim();
      var currentParagraphs = <String>[];
      for (final paragraph in paragraphs) {
        final value = paragraph.trim();
        if (value.isNotEmpty && headingPattern.hasMatch(value)) {
          detectedTextHeadingCount++;
          if (currentParagraphs.isNotEmpty) {
            groups.add((title: currentTitle, paragraphs: currentParagraphs));
          }
          currentTitle = value.replaceFirst(RegExp(r'^#{1,6}\s+'), '');
          currentParagraphs = <String>[];
        } else {
          currentParagraphs.add(paragraph);
        }
      }
      if (currentParagraphs.isNotEmpty || groups.isEmpty) {
        groups.add((title: currentTitle, paragraphs: currentParagraphs));
      }
      for (var index = 0; index < groups.length; index++) {
        final group = groups[index];
        final text = group.paragraphs.join('\n');
        final words = _countWords(text);
        final bytes = utf8.encode(text).length;
        entries.add({
          'source_section_index': index,
          'title': group.title,
          'estimated_text_bytes': bytes,
          'estimated_kb': double.parse((bytes / 1024).toStringAsFixed(1)),
          'words': words,
          'paragraphs': group.paragraphs.length,
          'exceeds_target': bytes > targetKb * 1024,
          'exceeds_long_section_threshold': words > longSectionThresholdWords,
          'level': 1,
        });
      }
      if (detectedTextHeadingCount == 0 && paragraphs.isNotEmpty) missingHeadingCount = 1;
    }

    final paragraphCount = entries.fold<int>(0, (sum, item) => sum + (item['paragraphs'] as int));
    final totalWords = entries.fold<int>(0, (sum, item) => sum + (item['words'] as int));
    final totalBytes = entries.fold<int>(0, (sum, item) => sum + (item['estimated_text_bytes'] as int));
    final longSections = entries.where((item) =>
      item['exceeds_target'] == true || item['exceeds_long_section_threshold'] == true
    ).toList();
    final warnings = <String>[];
    if (missingHeadingCount > 0) {
      warnings.add('Не удалось определить явные заголовки глав для части содержимого.');
    }
    if (longSections.isNotEmpty) {
      warnings.add('Обнаружены длинные разделы, превышающие целевой размер или порог слов.');
    }
    if (book.sections.isEmpty) {
      warnings.add('Формат не содержит распознанной иерархии разделов; показана оценка по текстовым заголовкам.');
    }
    return {
      'file': fileName,
      'analysis_mode': 'offline_flutter',
      'chapter_count': entries.length,
      'section_count': book.sections.length,
      'top_level_heading_count': topLevelCount > 0 ? topLevelCount : detectedTextHeadingCount,
      'paragraph_count': paragraphCount,
      'word_count': totalWords,
      'estimated_text_bytes': totalBytes,
      'estimated_kb': double.parse((totalBytes / 1024).toStringAsFixed(1)),
      'target_kb': targetKb,
      'long_section_threshold_words': longSectionThresholdWords,
      'missing_heading_count': missingHeadingCount,
      'asset_count': book.assets.length,
      'link_count': book.links.length,
      'proposed_splits': entries,
      'long_sections': longSections,
      'warnings': warnings,
    };
  }

  int _countWords(String text) =>
      RegExp(r'[\p{L}\p{N}]+', unicode: true).allMatches(text).length;

  BookContent _applyBookMetadataEdits(BookContent book, Map<String, Object> edits) => BookContent(
    title: edits['title'] as String? ?? book.title,
    author: edits.containsKey('authors')
        ? (edits['authors'] as List<String>).join('; ')
        : book.author,
    paragraphs: book.paragraphs,
    language: edits['language'] as String? ?? book.language,
    sections: book.sections,
    assets: book.assets,
    links: book.links,
    description: edits['description'] as String? ?? book.description,
    publisher: edits['publisher'] as String? ?? book.publisher,
    subjects: edits['subjects'] as List<String>? ?? book.subjects,
    identifier: edits.containsKey('identifiers')
        ? ((edits['identifiers'] as List<String>).firstOrNull ?? '')
        : book.identifier,
    date: edits['date'] as String? ?? book.date,
    rights: book.rights,
    epubMetadata: book.epubMetadata,
    series: edits['series'] as String? ?? book.series,
    seriesIndex: edits['series_index'] as String? ?? book.seriesIndex,
  );

  BookContent _applyCoverOverride(BookContent book, Map<String, Object> override) {
    if (override.isEmpty) return book;
    final action = override['action'];
    if (action == 'remove' && override.length == 1) {
      return _withCoverAsset(book, null);
    }
    final path = override['path'];
    if (action != 'set' || override.length != 2 || path is! String || path.isEmpty) {
      throw const FormatException('Некорректное действие с обложкой.');
    }
    final selected = book.assets.where((asset) => asset.id == path || asset.sourcePath == path).firstOrNull;
    if (selected == null || !selected.mediaType.startsWith('image/')) {
      throw const FormatException('Выбранное изображение не найдено среди ресурсов книги.');
    }
    return _withCoverAsset(book, selected.id);
  }

  BookContent _withCoverAsset(BookContent book, String? coverId) => BookContent(
    title: book.title,
    author: book.author,
    paragraphs: book.paragraphs,
    language: book.language,
    sections: book.sections,
    assets: book.assets.map((asset) => BookAsset(
      id: asset.id,
      marker: asset.marker,
      mediaType: asset.mediaType,
      bytes: asset.bytes,
      altText: asset.altText,
      sourcePath: asset.sourcePath,
      isCover: coverId != null && asset.id == coverId,
    )).toList(growable: false),
    links: book.links,
    description: book.description,
    publisher: book.publisher,
    subjects: book.subjects,
    identifier: book.identifier,
    date: book.date,
    rights: book.rights,
    epubMetadata: book.epubMetadata,
    series: book.series,
    seriesIndex: book.seriesIndex,
  );

  Future<ConvertedBook> convert({
    required String fileName,
    required Uint8List input,
    required String outputFormat,
    bool optimizeImages = false,
    bool optimizeCoverImages = true,
    bool optimizeInteriorImages = true,
    int imageMaxSide = 0,
    bool grayscaleImages = false,
    bool atkinsonDither = false,
    RasterTone rasterTone = const RasterTone(),
    int jpegQuality = 84,
    String txtEncoding = 'auto',
    String txtLineMode = 'paragraphs',
    String paragraphDetection = 'auto',
    bool splitChapters = false,
    int splitTargetKb = 30,
    Map<String, Object> metadataEdits = const {},
    Map<String, Object> coverOverride = const {},
    List<String> imageOptimizationExclusions = const [],
  }) => Isolate.run(() {
    final sourceExtension = _extension(fileName);
    final target = outputFormat.toLowerCase().replaceFirst('.', '');
    if (!supportedInputs.contains(sourceExtension)) {
      throw FormatException('Формат .$sourceExtension пока не поддерживается Flutter-движком.');
    }
    if (!supportedOutputs.contains(target)) {
      throw FormatException('Формат .$target пока не поддерживается Flutter-движком.');
    }
    if (splitTargetKb < 1 || splitTargetKb > 5000) {
      throw const FormatException('splitTargetKb must be between 1 and 5000.');
    }
    rasterTone.validate();
    final edits = validateMetadataEdits(metadataEdits);
    if (edits.isNotEmpty && !const {'epub', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip'}.contains(target)) {
      throw const FormatException('Metadata edits require EPUB, FB2 or FB3 conversion.');
    }
    if (const {'fb3', 'fb3zip'}.contains(target) &&
        (edits.containsKey('series') || edits.containsKey('series_index'))) {
      throw const FormatException('FB3 does not support series metadata edits.');
    }
    if (coverOverride.isNotEmpty &&
        !const {'epub', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip'}.contains(target)) {
      throw const FormatException('Изменение обложки требует вывода в EPUB, FB2 или FB3.');
    }
    final splitEpubChapters = splitChapters && const {'epub', 'epub2', 'kepub'}.contains(target);
    final isEpub = sourceExtension == 'epub' || sourceExtension == 'kepub';
    final isMarkdown = sourceExtension == 'md' || sourceExtension == 'markdown';
    final importedBook = _importBook(
      fileName, input, sourceExtension,
      splitEpubChapters: splitEpubChapters,
      txtEncoding: txtEncoding,
      txtLineMode: txtLineMode,
      paragraphDetection: paragraphDetection,
    );
    final book = _applyCoverOverride(importedBook, coverOverride);
    final metadataBook = const {'fb2', 'fb2zip', 'fb3', 'fb3zip'}.contains(target)
        ? _applyBookMetadataEdits(book, edits)
        : book;
    final outputBook = optimizeImages && const {'fb2', 'fb2zip', 'fb3', 'fb3zip', 'epub', 'epub2', 'kepub', 'docx', 'odt'}.contains(target)
        ? _processBookImages(
            metadataBook,
            maxSide: imageMaxSide,
            grayscale: grayscaleImages,
            atkinsonDither: atkinsonDither,
            rasterTone: rasterTone,
            jpegQuality: jpegQuality,
            excludedPaths: imageOptimizationExclusions.toSet(),
            optimizeCover: optimizeCoverImages,
            optimizeInterior: optimizeInteriorImages,
          )
        : metadataBook;
    final bytes = (isMarkdown && target == 'md') || (isEpub && target == 'epub' && !optimizeImages && !splitEpubChapters && edits.isEmpty && coverOverride.isEmpty)
        ? Uint8List.fromList(input)
        : switch (target) {
            'fb2' => Uint8List.fromList(utf8.encode(_writeFb2(outputBook))),
            'fb2zip' => _writeFb2Zip(outputBook, fileName),
            'fb3' => _writeFb3Package(outputBook),
            'fb3zip' => _writeFb3Zip(outputBook, fileName),
            'md' => Uint8List.fromList(utf8.encode(_writeText(outputBook, markdown: true))),
            'epub' => _writeEpub(outputBook, edits: edits),
            'kepub' => _writeEpub(outputBook, kepub: true, edits: edits),
            'epub2' => _writeEpub(outputBook, epub2: true, edits: edits),
            'docx' => _writeDocx(_flattenLinksForOffice(outputBook)),
            'odt' => _writeOdt(_flattenLinksForOffice(outputBook)),
            'rtf' => Uint8List.fromList(utf8.encode(_writeRtf(outputBook))),
            'html' => Uint8List.fromList(utf8.encode(_writeHtml(outputBook))),
            _ => Uint8List.fromList(utf8.encode(_writeText(outputBook))),
          };
    return ConvertedBook(
      fileName: switch (target) {
        'kepub' => '${_stem(fileName)}.kepub.epub',
        'fb2zip' => '${_stem(fileName)}.fb2.zip',
        'fb3zip' => '${_stem(fileName)}.fb3.zip',
        'epub2' => '${_stem(fileName)}.epub',
        _ => '${_stem(fileName)}.$target',
      },
      bytes: bytes,
      mimeType: switch (target) {
        'fb2' => 'application/x-fictionbook+xml',
        'fb2zip' || 'fb3' || 'fb3zip' => 'application/zip',
        'epub' || 'epub2' || 'kepub' => 'application/epub+zip',
        'docx' => 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        'odt' => 'application/vnd.oasis.opendocument.text',
        'rtf' => 'application/rtf',
        'html' => 'text/html;charset=utf-8',
        'md' => 'text/markdown',
        _ => 'text/plain',
      },
    );
  });

  BookContent _importBook(
    String fileName, Uint8List input, String extension, {
    bool splitEpubChapters = false,
    bool inspectImages = false,
    String txtEncoding = 'auto',
    String txtLineMode = 'paragraphs',
    String paragraphDetection = 'auto',
  }) {
    if (input.length > 32 * 1024 * 1024) {
      switch (extension) {
        case 'rtf':
          throw const FormatException('RTF document exceeds the 32 MiB import limit.');
        case 'html' || 'htm' || 'xhtml':
          throw const FormatException('HTML/XHTML document exceeds the 32 MiB import limit.');
      }
    }
    return switch (extension) {
      'fb3' || 'fb3zip' => _parseFb3(input, fileName),
      'fb2zip' => _parseFb2Zip(input, fileName),
      'epub' || 'kepub' => _parseEpub(input, fileName,
          splitChapters: splitEpubChapters, inspectImages: inspectImages),
      'docx' => _parseDocx(input, fileName),
      'odt' => _parseOdt(input, fileName),
      'rtf' => _parseRtf(_decode(input), fileName),
      'fb2' => _parseFb2(_decode(input), fileName),
      'html' || 'htm' || 'xhtml' => _parseHtml(_decode(input), fileName),
      'md' || 'markdown' => _parseMarkdown(_decodeWithEncoding(input, txtEncoding), fileName),
      'txt' => _parseText(
        _decodeWithEncoding(input, txtEncoding), fileName,
        lineMode: txtLineMode, paragraphDetection: paragraphDetection,
      ),
      _ => throw FormatException('Формат .$extension пока не поддерживается Flutter-движком.'),
    };
  }

  Future<Map<String, Object>> inspectBookMetadata({
    required String fileName,
    required Uint8List input,
    String txtEncoding = 'auto',
  }) => Isolate.run(() => _bookMetadata(_importBook(fileName, input, _extension(fileName), txtEncoding: txtEncoding)));

  Map<String, Object> _bookMetadata(BookContent book) => {
    'title': book.title,
    'language': book.language,
    'authors': book.author.isEmpty ? <String>[] : [book.author],
    'identifiers': book.identifier.isEmpty ? <String>[] : [book.identifier],
    'subjects': book.subjects,
    'description': book.description,
    'publisher': book.publisher,
    'date': book.date,
    'rights': book.rights,
    'series': book.series,
    'series_index': book.seriesIndex,
    ...?book.epubMetadata?.inspect(),
  };

  Future<List<BookAsset>> inspectBookImages({
    required String fileName,
    required Uint8List input,
    String txtEncoding = 'auto',
  }) => Isolate.run(() {
    final book = _importBook(fileName, input, _extension(fileName),
        inspectImages: true, txtEncoding: txtEncoding);
    return [
      ...book.assets.where((asset) => asset.isCover),
      ...book.assets.where((asset) => !asset.isCover),
    ];
  });

  Future<BookImagePreview> previewImage(BookAsset asset, {
    required bool optimize,
    required int maxSide,
    required bool grayscale,
    required RasterTone rasterTone,
    required int jpegQuality,
  }) => Isolate.run(() {
    final decoder = _rasterDecoder(asset);
    if (decoder == null) return const BookImagePreview();
    final size = _rasterSize(asset, decoder);
    if (!optimize) return BookImagePreview(originalSize: size);
    rasterTone.validate();
    final processed = _processImageAsset(asset,
        maxSide: maxSide, grayscale: grayscale, atkinsonDither: false,
        rasterTone: rasterTone, jpegQuality: jpegQuality);
    return BookImagePreview(
      originalSize: size,
      processed: processed,
      processedSize: identical(asset, processed)
          ? size
          : _rasterSize(processed, _rasterDecoder(processed)!),
    );
  });

  img.Decoder? _rasterDecoder(BookAsset asset) => switch (asset.mediaType) {
    'image/png' => img.PngDecoder(maxPixels: _maxImagePixels),
    'image/jpeg' => img.JpegDecoder(maxPixels: _maxImagePixels),
    _ => null,
  };

  (int, int) _rasterSize(BookAsset asset, img.Decoder decoder) {
    final info = decoder.startDecode(asset.bytes);
    if (info == null) throw FormatException('Unable to decode image ${asset.id}.');
    return (info.width, info.height);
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
    required RasterTone rasterTone,
    required int jpegQuality,
    required Set<String> excludedPaths,
    required bool optimizeCover,
    required bool optimizeInterior,
  }) {
    if (book.assets.isEmpty) return book;
    final assets = <BookAsset>[];
    final usedIds = book.assets.map((asset) => asset.id).toSet();
    final usedMarkers = book.assets.map((asset) => asset.marker).toSet();
    String uniqueValue(String base, Set<String> used) {
      var value = base;
      var suffix = 2;
      while (used.contains(value)) {
        value = '${base}_$suffix';
        suffix++;
      }
      used.add(value);
      return value;
    }
    for (final asset in book.assets) {
      final path = asset.sourcePath ?? (asset.isCover ? '@cover' : asset.id);
      final excluded = excludedPaths.contains(path) || (asset.isCover && excludedPaths.contains('@cover'));
      if (asset.isCover && optimizeCover != optimizeInterior) {
        final interior = asset.copyWith(isCover: false);
        assets.add(optimizeInterior && !excluded
            ? _processImageAsset(interior, maxSide: maxSide, grayscale: grayscale,
                atkinsonDither: atkinsonDither, rasterTone: rasterTone, jpegQuality: jpegQuality)
            : interior);
        final cover = asset.copyWith(
          id: uniqueValue('${asset.id}__cover', usedIds),
          marker: uniqueValue('${asset.marker}__cover', usedMarkers),
        );
        assets.add(optimizeCover && !excluded
            ? _processImageAsset(cover, maxSide: maxSide, grayscale: grayscale,
                atkinsonDither: atkinsonDither, rasterTone: rasterTone, jpegQuality: jpegQuality)
            : cover);
      } else {
        final enabled = asset.isCover ? optimizeCover : optimizeInterior;
        assets.add(enabled && !excluded
            ? _processImageAsset(asset, maxSide: maxSide, grayscale: grayscale,
                atkinsonDither: atkinsonDither, rasterTone: rasterTone, jpegQuality: jpegQuality)
            : asset);
      }
    }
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
      epubMetadata: book.epubMetadata,
      series: book.series,
      seriesIndex: book.seriesIndex,
    );
  }
  BookAsset _processImageAsset(BookAsset asset, {
    required int maxSide,
    required bool grayscale,
    required bool atkinsonDither,
    required RasterTone rasterTone,
    required int jpegQuality,
  }) {
    final isPng = asset.mediaType == 'image/png';
    final isJpeg = asset.mediaType == 'image/jpeg';
    // Preserve animated GIF/WebP and APNG resources exactly as supplied.
    if ((!isPng && !isJpeg) || (isPng && _isAnimatedPng(asset.bytes))) {
      return asset;
    }
    final decoder = _rasterDecoder(asset)!;
    var image = decoder.decode(asset.bytes);
    if (image == null) {
      throw FormatException('Не удалось декодировать изображение ${asset.id}.');
    }
    image = img.bakeOrientation(image);
    final shouldResize = maxSide > 0 &&
        (image.width > maxSide || image.height > maxSide);
    // Avoid rewriting PNG files when no visual transformation is requested;
    // this retains ancillary chunks and source metadata.
    if (isPng && !shouldResize && !grayscale && !rasterTone.adjustsColor) return asset;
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
    image = rasterTone.apply(image, grayscale: grayscale, legacyAtkinson: atkinsonDither);
    final processed = isJpeg
        ? img.encodeJpg(image, quality: jpegQuality.clamp(1, 100).toInt())
        : img.encodePng(image);
    return BookAsset(
      id: asset.id,
      marker: asset.marker,
      mediaType: asset.mediaType,
      bytes: processed,
      altText: asset.altText,
      sourcePath: asset.sourcePath,
      isCover: asset.isCover,
    );
  }

  String _extension(String name) {
    final lower = name.toLowerCase();
    if (lower.endsWith('.fb2.zip') || lower.endsWith('.fbz')) return 'fb2zip';
    if (lower.endsWith('.fb3.zip')) return 'fb3zip';
    if (lower.endsWith('.epub2') || lower.endsWith('.epub3')) return 'epub';
    if (lower.endsWith('.kepub.epub') || lower.endsWith('.kepub')) return 'kepub';
    final index = lower.lastIndexOf('.');
    return index < 0 ? '' : lower.substring(index + 1);
  }

  String _stem(String name) {
    final lower = name.toLowerCase();
    if (lower.endsWith('.fb2.zip')) return name.substring(0, name.length - '.fb2.zip'.length);
    if (lower.endsWith('.fbz')) return name.substring(0, name.length - '.fbz'.length);
    if (lower.endsWith('.fb3.zip')) return name.substring(0, name.length - '.fb3.zip'.length);
    if (lower.endsWith('.kepub.epub')) return name.substring(0, name.length - '.kepub.epub'.length);
    if (lower.endsWith('.kepub')) return name.substring(0, name.length - '.kepub'.length);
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

  String _decodeWithEncoding(Uint8List bytes, String encoding) {
    final normalized = encoding.trim().toLowerCase();
    if (normalized == 'auto') return _decode(bytes);
    if (normalized == 'utf-8' || normalized == 'utf-8-sig') {
      final payload = bytes.length >= 3 &&
              bytes[0] == 0xEF && bytes[1] == 0xBB && bytes[2] == 0xBF
          ? bytes.sublist(3)
          : bytes;
      return utf8.decode(payload);
    }
    if (normalized == 'cp1251' || normalized == 'windows-1251') {
      return _decodeWindows1251(bytes);
    }
    if (normalized == 'cp1252' || normalized == 'windows-1252') {
      return _decodeWindows1252(bytes);
    }
    if (normalized == 'latin-1' || normalized == 'iso-8859-1') {
      return latin1.decode(bytes);
    }
    if (normalized == 'utf-16') {
      if (bytes.length >= 2 && bytes[0] == 0xFE && bytes[1] == 0xFF) {
        return _decodeUtf16(bytes.sublist(2), littleEndian: false);
      }
      final payload = bytes.length >= 2 && bytes[0] == 0xFF && bytes[1] == 0xFE
          ? bytes.sublist(2)
          : bytes;
      return _decodeUtf16(payload, littleEndian: true);
    }
    if (normalized == 'utf-16-le') {
      final payload = bytes.length >= 2 && bytes[0] == 0xFF && bytes[1] == 0xFE
          ? bytes.sublist(2)
          : bytes;
      return _decodeUtf16(payload, littleEndian: true);
    }
    if (normalized == 'utf-16-be') {
      final payload = bytes.length >= 2 && bytes[0] == 0xFE && bytes[1] == 0xFF
          ? bytes.sublist(2)
          : bytes;
      return _decodeUtf16(payload, littleEndian: false);
    }
    if (normalized == 'utf-32') {
      if (bytes.length >= 4 &&
          bytes[0] == 0x00 && bytes[1] == 0x00 &&
          bytes[2] == 0xFE && bytes[3] == 0xFF) {
        return _decodeUtf32(bytes.sublist(4), littleEndian: false);
      }
      final payload = bytes.length >= 4 &&
              bytes[0] == 0xFF && bytes[1] == 0xFE &&
              bytes[2] == 0x00 && bytes[3] == 0x00
          ? bytes.sublist(4)
          : bytes;
      return _decodeUtf32(payload, littleEndian: true);
    }
    if (normalized == 'utf-32-le') {
      final payload = bytes.length >= 4 &&
              bytes[0] == 0xFF && bytes[1] == 0xFE &&
              bytes[2] == 0x00 && bytes[3] == 0x00
          ? bytes.sublist(4)
          : bytes;
      return _decodeUtf32(payload, littleEndian: true);
    }
    if (normalized == 'utf-32-be') {
      final payload = bytes.length >= 4 &&
              bytes[0] == 0x00 && bytes[1] == 0x00 &&
              bytes[2] == 0xFE && bytes[3] == 0xFF
          ? bytes.sublist(4)
          : bytes;
      return _decodeUtf32(payload, littleEndian: false);
    }
    throw FormatException('Неподдерживаемая кодировка TXT/Markdown: $encoding');
  }

  String _decodeWindows1252(Uint8List bytes) {
    const high = '\u20AC\u0081\u201A\u0192\u201E\u2026\u2020\u2021'
        '\u02C6\u2030\u0160\u2039\u0152\u008D\u017D\u008F'
        '\u0090\u2018\u2019\u201C\u201D\u2022\u2013\u2014'
        '\u02DC\u2122\u0161\u203A\u0153\u009D\u017E\u0178';
    final output = StringBuffer();
    for (final byte in bytes) {
      output.write(byte < 0x80 || byte >= 0xA0
          ? String.fromCharCode(byte)
          : high[byte - 0x80]);
    }
    return output.toString();
  }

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

  static const _fb3BodyNamespace = 'http://www.fictionbook.org/FictionBook3/body';
  static const _fb3DescriptionNamespace = 'http://www.fictionbook.org/FictionBook3/description';
  static const _fb3RelationshipsNamespace = 'http://schemas.openxmlformats.org/package/2006/relationships';
  static const _fb3ContentTypesNamespace = 'http://schemas.openxmlformats.org/package/2006/content-types';
  static const _fb3ImageRelationship = 'http://www.fictionbook.org/FictionBook3/relationships/image';

  String _fb3RelationshipPath(String sourcePart) {
    if (sourcePart.isEmpty) return '_rels/.rels';
    final slash = sourcePart.lastIndexOf('/');
    final directory = slash < 0 ? '' : sourcePart.substring(0, slash + 1);
    final name = slash < 0 ? sourcePart : sourcePart.substring(slash + 1);
    return '${directory}_rels/$name.rels';
  }

  String _fb3ResolveTarget(String target, String sourcePart) {
    final decoded = Uri.decodeComponent(target.trim());
    if (decoded.isEmpty || decoded.contains('\\') || decoded.contains('\u0000')) {
      throw const FormatException('FB3 содержит небезопасную OPC-ссылку.');
    }
    final slash = sourcePart.lastIndexOf('/');
    final base = sourcePart.isEmpty || slash < 0 ? '' : sourcePart.substring(0, slash + 1);
    final combined = decoded.startsWith('/') ? decoded.substring(1) : '$base$decoded';
    final parts = <String>[];
    for (final part in combined.split('/')) {
      if (part.isEmpty || part == '.') continue;
      if (part == '..') {
        if (parts.isEmpty) throw const FormatException('FB3 OPC-ссылка выходит за пределы пакета.');
        parts.removeLast();
      } else {
        parts.add(part);
      }
    }
    if (parts.isEmpty) throw const FormatException('FB3 содержит пустую OPC-ссылку.');
    return parts.join('/');
  }

  String _fb3MediaType(String path) {
    final lower = path.toLowerCase();
    if (lower.endsWith('.png')) return 'image/png';
    if (lower.endsWith('.jpg') || lower.endsWith('.jpeg')) return 'image/jpeg';
    if (lower.endsWith('.gif')) return 'image/gif';
    if (lower.endsWith('.webp')) return 'image/webp';
    return 'application/octet-stream';
  }

  BookContent _parseFb3(Uint8List bytes, String fileName, [int depth = 0]) {
    if (depth > 2) throw const FormatException('Вложенность FB3 ZIP превышает допустимый предел.');
    if (bytes.isEmpty || bytes.length > _maxEpubInputBytes) {
      throw const FormatException('Размер FB3 пуст или превышает лимит 128 МиБ.');
    }
    _preflightZipArchive(bytes, 'FB3');
    final archive = ZipDecoder().decodeBytes(bytes, verify: true, throwOnError: true);
    if (archive.isEmpty || archive.length > _maxEpubEntries) {
      throw const FormatException('FB3 содержит недопустимое количество ZIP-записей.');
    }
    final files = <String, ArchiveFile>{};
    var totalUncompressed = 0;
    for (final entry in archive.files) {
      _validateArchiveEntryName(entry.name);
      final key = entry.name.toLowerCase();
      if (files.containsKey(key)) throw FormatException('FB3 содержит повторяющиеся пути: ${entry.name}');
      if (entry.isSymbolicLink) throw const FormatException('FB3 не должен содержать символические ссылки.');
      if (entry.size < 0 || entry.size > _maxEpubEntryBytes) {
        throw FormatException('FB3 ZIP-запись превышает лимит: ${entry.name}');
      }
      totalUncompressed += entry.size;
      if (totalUncompressed > _maxEpubTotalBytes) {
        throw const FormatException('Распакованный FB3 превышает лимит 256 МиБ.');
      }
      files[key] = entry;
    }

    final hasDescriptionPart = files.keys.any((name) => name.endsWith('fb3/description.xml'));
    if (!hasDescriptionPart && !files.containsKey('_rels/.rels')) {
      final nested = archive.files.where((entry) =>
          entry.isFile && entry.name.toLowerCase().endsWith('.fb3')).toList(growable: false);
      if (nested.length == 1) {
        return _parseFb3(Uint8List.fromList(nested.single.content), fileName, depth + 1);
      }
    }

    ArchiveFile? fileAt(String path) => files[path.toLowerCase()];
    String findPart(String suffix) {
      final found = files.entries
          .where((entry) => entry.value.isFile && entry.key.endsWith(suffix.toLowerCase()))
          .map((entry) => entry.value.name)
          .toList(growable: false);
      if (found.length != 1) {
        throw FormatException(found.isEmpty
            ? 'FB3 не содержит обязательную часть $suffix.'
            : 'FB3 содержит неоднозначные части $suffix.');
      }
      return found.single;
    }
    XmlDocument readXml(String path) {
      final file = fileAt(path);
      if (file == null || !file.isFile) throw FormatException('FB3 не содержит файл $path.');
      final content = file.content;
      if (content.length != file.size) throw FormatException('Повреждённая ZIP-запись FB3: $path');
      try {
        return XmlDocument.parse(utf8.decode(content, allowMalformed: false));
      } catch (_) {
        throw const FormatException('Некорректный XML FB3.');
      }
    }
    Map<String, Map<String, String>> readRelationships(String sourcePart) {
      final path = _fb3RelationshipPath(sourcePart);
      final relationFile = fileAt(path);
      if (relationFile == null) return <String, Map<String, String>>{};
      final root = readXml(path).rootElement;
      if (root.name.local != 'Relationships') {
        throw FormatException('Некорректный корневой элемент FB3 relationships: $path');
      }
      final result = <String, Map<String, String>>{};
      for (final relation in root.childElements.where((element) => element.name.local == 'Relationship')) {
        final id = relation.getAttribute('Id') ?? '';
        final type = relation.getAttribute('Type') ?? '';
        final target = relation.getAttribute('Target') ?? '';
        final mode = (relation.getAttribute('TargetMode') ?? 'Internal').toLowerCase();
        if (id.isEmpty || type.isEmpty || target.isEmpty || result.containsKey(id) ||
            (mode != 'internal' && mode != 'external')) {
          throw FormatException('Некорректная или повторяющаяся FB3 relationship в $path.');
        }
        result[id] = <String, String>{
          'type': type,
          'mode': mode,
          'target': mode == 'external' ? target : _fb3ResolveTarget(target, sourcePart),
        };
      }
      return result;
    }

    final rootRelations = readRelationships('');
    var descriptionPath = '';
    for (final relation in rootRelations.values) {
      final type = relation['type']!.toLowerCase();
      if (relation['mode'] == 'internal' &&
          (type.endsWith('/book') || type.contains('description'))) {
        descriptionPath = relation['target']!;
        break;
      }
    }
    if (descriptionPath.isEmpty) descriptionPath = findPart('fb3/description.xml');
    final descriptionRoot = readXml(descriptionPath).rootElement;
    if (descriptionRoot.name.local != 'fb3-description') {
      throw const FormatException('FB3 description имеет неверный корневой элемент.');
    }
    final descriptionRelations = readRelationships(descriptionPath);
    var bodyPath = '';
    for (final relation in descriptionRelations.values) {
      if (relation['mode'] == 'internal' &&
          relation['type']!.toLowerCase().contains('/body')) {
        bodyPath = relation['target']!;
        break;
      }
    }
    if (bodyPath.isEmpty) {
      try {
        bodyPath = findPart('fb3/body.xml');
      } on FormatException {
        final nested = archive.files.where((entry) =>
            entry.isFile && entry.name.toLowerCase().endsWith('.fb3')).toList(growable: false);
        if (nested.length != 1) rethrow;
        return _parseFb3(Uint8List.fromList(nested.single.content), fileName, depth + 1);
      }
    }
    final bodyRoot = readXml(bodyPath).rootElement;
    if (bodyRoot.name.local != 'fb3-body') {
      throw const FormatException('FB3 body имеет неверный корневой элемент.');
    }
    final bodyRelations = readRelationships(bodyPath);
    final imageTargets = <String, String>{};
    for (final entry in bodyRelations.entries) {
      final relation = entry.value;
      if (relation['mode'] == 'internal' &&
          relation['type']!.toLowerCase().contains('image')) {
        final target = relation['target']!;
        final imageFile = fileAt(target);
        if (imageFile == null || !imageFile.isFile) {
          throw FormatException('FB3 image relationship target is missing: $target.');
        }
        imageTargets[entry.key] = target;
      }
    }

    XmlElement? firstDescendant(XmlElement? root, String localName) {
      if (root == null) return null;
      for (final element in root.descendants.whereType<XmlElement>()) {
        if (element.name.local == localName) return element;
      }
      return null;
    }
    String descendantText(XmlElement? root, String localName) =>
        firstDescendant(root, localName)?.innerText.trim() ?? '';
    final titleNode = firstDescendant(descriptionRoot, 'title');
    final title = descendantText(titleNode, 'main').isNotEmpty
        ? descendantText(titleNode, 'main')
        : titleNode?.innerText.trim() ?? '';
    final authorNames = <String>[];
    final relationsNode = firstDescendant(descriptionRoot, 'fb3-relations');
    for (final subject in relationsNode?.childElements ?? const <XmlElement>[]) {
      if (subject.name.local != 'subject' || subject.getAttribute('link') != 'author') continue;
      final parts = ['first-name', 'middle-name', 'last-name']
          .map((name) => descendantText(subject, name))
          .where((part) => part.isNotEmpty)
          .toList(growable: false);
      final author = parts.isEmpty ? descendantText(firstDescendant(subject, 'title'), 'main') : parts.join(' ');
      if (author.isNotEmpty) authorNames.add(author);
    }
    final classification = firstDescendant(descriptionRoot, 'fb3-classification');
    final subjects = (classification?.childElements ?? const <XmlElement>[])
        .where((element) => element.name.local == 'subject')
        .map((element) => element.innerText.trim())
        .where((value) => value.isNotEmpty)
        .toList(growable: false);
    final annotation = firstDescendant(descriptionRoot, 'annotation');
    final description = (annotation?.childElements ?? const <XmlElement>[])
        .where((element) => element.name.local == 'p')
        .map((element) => element.innerText.trim())
        .where((value) => value.isNotEmpty)
        .join(' ');
    final written = firstDescendant(descriptionRoot, 'written');
    final date = descendantText(written, 'date');
    final publisher = descendantText(firstDescendant(descriptionRoot, 'paper-publish-info'), 'title');
    final documentInfo = firstDescendant(descriptionRoot, 'document-info');
    final identifier = documentInfo?.getAttribute('id') ?? descendantText(documentInfo, 'id');
    final rights = descendantText(descriptionRoot, 'rights');

    final binaryXml = StringBuffer();
    var imageCount = 0;
    var totalImageBytes = 0;
    String convertBodyNode(XmlNode node, {int depth = 0}) {
      if (depth > 256) throw const FormatException('FB3 XML nesting exceeds the 256-level safety limit.');
      if (node is XmlText) return _escapeXml(node.value);
      if (node is! XmlElement) return '';
      final tag = node.name.local.toLowerCase();
      if (const {'script', 'style', 'object', 'embed', 'iframe', 'svg', 'math', 'canvas', 'nav'}.contains(tag)) {
        return '';
      }
      if (tag == 'img' || tag == 'image') {
        final source = node.getAttribute('src') ?? node.getAttribute('href') ?? node.getAttribute('id') ?? '';
        final relationId = source.startsWith('#') ? source.substring(1) : source;
        final target = imageTargets[relationId] ??
            (source.isNotEmpty && !source.startsWith('#') ? _fb3ResolveTarget(source, bodyPath) : '');
        final imageFile = target.isEmpty ? null : fileAt(target);
        if (imageFile != null && imageFile.isFile && imageFile.size > 0 &&
            imageFile.size <= _maxEpubEntryBytes &&
            imageFile.size <= _maxEpubImageAssetsBytes - totalImageBytes) {
          final imageBytes = Uint8List.fromList(imageFile.content);
          final mediaType = _fb3MediaType(target);
          if (_officeImageSignatureMatches(imageBytes, mediaType)) {
            final dimensions = _officeRasterDimensions(imageBytes, mediaType);
            if (dimensions != null && dimensions[0] * dimensions[1] <= _maxImagePixels) {
              final decoded = img.decodeImage(imageBytes);
              if (decoded != null && decoded.width == dimensions[0] && decoded.height == dimensions[1]) {
                imageCount++;
                totalImageBytes += imageBytes.length;
                final binaryId = 'fb3-image-$imageCount';
                binaryXml.write('<binary id="$binaryId" content-type="$mediaType">${base64.encode(imageBytes)}</binary>');
                return '<image l:href="#$binaryId"/>';
              }
            }
          }
        }
        return _escapeXml(node.getAttribute('alt') ?? '');
      }
      final attributes = StringBuffer();
      for (final attribute in node.attributes) {
        final name = attribute.name.local;
        if (name == 'src') continue;
        final outputName = tag == 'a' && name == 'href' ? 'l:href' : name;
        attributes.write(' $outputName="${_escapeXml(attribute.value)}"');
      }
      final children = node.children.map((child) => convertBodyNode(child, depth: depth + 1)).join();
      return '<$tag$attributes>$children</$tag>';
    }

    final bodyContent = bodyRoot.children.map((node) => convertBodyNode(node)).join();
    final fb2 = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
      '<description><title-info><genre>other</genre>',
    );
    if (authorNames.isNotEmpty) {
      for (final name in authorNames) {
        final parts = name.trim().split(RegExp(r'\s+'));
        if (parts.isEmpty || parts.first.isEmpty) continue;
        fb2.write('<author><first-name>${_escapeXml(parts.first)}</first-name>'
            '<last-name>${_escapeXml(parts.skip(1).join(' '))}</last-name></author>');
      }
    }
    fb2.write('<book-title>${_escapeXml(title.isEmpty ? _stem(fileName) : title)}</book-title>');
    if (description.isNotEmpty) fb2.write('<annotation><p>${_escapeXml(description)}</p></annotation>');
    if (subjects.isNotEmpty) fb2.write('<keywords>${_escapeXml(subjects.join(', '))}</keywords>');
    if (date.isNotEmpty) fb2.write('<date>${_escapeXml(date)}</date>');
    if (rights.isNotEmpty) fb2.write('<custom-info info-type="rights">${_escapeXml(rights)}</custom-info>');
    fb2.write('<lang>${_escapeXml(descendantText(descriptionRoot, 'lang').isEmpty ? 'und' : descendantText(descriptionRoot, 'lang'))}</lang>');
    fb2.write('</title-info>');
    if (publisher.isNotEmpty) fb2.write('<publish-info><publisher>${_escapeXml(publisher)}</publisher></publish-info>');
    if (identifier.isNotEmpty) fb2.write('<document-info><id>${_escapeXml(identifier)}</id></document-info>');
    fb2.write('</description><body>$bodyContent</body>${binaryXml.toString()}</FictionBook>');
    return _parseFb2(fb2.toString(), fileName);
  }

  Uint8List _writeFb3Package(BookContent book) {
    final fb2 = XmlDocument.parse(_writeFb2(book));
    XmlElement? sourceBody;
    final binaries = <String, XmlElement>{};
    for (final element in fb2.descendants.whereType<XmlElement>()) {
      if (element.name.local == 'body' && sourceBody == null) sourceBody = element;
      if (element.name.local == 'binary') {
        final id = element.getAttribute('id') ?? '';
        if (id.isNotEmpty) binaries[id] = element;
      }
    }
    final imageEntries = <Map<String, Object>>[];
    final imageRelations = <Map<String, String>>[];
    var imageCount = 0;
    var totalImageBytes = 0;
    String convertNode(XmlNode node) {
      if (node is XmlText) return _escapeXml(node.value);
      if (node is! XmlElement) return '';
      final tag = node.name.local.toLowerCase();
      if (tag == 'image') {
        final href = node.attributes
            .where((attribute) => attribute.name.local == 'href')
            .map((attribute) => attribute.value)
            .firstOrNull ?? '';
        final id = href.startsWith('#') ? href.substring(1) : href;
        final binary = binaries[id];
        if (binary != null) {
          try {
            final data = Uint8List.fromList(base64.decode(binary.innerText.replaceAll(RegExp(r'\s+'), '')));
            final mediaType = (binary.getAttribute('content-type') ?? '').toLowerCase();
            if (data.isNotEmpty && data.length <= _maxEpubEntryBytes &&
                _officeImageSignatureMatches(data, mediaType)) {
              final dimensions = _officeRasterDimensions(data, mediaType);
              if (dimensions != null && dimensions[0] * dimensions[1] <= _maxImagePixels) {
                final extension = switch (mediaType) {
                  'image/png' => 'png',
                  'image/jpeg' => 'jpg',
                  'image/gif' => 'gif',
                  'image/webp' => 'webp',
                  _ => '',
                };
                if (extension.isNotEmpty) {
                  if (data.length > _maxEpubImageAssetsBytes - totalImageBytes) {
                    throw const FormatException('FB3 image resources exceed the 64 MiB aggregate limit.');
                  }
                  if (imageCount >= _maxEpubEntries) {
                    throw const FormatException('FB3 contains too many image resources.');
                  }
                  imageCount++;
                  totalImageBytes += data.length;
                  final target = 'fb3/img/image_$imageCount.$extension';
                  final relationId = 'image_$imageCount';
                  imageEntries.add(<String, Object>{
                    'target': target,
                    'bytes': data,
                    'mediaType': mediaType,
                  });
                  imageRelations.add(<String, String>{
                    'id': relationId,
                    'target': target,
                  });
                  return '<img src="$relationId"/>';
                }
              }
            }
          } on Object {
            // Invalid or unsupported source images are omitted rather than copied unchecked.
          }
        }
        return '';
      }
      final attributes = StringBuffer();
      for (final attribute in node.attributes) {
        final name = attribute.name.local;
        if (name == 'href' && tag != 'a') continue;
        attributes.write(' $name="${_escapeXml(attribute.value)}"');
      }
      final children = node.children.map(convertNode).join();
      return '<$tag$attributes>$children</$tag>';
    }

    final bodyContent = sourceBody?.children.map(convertNode).join() ?? '';
    final authorXml = _splitAuthors(book.author).asMap().entries.map((entry) {
      final parts = entry.value.split(RegExp(r'\s+'));
      return '<subject id="einkxt-author-${entry.key + 1}" link="author">'
          '<title><main>${_escapeXml(entry.value)}</main></title>'
          '<first-name>${_escapeXml(parts.first)}</first-name>'
          '<last-name>${_escapeXml(parts.skip(1).join(' '))}</last-name></subject>';
    }).join();
    final annotationXml = book.description.isEmpty
        ? ''
        : '<annotation><p>${_escapeXml(book.description)}</p></annotation>';
    final subjectsXml = book.subjects.map((subject) => '<subject>${_escapeXml(subject)}</subject>').join();
    final dateXml = book.date.isEmpty
        ? ''
        : '<written><date value="${_escapeXml(book.date.length > 10 ? book.date.substring(0, 10) : book.date)}">${_escapeXml(book.date)}</date></written>';
    final publisherXml = book.publisher.isEmpty
        ? ''
        : '<paper-publish-info><title>${_escapeXml(book.publisher)}</title></paper-publish-info>';
    final identifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    final descriptionXml = '<?xml version="1.0" encoding="UTF-8"?>'
        '<fb3-description xmlns="$_fb3DescriptionNamespace" version="1.0">'
        '<title><main>${_escapeXml(book.title)}</main></title>'
        '${annotationXml.isEmpty ? '' : annotationXml}'
        '<fb3-relations>$authorXml</fb3-relations>'
        '<fb3-classification><class contents="standalone">novel</class>$subjectsXml</fb3-classification>'
        '<lang>${_escapeXml(book.language.isEmpty ? 'und' : book.language)}</lang>'
        '$dateXml$publisherXml'
        '<document-info id="${_escapeXml(identifier)}"><created>${DateTime.now().toUtc().toIso8601String()}</created></document-info>'
        '${book.rights.isEmpty ? '' : '<rights>${_escapeXml(book.rights)}</rights>'}'
        '</fb3-description>';
    final bodyXml = '<?xml version="1.0" encoding="UTF-8"?>'
        '<fb3-body xmlns="$_fb3BodyNamespace">$bodyContent</fb3-body>';
    final contentTypes = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Types xmlns="$_fb3ContentTypesNamespace">'
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
      '<Default Extension="xml" ContentType="application/xml"/>'
      '<Override PartName="/fb3/description.xml" ContentType="application/fb3-description+xml"/>'
      '<Override PartName="/fb3/body.xml" ContentType="application/fb3-body+xml"/>',
    );
    final seenExtensions = <String>{'rels', 'xml'};
    for (final image in imageEntries) {
      final target = image['target']! as String;
      final mediaType = image['mediaType']! as String;
      final extension = target.substring(target.lastIndexOf('.') + 1);
      if (seenExtensions.add(extension)) {
        contentTypes.write('<Default Extension="$extension" ContentType="$mediaType"/>');
      }
    }
    contentTypes.write('</Types>');
    final rootRelationships = '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="$_fb3RelationshipsNamespace">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="meta/core.xml"/>'
        '<Relationship Id="rId2" Type="http://www.fictionbook.org/FictionBook3/relationships/Book" Target="fb3/description.xml"/>'
        '</Relationships>';
    final descriptionRelationships = '<?xml version="1.0" encoding="UTF-8"?>'
        '<Relationships xmlns="$_fb3RelationshipsNamespace">'
        '<Relationship Id="rId1" Type="http://www.fictionbook.org/FictionBook3/relationships/body" Target="body.xml"/>'
        '</Relationships>';
    final bodyRelationshipXml = StringBuffer(
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<Relationships xmlns="$_fb3RelationshipsNamespace">',
    );
    for (final relation in imageRelations) {
      bodyRelationshipXml.write('<Relationship Id="${relation['id']}" Type="$_fb3ImageRelationship" Target="/${relation['target']}"/>');
    }
    bodyRelationshipXml.write('</Relationships>');
    final coreXml = '<?xml version="1.0" encoding="UTF-8"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:title>${_escapeXml(book.title)}</dc:title>'
        '<dc:creator>${_escapeXml(book.author)}</dc:creator>'
        '</cp:coreProperties>';

    final archive = Archive();
    void addText(String path, String content) {
      final bytes = utf8.encode(content);
      archive.addFile(ArchiveFile(path, bytes.length, bytes));
    }
    addText('[Content_Types].xml', contentTypes.toString());
    addText('_rels/.rels', rootRelationships);
    addText('fb3/description.xml', descriptionXml);
    addText('fb3/body.xml', bodyXml);
    addText('fb3/_rels/description.xml.rels', descriptionRelationships);
    addText('fb3/_rels/body.xml.rels', bodyRelationshipXml.toString());
    addText('meta/core.xml', coreXml);
    for (final image in imageEntries) {
      final data = image['bytes']! as Uint8List;
      archive.addFile(ArchiveFile(image['target']! as String, data.length, data));
    }
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  Uint8List _writeFb3Zip(BookContent book, String fileName) {
    final package = _writeFb3Package(book);
    final archive = Archive();
    final innerName = '${_stem(fileName)}.fb3';
    archive.addFile(ArchiveFile(innerName, package.length, package));
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  BookContent _parseEpub(Uint8List bytes, String fileName, {
    bool splitChapters = false,
    bool inspectImages = false,
  }) {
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
    final legacyCoverId = metadataElement.childElements
        .where((node) => node.name.local == 'meta' && node.getAttribute('name')?.toLowerCase() == 'cover')
        .firstOrNull?.getAttribute('content');
    String? coverPath;
    var coverPriority = 0;
    for (final entry in items.entries) {
      final item = entry.value;
      final mediaType = (item.getAttribute('media-type') ?? '').toLowerCase();
      final href = item.getAttribute('href');
      final supported = _supportedRasterImageMediaTypes.contains(mediaType);
      if ((!supported && !(inspectImages && mediaType.startsWith('image/'))) ||
          href == null || href.isEmpty) {
        continue;
      }
      try {
        final path = _resolveEpubPath(opfPath, href);
        imageManifestPaths[path] = mediaType;
        final properties = (item.getAttribute('properties') ?? '').split(RegExp(r'\s+'));
        final priority = properties.contains('cover-image') ? 3
            : entry.key == legacyCoverId ? 2 : entry.key.toLowerCase() == 'cover' ? 1 : 0;
        if (priority > coverPriority && archive.find(path)?.isFile == true) {
          coverPath = path;
          coverPriority = priority;
        }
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
    BookAsset? imageAsset(String imagePath, String altText) {
      final mediaType = imageManifestPaths[imagePath];
      if (mediaType == null) return null;
      final existing = assetsByPath[imagePath];
      if (existing != null) return existing;
      final imageFile = archive.find(imagePath);
      if (imageFile == null || !imageFile.isFile || imageFile.isSymbolicLink ||
          imageFile.size <= 0 || imageFile.size > _maxEpubEntryBytes ||
          imageFile.size > _maxEpubImageAssetsBytes - totalImageAssetBytes) {
        return null;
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
        sourcePath: imagePath,
        isCover: imagePath == coverPath,
      );
      assets.add(asset);
      assetsByPath[imagePath] = asset;
      totalImageAssetBytes += decoded.length;
      imageFile.clear();
      return asset;
    }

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
        return imageAsset(imagePath, altText)?.marker ?? altText;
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
      final topLevelNodes = body.children.toList(growable: false);
      bool containsHeading(XmlNode node) {
        bool isHeading(XmlElement element) =>
            const {'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'title'}
                .contains(element.name.local.toLowerCase()) &&
            element.innerText.trim().isNotEmpty;
        if (node is! XmlElement) return false;
        return isHeading(node) ||
            node.descendants.whereType<XmlElement>().any(isHeading);
      }
      final headingCandidates = <int>[
        for (var index = 0; index < topLevelNodes.length; index++)
          if (containsHeading(topLevelNodes[index])) index,
      ];
      final chunkStarts = splitChapters && headingCandidates.length > 1
          ? <int>[0, ...headingCandidates.skip(1)]
          : <int>[0];
      for (var chunkIndex = 0; chunkIndex < chunkStarts.length; chunkIndex++) {
        final chunkStart = chunkStarts[chunkIndex];
        final chunkEnd = chunkIndex + 1 < chunkStarts.length
            ? chunkStarts[chunkIndex + 1] - 1
            : topLevelNodes.length - 1;
        final chapterParagraphs = <String>[];
        final chapterListTypes = <int, String>{};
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
        if (const {'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'title'}.contains(tag) && firstHeading) {
          firstHeading = false;
          final heading = plainText(node, basePath: chapterPath).trim();
          if (heading.isNotEmpty) {
            if (!titleFound && tag == 'h1') {
              title = heading;
              titleFound = true;
            } else {
              sectionTitle = heading;
              if (!navigationLevels.containsKey(chapterPath)) {
                sectionLevel = tag == 'title' ? 1 : int.parse(tag.substring(1));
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
            if (orderedList) chapterListTypes[chapterParagraphs.length] = orderedListType;
            chapterParagraphs.add('$indent$marker$value');
          }
          for (final child in node.childElements.where(
            (element) => element.name.local == 'ul' || element.name.local == 'ol',
          )) {
            collect(child, listDepth: listDepth);
          }
          return;
        }
        if (tag == 'pre') {
          // A preformatted block is a semantic block, not a prose paragraph:
          // trimming here destroys leading indentation and terminal newlines.
          chapterParagraphs.add(
            _makePreformattedBlock(
              plainText(node, basePath: chapterPath),
              language: _xmlCodeLanguage(node),
            ),
          );
          return;
        }
        if (const {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote',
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
        if (topLevelNodes.isEmpty) {
          collect(body);
        } else {
          for (var nodeIndex = chunkStart; nodeIndex <= chunkEnd; nodeIndex++) {
            collect(topLevelNodes[nodeIndex]);
          }
        }
        paragraphs.addAll(chapterParagraphs);
        if (chapterParagraphs.isNotEmpty || sectionTitle.isNotEmpty) {
          sections.add(BookSection(
            title: sectionTitle,
            paragraphs: chapterParagraphs,
            level: sectionLevel,
            listTypes: Map<int, String>.unmodifiable(chapterListTypes),
          ));
        }
      }
    }
    if (paragraphs.isEmpty) throw const FormatException('В EPUB не найден читаемый текст в документах spine.');
    if (coverPath != null) imageAsset(coverPath, '');
    if (inspectImages) {
      for (final imagePath in imageManifestPaths.keys) {
        imageAsset(imagePath, '');
      }
    }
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
      epubMetadata: EpubSourceMetadata(metadataElement, uidId: uniqueIdentifierId,
        prefix: opf.rootElement.getAttribute('prefix')),
    );
  }


  String _renderEpubBlocks(
    List<String> paragraphs,
    String Function(String) renderInline, {
    Map<int, String> listTypes = const <int, String>{},
    bool epub2 = false,
  }) {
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
      const values = <String, int>{'M':1000,'CM':900,'D':500,'CD':400,'C':100,'XC':90,'L':50,'XL':40,'X':10,'IX':9,'V':5,'IV':4,'I':1};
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
      if (int.tryParse(marker) != null) return '1';
      if (RegExp(r'^[ivxlcdm]+').hasMatch(marker) && marker == marker.toLowerCase()) return 'i';
      if (RegExp(r'^[IVXLCDM]+').hasMatch(marker) && marker == marker.toUpperCase()) return 'I';
      return marker == marker.toLowerCase() ? 'a' : 'A';
    }

    String renderList(Map<String, dynamic> node) {
      final type = node['type'] as String;
      final ordered = type != '-';
      final tag = ordered ? 'ol' : 'ul';
      final typeAttribute = !epub2 && ordered && type != '1' ? ' type="$type"' : '';
      final start = node['start'] as int;
      final startAttribute = !epub2 && ordered && start != 1 ? ' start="$start"' : '';
      final items = (node['items'] as List<Map<String, dynamic>>).map((item) {
        final value = item['value'] as int;
        final expected = item['expected'] as int;
        final valueAttribute = !epub2 && ordered && value != expected ? ' value="$value"' : '';
        final children = item['children'] as List<Map<String, dynamic>>;
        final nested = children.map(renderList).join();
        final marker = epub2 && ordered
            ? '<span>${_escapeXml(_orderedListMarker(value, type))}</span>'
            : '';
        return '<li$valueAttribute>$marker${renderInline(item['text'] as String)}$nested</li>';
      }).join();
      final epub2OrderedStyle = epub2 && ordered ? ' style="list-style-type: none;"' : '';
      return '<$tag$typeAttribute$startAttribute$epub2OrderedStyle>$items</$tag>';
    }

    void flushLists() {
      if (listStack.isNotEmpty) output.write(renderList(listStack.first));
      listStack.clear();
      itemStack.clear();
    }

    for (var paragraphIndex = 0; paragraphIndex < paragraphs.length; paragraphIndex++) {
      final paragraph = paragraphs[paragraphIndex];
      if (paragraph.startsWith(_preformattedMarker)) {
        flushLists();
        final code = _preformattedCode(paragraph);
        final language = _preformattedLanguage(paragraph);
        final classAttribute = language.isEmpty
            ? ''
            : ' class="language-${_escapeXml(language)}"';
        output.write('<pre><code$classAttribute>${_escapeXml(code)}</code></pre>');
        continue;
      }
      if (paragraph == _horizontalRuleMarker) {
        flushLists();
        output.write('<hr />');
        continue;
      }
      final match = RegExp(r'^( *)([-*+]|[0-9]+|[A-Za-z]+)(?:\.\s+|\s+)').firstMatch(paragraph);
      final rawMarker = match?.group(2) ?? '';
      final isBulletMarker = const {'-', '*', '+'}.contains(rawMarker);
      final markerNeedsPunctuation = rawMarker.isNotEmpty && !isBulletMarker &&
          !(match?.group(0)?.contains('.') ?? false);
      final ambiguousAlphabeticMarker = RegExp(r'^[A-Za-z]+
        flushLists();
        output.write('<p>${renderInline(paragraph).replaceAll('\n', '<br />')}</p>');
        continue;
      }
      final depth = (match.group(1)!.length / 4).floor();
      final marker = match.group(2)!;
      final remainder = paragraph.substring(match.end).trimLeft();
      final type = listTypes[paragraphIndex] ??
          (marker == '-' || marker == '*' || marker == '+' ? '-' : markerType(marker));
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
        if (depth == 0) {
          flushLists();
          listStack.add(<String, dynamic>{'type': type, 'start': value, 'items': <Map<String, dynamic>>[]});
        } else {
          listStack.removeLast();
          final parent = itemStack[depth - 1];
          final sibling = <String, dynamic>{
            'type': type,
            'start': value,
            'items': <Map<String, dynamic>>[],
          };
          (parent['children'] as List<Map<String, dynamic>>).add(sibling);
          listStack.add(sibling);
          if (itemStack.length > depth) itemStack.removeRange(depth, itemStack.length);
        }
      }
      final items = listStack.last['items'] as List<Map<String, dynamic>>;
      final expected = items.isEmpty ? listStack.last['start'] as int : (items.last['value'] as int) + 1;
      final item = <String, dynamic>{'text':remainder,'value':value,'expected':expected,'children':<Map<String, dynamic>>[]};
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

  Uint8List _writeEpub(
    BookContent book, {
    bool epub2 = false,
    bool kepub = false,
    Map<String, Object> edits = const {},
  }) {
    if (epub2 && kepub) {
      throw const FormatException('KEPUB output requires EPUB 3.0.');
    }
    final archive = Archive();
    final mime = utf8.encode('application/epub+zip');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/container.xml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/>'
        '</rootfiles></container>'));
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
    String? coverId;
    final assetManifestItems = <String>[];
    for (final asset in book.assets) {
      final extension = imageExtensions[asset.mediaType];
      if (extension == null || asset.bytes.isEmpty) continue;
      final href = 'images/${asset.id}.$extension';
      epubAssets[asset] = href;
      final isCover = asset.isCover && coverId == null;
      if (isCover) coverId = _escapeXml(asset.id);
      final coverProperties = isCover && !epub2 ? ' properties="cover-image"' : '';
      assetManifestItems.add(
        '<item id="${_escapeXml(asset.id)}" href="$href" media-type="${_escapeXml(asset.mediaType)}"$coverProperties/>',
      );
      archive.add(ArchiveFile('EPUB/$href', asset.bytes.length, asset.bytes));
    }
    final metadata = buildEpubMetadata(
      source: _bookMetadata(book), edits: edits, epub: book.epubMetadata,
      epub2: epub2, coverId: coverId, escape: _escapeXml,
    );
    var koboChapterNumber = 0;
    var koboSpanNumber = 0;
    String renderKepubText(String text) {
      if (!kepub || text.isEmpty) return _escapeXml(text);
      final output = StringBuffer();
      final characters = text.runes.toList(growable: false);
      var start = 0;
      while (start < characters.length) {
        var end = start + 500;
        if (end < characters.length) {
          for (var index = end; index > start; index--) {
            if (characters[index] == 0x20) {
              end = index;
              break;
            }
          }
        } else {
          end = characters.length;
        }
        if (end <= start) end = start + 500;
        if (end > characters.length) end = characters.length;
        final chunk = String.fromCharCodes(characters, start, end);
        koboSpanNumber++;
        output.write(
          '<span class="koboSpan" id="kobo.$koboChapterNumber.$koboSpanNumber">'
          '${_escapeXml(chunk)}</span>',
        );
        start = end;
      }
      return output.toString();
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
          output.write(renderKepubText(value.substring(cursor)));
          break;
        }
        output.write(renderKepubText(value.substring(cursor, nextIndex)));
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
      koboChapterNumber = index + 1;
      koboSpanNumber = 0;
      final section = sections[index];
      final number = (index + 1).toString().padLeft(3, '0');
      final id = 'chapter-$number';
      final href = 'text/$id.xhtml';
      final heading = section.title.isEmpty ? 'Chapter ${index + 1}' : section.title;
      chapterItems.add('<item id="$id" href="$href" media-type="application/xhtml+xml"/>');
      spineItems.add('<itemref idref="$id"/>');
      if (section.title.isNotEmpty || epub2) {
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
      final blocks = _renderEpubBlocks(
        section.paragraphs,
        renderEpubInline,
        listTypes: section.listTypes,
        epub2: epub2,
      );
      final headingLevel = section.level.clamp(1, 6);
      final chapterHeading = section.title.isEmpty ? '' : '<h$headingLevel>${renderEpubInline(section.title)}</h$headingLevel>';
      final languageAttribute = epub2
          ? 'xml:lang="${_escapeXml(metadata.language)}"'
          : 'xml:lang="${_escapeXml(metadata.language)}" lang="${_escapeXml(metadata.language)}"';
      final documentType = epub2
          ? '<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" "http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">'
          : '';
      final bodyOpen = epub2
          ? '<body><div>'
          : '<body><section epub:type="bodymatter" xmlns:epub="http://www.idpf.org/2007/ops">';
      final bodyClose = epub2 ? '</div></body>' : '</section></body>';
      archive.add(ArchiveFile.string('EPUB/$href',
          '<?xml version="1.0" encoding="UTF-8"?>'
          '$documentType'
          '<html xmlns="http://www.w3.org/1999/xhtml" $languageAttribute>'
          '<head><title>${_escapeXml(heading)}</title><link rel="stylesheet" href="../style.css"/></head>'
          '$bodyOpen$chapterHeading$blocks$bodyClose</html>'));
    }
    final ncxManifest = epub2
        ? '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>'
        : '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>';
    final epubVersion = epub2 ? '2.0' : '3.0';
    final spineToc = epub2 ? ' toc="ncx"' : '';
    archive.add(ArchiveFile.string('EPUB/package.opf',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" version="$epubVersion" '
        'unique-identifier="${_escapeXml(metadata.uidId)}"${metadata.declarations}>'
        '<metadata>${metadata.elements}</metadata>'
        '<manifest>$ncxManifest'
        '${chapterItems.join()}${assetManifestItems.join()}<item id="style" href="style.css" media-type="text/css"/></manifest>'
        '<spine$spineToc>${spineItems.join()}</spine></package>'));
    String renderNavigationNode(Map<String, dynamic> node) {
      final children = (node['children'] as List<Map<String, dynamic>>)
          .map(renderNavigationNode)
          .join();
      final nested = children.isEmpty ? '' : '<ol>$children</ol>';
      return '<li><a href="${node['href']}">${_escapeXml(node['title'] as String)}</a>$nested</li>';
    }
    final navigationItems = navigationRoots.map(renderNavigationNode).join();
    if (epub2) {
      var playOrder = 0;
      String renderNcxNode(Map<String, dynamic> node) {
        playOrder++;
        final number = playOrder.toString();
        final children = (node['children'] as List<Map<String, dynamic>>)
            .map(renderNcxNode)
            .join();
        return '<navPoint id="navPoint-$number" playOrder="$playOrder">'
            '<navLabel><text>${_escapeXml(node['title'] as String)}</text></navLabel>'
            '<content src="${node['href']}"/>$children'
            '</navPoint>';
      }
      final navPoints = navigationRoots.map(renderNcxNode).join();
      archive.add(ArchiveFile.string('EPUB/toc.ncx',
          '<?xml version="1.0" encoding="UTF-8"?>'
          '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
          '<head><meta name="dtb:uid" content="${_escapeXml(metadata.uid)}"/>'
          '<meta name="dtb:depth" content="1"/><meta name="dtb:totalPageCount" content="0"/>'
          '<meta name="dtb:maxPageNumber" content="0"/></head>'
          '<docTitle><text>${_escapeXml(metadata.title)}</text></docTitle>'
          '<navMap>$navPoints</navMap></ncx>'));
    } else {
      archive.add(ArchiveFile.string('EPUB/nav.xhtml',
          '<?xml version="1.0" encoding="UTF-8"?>'
          '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
          '<head><title>Contents</title></head><body><nav epub:type="toc" id="toc">'
          '<h1>Contents</h1><ol>$navigationItems'
          '</ol></nav></body></html>'));
    }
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
    final numberingXml = _officeXml(archive, 'word/numbering.xml', required: false);
    final abstractNumbering = <String, Map<int, _OfficeNumberingLevel>>{};
    final numberToAbstract = <String, String>{};
    final numberStartOverrides = <String, Map<int, int>>{};
    if (numberingXml.isNotEmpty) {
      final numberingDocument = XmlDocument.parse(numberingXml);
      for (final abstract in numberingDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'abstractNum')) {
        final abstractId = _officeAttribute(abstract, 'abstractNumId');
        if (abstractId.isEmpty) continue;
        final levels = <int, _OfficeNumberingLevel>{};
        for (final level in abstract.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'lvl')) {
          final levelIndex = int.tryParse(_officeAttribute(level, 'ilvl')) ?? 0;
          final formatElement = level.descendants.whereType<XmlElement>()
              .where((element) => element.name.local == 'numFmt').firstOrNull;
          final markerElement = level.descendants.whereType<XmlElement>()
              .where((element) => element.name.local == 'lvlText').firstOrNull;
          final startElement = level.descendants.whereType<XmlElement>()
              .where((element) => element.name.local == 'start').firstOrNull;
          levels[levelIndex] = _OfficeNumberingLevel(
            format: formatElement == null ? 'decimal' : _officeAttribute(formatElement, 'val'),
            start: startElement == null ? 1 : (int.tryParse(_officeAttribute(startElement, 'val')) ?? 1),
            marker: markerElement == null ? '%${levelIndex + 1}.' : _officeAttribute(markerElement, 'val'),
          );
        }
        abstractNumbering[abstractId] = levels;
      }
      for (final number in numberingDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'num')) {
        final numberId = _officeAttribute(number, 'numId');
        final abstractElement = number.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'abstractNumId').firstOrNull;
        if (numberId.isEmpty || abstractElement == null) continue;
        numberToAbstract[numberId] = _officeAttribute(abstractElement, 'val');
        final overrides = <int, int>{};
        for (final override in number.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'lvlOverride')) {
          final levelIndex = int.tryParse(_officeAttribute(override, 'ilvl')) ?? 0;
          final startOverride = override.descendants.whereType<XmlElement>()
              .where((element) => element.name.local == 'startOverride').firstOrNull;
          if (startOverride != null) {
            overrides[levelIndex] = int.tryParse(_officeAttribute(startOverride, 'val')) ?? 1;
          }
        }
        numberStartOverrides[numberId] = overrides;
      }
    }

    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    var sectionListTypes = <int, String>{};
    final listCounters = <String, int>{};
    final previousListLevels = <String, int>{};

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
          listTypes: Map.unmodifiable(sectionListTypes),
        ));
      }
      sectionTitle = '';
      sectionLevel = 1;
      sectionParagraphs = <String>[];
      sectionListTypes = <int, String>{};
    }

    String? numberedParagraph(XmlElement paragraph) {
      final numbering = paragraph.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'numPr').firstOrNull;
      if (numbering == null) return null;
      final numberElement = numbering.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'numId').firstOrNull;
      if (numberElement == null) return null;
      final numberId = _officeAttribute(numberElement, 'val');
      if (numberId.isEmpty || numberId == '0') return null;
      final levelElement = numbering.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'ilvl').firstOrNull;
      final levelIndex = levelElement == null ? 0 : (int.tryParse(_officeAttribute(levelElement, 'val')) ?? 0).clamp(0, 8).toInt();
      final abstractId = numberToAbstract[numberId];
      final level = abstractId == null ? null : abstractNumbering[abstractId]?[levelIndex];
      final format = level?.format ?? 'bullet';
      final type = _officeListTypeForFormat(format);
      final key = '$numberId:$levelIndex';
      final previousLevel = previousListLevels[numberId];
      if (previousLevel != null && levelIndex != previousLevel) {
        final boundary = levelIndex < previousLevel ? levelIndex + 1 : levelIndex;
        listCounters.removeWhere((counterKey, _) =>
            counterKey.startsWith('$numberId:') &&
            (int.tryParse(counterKey.split(':').last) ?? 0) >= boundary);
      }
      final current = listCounters.containsKey(key)
          ? listCounters[key]! + 1
          : numberStartOverrides[numberId]?[levelIndex] ?? level?.start ?? 1;
      listCounters[key] = current;
      previousListLevels[numberId] = levelIndex;

      if (type == 'bullet') {
        final marker = level?.marker ?? '•';
        final glyph = marker.contains('%') ? '•' : marker;
        return '${List<String>.filled(levelIndex, '    ').join()}$glyph ';
      }
      final rawMarker = level?.marker ?? '%${levelIndex + 1}.';
      final placeholders = RegExp(r'%([1-9])').allMatches(rawMarker).toList(growable: false);
      final indentation = List<String>.filled(levelIndex, '    ').join();
      if (placeholders.isEmpty) return '$indentation$rawMarker ';
      var renderedMarker = rawMarker;
      for (final placeholder in placeholders) {
        final referencedLevel = int.parse(placeholder.group(1)!) - 1;
        final referencedLevelInfo = abstractId == null
            ? null
            : abstractNumbering[abstractId]?[referencedLevel];
        final referencedValue = referencedLevel == levelIndex
            ? current
            : listCounters['$numberId:$referencedLevel'] ?? referencedLevelInfo?.start ?? 1;
        final referencedFormat = referencedLevelInfo?.format ??
            (referencedLevel == levelIndex ? format : 'decimal');
        renderedMarker = renderedMarker.replaceAll(
          placeholder.group(0)!,
          _officeFormattedNumber(referencedValue, referencedFormat),
        );
      }
      return '$indentation$renderedMarker ';
    }

    for (final paragraph in body.descendants.whereType<XmlElement>().where((element) => element.name.local == 'p')) {
      final styleElements = paragraph.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'pStyle').toList(growable: false);
      final style = styleElements.isEmpty ? '' : _officeAttribute(styleElements.first, 'val');
      if (_isPreformattedOfficeStyle(style)) {
        final code = _wordParagraphText(
          paragraph,
          imageRelationships: imageRelationships,
        );
        final block = _makePreformattedBlock(code);
        paragraphs.add(block);
        sectionParagraphs.add(block);
        previousListLevels.clear();
        continue;
      }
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
        continue;
      }
      if (value.isEmpty) continue;
      final marker = numberedParagraph(paragraph);
      final text = marker == null ? value : '$marker$value';
      if (marker == null) {
        previousListLevels.clear();
      } else {
        final numbering = paragraph.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'numPr').firstOrNull;
        final numberElement = numbering?.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'numId').firstOrNull;
        final levelElement = numbering?.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'ilvl').firstOrNull;
        final numberId = numberElement == null ? '' : _officeAttribute(numberElement, 'val');
        final levelIndex = levelElement == null ? 0 : (int.tryParse(_officeAttribute(levelElement, 'val')) ?? 0).clamp(0, 8).toInt();
        final abstractId = numberToAbstract[numberId];
        final level = abstractId == null ? null : abstractNumbering[abstractId]?[levelIndex];
        final type = _officeListTypeForFormat(level?.format ?? 'bullet');
        if (type != 'bullet') sectionListTypes[sectionParagraphs.length] = type;
      }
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
    final listStyleDocuments = <XmlDocument>[document];
    final stylesXml = _officeXml(archive, 'styles.xml', required: false);
    if (stylesXml.isNotEmpty) listStyleDocuments.add(XmlDocument.parse(stylesXml));
    final odtListStyles = <String, Map<int, _OfficeNumberingLevel>>{};
    for (final styleDocument in listStyleDocuments) {
      for (final listStyle in styleDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'list-style')) {
        final styleName = _officeAttribute(listStyle, 'name');
        if (styleName.isEmpty) continue;
        final levels = odtListStyles.putIfAbsent(styleName, () => <int, _OfficeNumberingLevel>{});
        for (final level in listStyle.childElements) {
          final levelNumber = int.tryParse(_officeAttribute(level, 'level')) ?? 1;
          final levelIndex = (levelNumber - 1).clamp(0, 8).toInt();
          if (level.name.local == 'list-level-style-number') {
            levels[levelIndex] = _OfficeNumberingLevel(
              format: _officeAttribute(level, 'num-format').isEmpty
                  ? '1'
                  : _officeAttribute(level, 'num-format'),
              start: int.tryParse(_officeAttribute(level, 'start-value')) ?? 1,
              marker: _officeAttribute(level, 'num-suffix').isEmpty
                  ? '.'
                  : _officeAttribute(level, 'num-suffix'),
            );
          } else if (level.name.local == 'list-level-style-bullet') {
            levels[levelIndex] = _OfficeNumberingLevel(
              format: 'bullet',
              start: 1,
              marker: _officeAttribute(level, 'bullet-char').isEmpty
                  ? '•'
                  : _officeAttribute(level, 'bullet-char'),
            );
          }
        }
      }
    }

    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    var sectionListTypes = <int, String>{};
    final listCounters = <String, int>{};

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
          listTypes: Map.unmodifiable(sectionListTypes),
        ));
      }
      sectionTitle = '';
      sectionLevel = 1;
      sectionParagraphs = <String>[];
      sectionListTypes = <int, String>{};
    }

    void addParagraph(String value, {String? listType}) {
      final text = value.replaceAll('\u00a0', ' ').trimRight();
      if (text.trim().isEmpty) return;
      if (listType != null && listType != 'bullet') {
        sectionListTypes[sectionParagraphs.length] = listType;
      }
      paragraphs.add(text);
      sectionParagraphs.add(text);
    }

    String listMarker(String styleName, int depth, int value) {
      final level = odtListStyles[styleName]?[depth] ??
          odtListStyles[styleName]?[0];
      final type = _officeListTypeForFormat(level?.format ?? 'bullet');
      if (type == 'bullet') {
        return '${level?.marker.isNotEmpty == true ? level!.marker : '•'} ';
      }
      final label = switch (type) {
        'a' => _alphaListNumber(value, 0x61),
        'A' => _alphaListNumber(value, 0x41),
        'i' => _romanListNumber(value).toLowerCase(),
        'I' => _romanListNumber(value),
        _ => '$value',
      };
      return '$label${level?.marker.isNotEmpty == true ? level!.marker : '.'} ';
    }

    void processList(XmlElement list, int depth) {
      final styleName = _officeAttribute(list, 'style-name');
      final counterKey = '$styleName:$depth';
      for (final item in list.childElements.where((element) => element.name.local == 'list-item')) {
        final explicitStart = int.tryParse(_officeAttribute(item, 'start-value'));
        final current = explicitStart ?? (listCounters[counterKey] ?? 0) + 1;
        listCounters[counterKey] = current;
        final level = odtListStyles[styleName]?[depth] ?? odtListStyles[styleName]?[0];
        final type = _officeListTypeForFormat(level?.format ?? 'bullet');
        final prefix = '${List<String>.filled(depth.clamp(0, 8).toInt(), '    ').join()}${listMarker(styleName, depth, current)}';
        var firstParagraph = true;
        for (final child in item.childElements) {
          if (child.name.local == 'p' || child.name.local == 'h') {
            final value = _odtParagraphText(
              child,
              imageAssetsByHref: imageAssetsByHref,
            ).replaceAll('\u00a0', ' ').trim();
            if (value.isNotEmpty) {
              addParagraph(firstParagraph ? '$prefix$value' : '${List<String>.filled((depth + 1).clamp(0, 9).toInt(), '    ').join()}$value',
                  listType: firstParagraph ? type : null);
              firstParagraph = false;
            }
          } else if (child.name.local == 'list') {
            processList(child, depth + 1);
          }
        }
      }
    }

    void processBlock(XmlElement element) {
      if (element.name.local == 'h') {
        final value = _odtParagraphText(
          element,
          imageAssetsByHref: imageAssetsByHref,
        ).replaceAll('\u00a0', ' ').trim();
        if (value.isEmpty) return;
        flushSection();
        sectionTitle = value;
        final outlineLevel = int.tryParse(_officeAttribute(element, 'outline-level')) ?? 1;
        sectionLevel = outlineLevel.clamp(1, 9).toInt();
        return;
      }
      if (element.name.local == 'p') {
        if (_isPreformattedOfficeStyle(_officeAttribute(element, 'style-name'))) {
          final code = _odtParagraphText(
            element,
            imageAssetsByHref: imageAssetsByHref,
          );
          final block = _makePreformattedBlock(code);
          paragraphs.add(block);
          sectionParagraphs.add(block);
          return;
        }
        addParagraph(_odtParagraphText(
          element,
          imageAssetsByHref: imageAssetsByHref,
        ));
        return;
      }
      if (element.name.local == 'list') {
        processList(element, 0);
        return;
      }
      for (final child in element.childElements) {
        processBlock(child);
      }
    }

    final officeText = document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'text').firstOrNull;
    if (officeText != null) {
      for (final child in officeText.childElements) {
        processBlock(child);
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
      if (tag == 'hr') {
        addParagraph(_horizontalRuleMarker);
        return;
      }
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
      if (tag == 'pre') {
        final blockText = _decodeMarkdownEntities(plainText(node));
        addParagraph(
          _makePreformattedBlock(
            blockText,
            language: _markdownCodeLanguage(node),
          ),
        );
        return;
      }
      if (tag == 'p') {
        addParagraph(plainText(node).trim());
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
        if (tag == 'br') return '\n';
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
    var sectionListTypes = <int, String>{};

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
          listTypes: Map<int, String>.unmodifiable(sectionListTypes),
        ));
      }
    }

    void addParagraph(String value, {String? listType}) {
      if (value.isEmpty) return;
      if (listType != null) sectionListTypes[sectionParagraphs.length] = listType;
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
        sectionListTypes = <int, String>{};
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
        final requestedListType = tag == 'ol' ? node.attributes['type'] ?? '1' : '1';
        final listType = const {'1', 'a', 'A', 'i', 'I'}.contains(requestedListType)
            ? requestedListType
            : '1';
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
          addParagraph('$indent$marker$value', listType: orderedList ? orderedListType : null);
        }
        for (final child in node.children.where(
          (element) => element.localName == 'ul' || element.localName == 'ol',
        )) {
          collect(child, depth: depth + 1, listDepth: listDepth);
        }
        return;
      }
      if (tag == 'pre') {
        addParagraph(
          _makePreformattedBlock(
            plainText(node, depth: depth),
            language: _htmlCodeLanguage(node),
          ),
        );
        return;
      }
      if (tag == 'p' || tag == 'blockquote') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'hr') {
        addParagraph(_horizontalRuleMarker);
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
      // Generic HTML containers can mix inline text with block descendants.
      // Accumulate adjacent inline nodes into one paragraph instead of treating
      // every text node as a separate paragraph (which split text around <em>,
      // <strong>, <span> and other inline elements).
      const blockTags = <String>{
        'address', 'article', 'aside', 'blockquote', 'caption', 'dd', 'details', 'dialog', 'div',
        'dl', 'dt', 'fieldset', 'figcaption', 'figure', 'footer', 'form',
        'header', 'hr', 'main', 'menu', 'nav', 'ol', 'p', 'pre', 'section', 'summary',
        'table', 'tbody', 'tfoot', 'thead', 'ul',
      };
      var inlineText = StringBuffer();
      void flushInlineText() {
        final value = inlineText.toString().trim();
        if (value.isNotEmpty) addParagraph(value);
        inlineText = StringBuffer();
      }
      for (final child in node.nodes) {
        if (child is html_dom.Element) {
          final childTag = child.localName?.toLowerCase() ?? '';
          final isHeading = RegExp(r'^h[1-6]$').hasMatch(childTag);
          if (blockTags.contains(childTag) || isHeading || childTag == 'tr') {
            flushInlineText();
            collect(child, depth: depth + 1, listDepth: listDepth);
            continue;
          }
        }
        inlineText.write(plainText(child, depth: depth + 1));
      }
      flushInlineText();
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

  String _decodeRtf(String source) {
    if (!source.trimLeft().startsWith(r'{\rtf')) {
      throw const FormatException('Файл не содержит корректный заголовок RTF.');
    }
    final output = StringBuffer();
    final groups = <bool>[];
    var skipDestination = false;
    var unicodeFallback = 1;
    var fallbackRemaining = 0;
    var binaryRemaining = 0;
    var ansiCodePage = 1252;
    var index = 0;
    const destinations = {
      'fonttbl', 'colortbl', 'stylesheet', 'info', 'pict', 'object',
      'header', 'headerl', 'headerr', 'footer', 'footerl', 'footerr',
      'filetbl', 'listtable', 'listoverridetable', 'revtbl', 'xmlnstbl',
      'generator', 'datastore', 'themedata', 'colorschememapping',
    };
    while (index < source.length) {
      final unit = source.codeUnitAt(index++);
      if (binaryRemaining > 0) {
        binaryRemaining--;
        continue;
      }
      if (unit == 0x7b) {
        if (groups.length >= 256) throw const FormatException('Превышена допустимая вложенность RTF.');
        groups.add(skipDestination);
        continue;
      }
      if (unit == 0x7d) {
        if (groups.isEmpty) throw const FormatException('Несбалансированные группы RTF.');
        skipDestination = groups.removeLast();
        continue;
      }
      if (unit != 0x5c) {
        if (skipDestination) continue;
        if (fallbackRemaining > 0) {
          fallbackRemaining--;
          continue;
        }
        if (unit == 0x0d || unit == 0x0a) continue;
        output.writeCharCode(unit);
        continue;
      }
      if (index >= source.length) break;
      final next = source.codeUnitAt(index);
      if (next == 0x5c || next == 0x7b || next == 0x7d) {
        index++;
        if (!skipDestination && fallbackRemaining == 0) output.writeCharCode(next);
        if (fallbackRemaining > 0) fallbackRemaining--;
        continue;
      }
      if (next == 0x27) {
        index++;
        if (index + 1 >= source.length) throw const FormatException('Обрезанная hex-последовательность RTF.');
        final hex = source.substring(index, index + 2);
        final byte = int.tryParse(hex, radix: 16);
        if (byte == null) throw const FormatException('Некорректная hex-последовательность RTF.');
        index += 2;
        if (!skipDestination && fallbackRemaining == 0) {
          output.writeCharCode(byte < 0x80 ? byte : ansiCodePage == 1251 ? _windows1251High.codeUnitAt(byte - 0x80) : byte >= 0xa0 ? byte : const <int>[0x20ac,0x81,0x201a,0x192,0x201e,0x2026,0x2020,0x2021,0x2c6,0x2030,0x160,0x2039,0x152,0x8d,0x17d,0x8f,0x90,0x2018,0x2019,0x201c,0x201d,0x2022,0x2013,0x2014,0x2dc,0x2122,0x161,0x203a,0x153,0x9d,0x17e,0x178][byte - 0x80]);
        } else if (fallbackRemaining > 0) {
          fallbackRemaining--;
        }
        continue;
      }
      if (next == 0x2a) {
        index++;
        skipDestination = true;
        continue;
      }
      if (!((next >= 0x41 && next <= 0x5a) || (next >= 0x61 && next <= 0x7a))) {
        index++;
        if (!skipDestination && fallbackRemaining == 0) {
          if (next == 0x7e) output.write(' ');
          if (next == 0x2d) output.write('­');
          if (next == 0x5f) output.write('‑');
        } else if (fallbackRemaining > 0) {
          fallbackRemaining--;
        }
        continue;
      }
      final start = index;
      while (index < source.length) {
        final ch = source.codeUnitAt(index);
        if (!((ch >= 0x41 && ch <= 0x5a) || (ch >= 0x61 && ch <= 0x7a))) break;
        index++;
      }
      final word = source.substring(start, index).toLowerCase();
      var sign = 1;
      if (index < source.length && source.codeUnitAt(index) == 0x2d) {
        sign = -1;
        index++;
      }
      final numberStart = index;
      while (index < source.length) {
        final ch = source.codeUnitAt(index);
        if (ch < 0x30 || ch > 0x39) break;
        index++;
      }
      final number = numberStart == index ? null : sign * int.parse(source.substring(numberStart, index));
      if (index < source.length && source.codeUnitAt(index) == 0x20) index++;
      if (word == 'bin' && number != null) {
        if (number < 0 || number > source.length - index) {
          throw const FormatException('Некорректная длина бинарного блока RTF.');
        }
        binaryRemaining = number;
        continue;
      }
      if (skipDestination) continue;
      if (word == 'ansicpg' && number != null) {
        ansiCodePage = number;
      } else if (word == 'uc' && number != null) {
        unicodeFallback = number.clamp(0, 16).toInt();
      } else if (word == 'u' && number != null) {
        final code = number < 0 ? number + 65536 : number;
        output.writeCharCode(code.clamp(0, 65535).toInt());
        fallbackRemaining = unicodeFallback;
      } else if (fallbackRemaining > 0) {
        fallbackRemaining--;
      } else {
        switch (word) {
          case 'par':
            output.write('\n\n');
            break;
          case 'line':
            output.write('\n');
            break;
          case 'tab':
            output.write('\t');
            break;
          case 'emdash':
            output.write('—');
            break;
          case 'endash':
            output.write('–');
            break;
          case 'bullet':
            output.write('•');
            break;
          case 'lquote':
            output.write('‘');
            break;
          case 'rquote':
            output.write('’');
            break;
          case 'ldblquote':
            output.write('“');
            break;
          case 'rdblquote':
            output.write('”');
            break;
          case 'page':
            output.write('\n\n');
            break;
          default:
            if (groups.isNotEmpty && destinations.contains(word)) skipDestination = true;
        }
      }
    }
    if (groups.isNotEmpty) throw const FormatException('Незакрытая группа RTF.');
    return output.toString().replaceAll(RegExp(r'\n{3,}'), '\n\n').trim();
  }

  BookContent _parseRtf(String text, String fileName) {
    final decoded = _decodeRtf(text);
    final parsed = _parseText(decoded, fileName);
    return BookContent(
      title: parsed.title,
      author: parsed.author,
      paragraphs: parsed.paragraphs,
      language: parsed.language,
      sections: parsed.sections,
      assets: parsed.assets,
      links: parsed.links,
      description: parsed.description,
      publisher: parsed.publisher,
      subjects: parsed.subjects,
      identifier: parsed.identifier,
      date: parsed.date,
      rights: parsed.rights,
    );
  }

  String _encodeRtfText(String value) {
    final output = StringBuffer();
    for (final rune in value.runes) {
      if (rune == 0x5c || rune == 0x7b || rune == 0x7d) {
        output.write('\\${String.fromCharCode(rune)}');
      } else if (rune == 0x09) {
        output.write(r'\tab ');
      } else if (rune == 0x0a || rune == 0x0d) {
        output.write(r'\line ');
      } else if (rune >= 0x20 && rune <= 0x7e) {
        output.writeCharCode(rune);
      } else if (rune <= 0xffff) {
        final signed = rune > 0x7fff ? rune - 0x10000 : rune;
        output.write(r'\u');
        output.write(signed);
        output.write('?');
      } else {
        final value = rune - 0x10000;
        for (final unit in [0xd800 + (value >> 10), 0xdc00 + (value & 0x3ff)]) {
          output.write(r'\u');
          output.write(unit > 0x7fff ? unit - 0x10000 : unit);
          output.write('?');
        }
      }
    }
    return output.toString();
  }

  String _writeHtml(BookContent book) {
    String escapeHtml(String value) => value
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#39;');

    String renderInline(String value) {
      if (value.startsWith(_preformattedMarker)) {
        final code = _preformattedCode(value);
        final language = _preformattedLanguage(value);
        final classAttribute = language.isEmpty
            ? ''
            : ' class="language-${escapeHtml(language)}"';
        return '<pre><code$classAttribute>${escapeHtml(code)}</code></pre>';
      }
      if (value == _horizontalRuleMarker) return '<hr/>';
      final output = StringBuffer();
      var offset = 0;
      while (offset < value.length) {
        var nextIndex = value.length;
        BookAsset? nextAsset;
        BookLink? nextLink;
        for (final asset in book.assets) {
          final index = value.indexOf(asset.marker, offset);
          if (index >= 0 && index < nextIndex) {
            nextIndex = index;
            nextAsset = asset;
            nextLink = null;
          }
        }
        for (final link in book.links) {
          final index = value.indexOf(link.marker, offset);
          if (index >= 0 && index < nextIndex) {
            nextIndex = index;
            nextLink = link;
            nextAsset = null;
          }
        }
        output.write(escapeHtml(value.substring(offset, nextIndex)).replaceAll('\n', '<br/>\n'));
        if (nextAsset != null) {
          const safeImageTypes = {'image/png', 'image/jpeg', 'image/gif', 'image/webp'};
          if (safeImageTypes.contains(nextAsset.mediaType.toLowerCase())) {
            final encoded = base64.encode(nextAsset.bytes);
            output.write('<img src="data:${escapeHtml(nextAsset.mediaType)};base64,$encoded" alt="${escapeHtml(nextAsset.altText)}"/>');
          } else {
            output.write(escapeHtml(nextAsset.altText));
          }
          offset = nextIndex + nextAsset.marker.length;
        } else if (nextLink != null) {
          final uri = Uri.tryParse(nextLink.href);
          final scheme = uri?.scheme.toLowerCase();
          final allowed = uri != null && switch (scheme) {
            'http' || 'https' =>
              uri.hasAuthority && uri.host.isNotEmpty && uri.userInfo.isEmpty,
            'mailto' => !uri.hasAuthority && uri.path.isNotEmpty,
            _ => false,
          };
          final label = renderInline(nextLink.label);
          output.write(allowed
              ? '<a href="${escapeHtml(nextLink.href)}">$label</a>'
              : label);
          offset = nextIndex + nextLink.marker.length;
        } else {
          break;
        }
      }
      return output.toString();
    }

    final output = StringBuffer()
      ..write('<!doctype html><html lang="${escapeHtml(book.language)}"><head><meta charset="utf-8"/>')
      ..write('<meta name="viewport" content="width=device-width, initial-scale=1"/>')
      ..write('<title>${escapeHtml(book.title)}</title>');
    if (book.author.isNotEmpty) {
      output.write('<meta name="author" content="${escapeHtml(book.author)}"/>');
    }
    if (book.description.isNotEmpty) {
      output.write('<meta name="description" content="${escapeHtml(book.description)}"/>');
    }
    output.write('<style>body{max-width:48rem;margin:2rem auto;padding:0 1rem;font:1.05rem/1.7 system-ui,sans-serif;color:#222}img{max-width:100%;height:auto}pre{overflow:auto;padding:1rem;background:#f4f4f4}h1,h2,h3,h4,h5,h6{line-height:1.25}</style></head><body>');
    output.write('<header><h1>${escapeHtml(book.title)}</h1>');
    if (book.author.isNotEmpty) output.write('<p class="author">${escapeHtml(book.author)}</p>');
    output.write('</header><main>');
    if (book.sections.isNotEmpty) {
      for (final section in book.sections) {
        final level = section.level.clamp(1, 6);
        output.write('<section>');
        if (section.title.isNotEmpty) {
          output.write('<h$level>${renderInline(section.title)}</h$level>');
        }
        for (final paragraph in section.paragraphs) {
          output.write(paragraph.startsWith(_preformattedMarker) ||
                  paragraph == _horizontalRuleMarker
              ? renderInline(paragraph)
              : '<p>${renderInline(paragraph)}</p>');
        }
        output.write('</section>');
      }
    } else {
      for (final paragraph in book.paragraphs) {
        output.write(paragraph.startsWith(_preformattedMarker) ||
                paragraph == _horizontalRuleMarker
            ? renderInline(paragraph)
            : '<p>${renderInline(paragraph)}</p>');
      }
    }
    output.write('</main></body></html>');
    return output.toString();
  }

  String _writeRtf(BookContent book) {
    final paragraphs = <String>[];
    if (book.author.isNotEmpty) paragraphs.add('Автор: ${book.author}');
    if (book.sections.isNotEmpty) {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) paragraphs.add(section.title);
        paragraphs.addAll(section.paragraphs.map((value) =>
            value.startsWith(_preformattedMarker) ? _preformattedCode(value) : value));
      }
    } else {
      paragraphs.addAll(book.paragraphs.map((value) =>
          value.startsWith(_preformattedMarker) ? _preformattedCode(value) : value));
    }
    final body = paragraphs.map(_encodeRtfText).join(r'\par ');
    return '{\\rtf1\\ansi\\deff0\\uc1 {\\fonttbl{\\f0\\fnil Arial;}}\\viewkind4\\f0\\fs22 $body\\par}';
  }

  BookContent _parseText(
    String text,
    String fileName, {
    String lineMode = 'paragraphs',
    String paragraphDetection = 'auto',
  }) {
    if (!const {'paragraphs', 'lines'}.contains(lineMode)) {
      throw const FormatException('TXT line mode must be paragraphs or lines.');
    }
    if (!const {'auto', 'blank-lines', 'single-line', 'none'}.contains(paragraphDetection)) {
      throw const FormatException('Invalid TXT paragraph detection mode.');
    }
    final normalized = text.replaceAll('\r\n', '\n').replaceAll('\r', '\n');
    final effectiveDetection = paragraphDetection == 'auto'
        ? 'blank-lines'
        : paragraphDetection;
    final List<String> paragraphs;
    if (effectiveDetection == 'single-line' || lineMode == 'lines') {
      paragraphs = normalized
          .split('\n')
          .map((line) => line.trim())
          .where((line) => line.isNotEmpty)
          .toList(growable: false);
    } else if (effectiveDetection == 'none') {
      final value = normalized.replaceAll(RegExp(r'\s+'), ' ').trim();
      paragraphs = value.isEmpty ? const <String>[] : <String>[value];
    } else if (effectiveDetection == 'blank-lines') {
      paragraphs = normalized
          .split(RegExp(r'\n[ \t]*\n+'))
          .map((block) => block
              .split('\n')
              .map((line) => line.trim())
              .where((line) => line.isNotEmpty)
              .join(' '))
          .where((value) => value.isNotEmpty)
          .toList(growable: false);
    } else {
      throw FormatException('Неизвестный режим определения абзацев: $paragraphDetection');
    }
    return BookContent(title: _stem(fileName), author: '', paragraphs: paragraphs);
  }

  BookContent _parseFb2Zip(Uint8List bytes, String fileName) {
    if (bytes.isEmpty || bytes.length > _maxEpubInputBytes) {
      throw const FormatException('Размер FB2 ZIP пуст или превышает лимит 128 МиБ.');
    }
    _preflightZipArchive(bytes, 'FB2 ZIP');
    final archive = ZipDecoder().decodeBytes(bytes, verify: true, throwOnError: true);
    if (archive.isEmpty || archive.length > _maxEpubEntries) {
      throw const FormatException('FB2 ZIP содержит недопустимое количество записей.');
    }
    final seen = <String>{};
    ArchiveFile? fb2Entry;
    var totalUncompressed = 0;
    for (final entry in archive.files) {
      _validateArchiveEntryName(entry.name);
      final key = entry.name.toLowerCase();
      if (!seen.add(key)) throw FormatException('FB2 ZIP содержит повторяющийся путь: ${entry.name}');
      if (entry.isSymbolicLink || entry.size < 0 || entry.size > _maxEpubEntryBytes) {
        throw FormatException('Недопустимая ZIP-запись FB2: ${entry.name}');
      }
      totalUncompressed += entry.size;
      if (totalUncompressed > _maxEpubTotalBytes) {
        throw const FormatException('Распакованный FB2 ZIP превышает лимит 256 МиБ.');
      }
      if (entry.isFile && key.endsWith('.fb2')) {
        if (fb2Entry != null) {
          throw const FormatException('FB2 ZIP содержит несколько FB2-книг; выберите архив с одной книгой.');
        }
        fb2Entry = entry;
      }
    }
    if (fb2Entry == null) {
      throw const FormatException('В FB2 ZIP не найден файл с расширением .fb2.');
    }
    if (fb2Entry.content.length != fb2Entry.size) {
      throw FormatException('Повреждённая ZIP-запись FB2: ${fb2Entry.name}');
    }
    return _parseFb2(_decode(Uint8List.fromList(fb2Entry.content)), fileName);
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
    final sequence = titleInfo?.childElements.where((element) => element.name.local == 'sequence').firstOrNull;
    final cover = titleInfo?.childElements
        .where((element) => element.name.local == 'coverpage').firstOrNull;
    final coverId = cover?.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'image').firstOrNull
        ?.attributes.where((attribute) => attribute.name.local == 'href').firstOrNull
        ?.value;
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
          sourcePath: id,
          isCover: coverId == '#$id',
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
      series: sequence?.getAttribute('name') ?? '',
      seriesIndex: sequence?.getAttribute('number') ?? '',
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
        listTypes: section.listTypes,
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
    String render(String value) {
      if (value.startsWith(_preformattedMarker)) {
        final code = _preformattedCode(value);
        final language = _preformattedLanguage(value);
        if (!markdown) return code;
        var fenceLength = 3;
        for (final match in RegExp(r'`+').allMatches(code)) {
          if (match.group(0)!.length >= fenceLength) fenceLength = match.group(0)!.length + 1;
        }
        final fence = List<String>.filled(fenceLength, '`').join();
        return '$fence$language\n$code${code.endsWith('\n') ? '' : '\n'}$fence';
      }
      if (value == _horizontalRuleMarker) return markdown ? '---' : '────────';
      return _replaceLinkMarkersWithText(
        _replaceAssetMarkersWithAlt(value, book.assets),
        book.links,
        book.assets,
        markdown: markdown,
      );
    }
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

  List<String> _splitAuthors(String value) => value
      .split(RegExp(r'\s*[;,]\s*'))
      .map((author) => author.trim())
      .where((author) => author.isNotEmpty)
      .toList(growable: false);

  Uint8List _writeFb2Zip(BookContent book, String fileName) {
    final fb2Bytes = Uint8List.fromList(utf8.encode(_writeFb2(book)));
    final archive = Archive()
      ..addFile(ArchiveFile('${_stem(fileName)}.fb2', fb2Bytes.length, fb2Bytes));
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  String _writeFb2(BookContent book) {
    String renderFb2Paragraph(String value) {
      if (value.startsWith(_preformattedMarker)) {
        return '<p><code>${_escapeXml(_preformattedCode(value))}</code></p>';
      }
      if (value == _horizontalRuleMarker) return '<p>────────</p>';
      return '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>';
    }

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
            section.paragraphs.map(renderFb2Paragraph),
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
            ...section.paragraphs.map(renderFb2Paragraph),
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

    final cover = book.assets.where((asset) => asset.isCover).firstOrNull;
    final coverPage = cover == null ? '' : '<coverpage><image l:href="#${_escapeXml(cover.id)}"/></coverpage>';
    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map(renderFb2Paragraph).join()}</section>'
        : renderHierarchy(book.sections);
    final binaries = book.assets.map((asset) =>
        '<binary id="${_escapeXml(asset.id)}" content-type="${_escapeXml(asset.mediaType)}">'
        '${base64.encode(asset.bytes)}</binary>').join();
    final author = _splitAuthors(book.author).map((name) {
      final parts = name.split(RegExp(r'\s+'));
      return '<author><first-name>${_escapeXml(parts.first)}</first-name>'
          '<last-name>${_escapeXml(parts.skip(1).join(' '))}</last-name></author>';
    }).join();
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
    final series = book.series.isEmpty
        ? ''
        : '<sequence name="${_escapeXml(book.series)}"${book.seriesIndex.isEmpty ? '' : ' number="${_escapeXml(book.seriesIndex)}"'}/>';
    final documentIdentifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title>$annotation$keywords$date$coverPage$copyright'
        '<lang>${_escapeXml(book.language)}</lang>$series</title-info>$publishInfo'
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
    const listStyleIds = <String, int>{
      'bullet': 0, '1': 1, 'a': 2, 'A': 3, 'i': 4, 'I': 5,
    };
    final activeNumbering = <String, int>{};
    final expectedNumber = <String, int>{};
    final numberingInstances = StringBuffer();
    var nextNumberingId = 1;
    var previousListDepth = -1;
    String? previousListType;

    String numberingProperties(({int depth, String type, String content, int value}) item) {
      if (previousListDepth > item.depth) {
        activeNumbering.removeWhere((key, _) => int.parse(key.split(':').last) > item.depth);
        expectedNumber.removeWhere((key, _) => int.parse(key.split(':').last) > item.depth);
      }
      if (previousListDepth < item.depth ||
          (previousListDepth == item.depth && previousListType != item.type)) {
        activeNumbering.removeWhere((key, _) => int.parse(key.split(':').last) >= item.depth);
        expectedNumber.removeWhere((key, _) => int.parse(key.split(':').last) >= item.depth);
      }
      final key = '${item.type}:${item.depth}';
      var numberId = activeNumbering[key];
      if (numberId == null || expectedNumber[key] != item.value) {
        numberId = nextNumberingId++;
        activeNumbering[key] = numberId;
        numberingInstances.write('<w:num w:numId="$numberId">'
            '<w:abstractNumId w:val="${listStyleIds[item.type]}"/>'
            '<w:lvlOverride w:ilvl="${item.depth}">'
            '<w:startOverride w:val="${item.value}"/>'
            '</w:lvlOverride></w:num>');
      }
      expectedNumber[key] = item.value + 1;
      previousListDepth = item.depth;
      previousListType = item.type;
      return '<w:numPr><w:ilvl w:val="${item.depth}"/>'
          '<w:numId w:val="$numberId"/></w:numPr>';
    }

    void resetNumberingSequence() {
      activeNumbering.clear();
      expectedNumber.clear();
      previousListDepth = -1;
      previousListType = null;
    }

    void addParagraph(
      String value, {
      String style = '',
      String listProperties = '',
    }) {
      final properties = style.isEmpty && listProperties.isEmpty
          ? ''
          : '<w:pPr>${style.isEmpty ? '' : '<w:pStyle w:val="${_escapeXml(style)}"/>'}$listProperties</w:pPr>';
      final paragraphText = value == _horizontalRuleMarker ? '────────' : normalizeImageMarkers(value);
      body.write('<w:p>$properties${_docxTextRuns(paragraphText, imageRelationshipIds, imagesByMarker)}</w:p>');
    }

    void writeParagraphs(List<String> paragraphs, Map<int, String> listTypes) {
      for (var index = 0; index < paragraphs.length; index++) {
        final paragraph = paragraphs[index];
        if (paragraph.startsWith(_preformattedMarker)) {
          resetNumberingSequence();
          addParagraph(_preformattedCode(paragraph), style: 'CodeBlock');
          continue;
        }
        final item = _parseOfficeListParagraph(paragraph, listTypes[index]);
        if (item == null) {
          resetNumberingSequence();
          addParagraph(paragraph);
        } else {
          addParagraph(item.content, listProperties: numberingProperties(item));
        }
      }
    }

    if (book.sections.isEmpty) {
      writeParagraphs(book.paragraphs, const <int, String>{});
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          resetNumberingSequence();
          addParagraph(section.title, style: 'Heading${section.level.clamp(1, 9)}');
        }
        writeParagraphs(section.paragraphs, section.listTypes);
      }
    }
    body.write('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>');

    final subjects = book.subjects.join(', ');
    const numberingFormats = <String, String>{
      'bullet': 'bullet', '1': 'decimal', 'a': 'lowerLetter',
      'A': 'upperLetter', 'i': 'lowerRoman', 'I': 'upperRoman',
    };
    const bulletGlyphs = <String>['•', '◦', '▪', '–', '·', '○', '■', '□', '◆'];
    final abstractNumbering = StringBuffer();
    for (final entry in listStyleIds.entries) {
      abstractNumbering.write('<w:abstractNum w:abstractNumId="${entry.value}">'
          '<w:multiLevelType w:val="multilevel"/>');
      for (var level = 0; level < 9; level++) {
        final glyph = bulletGlyphs[level];
        final marker = entry.key == 'bullet' ? glyph : '%${level + 1}.';
        abstractNumbering.write('<w:lvl w:ilvl="$level"><w:start w:val="1"/>'
            '<w:numFmt w:val="${numberingFormats[entry.key]}"/>'
            '<w:lvlText w:val="${_escapeXml(marker)}"/>'
            '<w:lvlJc w:val="left"/><w:pPr><w:tabs><w:tab w:val="num" '
            'w:pos="${720 * (level + 1)}"/></w:tabs>'
            '<w:ind w:left="${720 * (level + 1)}" w:hanging="360"/></w:pPr>'
            '</w:lvl>');
      }
      abstractNumbering.write('</w:abstractNum>');
    }
    final numbering = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '${abstractNumbering.toString()}${numberingInstances.toString()}</w:numbering>';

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
    styles.write('<w:style w:type="paragraph" w:styleId="CodeBlock"><w:name w:val="Code Block"/>'
        '<w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="120" w:after="120"/></w:pPr>'
        '<w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/></w:rPr></w:style>');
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
      '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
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
      '<Relationship Id="rIdNumbering" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
      '$imageRelationships'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/styles.xml', styles.toString()));
    archive.add(ArchiveFile.string('word/numbering.xml', numbering));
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
    const listStyleNames = <String, String>{
      'bullet': 'ListBullet', '1': 'ListDecimal', 'a': 'ListLowerAlpha',
      'A': 'ListUpperAlpha', 'i': 'ListLowerRoman', 'I': 'ListUpperRoman',
    };
    const listNumberFormats = <String, String>{
      '1': '1', 'a': 'a', 'A': 'A', 'i': 'i', 'I': 'I',
    };
    const bulletGlyphs = <String>['•', '◦', '▪', '–', '·', '○', '■', '□', '◆'];
    final listStyles = StringBuffer();
    for (final entry in listStyleNames.entries) {
      listStyles.write('<text:list-style style:name="${entry.value}">');
      for (var level = 0; level < 9; level++) {
        if (entry.key == 'bullet') {
          listStyles.write('<text:list-level-style-bullet text:level="${level + 1}" '
              'text:bullet-char="${bulletGlyphs[level]}">'
              '<style:list-level-properties text:space-before="${0.5 * (level + 1)}cm" '
              'text:min-label-width="0.5cm"/></text:list-level-style-bullet>');
        } else {
          listStyles.write('<text:list-level-style-number text:level="${level + 1}" '
              'style:num-format="${listNumberFormats[entry.key]}" style:num-suffix=".">'
              '<style:list-level-properties text:space-before="${0.5 * (level + 1)}cm" '
              'text:min-label-width="0.5cm"/></text:list-level-style-number>');
        }
      }
      listStyles.write('</text:list-style>');
    }

    void addParagraph(
      String value, {
      int? headingLevel,
      String? paragraphStyle,
      bool preformatted = false,
    }) {
      final text = preformatted
          ? _odtTextContent(value)
          : renderInline(value == _horizontalRuleMarker ? '────────' : value);
      if (headingLevel != null) {
        content.write('<text:h text:outline-level="${headingLevel.clamp(1, 10)}">$text</text:h>');
      } else {
        final styleAttribute = paragraphStyle == null
            ? ''
            : ' text:style-name="$paragraphStyle"';
        content.write('<text:p$styleAttribute>$text</text:p>');
      }
    }

    String renderListGroup(_OfficeListGroup group) {
      final styleName = listStyleNames[group.type]!;
      final items = group.items.map((item) =>
        '<text:list-item text:start-value="${item.value}"><text:p>${renderInline(item.content)}</text:p>'
        '${item.children.map(renderListGroup).join()}</text:list-item>').join();
      return '<text:list text:style-name="$styleName">$items</text:list>';
    }

    String renderListRun(List<({int depth, String type, String content, int value})> records) {
      final roots = <_OfficeListGroup>[];
      final stack = <_OfficeListGroup>[];
      for (final record in records) {
        var depth = record.depth;
        if (depth > stack.length) depth = stack.length;
        while (stack.length > depth + 1) {
          stack.removeLast();
        }
        if (stack.length == depth + 1 && stack[depth].type != record.type) {
          stack.removeLast();
        }
        if (stack.length <= depth) {
          final siblings = depth == 0 ? roots : stack[depth - 1].items.last.children;
          final group = _OfficeListGroup(record.type);
          siblings.add(group);
          if (stack.length > depth) stack.removeRange(depth, stack.length);
          stack.add(group);
        }
        stack[depth].items.add(_OfficeListItem(record.content, record.value));
        if (stack.length > depth + 1) stack.removeRange(depth + 1, stack.length);
      }
      return roots.map(renderListGroup).join();
    }

    void writeParagraphs(List<String> paragraphs, Map<int, String> listTypes) {
      var index = 0;
      while (index < paragraphs.length) {
        if (paragraphs[index].startsWith(_preformattedMarker)) {
          addParagraph(
            _preformattedCode(paragraphs[index]),
            paragraphStyle: 'CodeBlock',
            preformatted: true,
          );
          index++;
          continue;
        }
        final first = _parseOfficeListParagraph(paragraphs[index], listTypes[index]);
        if (first == null) {
          addParagraph(paragraphs[index]);
          index++;
          continue;
        }
        final records = <({int depth, String type, String content, int value})>[first];
        index++;
        while (index < paragraphs.length) {
          final item = _parseOfficeListParagraph(paragraphs[index], listTypes[index]);
          if (item == null) break;
          records.add(item);
          index++;
        }
        content.write(renderListRun(records));
      }
    }

    if (book.sections.isEmpty) {
      writeParagraphs(book.paragraphs, const <int, String>{});
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) addParagraph(section.title, headingLevel: section.level);
        writeParagraphs(section.paragraphs, section.listTypes);
      }
    }
    final contentXml = '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
        'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'office:version="1.3">'
        '<office:automatic-styles>${listStyles.toString()}'
        '<style:style style:name="CodeBlock" style:family="paragraph">'
        '<style:paragraph-properties fo:margin-left="0cm" fo:margin-right="0cm"/>'
        '<style:text-properties fo:font-family="monospace"/>'
        '</style:style></office:automatic-styles>'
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
).hasMatch(rawMarker) &&
          rawMarker.length > 1 && !listTypes.containsKey(paragraphIndex);
      if (match == null || markerNeedsPunctuation || ambiguousAlphabeticMarker) {
        flushLists();
        output.write('<p>${renderInline(paragraph).replaceAll('\n', '<br />')}</p>');
        continue;
      }
      final depth = (match.group(1)!.length / 4).floor();
      final marker = match.group(2)!;
      final remainder = paragraph.substring(match.end).trimLeft();
      final type = listTypes[paragraphIndex] ??
          (marker == '-' || marker == '*' || marker == '+' ? '-' : markerType(marker));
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
        if (depth == 0) {
          flushLists();
          listStack.add(<String, dynamic>{'type': type, 'start': value, 'items': <Map<String, dynamic>>[]});
        } else {
          listStack.removeLast();
          final parent = itemStack[depth - 1];
          final sibling = <String, dynamic>{
            'type': type,
            'start': value,
            'items': <Map<String, dynamic>>[],
          };
          (parent['children'] as List<Map<String, dynamic>>).add(sibling);
          listStack.add(sibling);
          if (itemStack.length > depth) itemStack.removeRange(depth, itemStack.length);
        }
      }
      final items = listStack.last['items'] as List<Map<String, dynamic>>;
      final expected = items.isEmpty ? listStack.last['start'] as int : (items.last['value'] as int) + 1;
      final item = <String, dynamic>{'text':remainder,'value':value,'expected':expected,'children':<Map<String, dynamic>>[]};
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

  Uint8List _writeEpub(
    BookContent book, {
    bool epub2 = false,
    bool kepub = false,
    Map<String, Object> edits = const {},
  }) {
    if (epub2 && kepub) {
      throw const FormatException('KEPUB output requires EPUB 3.0.');
    }
    final archive = Archive();
    final mime = utf8.encode('application/epub+zip');
    archive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
    archive.add(ArchiveFile.string('META-INF/container.xml',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/>'
        '</rootfiles></container>'));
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
    String? coverId;
    final assetManifestItems = <String>[];
    for (final asset in book.assets) {
      final extension = imageExtensions[asset.mediaType];
      if (extension == null || asset.bytes.isEmpty) continue;
      final href = 'images/${asset.id}.$extension';
      epubAssets[asset] = href;
      final isCover = asset.isCover && coverId == null;
      if (isCover) coverId = _escapeXml(asset.id);
      final coverProperties = isCover && !epub2 ? ' properties="cover-image"' : '';
      assetManifestItems.add(
        '<item id="${_escapeXml(asset.id)}" href="$href" media-type="${_escapeXml(asset.mediaType)}"$coverProperties/>',
      );
      archive.add(ArchiveFile('EPUB/$href', asset.bytes.length, asset.bytes));
    }
    final metadata = buildEpubMetadata(
      source: _bookMetadata(book), edits: edits, epub: book.epubMetadata,
      epub2: epub2, coverId: coverId, escape: _escapeXml,
    );
    var koboChapterNumber = 0;
    var koboSpanNumber = 0;
    String renderKepubText(String text) {
      if (!kepub || text.isEmpty) return _escapeXml(text);
      final output = StringBuffer();
      final characters = text.runes.toList(growable: false);
      var start = 0;
      while (start < characters.length) {
        var end = start + 500;
        if (end < characters.length) {
          for (var index = end; index > start; index--) {
            if (characters[index] == 0x20) {
              end = index;
              break;
            }
          }
        } else {
          end = characters.length;
        }
        if (end <= start) end = start + 500;
        if (end > characters.length) end = characters.length;
        final chunk = String.fromCharCodes(characters, start, end);
        koboSpanNumber++;
        output.write(
          '<span class="koboSpan" id="kobo.$koboChapterNumber.$koboSpanNumber">'
          '${_escapeXml(chunk)}</span>',
        );
        start = end;
      }
      return output.toString();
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
          output.write(renderKepubText(value.substring(cursor)));
          break;
        }
        output.write(renderKepubText(value.substring(cursor, nextIndex)));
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
      koboChapterNumber = index + 1;
      koboSpanNumber = 0;
      final section = sections[index];
      final number = (index + 1).toString().padLeft(3, '0');
      final id = 'chapter-$number';
      final href = 'text/$id.xhtml';
      final heading = section.title.isEmpty ? 'Chapter ${index + 1}' : section.title;
      chapterItems.add('<item id="$id" href="$href" media-type="application/xhtml+xml"/>');
      spineItems.add('<itemref idref="$id"/>');
      if (section.title.isNotEmpty || epub2) {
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
      final blocks = _renderEpubBlocks(
        section.paragraphs,
        renderEpubInline,
        listTypes: section.listTypes,
        epub2: epub2,
      );
      final headingLevel = section.level.clamp(1, 6);
      final chapterHeading = section.title.isEmpty ? '' : '<h$headingLevel>${renderEpubInline(section.title)}</h$headingLevel>';
      final languageAttribute = epub2
          ? 'xml:lang="${_escapeXml(metadata.language)}"'
          : 'xml:lang="${_escapeXml(metadata.language)}" lang="${_escapeXml(metadata.language)}"';
      final documentType = epub2
          ? '<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" "http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">'
          : '';
      final bodyOpen = epub2
          ? '<body><div>'
          : '<body><section epub:type="bodymatter" xmlns:epub="http://www.idpf.org/2007/ops">';
      final bodyClose = epub2 ? '</div></body>' : '</section></body>';
      archive.add(ArchiveFile.string('EPUB/$href',
          '<?xml version="1.0" encoding="UTF-8"?>'
          '$documentType'
          '<html xmlns="http://www.w3.org/1999/xhtml" $languageAttribute>'
          '<head><title>${_escapeXml(heading)}</title><link rel="stylesheet" href="../style.css"/></head>'
          '$bodyOpen$chapterHeading$blocks$bodyClose</html>'));
    }
    final ncxManifest = epub2
        ? '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>'
        : '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>';
    final epubVersion = epub2 ? '2.0' : '3.0';
    final spineToc = epub2 ? ' toc="ncx"' : '';
    archive.add(ArchiveFile.string('EPUB/package.opf',
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" version="$epubVersion" '
        'unique-identifier="${_escapeXml(metadata.uidId)}"${metadata.declarations}>'
        '<metadata>${metadata.elements}</metadata>'
        '<manifest>$ncxManifest'
        '${chapterItems.join()}${assetManifestItems.join()}<item id="style" href="style.css" media-type="text/css"/></manifest>'
        '<spine$spineToc>${spineItems.join()}</spine></package>'));
    String renderNavigationNode(Map<String, dynamic> node) {
      final children = (node['children'] as List<Map<String, dynamic>>)
          .map(renderNavigationNode)
          .join();
      final nested = children.isEmpty ? '' : '<ol>$children</ol>';
      return '<li><a href="${node['href']}">${_escapeXml(node['title'] as String)}</a>$nested</li>';
    }
    final navigationItems = navigationRoots.map(renderNavigationNode).join();
    if (epub2) {
      var playOrder = 0;
      String renderNcxNode(Map<String, dynamic> node) {
        playOrder++;
        final number = playOrder.toString();
        final children = (node['children'] as List<Map<String, dynamic>>)
            .map(renderNcxNode)
            .join();
        return '<navPoint id="navPoint-$number" playOrder="$playOrder">'
            '<navLabel><text>${_escapeXml(node['title'] as String)}</text></navLabel>'
            '<content src="${node['href']}"/>$children'
            '</navPoint>';
      }
      final navPoints = navigationRoots.map(renderNcxNode).join();
      archive.add(ArchiveFile.string('EPUB/toc.ncx',
          '<?xml version="1.0" encoding="UTF-8"?>'
          '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
          '<head><meta name="dtb:uid" content="${_escapeXml(metadata.uid)}"/>'
          '<meta name="dtb:depth" content="1"/><meta name="dtb:totalPageCount" content="0"/>'
          '<meta name="dtb:maxPageNumber" content="0"/></head>'
          '<docTitle><text>${_escapeXml(metadata.title)}</text></docTitle>'
          '<navMap>$navPoints</navMap></ncx>'));
    } else {
      archive.add(ArchiveFile.string('EPUB/nav.xhtml',
          '<?xml version="1.0" encoding="UTF-8"?>'
          '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
          '<head><title>Contents</title></head><body><nav epub:type="toc" id="toc">'
          '<h1>Contents</h1><ol>$navigationItems'
          '</ol></nav></body></html>'));
    }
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
    final numberingXml = _officeXml(archive, 'word/numbering.xml', required: false);
    final abstractNumbering = <String, Map<int, _OfficeNumberingLevel>>{};
    final numberToAbstract = <String, String>{};
    final numberStartOverrides = <String, Map<int, int>>{};
    if (numberingXml.isNotEmpty) {
      final numberingDocument = XmlDocument.parse(numberingXml);
      for (final abstract in numberingDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'abstractNum')) {
        final abstractId = _officeAttribute(abstract, 'abstractNumId');
        if (abstractId.isEmpty) continue;
        final levels = <int, _OfficeNumberingLevel>{};
        for (final level in abstract.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'lvl')) {
          final levelIndex = int.tryParse(_officeAttribute(level, 'ilvl')) ?? 0;
          final formatElement = level.descendants.whereType<XmlElement>()
              .where((element) => element.name.local == 'numFmt').firstOrNull;
          final markerElement = level.descendants.whereType<XmlElement>()
              .where((element) => element.name.local == 'lvlText').firstOrNull;
          final startElement = level.descendants.whereType<XmlElement>()
              .where((element) => element.name.local == 'start').firstOrNull;
          levels[levelIndex] = _OfficeNumberingLevel(
            format: formatElement == null ? 'decimal' : _officeAttribute(formatElement, 'val'),
            start: startElement == null ? 1 : (int.tryParse(_officeAttribute(startElement, 'val')) ?? 1),
            marker: markerElement == null ? '%${levelIndex + 1}.' : _officeAttribute(markerElement, 'val'),
          );
        }
        abstractNumbering[abstractId] = levels;
      }
      for (final number in numberingDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'num')) {
        final numberId = _officeAttribute(number, 'numId');
        final abstractElement = number.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'abstractNumId').firstOrNull;
        if (numberId.isEmpty || abstractElement == null) continue;
        numberToAbstract[numberId] = _officeAttribute(abstractElement, 'val');
        final overrides = <int, int>{};
        for (final override in number.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'lvlOverride')) {
          final levelIndex = int.tryParse(_officeAttribute(override, 'ilvl')) ?? 0;
          final startOverride = override.descendants.whereType<XmlElement>()
              .where((element) => element.name.local == 'startOverride').firstOrNull;
          if (startOverride != null) {
            overrides[levelIndex] = int.tryParse(_officeAttribute(startOverride, 'val')) ?? 1;
          }
        }
        numberStartOverrides[numberId] = overrides;
      }
    }

    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    var sectionListTypes = <int, String>{};
    final listCounters = <String, int>{};
    final previousListLevels = <String, int>{};

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
          listTypes: Map.unmodifiable(sectionListTypes),
        ));
      }
      sectionTitle = '';
      sectionLevel = 1;
      sectionParagraphs = <String>[];
      sectionListTypes = <int, String>{};
    }

    String? numberedParagraph(XmlElement paragraph) {
      final numbering = paragraph.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'numPr').firstOrNull;
      if (numbering == null) return null;
      final numberElement = numbering.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'numId').firstOrNull;
      if (numberElement == null) return null;
      final numberId = _officeAttribute(numberElement, 'val');
      if (numberId.isEmpty || numberId == '0') return null;
      final levelElement = numbering.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'ilvl').firstOrNull;
      final levelIndex = levelElement == null ? 0 : (int.tryParse(_officeAttribute(levelElement, 'val')) ?? 0).clamp(0, 8).toInt();
      final abstractId = numberToAbstract[numberId];
      final level = abstractId == null ? null : abstractNumbering[abstractId]?[levelIndex];
      final format = level?.format ?? 'bullet';
      final type = _officeListTypeForFormat(format);
      final key = '$numberId:$levelIndex';
      final previousLevel = previousListLevels[numberId];
      if (previousLevel != null && levelIndex != previousLevel) {
        final boundary = levelIndex < previousLevel ? levelIndex + 1 : levelIndex;
        listCounters.removeWhere((counterKey, _) =>
            counterKey.startsWith('$numberId:') &&
            (int.tryParse(counterKey.split(':').last) ?? 0) >= boundary);
      }
      final current = listCounters.containsKey(key)
          ? listCounters[key]! + 1
          : numberStartOverrides[numberId]?[levelIndex] ?? level?.start ?? 1;
      listCounters[key] = current;
      previousListLevels[numberId] = levelIndex;

      if (type == 'bullet') {
        final marker = level?.marker ?? '•';
        final glyph = marker.contains('%') ? '•' : marker;
        return '${List<String>.filled(levelIndex, '    ').join()}$glyph ';
      }
      final rawMarker = level?.marker ?? '%${levelIndex + 1}.';
      final placeholders = RegExp(r'%([1-9])').allMatches(rawMarker).toList(growable: false);
      final indentation = List<String>.filled(levelIndex, '    ').join();
      if (placeholders.isEmpty) return '$indentation$rawMarker ';
      var renderedMarker = rawMarker;
      for (final placeholder in placeholders) {
        final referencedLevel = int.parse(placeholder.group(1)!) - 1;
        final referencedLevelInfo = abstractId == null
            ? null
            : abstractNumbering[abstractId]?[referencedLevel];
        final referencedValue = referencedLevel == levelIndex
            ? current
            : listCounters['$numberId:$referencedLevel'] ?? referencedLevelInfo?.start ?? 1;
        final referencedFormat = referencedLevelInfo?.format ??
            (referencedLevel == levelIndex ? format : 'decimal');
        renderedMarker = renderedMarker.replaceAll(
          placeholder.group(0)!,
          _officeFormattedNumber(referencedValue, referencedFormat),
        );
      }
      return '$indentation$renderedMarker ';
    }

    for (final paragraph in body.descendants.whereType<XmlElement>().where((element) => element.name.local == 'p')) {
      final styleElements = paragraph.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'pStyle').toList(growable: false);
      final style = styleElements.isEmpty ? '' : _officeAttribute(styleElements.first, 'val');
      if (_isPreformattedOfficeStyle(style)) {
        final code = _wordParagraphText(
          paragraph,
          imageRelationships: imageRelationships,
        );
        final block = _makePreformattedBlock(code);
        paragraphs.add(block);
        sectionParagraphs.add(block);
        previousListLevels.clear();
        continue;
      }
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
        continue;
      }
      if (value.isEmpty) continue;
      final marker = numberedParagraph(paragraph);
      final text = marker == null ? value : '$marker$value';
      if (marker == null) {
        previousListLevels.clear();
      } else {
        final numbering = paragraph.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'numPr').firstOrNull;
        final numberElement = numbering?.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'numId').firstOrNull;
        final levelElement = numbering?.descendants.whereType<XmlElement>()
            .where((element) => element.name.local == 'ilvl').firstOrNull;
        final numberId = numberElement == null ? '' : _officeAttribute(numberElement, 'val');
        final levelIndex = levelElement == null ? 0 : (int.tryParse(_officeAttribute(levelElement, 'val')) ?? 0).clamp(0, 8).toInt();
        final abstractId = numberToAbstract[numberId];
        final level = abstractId == null ? null : abstractNumbering[abstractId]?[levelIndex];
        final type = _officeListTypeForFormat(level?.format ?? 'bullet');
        if (type != 'bullet') sectionListTypes[sectionParagraphs.length] = type;
      }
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
    final listStyleDocuments = <XmlDocument>[document];
    final stylesXml = _officeXml(archive, 'styles.xml', required: false);
    if (stylesXml.isNotEmpty) listStyleDocuments.add(XmlDocument.parse(stylesXml));
    final odtListStyles = <String, Map<int, _OfficeNumberingLevel>>{};
    for (final styleDocument in listStyleDocuments) {
      for (final listStyle in styleDocument.descendants.whereType<XmlElement>()
          .where((element) => element.name.local == 'list-style')) {
        final styleName = _officeAttribute(listStyle, 'name');
        if (styleName.isEmpty) continue;
        final levels = odtListStyles.putIfAbsent(styleName, () => <int, _OfficeNumberingLevel>{});
        for (final level in listStyle.childElements) {
          final levelNumber = int.tryParse(_officeAttribute(level, 'level')) ?? 1;
          final levelIndex = (levelNumber - 1).clamp(0, 8).toInt();
          if (level.name.local == 'list-level-style-number') {
            levels[levelIndex] = _OfficeNumberingLevel(
              format: _officeAttribute(level, 'num-format').isEmpty
                  ? '1'
                  : _officeAttribute(level, 'num-format'),
              start: int.tryParse(_officeAttribute(level, 'start-value')) ?? 1,
              marker: _officeAttribute(level, 'num-suffix').isEmpty
                  ? '.'
                  : _officeAttribute(level, 'num-suffix'),
            );
          } else if (level.name.local == 'list-level-style-bullet') {
            levels[levelIndex] = _OfficeNumberingLevel(
              format: 'bullet',
              start: 1,
              marker: _officeAttribute(level, 'bullet-char').isEmpty
                  ? '•'
                  : _officeAttribute(level, 'bullet-char'),
            );
          }
        }
      }
    }

    final paragraphs = <String>[];
    final sections = <BookSection>[];
    var sectionTitle = '';
    var sectionLevel = 1;
    var sectionParagraphs = <String>[];
    var sectionListTypes = <int, String>{};
    final listCounters = <String, int>{};

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List.unmodifiable(sectionParagraphs),
          level: sectionLevel,
          listTypes: Map.unmodifiable(sectionListTypes),
        ));
      }
      sectionTitle = '';
      sectionLevel = 1;
      sectionParagraphs = <String>[];
      sectionListTypes = <int, String>{};
    }

    void addParagraph(String value, {String? listType}) {
      final text = value.replaceAll('\u00a0', ' ').trimRight();
      if (text.trim().isEmpty) return;
      if (listType != null && listType != 'bullet') {
        sectionListTypes[sectionParagraphs.length] = listType;
      }
      paragraphs.add(text);
      sectionParagraphs.add(text);
    }

    String listMarker(String styleName, int depth, int value) {
      final level = odtListStyles[styleName]?[depth] ??
          odtListStyles[styleName]?[0];
      final type = _officeListTypeForFormat(level?.format ?? 'bullet');
      if (type == 'bullet') {
        return '${level?.marker.isNotEmpty == true ? level!.marker : '•'} ';
      }
      final label = switch (type) {
        'a' => _alphaListNumber(value, 0x61),
        'A' => _alphaListNumber(value, 0x41),
        'i' => _romanListNumber(value).toLowerCase(),
        'I' => _romanListNumber(value),
        _ => '$value',
      };
      return '$label${level?.marker.isNotEmpty == true ? level!.marker : '.'} ';
    }

    void processList(XmlElement list, int depth) {
      final styleName = _officeAttribute(list, 'style-name');
      final counterKey = '$styleName:$depth';
      for (final item in list.childElements.where((element) => element.name.local == 'list-item')) {
        final explicitStart = int.tryParse(_officeAttribute(item, 'start-value'));
        final current = explicitStart ?? (listCounters[counterKey] ?? 0) + 1;
        listCounters[counterKey] = current;
        final level = odtListStyles[styleName]?[depth] ?? odtListStyles[styleName]?[0];
        final type = _officeListTypeForFormat(level?.format ?? 'bullet');
        final prefix = '${List<String>.filled(depth.clamp(0, 8).toInt(), '    ').join()}${listMarker(styleName, depth, current)}';
        var firstParagraph = true;
        for (final child in item.childElements) {
          if (child.name.local == 'p' || child.name.local == 'h') {
            final value = _odtParagraphText(
              child,
              imageAssetsByHref: imageAssetsByHref,
            ).replaceAll('\u00a0', ' ').trim();
            if (value.isNotEmpty) {
              addParagraph(firstParagraph ? '$prefix$value' : '${List<String>.filled((depth + 1).clamp(0, 9).toInt(), '    ').join()}$value',
                  listType: firstParagraph ? type : null);
              firstParagraph = false;
            }
          } else if (child.name.local == 'list') {
            processList(child, depth + 1);
          }
        }
      }
    }

    void processBlock(XmlElement element) {
      if (element.name.local == 'h') {
        final value = _odtParagraphText(
          element,
          imageAssetsByHref: imageAssetsByHref,
        ).replaceAll('\u00a0', ' ').trim();
        if (value.isEmpty) return;
        flushSection();
        sectionTitle = value;
        final outlineLevel = int.tryParse(_officeAttribute(element, 'outline-level')) ?? 1;
        sectionLevel = outlineLevel.clamp(1, 9).toInt();
        return;
      }
      if (element.name.local == 'p') {
        if (_isPreformattedOfficeStyle(_officeAttribute(element, 'style-name'))) {
          final code = _odtParagraphText(
            element,
            imageAssetsByHref: imageAssetsByHref,
          );
          final block = _makePreformattedBlock(code);
          paragraphs.add(block);
          sectionParagraphs.add(block);
          return;
        }
        addParagraph(_odtParagraphText(
          element,
          imageAssetsByHref: imageAssetsByHref,
        ));
        return;
      }
      if (element.name.local == 'list') {
        processList(element, 0);
        return;
      }
      for (final child in element.childElements) {
        processBlock(child);
      }
    }

    final officeText = document.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'text').firstOrNull;
    if (officeText != null) {
      for (final child in officeText.childElements) {
        processBlock(child);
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
      if (tag == 'hr') {
        addParagraph(_horizontalRuleMarker);
        return;
      }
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
      if (tag == 'pre') {
        final blockText = _decodeMarkdownEntities(plainText(node));
        addParagraph(
          _makePreformattedBlock(
            blockText,
            language: _markdownCodeLanguage(node),
          ),
        );
        return;
      }
      if (tag == 'p') {
        addParagraph(plainText(node).trim());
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
        if (tag == 'br') return '\n';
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
    var sectionListTypes = <int, String>{};

    void flushSection() {
      if (sectionTitle.isNotEmpty || sectionParagraphs.isNotEmpty) {
        sections.add(BookSection(
          title: sectionTitle,
          paragraphs: List<String>.unmodifiable(sectionParagraphs),
          level: sectionLevel,
          listTypes: Map<int, String>.unmodifiable(sectionListTypes),
        ));
      }
    }

    void addParagraph(String value, {String? listType}) {
      if (value.isEmpty) return;
      if (listType != null) sectionListTypes[sectionParagraphs.length] = listType;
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
        sectionListTypes = <int, String>{};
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
        final requestedListType = tag == 'ol' ? node.attributes['type'] ?? '1' : '1';
        final listType = const {'1', 'a', 'A', 'i', 'I'}.contains(requestedListType)
            ? requestedListType
            : '1';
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
          addParagraph('$indent$marker$value', listType: orderedList ? orderedListType : null);
        }
        for (final child in node.children.where(
          (element) => element.localName == 'ul' || element.localName == 'ol',
        )) {
          collect(child, depth: depth + 1, listDepth: listDepth);
        }
        return;
      }
      if (tag == 'pre') {
        addParagraph(
          _makePreformattedBlock(
            plainText(node, depth: depth),
            language: _htmlCodeLanguage(node),
          ),
        );
        return;
      }
      if (tag == 'p' || tag == 'blockquote') {
        addParagraph(plainText(node, depth: depth).trim());
        return;
      }
      if (tag == 'hr') {
        addParagraph(_horizontalRuleMarker);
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
      // Generic HTML containers can mix inline text with block descendants.
      // Accumulate adjacent inline nodes into one paragraph instead of treating
      // every text node as a separate paragraph (which split text around <em>,
      // <strong>, <span> and other inline elements).
      const blockTags = <String>{
        'address', 'article', 'aside', 'blockquote', 'caption', 'dd', 'details', 'dialog', 'div',
        'dl', 'dt', 'fieldset', 'figcaption', 'figure', 'footer', 'form',
        'header', 'hr', 'main', 'menu', 'nav', 'ol', 'p', 'pre', 'section', 'summary',
        'table', 'tbody', 'tfoot', 'thead', 'ul',
      };
      var inlineText = StringBuffer();
      void flushInlineText() {
        final value = inlineText.toString().trim();
        if (value.isNotEmpty) addParagraph(value);
        inlineText = StringBuffer();
      }
      for (final child in node.nodes) {
        if (child is html_dom.Element) {
          final childTag = child.localName?.toLowerCase() ?? '';
          final isHeading = RegExp(r'^h[1-6]$').hasMatch(childTag);
          if (blockTags.contains(childTag) || isHeading || childTag == 'tr') {
            flushInlineText();
            collect(child, depth: depth + 1, listDepth: listDepth);
            continue;
          }
        }
        inlineText.write(plainText(child, depth: depth + 1));
      }
      flushInlineText();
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

  String _decodeRtf(String source) {
    if (!source.trimLeft().startsWith(r'{\rtf')) {
      throw const FormatException('Файл не содержит корректный заголовок RTF.');
    }
    final output = StringBuffer();
    final groups = <bool>[];
    var skipDestination = false;
    var unicodeFallback = 1;
    var fallbackRemaining = 0;
    var binaryRemaining = 0;
    var ansiCodePage = 1252;
    var index = 0;
    const destinations = {
      'fonttbl', 'colortbl', 'stylesheet', 'info', 'pict', 'object',
      'header', 'headerl', 'headerr', 'footer', 'footerl', 'footerr',
      'filetbl', 'listtable', 'listoverridetable', 'revtbl', 'xmlnstbl',
      'generator', 'datastore', 'themedata', 'colorschememapping',
    };
    while (index < source.length) {
      final unit = source.codeUnitAt(index++);
      if (binaryRemaining > 0) {
        binaryRemaining--;
        continue;
      }
      if (unit == 0x7b) {
        if (groups.length >= 256) throw const FormatException('Превышена допустимая вложенность RTF.');
        groups.add(skipDestination);
        continue;
      }
      if (unit == 0x7d) {
        if (groups.isEmpty) throw const FormatException('Несбалансированные группы RTF.');
        skipDestination = groups.removeLast();
        continue;
      }
      if (unit != 0x5c) {
        if (skipDestination) continue;
        if (fallbackRemaining > 0) {
          fallbackRemaining--;
          continue;
        }
        if (unit == 0x0d || unit == 0x0a) continue;
        output.writeCharCode(unit);
        continue;
      }
      if (index >= source.length) break;
      final next = source.codeUnitAt(index);
      if (next == 0x5c || next == 0x7b || next == 0x7d) {
        index++;
        if (!skipDestination && fallbackRemaining == 0) output.writeCharCode(next);
        if (fallbackRemaining > 0) fallbackRemaining--;
        continue;
      }
      if (next == 0x27) {
        index++;
        if (index + 1 >= source.length) throw const FormatException('Обрезанная hex-последовательность RTF.');
        final hex = source.substring(index, index + 2);
        final byte = int.tryParse(hex, radix: 16);
        if (byte == null) throw const FormatException('Некорректная hex-последовательность RTF.');
        index += 2;
        if (!skipDestination && fallbackRemaining == 0) {
          output.writeCharCode(byte < 0x80 ? byte : ansiCodePage == 1251 ? _windows1251High.codeUnitAt(byte - 0x80) : byte >= 0xa0 ? byte : const <int>[0x20ac,0x81,0x201a,0x192,0x201e,0x2026,0x2020,0x2021,0x2c6,0x2030,0x160,0x2039,0x152,0x8d,0x17d,0x8f,0x90,0x2018,0x2019,0x201c,0x201d,0x2022,0x2013,0x2014,0x2dc,0x2122,0x161,0x203a,0x153,0x9d,0x17e,0x178][byte - 0x80]);
        } else if (fallbackRemaining > 0) {
          fallbackRemaining--;
        }
        continue;
      }
      if (next == 0x2a) {
        index++;
        skipDestination = true;
        continue;
      }
      if (!((next >= 0x41 && next <= 0x5a) || (next >= 0x61 && next <= 0x7a))) {
        index++;
        if (!skipDestination && fallbackRemaining == 0) {
          if (next == 0x7e) output.write(' ');
          if (next == 0x2d) output.write('­');
          if (next == 0x5f) output.write('‑');
        } else if (fallbackRemaining > 0) {
          fallbackRemaining--;
        }
        continue;
      }
      final start = index;
      while (index < source.length) {
        final ch = source.codeUnitAt(index);
        if (!((ch >= 0x41 && ch <= 0x5a) || (ch >= 0x61 && ch <= 0x7a))) break;
        index++;
      }
      final word = source.substring(start, index).toLowerCase();
      var sign = 1;
      if (index < source.length && source.codeUnitAt(index) == 0x2d) {
        sign = -1;
        index++;
      }
      final numberStart = index;
      while (index < source.length) {
        final ch = source.codeUnitAt(index);
        if (ch < 0x30 || ch > 0x39) break;
        index++;
      }
      final number = numberStart == index ? null : sign * int.parse(source.substring(numberStart, index));
      if (index < source.length && source.codeUnitAt(index) == 0x20) index++;
      if (word == 'bin' && number != null) {
        if (number < 0 || number > source.length - index) {
          throw const FormatException('Некорректная длина бинарного блока RTF.');
        }
        binaryRemaining = number;
        continue;
      }
      if (skipDestination) continue;
      if (word == 'ansicpg' && number != null) {
        ansiCodePage = number;
      } else if (word == 'uc' && number != null) {
        unicodeFallback = number.clamp(0, 16).toInt();
      } else if (word == 'u' && number != null) {
        final code = number < 0 ? number + 65536 : number;
        output.writeCharCode(code.clamp(0, 65535).toInt());
        fallbackRemaining = unicodeFallback;
      } else if (fallbackRemaining > 0) {
        fallbackRemaining--;
      } else {
        switch (word) {
          case 'par':
            output.write('\n\n');
            break;
          case 'line':
            output.write('\n');
            break;
          case 'tab':
            output.write('\t');
            break;
          case 'emdash':
            output.write('—');
            break;
          case 'endash':
            output.write('–');
            break;
          case 'bullet':
            output.write('•');
            break;
          case 'lquote':
            output.write('‘');
            break;
          case 'rquote':
            output.write('’');
            break;
          case 'ldblquote':
            output.write('“');
            break;
          case 'rdblquote':
            output.write('”');
            break;
          case 'page':
            output.write('\n\n');
            break;
          default:
            if (groups.isNotEmpty && destinations.contains(word)) skipDestination = true;
        }
      }
    }
    if (groups.isNotEmpty) throw const FormatException('Незакрытая группа RTF.');
    return output.toString().replaceAll(RegExp(r'\n{3,}'), '\n\n').trim();
  }

  BookContent _parseRtf(String text, String fileName) {
    final decoded = _decodeRtf(text);
    final parsed = _parseText(decoded, fileName);
    return BookContent(
      title: parsed.title,
      author: parsed.author,
      paragraphs: parsed.paragraphs,
      language: parsed.language,
      sections: parsed.sections,
      assets: parsed.assets,
      links: parsed.links,
      description: parsed.description,
      publisher: parsed.publisher,
      subjects: parsed.subjects,
      identifier: parsed.identifier,
      date: parsed.date,
      rights: parsed.rights,
    );
  }

  String _encodeRtfText(String value) {
    final output = StringBuffer();
    for (final rune in value.runes) {
      if (rune == 0x5c || rune == 0x7b || rune == 0x7d) {
        output.write('\\${String.fromCharCode(rune)}');
      } else if (rune == 0x09) {
        output.write(r'\tab ');
      } else if (rune == 0x0a || rune == 0x0d) {
        output.write(r'\line ');
      } else if (rune >= 0x20 && rune <= 0x7e) {
        output.writeCharCode(rune);
      } else if (rune <= 0xffff) {
        final signed = rune > 0x7fff ? rune - 0x10000 : rune;
        output.write(r'\u');
        output.write(signed);
        output.write('?');
      } else {
        final value = rune - 0x10000;
        for (final unit in [0xd800 + (value >> 10), 0xdc00 + (value & 0x3ff)]) {
          output.write(r'\u');
          output.write(unit > 0x7fff ? unit - 0x10000 : unit);
          output.write('?');
        }
      }
    }
    return output.toString();
  }

  String _writeHtml(BookContent book) {
    String escapeHtml(String value) => value
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#39;');

    String renderInline(String value) {
      if (value.startsWith(_preformattedMarker)) {
        final code = _preformattedCode(value);
        final language = _preformattedLanguage(value);
        final classAttribute = language.isEmpty
            ? ''
            : ' class="language-${escapeHtml(language)}"';
        return '<pre><code$classAttribute>${escapeHtml(code)}</code></pre>';
      }
      if (value == _horizontalRuleMarker) return '<hr/>';
      final output = StringBuffer();
      var offset = 0;
      while (offset < value.length) {
        var nextIndex = value.length;
        BookAsset? nextAsset;
        BookLink? nextLink;
        for (final asset in book.assets) {
          final index = value.indexOf(asset.marker, offset);
          if (index >= 0 && index < nextIndex) {
            nextIndex = index;
            nextAsset = asset;
            nextLink = null;
          }
        }
        for (final link in book.links) {
          final index = value.indexOf(link.marker, offset);
          if (index >= 0 && index < nextIndex) {
            nextIndex = index;
            nextLink = link;
            nextAsset = null;
          }
        }
        output.write(escapeHtml(value.substring(offset, nextIndex)).replaceAll('\n', '<br/>\n'));
        if (nextAsset != null) {
          const safeImageTypes = {'image/png', 'image/jpeg', 'image/gif', 'image/webp'};
          if (safeImageTypes.contains(nextAsset.mediaType.toLowerCase())) {
            final encoded = base64.encode(nextAsset.bytes);
            output.write('<img src="data:${escapeHtml(nextAsset.mediaType)};base64,$encoded" alt="${escapeHtml(nextAsset.altText)}"/>');
          } else {
            output.write(escapeHtml(nextAsset.altText));
          }
          offset = nextIndex + nextAsset.marker.length;
        } else if (nextLink != null) {
          final uri = Uri.tryParse(nextLink.href);
          final scheme = uri?.scheme.toLowerCase();
          final allowed = uri != null && switch (scheme) {
            'http' || 'https' =>
              uri.hasAuthority && uri.host.isNotEmpty && uri.userInfo.isEmpty,
            'mailto' => !uri.hasAuthority && uri.path.isNotEmpty,
            _ => false,
          };
          final label = renderInline(nextLink.label);
          output.write(allowed
              ? '<a href="${escapeHtml(nextLink.href)}">$label</a>'
              : label);
          offset = nextIndex + nextLink.marker.length;
        } else {
          break;
        }
      }
      return output.toString();
    }

    final output = StringBuffer()
      ..write('<!doctype html><html lang="${escapeHtml(book.language)}"><head><meta charset="utf-8"/>')
      ..write('<meta name="viewport" content="width=device-width, initial-scale=1"/>')
      ..write('<title>${escapeHtml(book.title)}</title>');
    if (book.author.isNotEmpty) {
      output.write('<meta name="author" content="${escapeHtml(book.author)}"/>');
    }
    if (book.description.isNotEmpty) {
      output.write('<meta name="description" content="${escapeHtml(book.description)}"/>');
    }
    output.write('<style>body{max-width:48rem;margin:2rem auto;padding:0 1rem;font:1.05rem/1.7 system-ui,sans-serif;color:#222}img{max-width:100%;height:auto}pre{overflow:auto;padding:1rem;background:#f4f4f4}h1,h2,h3,h4,h5,h6{line-height:1.25}</style></head><body>');
    output.write('<header><h1>${escapeHtml(book.title)}</h1>');
    if (book.author.isNotEmpty) output.write('<p class="author">${escapeHtml(book.author)}</p>');
    output.write('</header><main>');
    if (book.sections.isNotEmpty) {
      for (final section in book.sections) {
        final level = section.level.clamp(1, 6);
        output.write('<section>');
        if (section.title.isNotEmpty) {
          output.write('<h$level>${renderInline(section.title)}</h$level>');
        }
        for (final paragraph in section.paragraphs) {
          output.write(paragraph.startsWith(_preformattedMarker) ||
                  paragraph == _horizontalRuleMarker
              ? renderInline(paragraph)
              : '<p>${renderInline(paragraph)}</p>');
        }
        output.write('</section>');
      }
    } else {
      for (final paragraph in book.paragraphs) {
        output.write(paragraph.startsWith(_preformattedMarker) ||
                paragraph == _horizontalRuleMarker
            ? renderInline(paragraph)
            : '<p>${renderInline(paragraph)}</p>');
      }
    }
    output.write('</main></body></html>');
    return output.toString();
  }

  String _writeRtf(BookContent book) {
    final paragraphs = <String>[];
    if (book.author.isNotEmpty) paragraphs.add('Автор: ${book.author}');
    if (book.sections.isNotEmpty) {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) paragraphs.add(section.title);
        paragraphs.addAll(section.paragraphs.map((value) =>
            value.startsWith(_preformattedMarker) ? _preformattedCode(value) : value));
      }
    } else {
      paragraphs.addAll(book.paragraphs.map((value) =>
          value.startsWith(_preformattedMarker) ? _preformattedCode(value) : value));
    }
    final body = paragraphs.map(_encodeRtfText).join(r'\par ');
    return '{\\rtf1\\ansi\\deff0\\uc1 {\\fonttbl{\\f0\\fnil Arial;}}\\viewkind4\\f0\\fs22 $body\\par}';
  }

  BookContent _parseText(
    String text,
    String fileName, {
    String lineMode = 'paragraphs',
    String paragraphDetection = 'auto',
  }) {
    if (!const {'paragraphs', 'lines'}.contains(lineMode)) {
      throw const FormatException('TXT line mode must be paragraphs or lines.');
    }
    if (!const {'auto', 'blank-lines', 'single-line', 'none'}.contains(paragraphDetection)) {
      throw const FormatException('Invalid TXT paragraph detection mode.');
    }
    final normalized = text.replaceAll('\r\n', '\n').replaceAll('\r', '\n');
    final effectiveDetection = paragraphDetection == 'auto'
        ? 'blank-lines'
        : paragraphDetection;
    final List<String> paragraphs;
    if (effectiveDetection == 'single-line' || lineMode == 'lines') {
      paragraphs = normalized
          .split('\n')
          .map((line) => line.trim())
          .where((line) => line.isNotEmpty)
          .toList(growable: false);
    } else if (effectiveDetection == 'none') {
      final value = normalized.replaceAll(RegExp(r'\s+'), ' ').trim();
      paragraphs = value.isEmpty ? const <String>[] : <String>[value];
    } else if (effectiveDetection == 'blank-lines') {
      paragraphs = normalized
          .split(RegExp(r'\n[ \t]*\n+'))
          .map((block) => block
              .split('\n')
              .map((line) => line.trim())
              .where((line) => line.isNotEmpty)
              .join(' '))
          .where((value) => value.isNotEmpty)
          .toList(growable: false);
    } else {
      throw FormatException('Неизвестный режим определения абзацев: $paragraphDetection');
    }
    return BookContent(title: _stem(fileName), author: '', paragraphs: paragraphs);
  }

  BookContent _parseFb2Zip(Uint8List bytes, String fileName) {
    if (bytes.isEmpty || bytes.length > _maxEpubInputBytes) {
      throw const FormatException('Размер FB2 ZIP пуст или превышает лимит 128 МиБ.');
    }
    _preflightZipArchive(bytes, 'FB2 ZIP');
    final archive = ZipDecoder().decodeBytes(bytes, verify: true, throwOnError: true);
    if (archive.isEmpty || archive.length > _maxEpubEntries) {
      throw const FormatException('FB2 ZIP содержит недопустимое количество записей.');
    }
    final seen = <String>{};
    ArchiveFile? fb2Entry;
    var totalUncompressed = 0;
    for (final entry in archive.files) {
      _validateArchiveEntryName(entry.name);
      final key = entry.name.toLowerCase();
      if (!seen.add(key)) throw FormatException('FB2 ZIP содержит повторяющийся путь: ${entry.name}');
      if (entry.isSymbolicLink || entry.size < 0 || entry.size > _maxEpubEntryBytes) {
        throw FormatException('Недопустимая ZIP-запись FB2: ${entry.name}');
      }
      totalUncompressed += entry.size;
      if (totalUncompressed > _maxEpubTotalBytes) {
        throw const FormatException('Распакованный FB2 ZIP превышает лимит 256 МиБ.');
      }
      if (entry.isFile && key.endsWith('.fb2')) {
        if (fb2Entry != null) {
          throw const FormatException('FB2 ZIP содержит несколько FB2-книг; выберите архив с одной книгой.');
        }
        fb2Entry = entry;
      }
    }
    if (fb2Entry == null) {
      throw const FormatException('В FB2 ZIP не найден файл с расширением .fb2.');
    }
    if (fb2Entry.content.length != fb2Entry.size) {
      throw FormatException('Повреждённая ZIP-запись FB2: ${fb2Entry.name}');
    }
    return _parseFb2(_decode(Uint8List.fromList(fb2Entry.content)), fileName);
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
    final sequence = titleInfo?.childElements.where((element) => element.name.local == 'sequence').firstOrNull;
    final cover = titleInfo?.childElements
        .where((element) => element.name.local == 'coverpage').firstOrNull;
    final coverId = cover?.descendants.whereType<XmlElement>()
        .where((element) => element.name.local == 'image').firstOrNull
        ?.attributes.where((attribute) => attribute.name.local == 'href').firstOrNull
        ?.value;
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
          sourcePath: id,
          isCover: coverId == '#$id',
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
      series: sequence?.getAttribute('name') ?? '',
      seriesIndex: sequence?.getAttribute('number') ?? '',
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
        listTypes: section.listTypes,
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
    String render(String value) {
      if (value.startsWith(_preformattedMarker)) {
        final code = _preformattedCode(value);
        final language = _preformattedLanguage(value);
        if (!markdown) return code;
        var fenceLength = 3;
        for (final match in RegExp(r'`+').allMatches(code)) {
          if (match.group(0)!.length >= fenceLength) fenceLength = match.group(0)!.length + 1;
        }
        final fence = List<String>.filled(fenceLength, '`').join();
        return '$fence$language\n$code${code.endsWith('\n') ? '' : '\n'}$fence';
      }
      if (value == _horizontalRuleMarker) return markdown ? '---' : '────────';
      return _replaceLinkMarkersWithText(
        _replaceAssetMarkersWithAlt(value, book.assets),
        book.links,
        book.assets,
        markdown: markdown,
      );
    }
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

  List<String> _splitAuthors(String value) => value
      .split(RegExp(r'\s*[;,]\s*'))
      .map((author) => author.trim())
      .where((author) => author.isNotEmpty)
      .toList(growable: false);

  Uint8List _writeFb2Zip(BookContent book, String fileName) {
    final fb2Bytes = Uint8List.fromList(utf8.encode(_writeFb2(book)));
    final archive = Archive()
      ..addFile(ArchiveFile('${_stem(fileName)}.fb2', fb2Bytes.length, fb2Bytes));
    return Uint8List.fromList(ZipEncoder().encodeBytes(archive));
  }

  String _writeFb2(BookContent book) {
    String renderFb2Paragraph(String value) {
      if (value.startsWith(_preformattedMarker)) {
        return '<p><code>${_escapeXml(_preformattedCode(value))}</code></p>';
      }
      if (value == _horizontalRuleMarker) return '<p>────────</p>';
      return '<p>${_renderFb2Inline(value, book.assets, book.links)}</p>';
    }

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
            section.paragraphs.map(renderFb2Paragraph),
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
            ...section.paragraphs.map(renderFb2Paragraph),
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

    final cover = book.assets.where((asset) => asset.isCover).firstOrNull;
    final coverPage = cover == null ? '' : '<coverpage><image l:href="#${_escapeXml(cover.id)}"/></coverpage>';
    final sections = book.sections.isEmpty
        ? '<section>${book.paragraphs.map(renderFb2Paragraph).join()}</section>'
        : renderHierarchy(book.sections);
    final binaries = book.assets.map((asset) =>
        '<binary id="${_escapeXml(asset.id)}" content-type="${_escapeXml(asset.mediaType)}">'
        '${base64.encode(asset.bytes)}</binary>').join();
    final author = _splitAuthors(book.author).map((name) {
      final parts = name.split(RegExp(r'\s+'));
      return '<author><first-name>${_escapeXml(parts.first)}</first-name>'
          '<last-name>${_escapeXml(parts.skip(1).join(' '))}</last-name></author>';
    }).join();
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
    final series = book.series.isEmpty
        ? ''
        : '<sequence name="${_escapeXml(book.series)}"${book.seriesIndex.isEmpty ? '' : ' number="${_escapeXml(book.seriesIndex)}"'}/>';
    final documentIdentifier = book.identifier.isEmpty
        ? 'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}'
        : book.identifier;
    return '<?xml version="1.0" encoding="UTF-8"?>'
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>other</genre>$author'
        '<book-title>${_escapeXml(book.title)}</book-title>$annotation$keywords$date$coverPage$copyright'
        '<lang>${_escapeXml(book.language)}</lang>$series</title-info>$publishInfo'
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
    const listStyleIds = <String, int>{
      'bullet': 0, '1': 1, 'a': 2, 'A': 3, 'i': 4, 'I': 5,
    };
    final activeNumbering = <String, int>{};
    final expectedNumber = <String, int>{};
    final numberingInstances = StringBuffer();
    var nextNumberingId = 1;
    var previousListDepth = -1;
    String? previousListType;

    String numberingProperties(({int depth, String type, String content, int value}) item) {
      if (previousListDepth > item.depth) {
        activeNumbering.removeWhere((key, _) => int.parse(key.split(':').last) > item.depth);
        expectedNumber.removeWhere((key, _) => int.parse(key.split(':').last) > item.depth);
      }
      if (previousListDepth < item.depth ||
          (previousListDepth == item.depth && previousListType != item.type)) {
        activeNumbering.removeWhere((key, _) => int.parse(key.split(':').last) >= item.depth);
        expectedNumber.removeWhere((key, _) => int.parse(key.split(':').last) >= item.depth);
      }
      final key = '${item.type}:${item.depth}';
      var numberId = activeNumbering[key];
      if (numberId == null || expectedNumber[key] != item.value) {
        numberId = nextNumberingId++;
        activeNumbering[key] = numberId;
        numberingInstances.write('<w:num w:numId="$numberId">'
            '<w:abstractNumId w:val="${listStyleIds[item.type]}"/>'
            '<w:lvlOverride w:ilvl="${item.depth}">'
            '<w:startOverride w:val="${item.value}"/>'
            '</w:lvlOverride></w:num>');
      }
      expectedNumber[key] = item.value + 1;
      previousListDepth = item.depth;
      previousListType = item.type;
      return '<w:numPr><w:ilvl w:val="${item.depth}"/>'
          '<w:numId w:val="$numberId"/></w:numPr>';
    }

    void resetNumberingSequence() {
      activeNumbering.clear();
      expectedNumber.clear();
      previousListDepth = -1;
      previousListType = null;
    }

    void addParagraph(
      String value, {
      String style = '',
      String listProperties = '',
    }) {
      final properties = style.isEmpty && listProperties.isEmpty
          ? ''
          : '<w:pPr>${style.isEmpty ? '' : '<w:pStyle w:val="${_escapeXml(style)}"/>'}$listProperties</w:pPr>';
      final paragraphText = value == _horizontalRuleMarker ? '────────' : normalizeImageMarkers(value);
      body.write('<w:p>$properties${_docxTextRuns(paragraphText, imageRelationshipIds, imagesByMarker)}</w:p>');
    }

    void writeParagraphs(List<String> paragraphs, Map<int, String> listTypes) {
      for (var index = 0; index < paragraphs.length; index++) {
        final paragraph = paragraphs[index];
        if (paragraph.startsWith(_preformattedMarker)) {
          resetNumberingSequence();
          addParagraph(_preformattedCode(paragraph), style: 'CodeBlock');
          continue;
        }
        final item = _parseOfficeListParagraph(paragraph, listTypes[index]);
        if (item == null) {
          resetNumberingSequence();
          addParagraph(paragraph);
        } else {
          addParagraph(item.content, listProperties: numberingProperties(item));
        }
      }
    }

    if (book.sections.isEmpty) {
      writeParagraphs(book.paragraphs, const <int, String>{});
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) {
          resetNumberingSequence();
          addParagraph(section.title, style: 'Heading${section.level.clamp(1, 9)}');
        }
        writeParagraphs(section.paragraphs, section.listTypes);
      }
    }
    body.write('<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>');

    final subjects = book.subjects.join(', ');
    const numberingFormats = <String, String>{
      'bullet': 'bullet', '1': 'decimal', 'a': 'lowerLetter',
      'A': 'upperLetter', 'i': 'lowerRoman', 'I': 'upperRoman',
    };
    const bulletGlyphs = <String>['•', '◦', '▪', '–', '·', '○', '■', '□', '◆'];
    final abstractNumbering = StringBuffer();
    for (final entry in listStyleIds.entries) {
      abstractNumbering.write('<w:abstractNum w:abstractNumId="${entry.value}">'
          '<w:multiLevelType w:val="multilevel"/>');
      for (var level = 0; level < 9; level++) {
        final glyph = bulletGlyphs[level];
        final marker = entry.key == 'bullet' ? glyph : '%${level + 1}.';
        abstractNumbering.write('<w:lvl w:ilvl="$level"><w:start w:val="1"/>'
            '<w:numFmt w:val="${numberingFormats[entry.key]}"/>'
            '<w:lvlText w:val="${_escapeXml(marker)}"/>'
            '<w:lvlJc w:val="left"/><w:pPr><w:tabs><w:tab w:val="num" '
            'w:pos="${720 * (level + 1)}"/></w:tabs>'
            '<w:ind w:left="${720 * (level + 1)}" w:hanging="360"/></w:pPr>'
            '</w:lvl>');
      }
      abstractNumbering.write('</w:abstractNum>');
    }
    final numbering = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '${abstractNumbering.toString()}${numberingInstances.toString()}</w:numbering>';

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
    styles.write('<w:style w:type="paragraph" w:styleId="CodeBlock"><w:name w:val="Code Block"/>'
        '<w:basedOn w:val="Normal"/><w:pPr><w:spacing w:before="120" w:after="120"/></w:pPr>'
        '<w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/></w:rPr></w:style>');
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
      '<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>'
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
      '<Relationship Id="rIdNumbering" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
      '$imageRelationships'
      '</Relationships>',
    ));
    archive.add(ArchiveFile.string('word/styles.xml', styles.toString()));
    archive.add(ArchiveFile.string('word/numbering.xml', numbering));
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
    const listStyleNames = <String, String>{
      'bullet': 'ListBullet', '1': 'ListDecimal', 'a': 'ListLowerAlpha',
      'A': 'ListUpperAlpha', 'i': 'ListLowerRoman', 'I': 'ListUpperRoman',
    };
    const listNumberFormats = <String, String>{
      '1': '1', 'a': 'a', 'A': 'A', 'i': 'i', 'I': 'I',
    };
    const bulletGlyphs = <String>['•', '◦', '▪', '–', '·', '○', '■', '□', '◆'];
    final listStyles = StringBuffer();
    for (final entry in listStyleNames.entries) {
      listStyles.write('<text:list-style style:name="${entry.value}">');
      for (var level = 0; level < 9; level++) {
        if (entry.key == 'bullet') {
          listStyles.write('<text:list-level-style-bullet text:level="${level + 1}" '
              'text:bullet-char="${bulletGlyphs[level]}">'
              '<style:list-level-properties text:space-before="${0.5 * (level + 1)}cm" '
              'text:min-label-width="0.5cm"/></text:list-level-style-bullet>');
        } else {
          listStyles.write('<text:list-level-style-number text:level="${level + 1}" '
              'style:num-format="${listNumberFormats[entry.key]}" style:num-suffix=".">'
              '<style:list-level-properties text:space-before="${0.5 * (level + 1)}cm" '
              'text:min-label-width="0.5cm"/></text:list-level-style-number>');
        }
      }
      listStyles.write('</text:list-style>');
    }

    void addParagraph(
      String value, {
      int? headingLevel,
      String? paragraphStyle,
      bool preformatted = false,
    }) {
      final text = preformatted
          ? _odtTextContent(value)
          : renderInline(value == _horizontalRuleMarker ? '────────' : value);
      if (headingLevel != null) {
        content.write('<text:h text:outline-level="${headingLevel.clamp(1, 10)}">$text</text:h>');
      } else {
        final styleAttribute = paragraphStyle == null
            ? ''
            : ' text:style-name="$paragraphStyle"';
        content.write('<text:p$styleAttribute>$text</text:p>');
      }
    }

    String renderListGroup(_OfficeListGroup group) {
      final styleName = listStyleNames[group.type]!;
      final items = group.items.map((item) =>
        '<text:list-item text:start-value="${item.value}"><text:p>${renderInline(item.content)}</text:p>'
        '${item.children.map(renderListGroup).join()}</text:list-item>').join();
      return '<text:list text:style-name="$styleName">$items</text:list>';
    }

    String renderListRun(List<({int depth, String type, String content, int value})> records) {
      final roots = <_OfficeListGroup>[];
      final stack = <_OfficeListGroup>[];
      for (final record in records) {
        var depth = record.depth;
        if (depth > stack.length) depth = stack.length;
        while (stack.length > depth + 1) {
          stack.removeLast();
        }
        if (stack.length == depth + 1 && stack[depth].type != record.type) {
          stack.removeLast();
        }
        if (stack.length <= depth) {
          final siblings = depth == 0 ? roots : stack[depth - 1].items.last.children;
          final group = _OfficeListGroup(record.type);
          siblings.add(group);
          if (stack.length > depth) stack.removeRange(depth, stack.length);
          stack.add(group);
        }
        stack[depth].items.add(_OfficeListItem(record.content, record.value));
        if (stack.length > depth + 1) stack.removeRange(depth + 1, stack.length);
      }
      return roots.map(renderListGroup).join();
    }

    void writeParagraphs(List<String> paragraphs, Map<int, String> listTypes) {
      var index = 0;
      while (index < paragraphs.length) {
        if (paragraphs[index].startsWith(_preformattedMarker)) {
          addParagraph(
            _preformattedCode(paragraphs[index]),
            paragraphStyle: 'CodeBlock',
            preformatted: true,
          );
          index++;
          continue;
        }
        final first = _parseOfficeListParagraph(paragraphs[index], listTypes[index]);
        if (first == null) {
          addParagraph(paragraphs[index]);
          index++;
          continue;
        }
        final records = <({int depth, String type, String content, int value})>[first];
        index++;
        while (index < paragraphs.length) {
          final item = _parseOfficeListParagraph(paragraphs[index], listTypes[index]);
          if (item == null) break;
          records.add(item);
          index++;
        }
        content.write(renderListRun(records));
      }
    }

    if (book.sections.isEmpty) {
      writeParagraphs(book.paragraphs, const <int, String>{});
    } else {
      for (final section in book.sections) {
        if (section.title.isNotEmpty) addParagraph(section.title, headingLevel: section.level);
        writeParagraphs(section.paragraphs, section.listTypes);
      }
    }
    final contentXml = '<?xml version="1.0" encoding="UTF-8"?>'
        '<office:document-content '
        'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
        'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
        'xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
        'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
        'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
        'xmlns:xlink="http://www.w3.org/1999/xlink" '
        'office:version="1.3">'
        '<office:automatic-styles>${listStyles.toString()}'
        '<style:style style:name="CodeBlock" style:family="paragraph">'
        '<style:paragraph-properties fo:margin-left="0cm" fo:margin-right="0cm"/>'
        '<style:text-properties fo:font-family="monospace"/>'
        '</style:style></office:automatic-styles>'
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
