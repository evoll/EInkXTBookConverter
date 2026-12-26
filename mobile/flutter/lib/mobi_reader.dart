import 'dart:convert';
import 'dart:typed_data';

import 'huffcdic.dart';
import 'kf8_markup.dart';

/// Text and metadata from an unencrypted MOBI6/PalmDOC database.
class MobiSource {
  const MobiSource(this.html, this.title, this.author, this.language, this.images, {
    this.publisher = '', this.description = '', this.identifier = '',
    this.subjects = const [], this.identifiers = const [], this.date = '', this.coverIndex, this.rawText, this.imageStart, this.coverOffset,
  });
  final String html;
  final String title;
  final String author;
  final String language;
  final Map<int, Uint8List> images;
  final String publisher;
  final String description;
  final String identifier;
  final List<String> identifiers;
  final List<String> subjects;
  final String date;
  final int? coverIndex;
  final int? imageStart;
  final int? coverOffset;
  final Uint8List? rawText;
}

int _u16(Uint8List data, int offset) => (data[offset] << 8) | data[offset + 1];
int _u32(Uint8List data, int offset) =>
    (data[offset] << 24) | (data[offset + 1] << 16) |
    (data[offset + 2] << 8) | data[offset + 3];

Uint8List _recordText(Uint8List record, Uint8List header) {
  if (header.length < 0xf4 || _u32(header, 20) < 0xe4) return record;
  final flags = _u16(header, 0xf2);
  var end = record.length;
  for (var bit = 1; bit < 16; bit++) {
    if ((flags & (1 << bit)) == 0) continue;
    var size = 0;
    var consumed = 0;
    var found = false;
    for (var i = end - 1; i >= 0 && consumed < 4; i--) {
      final value = record[i];
      size |= (value & 0x7f) << (7 * consumed++);
      if ((value & 0x80) != 0) { found = true; break; }
    }
    if (!found || size < consumed || size > end) {
      throw const FormatException('Invalid MOBI record trailer.');
    }
    end -= size;
  }
  if ((flags & 1) != 0) {
    if (end == 0) throw const FormatException('Missing MOBI record trailer.');
    final size = (record[end - 1] & 3) + 1;
    if (size > end) throw const FormatException('Invalid MOBI record trailer.');
    end -= size;
  }
  return Uint8List.sublistView(record, 0, end);
}

Uint8List _palmDoc(Uint8List data, int limit) {
  final output = BytesBuilder(copy: false);
  final decoded = <int>[];
  var i = 0;
  while (i < data.length) {
    final byte = data[i++];
    if (byte >= 1 && byte <= 8) {
      if (i + byte > data.length) throw const FormatException('Truncated PalmDOC literal.');
      decoded.addAll(data.getRange(i, i + byte));
      i += byte;
    } else if (byte >= 0xc0) {
      decoded.addAll([0x20, byte ^ 0x80]);
    } else if (byte >= 0x80) {
      if (i >= data.length) throw const FormatException('Truncated PalmDOC reference.');
      final pair = (byte << 8) | data[i++];
      final distance = (pair >> 3) & 0x7ff;
      final length = (pair & 7) + 3;
      if (distance == 0 || distance > decoded.length) {
        throw const FormatException('Invalid PalmDOC reference.');
      }
      for (var j = 0; j < length; j++) {
        decoded.add(decoded[decoded.length - distance]);
      }
    } else {
      decoded.add(byte);
    }
    if (decoded.length > limit) throw const FormatException('PalmDOC exceeds declared text length.');
  }
  output.add(decoded);
  return output.takeBytes();
}

