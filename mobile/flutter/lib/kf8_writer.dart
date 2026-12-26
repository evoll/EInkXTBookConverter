import 'dart:convert';
import 'dart:typed_data';

import 'package:html/parser.dart' as html_parser;

import 'kf8_markup.dart';

Uint8List _be32(int value) {
  final bytes = Uint8List(4);
  ByteData.sublistView(bytes).setUint32(0, value);
  return bytes;
}

List<int> _varint(int value) {
  if (value < 0 || value >= 1 << 28) {
    throw const FormatException('KF8 index value is out of range.');
  }
  final result = <int>[value & 127];
  value >>= 7;
  while (value > 0) {
    result.add(value & 127);
    value >>= 7;
  }
  final ordered = result.reversed.toList();
  ordered[ordered.length - 1] |= 128;
  return ordered;
}

typedef _Entry = ({String name, Map<int, List<int>> values, String label});

/// Build one INDX entry record and, for navigation, bounded CNCX label records.
(List<int>, List<int>, List<List<int>>) _index(
  List<List<int>> rows,
  List<_Entry> entries, {
  int? labelTag,
}) {
  if (entries.isEmpty || entries.length > 2000) {
    throw const FormatException('KF8 index entry count is out of range.');
  }
  final tagx = BytesBuilder(copy: false)
    ..add(ascii.encode('TAGX'))
    ..add(_be32(12 + 4 * rows.length))
    ..add(_be32(1));
  for (final row in rows) {
    tagx.add(row);
  }
  const headerSize = 192;
  final first = Uint8List(headerSize);
  first.setRange(0, 4, ascii.encode('INDX'));
  final header = ByteData.sublistView(first);
  header.setUint32(4, headerSize);
  header.setUint32(24, 1);
  final labels = <List<int>>[];
  final payload = BytesBuilder(copy: false);
  final offsets = <int>[];
  var labelRecord = BytesBuilder(copy: false);
  for (final entry in entries) {
    var labelOffset = 0;
    if (labelTag != null) {
      final label = utf8.encode(
        String.fromCharCodes(entry.label.runes.take(256)),
      );
      final encoded = [..._varint(label.length), ...label];
      if (labelRecord.length + encoded.length > 65535) {
        labels.add(labelRecord.takeBytes());
        labelRecord = BytesBuilder(copy: false);
      }
      labelOffset = labels.length * 65536 + labelRecord.length;
      labelRecord.add(encoded);
    }
    final name = ascii.encode(entry.name);
    if (name.length > 255) {
      throw const FormatException('KF8 index name is too long.');
    }
    offsets.add(headerSize + payload.length);
    var control = 0;
    final values = BytesBuilder(copy: false);
    for (final row in rows) {
      if ((row[3] & 1) != 0 || row[2] == 0) continue;
      final items = labelTag != null && row[0] == labelTag
          ? [labelOffset]
          : entry.values[row[0]];
      if (items == null || items.isEmpty) continue;
      if (items.length != row[1]) {
        throw const FormatException('Invalid KF8 tag value count.');
      }
      control |= row[2];
      for (final value in items) {
        values.add(_varint(value));
      }
    }
    payload
      ..add([name.length])
      ..add(name)
      ..add([control])
      ..add(values.takeBytes());
  }
  if (labelTag != null) labels.add(labelRecord.takeBytes());
  if (headerSize + payload.length > 60000) {
    throw const FormatException('KF8 index record is too large.');
  }
  header.setUint32(52, labels.length);
  final entryBytes = payload.takeBytes();
  final idxt = headerSize + entryBytes.length;
  final record = Uint8List(idxt + 4 + offsets.length * 2);
  record.setRange(0, 4, ascii.encode('INDX'));
  final fields = ByteData.sublistView(record);
  fields.setUint32(4, headerSize);
  fields.setUint32(20, idxt);
  fields.setUint32(24, entries.length);
  record.setRange(headerSize, idxt, entryBytes);
  record.setRange(idxt, idxt + 4, ascii.encode('IDXT'));
  for (var i = 0; i < offsets.length; i++) {
    fields.setUint16(idxt + 4 + i * 2, offsets[i]);
  }
  return ([...first, ...tagx.takeBytes()], record, labels);
}