String _decodeMobi(Uint8List data, int encoding) {
  if (encoding == 65001) return utf8.decode(data, allowMalformed: true);
  if (encoding != 1252) throw FormatException('Unsupported MOBI encoding: $encoding.');
  const cp1252 = <int>[
    0x20ac,0x81,0x201a,0x192,0x201e,0x2026,0x2020,0x2021,
    0x2c6,0x2030,0x160,0x2039,0x152,0x8d,0x17d,0x8f,
    0x90,0x2018,0x2019,0x201c,0x201d,0x2022,0x2013,0x2014,
    0x2dc,0x2122,0x161,0x203a,0x153,0x9d,0x17e,0x178,
  ];
  return String.fromCharCodes(data.map((b) => b >= 0x80 && b < 0xa0 ? cp1252[b - 0x80] : b));
}

bool _mobiRaster(Uint8List bytes) {
  final jpeg = bytes.length >= 3 && bytes[0] == 0xff && bytes[1] == 0xd8 && bytes[2] == 0xff;
  final png = bytes.length >= 8 && latin1.decode(bytes.sublist(0, 8)) == '\x89PNG\r\n\x1a\n';
  final gif = bytes.length >= 6 && (latin1.decode(bytes.sublist(0, 6)) == 'GIF87a' ||
      latin1.decode(bytes.sublist(0, 6)) == 'GIF89a');
  final webp = bytes.length >= 12 && latin1.decode(bytes.sublist(0, 4)) == 'RIFF' &&
      latin1.decode(bytes.sublist(8, 12)) == 'WEBP';
  return jpeg || png || gif || webp;
}

/// Supports MOBI6 with uncompressed, PalmDOC and HUFF/CDIC text.
/// DRM is unsupported. KF8 reconstruction is handled by readKf8.
MobiSource readMobi6(Uint8List data, {bool allowKf8 = false, int recordStart = 0}) {
  if (data.length > 128 * 1024 * 1024 || data.length < 86) {
    throw const FormatException('MOBI input is too large or truncated.');
  }
  final signature = latin1.decode(data.sublist(60, 68));
  if (signature != 'BOOKMOBI' && signature != 'TEXtREAd') {
    throw const FormatException('Not a MOBI/PalmDOC database.');
  }
  final totalCount = _u16(data, 76);
  final count = totalCount - recordStart;
  final tableEnd = 78 + totalCount * 8;
  if (recordStart < 0 || count < 2 || tableEnd > data.length) throw const FormatException('Invalid MOBI record table.');
  final offsets = [for (var i = 0; i < totalCount; i++) _u32(data, 78 + i * 8), data.length];
  for (var i = 0; i < totalCount; i++) {
    if (offsets[i] < tableEnd || offsets[i] >= offsets[i + 1] || offsets[i + 1] > data.length) {
      throw const FormatException('Invalid MOBI record offsets.');
    }
  }
  Uint8List record(int i) => Uint8List.sublistView(data, offsets[i + recordStart], offsets[i + recordStart + 1]);
  final header = record(0);
  if (header.length < 40 || latin1.decode(header.sublist(16, 20)) != 'MOBI') {
    throw const FormatException('Invalid MOBI header.');
  }
  final headerLength = _u32(header, 20);
  if (headerLength < 24 || headerLength > header.length - 16) {
    throw const FormatException('Invalid MOBI header length.');
  }
  if (_u16(header, 12) != 0) throw const FormatException('Encrypted MOBI is not supported.');
  if (!allowKf8 && (_u32(header, 24) == 248 || _u32(header, 36) >= 8)) {
    throw const FormatException('KF8/AZW3 requires the optional conversion server.');
  }
  final compression = _u16(header, 0);
  if (compression != 1 && compression != 2 && compression != 17480) {
    throw const FormatException('This MOBI compression requires the optional conversion server.');
  }
  final length = _u32(header, 4);
  final textRecords = _u16(header, 8);
  final encoding = _u32(header, 28);
  if (length > 128 * 1024 * 1024 || textRecords < 1 || textRecords >= count) {
    throw const FormatException('Invalid MOBI text length or record count.');
  }
  HuffCdicDecoder? huff;
  if (compression == 17480) {
    if (header.length < 120 || headerLength < 0x68) {
      throw const FormatException('MOBI header has no HUFF/CDIC indices.');
    }
    final index = _u32(header, 112), records = _u32(header, 116);
    if (records < 2 || index >= count || records > count - index) {
      throw const FormatException('Invalid HUFF/CDIC record range.');
    }
    huff = HuffCdicDecoder(record(index), [for (var i = 1; i < records; i++) record(index + i)]);
  }
  final text = BytesBuilder(copy: false);
  var produced = 0;
  for (var i = 1; i <= textRecords && produced < length; i++) {
    final part = _recordText(record(i), header);
    final remaining = length - produced;
    final decoded = compression == 2 ? _palmDoc(part, remaining < 1048576 ? remaining : 1048576)
        : compression == 17480 ? huff!.decode(part, remaining)
        : Uint8List.sublistView(part, 0, part.length < remaining ? part.length : remaining);
    text.add(decoded);
    produced += decoded.length;
  }
  if (produced != length) throw const FormatException('MOBI text length does not match its header.');
  var title = '';
  var author = '';
  var language = '';
  var publisher = '', description = '', identifier = '', date = '';
  final subjects = <String>[];
  final identifiers = <String>[];
  int? coverOffset;
  if (header.length >= 0x5c) {
    final start = _u32(header, 0x54), size = _u32(header, 0x58);
    if (start <= header.length && size <= header.length - start) {
      title = _decodeMobi(Uint8List.sublistView(header, start, start + size), encoding).trim();
    }
  }
  final exth = 16 + headerLength;
  if (exth + 12 <= header.length && latin1.decode(header.sublist(exth, exth + 4)) == 'EXTH') {
    final end = exth + _u32(header, exth + 4);
    final entries = _u32(header, exth + 8);
    if (end > header.length || entries > 4096) throw const FormatException('Invalid MOBI metadata.');
    var pos = exth + 12;
    final authors = <String>[];
    for (var i = 0; i < entries; i++) {
      if (pos + 8 > end) throw const FormatException('Truncated MOBI metadata.');
      final type = _u32(header, pos), size = _u32(header, pos + 4);
      if (size < 8 || size > end - pos) throw const FormatException('Invalid MOBI metadata record.');
      if (type == 201 && size >= 12) coverOffset = _u32(header, pos + 8);
      if (const {100, 101, 103, 104, 105, 106, 113, 503, 524}.contains(type)) {
        final value = _decodeMobi(Uint8List.sublistView(header, pos + 8, pos + size), encoding).trim();
        if (type == 100 && value.isNotEmpty) authors.add(value);
        if (type == 101 && publisher.isEmpty) publisher = value;
        if (type == 103 && description.isEmpty) description = value;
        if ((type == 104 || type == 113) && value.isNotEmpty && !identifiers.contains(value)) {
          identifiers.add(value);
          if (identifier.isEmpty) identifier = value;
        }
        if (type == 105 && value.isNotEmpty && !subjects.contains(value)) subjects.add(value);
        if (type == 106 && date.isEmpty) date = value;
        if (type == 503 && value.isNotEmpty) title = value;
        if (type == 524 && value.isNotEmpty) language = value;
      }
      pos += size;
    }
    author = authors.join('; ');
  }
  final images = <int, Uint8List>{};
  int? coverIndex;
  if (header.length >= 0x70) {
    final firstImage = _u32(header, 0x6c);
    if (firstImage < count) {
      if (coverOffset != null && coverOffset < count - firstImage) coverIndex = firstImage + coverOffset;
      for (var i = firstImage; i < count; i++) {
        final bytes = record(i);
        if (_mobiRaster(bytes)) images[i] = bytes;
      }
    }
  }
  if (!images.containsKey(coverIndex)) coverIndex = null;
  final rawText = text.takeBytes();
  return MobiSource(allowKf8 ? '' : _decodeMobi(rawText, encoding), title, author, language, images,
      publisher: publisher, description: description, identifier: identifier, identifiers: identifiers, subjects: subjects, date: date, coverIndex: coverIndex, rawText: allowKf8 ? rawText : null, coverOffset: coverOffset,
      imageStart: allowKf8 || header.length < 0x70 || _u32(header, 0x50) == 0 ? null : _u32(header, 0x6c));
}