/// Write a standalone, unencrypted KF8 book with section navigation.
Uint8List writeKf8({
  required String html,
  required String title,
  required String author,
  required String language,
  required String publisher,
  required String description,
  required String identifier, List<String> identifiers = const [],
  required List<String> subjects,
  required String date,
  Uint8List? cover,
  String? coverMediaType,
  List<int> sectionOffsets = const [],
  List<({String label, int level})> sections = const [],
}) {
  const maxBytes = 128 * 1024 * 1024;
  if (html.length > 2 * maxBytes) {
    throw const FormatException('KF8 HTML exceeds the safety limit.');
  }
  final body = RegExp(
    r'<body\b[^>]*>([\s\S]*?)</body\s*>',
    caseSensitive: false,
  ).firstMatch(html);
  if (body == null) {
    throw const FormatException('KF8 output requires an HTML body.');
  }
  final bodyStart = body.start + body.group(0)!.indexOf('>') + 1;
  final bodyEnd = bodyStart + body.group(1)!.length;
  if (sectionOffsets.length != sections.length ||
      sectionOffsets.length > 2000) {
    throw const FormatException('Invalid KF8 section navigation.');
  }
  final fragments = <String>[];
  if (sectionOffsets.isEmpty || sections.length != sectionOffsets.length) {
    fragments.add(body.group(1)!);
  } else {
    for (var i = 0; i < sectionOffsets.length; i++) {
      final start = sectionOffsets[i];
      final end = i + 1 < sectionOffsets.length
          ? sectionOffsets[i + 1]
          : bodyEnd;
      if (start < bodyStart || end < start || end > bodyEnd) {
        throw const FormatException('Invalid KF8 section boundaries.');
      }
      fragments.add(
        (i == 0 ? html.substring(bodyStart, start) : '<main>') +
            html.substring(start, end) +
            (i + 1 < sectionOffsets.length ? '</main>' : ''),
      );
    }
  }
  final imagePattern = RegExp(
    r'src="(data:(image/(?:png|jpeg|gif|webp));base64,([A-Za-z0-9+/=]+))"',
  );
  final images = <String, Uint8List>{};
  var imageBytes = 0;
  for (final fragment in fragments) {
    for (final match in imagePattern.allMatches(fragment)) {
      final key = match[1]!;
      if (images.containsKey(key)) continue;
      final encoded = match[3]!;
      if (encoded.length > ((maxBytes - imageBytes) * 4 ~/ 3) + 4) {
        throw const FormatException('KF8 images exceed the safety limit.');
      }
      final bytes = base64.decode(encoded);
      imageBytes += bytes.length;
      images[key] = bytes;
    }
  }
  String? coverKey;
  if (cover != null &&
      const {
        'image/png',
        'image/jpeg',
        'image/gif',
        'image/webp',
      }.contains(coverMediaType)) {
    if (cover.length > maxBytes - imageBytes) {
      throw const FormatException('KF8 cover exceeds the safety limit.');
    }
    coverKey = 'data:${coverMediaType!};base64,${base64.encode(cover)}';
    if (!images.containsKey(coverKey)) imageBytes += cover.length;
    images.putIfAbsent(coverKey, () => cover);
  }
  final keys = images.keys.toList(growable: false);
  final indexes = <String, int>{
    for (var i = 0; i < keys.length; i++) keys[i]: i + 1,
  };
  for (var i = 0; i < fragments.length; i++) {
    fragments[i] = fragments[i].replaceAllMapped(imagePattern, (match) {
      return 'src="kindle:embed:${kf8Base32(indexes[match[1]]!)}?mime=${match[2]!}"';
    });
  }
  final owners = <String, Set<int>>{};
  final existingHrefs = <String>{};
  var anchorCount = 0;
  for (var i = 0; i < fragments.length; i++) {
    for (final tag in kf8OpeningTag.allMatches(fragments[i])) {
      final markup = tag.group(0)!;
      final id = kf8Attribute(markup, 'id');
      if (id != null) {
        if (++anchorCount > 100000) throw const FormatException('KF8 anchor count exceeds safety limit.');
        owners.putIfAbsent(kf8DecodeAttribute(id.value), () => <int>{}).add(i);
      }
      final href = kf8Attribute(markup, 'href');
      if (href != null && href.value.startsWith('einkxt:link:')) {
        existingHrefs.add(href.value);
        if (existingHrefs.length > 100000) throw const FormatException('KF8 link count exceeds safety limit.');
      }
    }
  }
  final placeholders = <String, ({int target, String anchor})>{};
  const prefix = 'einkxt:link:';
  final width = kf8PositionUri(0, 0).length;
  var serial = 0;
  for (var i = 0; i < fragments.length; i++) {
    fragments[i] = fragments[i].replaceAllMapped(kf8OpeningTag, (match) {
      final tag = match.group(0)!;
      if (!RegExp(r'^<a(?:\s|>)', caseSensitive: false).hasMatch(tag)) return tag;
      final href = kf8Attribute(tag, 'href');
      if (href == null || !href.value.startsWith('#')) return tag;
      late final String anchor;
      try {
        final decoded = kf8DecodeAttribute(href.value.substring(1));
        anchor = decoded.contains('%') ? Uri.decodeComponent(decoded) : decoded;
      } on ArgumentError {
        return tag;
      } on FormatException {
        return tag;
      }
      final candidates = owners[anchor];
      final target = candidates == null ? null :
          candidates.contains(i) ? i : candidates.length == 1 ? candidates.first : null;
      if (target == null) return tag;
      if (placeholders.length >= 100000) throw const FormatException('KF8 link count exceeds safety limit.');
      late String key;
      do {
        key = '$prefix${(++serial).toString().padLeft(width - prefix.length, '0')}';
      } while (existingHrefs.contains(key));
      placeholders[key] = (target: target, anchor: anchor);
      return tag.replaceRange(href.start, href.end, key);
    });
  }
  final actualTitle = title.trim().isEmpty ? 'Untitled' : title.trim();
  final titleBytes = utf8.encode(actualTitle);
  if (titleBytes.length > 65535) {
    throw const FormatException('KF8 title is too long.');
  }
  // XML 1.0 disallows control characters except tab, newline and carriage return.
  final xmlTitle = const HtmlEscape(HtmlEscapeMode.element).convert(
    actualTitle.replaceAll(RegExp(r'[\x00-\x08\x0B\x0C\x0E-\x1F]'), '\uFFFD'),
  );
  final skeleton =
      '<html xmlns="http://www.w3.org/1999/xhtml">'
      '<head><title>$xmlTitle</title></head><body></body></html>';
  final skel = utf8.encode(skeleton);
  // Index positions are byte offsets, including when the title is non-ASCII.
  final insert = utf8.encode(skeleton.substring(0, skeleton.indexOf('</body>'))).length;
  final flow = BytesBuilder(copy: false);
  final skelEntries = <_Entry>[],
      fragEntries = <_Entry>[],
      navEntries = <_Entry>[];
  final headingPattern = RegExp(
    r"""<h([1-6])\b(?:[^<>"']|"[^"]*"|'[^']*')*>([\s\S]*?)</h\1\s*>""",
    caseSensitive: false,
  );
  for (var i = 0; i < fragments.length; i++) {
    var markup = fragments[i].isEmpty ? '<p></p>' : fragments[i];
    final selected = <({String label, int level, int offset})>[];
    final usedIds = RegExp(r'''\sid\s*=\s*(?:"([^"]*)"|'([^']*)')''', caseSensitive: false)
        .allMatches(markup)
        .map((m) => m.group(1) ?? m.group(2) ?? '')
        .toSet();
    final rebuilt = StringBuffer();
    var last = 0, byteOffset = 0;
    for (final heading in headingPattern.allMatches(markup)) {
      if (navEntries.length + selected.length >= 2000) break;
      final label = html_parser.parseFragment(heading.group(2)!).text?.trim() ?? '';
      if (label.isEmpty) continue;
      if (sections.isNotEmpty && (i >= sections.length || label != sections[i].label.trim())) continue;
      if (sections.isNotEmpty && selected.isNotEmpty) break;
      final openEnd = heading.start + kf8OpeningTag.matchAsPrefix(markup, heading.start)!.group(0)!.length;
      final opening = markup.substring(heading.start, openEnd);
      final preceding = markup.substring(last, openEnd - 1);
      rebuilt.write(preceding);
      byteOffset += utf8.encode(preceding).length;
      if (kf8Attribute(opening, 'id') == null) {
        var id = 'einkxt-kf8-heading-${navEntries.length + selected.length + 1}';
        while (usedIds.contains(id)) { id += 'x'; }
        usedIds.add(id);
        final attribute = ' id="$id"';
        rebuilt.write(attribute);
        byteOffset += utf8.encode(attribute).length;
      }
      rebuilt.write('>');
      byteOffset++;
      selected.add((label: label, level: sections.isNotEmpty
          ? (sections[i].level - 1).clamp(0, 5).toInt()
          : int.parse(heading.group(1)!) - 1, offset: byteOffset));
      last = openEnd;
    }
    if (selected.isNotEmpty) {
      rebuilt.write(markup.substring(last));
      markup = rebuilt.toString();
    }
    fragments[i] = markup;
    if (selected.isEmpty) {
      final label = i < sections.length && sections[i].label.trim().isNotEmpty
          ? sections[i].label.trim() : title;
      selected.add((label: label, level: i < sections.length
          ? (sections[i].level - 1).clamp(0, 5).toInt() : 0, offset: 0));
    }
    for (final heading in selected) {
      navEntries.add((
        name: navEntries.length.toString(),
        values: {4: [heading.level], 6: [i, heading.offset]},
        label: heading.label,
      ));
    }
  }
  final anchorOffsets = <Map<String, int>>[];
  if (placeholders.isNotEmpty) {
    for (final markup in fragments) {
      final anchors = <String, int>{};
      var last = 0, offset = 0;
      for (final tag in kf8OpeningTag.allMatches(markup)) {
        offset += utf8.encode(markup.substring(last, tag.end)).length;
        last = tag.end;
        final id = kf8Attribute(tag.group(0)!, 'id');
        if (id != null) anchors.putIfAbsent(kf8DecodeAttribute(id.value), () => offset);
      }
      anchorOffsets.add(anchors);
    }
  }
  for (var i = 0; i < fragments.length; i++) {
    final markup = placeholders.isEmpty ? fragments[i] : fragments[i].replaceAllMapped(kf8OpeningTag, (match) {
      final tag = match.group(0)!;
      if (!RegExp(r'^<a(?:\s|>)', caseSensitive: false).hasMatch(tag)) return tag;
      final href = kf8Attribute(tag, 'href');
      final link = href == null ? null : placeholders[href.value];
      if (link == null) return tag;
      final offset = anchorOffsets[link.target][link.anchor];
      if (offset == null) throw const FormatException('Missing KF8 link target.');
      return tag.replaceRange(href!.start, href.end, kf8PositionUri(link.target, offset));
    });
    final frag = utf8.encode(markup);
    if (flow.length + skel.length + frag.length > maxBytes) {
      throw const FormatException('KF8 text exceeds the safety limit.');
    }
    final offset = flow.length;
    skelEntries.add((
      name: i.toString(),
      values: {1: [1], 6: [offset, skel.length]},
      label: '',
    ));
    fragEntries.add((
      name: (offset + insert).toString(),
      values: {2: [i], 3: [i], 4: [i], 6: [0, frag.length]},
      label: kf8PositionUri(i, 0),
    ));
    flow..add(skel)..add(frag);
  }
  final raw = flow.takeBytes();
  final fdst = Uint8List(20);
  fdst.setRange(0, 4, ascii.encode('FDST'));
  final fd = ByteData.sublistView(fdst);
  fd.setUint32(4, 20);
  fd.setUint32(8, 1);
  fd.setUint32(16, raw.length);
  final skelIndex = _index([
    [1, 1, 1, 0],
    [6, 2, 2, 0],
    [0, 0, 0, 1],
  ], skelEntries);
  final fragIndex = _index([
    [2, 1, 1, 0],
    [3, 1, 2, 0],
    [4, 1, 4, 0],
    [6, 2, 8, 0],
    [0, 0, 0, 1],
  ], fragEntries, labelTag: 2);
  final navStack = <int>[];
  for (var i = 0; i < navEntries.length; i++) {
    final values = navEntries[i].values;
    final level = (values[4]!.first).clamp(0, navStack.length).toInt();
    values[4] = [level];
    if (navStack.length > level) navStack.removeRange(level, navStack.length);
    if (navStack.isNotEmpty) {
      final parent = navStack.last;
      values[21] = [parent];
      final parentValues = navEntries[parent].values;
      parentValues.putIfAbsent(22, () => [i]);
      parentValues[23] = [i];
    }
    navStack.add(i);
  }
  final navIndex = _index(
    [
      [3, 1, 1, 0],
      [4, 1, 2, 0],
      [6, 2, 4, 0],
      [21, 1, 8, 0],
      [22, 1, 16, 0],
      [23, 1, 32, 0],
      [0, 0, 0, 1],
    ],
    navEntries,
    labelTag: 3,
  );
  final textCount = (raw.length + 4095) ~/ 4096;
  final fdstIndex = 1 + textCount,
      ncxIndex = fdstIndex + 5 + fragIndex.$3.length,
      resourceStart = ncxIndex + 2 + navIndex.$3.length;
  final exthBody = BytesBuilder(copy: false);
  var exthCount = 0;
  void addExth(int type, List<int> bytes) {
    if (bytes.isEmpty) return;
    if (bytes.length > 1024 * 1024 || exthCount >= 4096) {
      throw const FormatException('KF8 metadata exceeds the safety limit.');
    }
    exthBody.add(_be32(type));
    exthBody.add(_be32(8 + bytes.length));
    exthBody.add(bytes);
    exthCount++;
  }

  for (final name in author.split(';').map((s) => s.trim()).where((s) => s.isNotEmpty)) {
    addExth(100, utf8.encode(name));
  }
  for (final field in <int, String>{
    101: publisher,
    103: description,
    106: date,
    503: actualTitle,
    524: language,
  }.entries) {
    addExth(field.key, utf8.encode(field.value));
  }
  for (final id in identifiers.isEmpty ? [identifier] : identifiers) { addExth(104, utf8.encode(id)); }
  for (final subject in subjects) {
    addExth(105, utf8.encode(subject));
  }
  if (coverKey != null) addExth(201, _be32(indexes[coverKey]! - 1));
  final exth = exthBody.takeBytes();
  final header = Uint8List(264 + 12 + exth.length + titleBytes.length);
  final h = ByteData.sublistView(header);
  h.setUint16(0, 1);
  h.setUint32(4, raw.length);
  h.setUint16(8, textCount);
  h.setUint16(10, 4096);
  header.setRange(16, 20, ascii.encode('MOBI'));
  h.setUint32(20, 248);
  h.setUint32(24, 248);
  h.setUint32(28, 65001);
  h.setUint32(32, 1);
  h.setUint32(36, 8);
  h.setUint32(0x54, 264 + 12 + exth.length);
  h.setUint32(0x58, titleBytes.length);
  h.setUint32(0x6c, images.isEmpty ? 0xffffffff : resourceStart);
  h.setUint32(0x80, 0x40);
  h.setUint32(192, fdstIndex);
  h.setUint32(244, ncxIndex);
  h.setUint32(248, fdstIndex + 3);
  h.setUint32(252, fdstIndex + 1);
  h.setUint32(260, 0xffffffff);
  header.setRange(264, 268, ascii.encode('EXTH'));
  h.setUint32(268, 12 + exth.length);
  h.setUint32(272, exthCount);
  header.setRange(276, 276 + exth.length, exth);
  header.setRange(276 + exth.length, header.length, titleBytes);
  final records = <List<int>>[header];
  for (var offset = 0; offset < raw.length; offset += 4096) {
    final end = offset + 4096 < raw.length ? offset + 4096 : raw.length;
    records.add(Uint8List.sublistView(raw, offset, end));
  }
  records.addAll([
    fdst,
    skelIndex.$1,
    skelIndex.$2,
    fragIndex.$1,
    fragIndex.$2,
    ...fragIndex.$3,
    navIndex.$1,
    navIndex.$2,
    ...navIndex.$3,
    ...images.values,
  ]);
  if (records.length > 65535) {
    throw const FormatException('Too many KF8 records.');
  }
  final pdb = Uint8List(78 + records.length * 8);
  pdb.setRange(60, 68, ascii.encode('BOOKMOBI'));
  final table = ByteData.sublistView(pdb);
  table.setUint32(68, 1);
  table.setUint16(76, records.length);
  var offset = pdb.length;
  for (var i = 0; i < records.length; i++) {
    table.setUint32(78 + i * 8, offset);
    pdb[78 + i * 8 + 5] = (i >> 16) & 255;
    pdb[78 + i * 8 + 6] = (i >> 8) & 255;
    pdb[78 + i * 8 + 7] = i & 255;
    offset += records[i].length;
    if (offset > maxBytes) {
      throw const FormatException('KF8 output exceeds the safety limit.');
    }
  }
  final output = BytesBuilder(copy: false)..add(pdb);
  for (final record in records) {
    output.add(record);
  }
  return output.takeBytes();
}