int _kfVar(Uint8List bytes, int pos, int end) {
  var value = 0;
  for (var i = 0; i < 4 && pos + i < end; i++) {
    final byte = bytes[pos + i];
    value = (value << 7) | (byte & 127);
    if ((byte & 128) != 0) return value;
  }
  throw const FormatException('Invalid KF8 variable-length integer.');
}

int _kfVarSize(Uint8List bytes, int pos, int end) {
  for (var i = 0; i < 4 && pos + i < end; i++) {
    if ((bytes[pos + i] & 128) != 0) return i + 1;
  }
  throw const FormatException('Invalid KF8 variable-length integer.');
}

class _KfEntry {
  const _KfEntry(this.name, this.tags);
  final String name;
  final Map<int, List<int>> tags;
}

List<_KfEntry> _kfIndex(List<Uint8List> records, int index) {
  if (index >= records.length) throw const FormatException('KF8 index is out of range.');
  final first = records[index];
  if (first.length < 56 || latin1.decode(first.sublist(0, 4)) != 'INDX') {
    throw const FormatException('Invalid KF8 index header.');
  }
  final tagOffset = _u32(first, 4), count = _u32(first, 24), cncx = _u32(first, 52);
  if (count > 100000 || cncx > 100000 || index + 1 + count + cncx > records.length ||
      tagOffset + 12 > first.length || latin1.decode(first.sublist(tagOffset, tagOffset + 4)) != 'TAGX') {
    throw const FormatException('Invalid KF8 index range.');
  }
  final tagLength = _u32(first, tagOffset + 4), controls = _u32(first, tagOffset + 8);
  if (tagLength < 12 || tagLength > first.length - tagOffset || (tagLength - 12) % 4 != 0 || controls > 32) {
    throw const FormatException('Invalid KF8 TAGX table.');
  }
  final entries = <_KfEntry>[];
  for (var n = 0; n < count; n++) {
    final record = records[index + 1 + n];
    if (record.length < 56 || latin1.decode(record.sublist(0, 4)) != 'INDX') {
      throw const FormatException('Invalid KF8 entry record.');
    }
    final idxt = _u32(record, 20), size = _u32(record, 24);
    if (size > 100000 - entries.length || idxt + 4 + 2 * size > record.length ||
        latin1.decode(record.sublist(idxt, idxt + 4)) != 'IDXT') {
      throw const FormatException('Invalid KF8 IDXT table.');
    }
    for (var j = 0; j < size; j++) {
      final offset = _u16(record, idxt + 4 + 2 * j);
      if (offset >= record.length) throw const FormatException('Invalid KF8 entry offset.');
      final nameSize = record[offset], start = offset + 1 + nameSize;
      if (start + controls > record.length) throw const FormatException('Truncated KF8 entry.');
      final name = latin1.decode(record.sublist(offset + 1, start));
      var pos = start + controls, control = 0;
      final tags = <int, List<int>>{};
      for (var t = tagOffset + 12; t < tagOffset + tagLength; t += 4) {
        final tag = first[t], values = first[t + 1], mask = first[t + 2], endFlag = first[t + 3];
        if ((endFlag & 1) != 0) { control++; continue; }
        if (mask == 0) continue;
        if (control >= controls) throw const FormatException('Invalid KF8 control byte.');
        final value = record[start + control] & mask;
        var bits = 0, m = mask;
        while (m != 0) { bits += m & 1; m >>= 1; }
        int number;
        int? budget;
        if (value == mask && bits > 1) {
          budget = _kfVar(record, pos, record.length);
          pos += _kfVarSize(record, pos, record.length);
          number = 0;
        } else if (value == mask) {
          number = values;
        } else {
          var shift = 0;
          while (((mask >> shift) & 1) == 0) { shift++; }
          number = (value >> shift) * values;
        }
        if (number > 100000) throw const FormatException('Too many KF8 tag values.');
        final list = tags.putIfAbsent(tag, () => <int>[]);
        if (budget != null) {
          var used = 0;
          while (used < budget) {
            final width = _kfVarSize(record, pos, record.length);
            used += width;
            if (used > budget || list.length >= 100000) throw const FormatException('Invalid KF8 tag budget.');
            list.add(_kfVar(record, pos, record.length)); pos += width;
          }
        } else {
          for (var k = 0; k < number; k++) {
            final width = _kfVarSize(record, pos, record.length);
            list.add(_kfVar(record, pos, record.length)); pos += width;
          }
        }
      }
      entries.add(_KfEntry(name, tags));
    }
  }
  return entries;
}

/// Read a CNCX label referenced by an NCX entry. Offsets use 64 KiB records.
String _kfNavigationLabel(List<Uint8List> records, int index, int offset) {
  if (index >= records.length || records[index].length < 56) return '';
  final header = records[index];
  final entryCount = _u32(header, 24), labelCount = _u32(header, 52);
  final recordNumber = offset >> 16;
  if (recordNumber >= labelCount ||
      index + 1 + entryCount + recordNumber >= records.length) {
    return '';
  }
  final record = records[index + 1 + entryCount + recordNumber];
  final start = offset & 0xffff;
  if (start >= record.length) return '';
  final size = _kfVar(record, start, record.length);
  final content = start + _kfVarSize(record, start, record.length);
  if (size > 16384 || size > record.length - content) return '';
  return utf8
      .decode(record.sublist(content, content + size), allowMalformed: true)
      .trim();
}

Map<int, ({String label, int level})> _kfNavigation(
  List<Uint8List> records,
  int index,
  List<_KfEntry> fragments,
) {
  final result = <int, ({String label, int level})>{};
  if (index == 0 || index >= records.length) return result;
  final sectionByFid = <int, int>{};
  // FID is the row index in the fragment table, not its sequence-number tag.
  for (var fid = 0; fid < fragments.length; fid++) {
    final section = fragments[fid].tags[3]?.firstOrNull;
    if (section != null) sectionByFid[fid] = section;
  }
  // Navigation is optional. A damaged NCX must not prevent reading intact text.
  try {
    for (final entry in _kfIndex(records, index)) {
      final labelOffset = entry.tags[3]?.firstOrNull;
      final fid = entry.tags[6]?.firstOrNull;
      final section = sectionByFid[fid];
      if (labelOffset == null || section == null || result.containsKey(section)) {
        continue;
      }
      final label = _kfNavigationLabel(records, index, labelOffset);
      if (label.isNotEmpty) {
        result[section] = (
          label: label,
          level: ((entry.tags[4]?.firstOrNull ?? 0) + 1).clamp(1, 6).toInt(),
        );
      }
    }
  } on FormatException {
    return {};
  }
  return result;
}

/// Reconstruct unencrypted standalone or combo KF8 primary XHTML flows.
/// Resource and text sizes remain bounded by the MOBI reader's input limits.
MobiSource readKf8(Uint8List data) {
  if (data.length < 86 || data.length > 128 * 1024 * 1024) {
    throw const FormatException('Invalid KF8 input size.');
  }
  final recordStart = _kfStart(data);
  if (recordStart == null) throw const FormatException('Not a KF8 book.');
  final totalCount = _u16(data, 76), count = totalCount - recordStart, tableEnd = 78 + totalCount * 8;
  if (count < 2 || tableEnd > data.length) throw const FormatException('Invalid KF8 record table.');
  final offsets = [for (var i = 0; i < totalCount; i++) _u32(data, 78 + i * 8), data.length];
  final records = <Uint8List>[];
  for (var i = 0; i < totalCount; i++) {
    if (offsets[i] < tableEnd || offsets[i] >= offsets[i + 1] || offsets[i + 1] > data.length) {
      throw const FormatException('Invalid KF8 record offsets.');
    }
    if (i >= recordStart) records.add(Uint8List.sublistView(data, offsets[i], offsets[i + 1]));
  }
  final header = records.first;
  if (header.length < 256 || (_u32(header, 24) != 248 && _u32(header, 36) < 8)) {
    throw const FormatException('Not a standalone KF8 book.');
  }
  final source = readMobi6(data, allowKf8: true, recordStart: recordStart);
  final raw = source.rawText!, encoding = _u32(header, 28);
  final fdstIndex = _u32(header, 192), fragIndex = _u32(header, 248), skelIndex = _u32(header, 252);
  if (fdstIndex >= count || fragIndex >= count || skelIndex >= count) {
    throw const FormatException('Invalid KF8 flow indices.');
  }
  final fdst = records[fdstIndex];
  if (fdst.length < 20 || latin1.decode(fdst.sublist(0, 4)) != 'FDST') {
    throw const FormatException('Missing KF8 FDST.');
  }
  final flows = _u32(fdst, 8), flowStart = _u32(fdst, 12), flowEnd = _u32(fdst, 16);
  if (flows < 1 || flows > 1024 || 12 + flows * 8 > fdst.length ||
      flowStart > flowEnd || flowEnd > raw.length) {
    throw const FormatException('Invalid KF8 primary flow.');
  }
  final skeletons = _kfIndex(records, skelIndex), fragments = _kfIndex(records, fragIndex);
  final navigation = _kfNavigation(records, _u32(header, 244), fragments);
  var cursor = 0, work = 0, sectionIndex = 0, anchorCount = 0;
  final positionPattern = RegExp(r'^kindle:pos:fid:([0-9a-v]{1,8}):off:([0-9a-v]{1,10})$', caseSensitive: false);
  final positionPrefix = ascii.encode('kindle:pos:fid:');
  var hasLinks = false;
  for (var i = 0; i + positionPrefix.length <= raw.length; i++) {
    if ((raw[i] | 32) != positionPrefix.first) continue;
    var j = 1;
    while (j < positionPrefix.length && (raw[i + j] | 32) == positionPrefix[j]) {
      j++;
    }
    if (j == positionPrefix.length) {
      hasLinks = true;
      break;
    }
  }
  final targets = <int, ({int section, int length, List<({int start, String id})> anchors})>{};
  final bodies = <String>[];
  final bodyPattern = RegExp(r'<body\b[^>]*>([\s\S]*?)</body\s*>', caseSensitive: false);
  for (final skeleton in skeletons) {
    final nav = navigation[sectionIndex++];
    final num = skeleton.tags[1]?.firstOrNull ?? 0, pair = skeleton.tags[6] ?? const <int>[];
    if (pair.length < 2 || num > fragments.length - cursor || num > 4096) {
      throw const FormatException('Invalid KF8 skeleton.');
    }
    final offset = pair[0], length = pair[1];
    if (offset < flowStart || offset + length > flowEnd) throw const FormatException('Invalid KF8 skeleton range.');
    work += length;
    if (work > 512 * 1024 * 1024) throw const FormatException('KF8 reconstruction exceeds safety limit.');
    var section = Uint8List.fromList(Uint8List.sublistView(raw, offset, offset + length));
    for (var i = 0; i < num; i++) {
      final fid = cursor;
      final fragment = fragments[cursor++], p = fragment.tags[6] ?? const <int>[];
      if (p.length < 2) throw const FormatException('Invalid KF8 fragment.');
      final insert = (int.tryParse(fragment.name) ?? -1) - offset;
      final start = offset + length + p[0], size = p[1];
      if (insert < 0 || insert > section.length || start < flowStart || start + size > flowEnd) {
        throw const FormatException('Invalid KF8 fragment range.');
      }
      work += section.length + size;
      if (work > 512 * 1024 * 1024) throw const FormatException('KF8 reconstruction exceeds safety limit.');
      if (hasLinks) {
        final payload = Uint8List.sublistView(raw, start, start + size);
        final markup = latin1.decode(payload);
        final anchors = <({int start, String id})>[];
        for (final tag in kf8OpeningTag.allMatches(markup)) {
          final id = kf8Attribute(tag.group(0)!, 'id');
          if (id == null) continue;
          if (++anchorCount > 100000) throw const FormatException('KF8 anchor count exceeds safety limit.');
          final value = _decodeMobi(Uint8List.sublistView(payload,
              tag.start + id.start, tag.start + id.end), encoding);
          anchors.add((start: tag.start, id: kf8DecodeAttribute(value)));
        }
        targets[fid] = (section: bodies.length, length: size, anchors: anchors);
      }
      final next = Uint8List(section.length + size);
      next.setRange(0, insert, section);
      next.setRange(insert, insert + size, raw, start);
      next.setRange(insert + size, next.length, section, insert);
      section = next;
    }
    final match = bodyPattern.firstMatch(_decodeMobi(section, encoding));
    if (match == null) throw const FormatException('KF8 section has no body.');
    var content = match.group(1)!;
    if (nav != null && !RegExp(r'<h[1-6](?:\s|>)', caseSensitive: false).hasMatch(content)) {
      final label = const HtmlEscape(HtmlEscapeMode.element).convert(nav.label);
      content = '<h${nav.level}>$label</h${nav.level}>$content';
    }
    bodies.add(content);
  }
  if (bodies.isEmpty || bodies.every((body) => body.isEmpty)) {
    throw const FormatException('KF8 has no readable sections.');
  }
  if (hasLinks || bodies.length > 1) {
    // IDs are scoped to KF8 XHTML sections. Give repeated IDs distinct names
    // before flattening the spine into the mobile HTML model.
    final owners = <String, Set<int>>{};
    final ambiguous = <(int, String)>{};
    var ids = 0;
    for (var section = 0; section < bodies.length; section++) {
      for (final tag in kf8OpeningTag.allMatches(bodies[section])) {
        final id = kf8Attribute(tag.group(0)!, 'id');
        if (id == null) continue;
        if (++ids > 100000) throw const FormatException('KF8 anchor count exceeds safety limit.');
        final value = kf8DecodeAttribute(id.value);
        if (!owners.putIfAbsent(value, () => <int>{}).add(section)) {
          ambiguous.add((section, value));
        }
      }
    }
    final generated = <(int, String), String>{};
    final reserved = owners.keys.toSet();
    var serial = 0;
    for (final entry in owners.entries) {
      if (entry.value.length < 2) continue;
      for (final section in entry.value) {
        if (ambiguous.contains((section, entry.key))) continue;
        String id;
        do {
          id = 'einkxt-kf8-anchor-${++serial}';
        } while (!reserved.add(id));
        generated[(section, entry.key)] = id;
      }
    }
    String? resolvedId(int section, String id) {
      if (owners[id]?.contains(section) != true || ambiguous.contains((section, id))) return null;
      return generated[(section, id)] ?? id;
    }
    for (var section = 0; section < bodies.length; section++) {
      bodies[section] = bodies[section].replaceAllMapped(kf8OpeningTag, (match) {
        var tag = match.group(0)!;
        if (RegExp(r'^<a(?:\s|>)', caseSensitive: false).hasMatch(tag)) {
          final href = kf8Attribute(tag, 'href');
          if (href != null) {
            String? resolved;
            final position = positionPattern.firstMatch(href.value);
            if (position != null) {
              final fid = int.tryParse(position.group(1)!, radix: 32);
              final off = int.tryParse(position.group(2)!, radix: 32);
              final target = targets[fid];
              if (target != null && off != null && off > 0 && off <= target.length) {
                var lo = 0, hi = target.anchors.length;
                while (lo < hi) {
                  final mid = (lo + hi) ~/ 2;
                  if (target.anchors[mid].start <= off) {
                    lo = mid + 1;
                  } else {
                    hi = mid;
                  }
                }
                if (lo > 0) resolved = resolvedId(target.section, target.anchors[lo - 1].id);
              }
            } else if (href.value.startsWith('#')) {
              final value = kf8DecodeAttribute(href.value.substring(1));
              try {
                final id = value.contains('%') ? Uri.decodeComponent(value) : value;
                final candidates = owners[id];
                if (candidates?.contains(section) == true) {
                  resolved = resolvedId(section, id);
                } else if (candidates?.length == 1) {
                  resolved = resolvedId(candidates!.first, id);
                }
              } on ArgumentError {
                // Invalid percent escapes remain unresolved.
              } on FormatException {
                // Invalid percent escapes remain unresolved.
              }
            }
            if (resolved != null) {
              tag = tag.replaceRange(href.start, href.end, '#${Uri.encodeComponent(resolved)}');
            }
          }
        }
        final id = kf8Attribute(tag, 'id');
        final name = id == null ? null : generated[(section, kf8DecodeAttribute(id.value))];
        if (name != null) tag = tag.replaceRange(id!.start, id.end, name);
        return tag;
      });
    }
  }
  final html = '<html><body>${bodies.join()}</body></html>';
  final firstImage = _u32(header, 108);
  final images = <int, Uint8List>{};
  for (final entry in source.images.entries) { images[entry.key - firstImage + 1] = entry.value; }
  if (recordStart > 0) {
    final legacyHeader = Uint8List.sublistView(data, offsets[0], offsets[1]);
    if (legacyHeader.length >= 112) {
      final legacyStart = _u32(legacyHeader, 108);
      if (legacyStart >= 1 + _u16(legacyHeader, 8) && legacyStart < recordStart - 1) {
        for (var i = legacyStart; i < recordStart - 1; i++) {
          final relative = i - legacyStart + 1;
          if (images.containsKey(relative)) continue;
          final bytes = Uint8List.sublistView(data, offsets[i], offsets[i + 1]);
          if (_mobiRaster(bytes)) images[relative] = bytes;
        }
      }
    }
  }
  final cover = source.coverOffset == null ? null : source.coverOffset! + 1;
  return MobiSource(html, source.title, source.author, source.language, images,
      publisher: source.publisher, description: source.description, identifier: source.identifier, identifiers: source.identifiers,
      subjects: source.subjects, date: source.date, coverIndex: cover != null && images.containsKey(cover) ? cover : null);
}



int? _kfStart(Uint8List data) {
  if (data.length < 86) return null;
  final count = _u16(data, 76), tableEnd = 78 + count * 8;
  if (count < 2 || tableEnd > data.length) return null;
  bool isHeader(int offset) {
    return offset >= tableEnd && offset <= data.length - 40 &&
        latin1.decode(data.sublist(offset + 16, offset + 20)) == 'MOBI' &&
        (_u32(data, offset + 24) == 248 || _u32(data, offset + 36) >= 8);
  }
  if (isHeader(_u32(data, 78))) return 0;
  for (var i = 1; i + 1 < count; i++) {
    final offset = _u32(data, 78 + i * 8);
    if (offset >= tableEnd && offset <= data.length - 8 &&
        latin1.decode(data.sublist(offset, offset + 8)) == 'BOUNDARY' &&
        isHeader(_u32(data, 78 + (i + 1) * 8))) {
      return i + 1;
    }
  }
  return null;
}

bool isKf8(Uint8List data) => _kfStart(data) != null;
