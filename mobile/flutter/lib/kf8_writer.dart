import 'dart:convert';
import 'dart:typed_data';

Uint8List _be32(int value) {
  final bytes = Uint8List(4);
  ByteData.sublistView(bytes).setUint32(0, value);
  return bytes;
}

List<int> _varint(int value) {
  if (value < 0 || value >= 1 << 28) throw const FormatException('KF8 index value is out of range.');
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

(List<int>, List<int>) _index(List<List<int>> rows, Map<int, List<int>> values, String name) {
  final tagx = BytesBuilder(copy: false)
    ..add(ascii.encode('TAGX'))
    ..add(_be32(12 + 4 * rows.length))
    ..add(_be32(1));
  for (final row in rows) {
    tagx.add(row);
  }
  final first = Uint8List(56);
  first.setRange(0, 4, ascii.encode('INDX'));
  final header = ByteData.sublistView(first);
  header.setUint32(4, 56);
  header.setUint32(24, 1);
  final nameBytes = ascii.encode(name);
  if (nameBytes.length > 255) throw const FormatException('KF8 index name is too long.');
  var control = 0;
  final payload = BytesBuilder(copy: false);
  for (final row in rows) {
    if ((row[3] & 1) != 0 || row[2] == 0) continue;
    final items = values[row[0]];
    if (items == null || items.isEmpty) continue;
    control |= row[2];
    for (final value in items) {
      payload.add(_varint(value));
    }
  }
  final entry = BytesBuilder(copy: false)
    ..add([nameBytes.length])
    ..add(nameBytes)
    ..add([control])
    ..add(payload.takeBytes());
  final entryBytes = entry.takeBytes();
  final idxt = 56 + entryBytes.length;
  final record = Uint8List(idxt + 6);
  record.setRange(0, 4, ascii.encode('INDX'));
  final fields = ByteData.sublistView(record);
  fields.setUint32(20, idxt);
  fields.setUint32(24, 1);
  record.setRange(56, idxt, entryBytes);
  record.setRange(idxt, idxt + 4, ascii.encode('IDXT'));
  fields.setUint16(idxt + 4, 56);
  return ([...first, ...tagx.takeBytes()], record);
}

/// Write a basic standalone, unencrypted KF8 book with one XHTML section.
Uint8List writeKf8({
  required String html, required String title, required String author,
  required String language, required String publisher, required String description,
  required String identifier, required List<String> subjects, required String date,
  Uint8List? cover, String? coverMediaType,
}) {
  const maxBytes = 128 * 1024 * 1024;
  if (html.length > 2 * maxBytes) throw const FormatException('KF8 HTML exceeds the safety limit.');
  final body = RegExp(r'<body\b[^>]*>([\s\S]*?)</body\s*>', caseSensitive: false).firstMatch(html);
  if (body == null) throw const FormatException('KF8 output requires an HTML body.');
  var fragment = body.group(1)!;
  final imagePattern = RegExp(r'src="(data:(image/(?:png|jpeg|gif|webp));base64,([A-Za-z0-9+/=]+))"');
  final images = <String, Uint8List>{};
  var imageBytes = 0;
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
  String? coverKey;
  if (cover != null && const {'image/png', 'image/jpeg', 'image/gif', 'image/webp'}.contains(coverMediaType)) {
    if (cover.length > maxBytes - imageBytes) throw const FormatException('KF8 cover exceeds the safety limit.');
    coverKey = 'data:' + coverMediaType! + ';base64,' + base64.encode(cover);
    if (!images.containsKey(coverKey)) imageBytes += cover.length;
    images.putIfAbsent(coverKey, () => cover);
  }
  final keys = images.keys.toList(growable: false);
  final indexes = <String, int>{for (var i = 0; i < keys.length; i++) keys[i]: i + 1};
  const alphabet = '0123456789ABCDEFGHIJKLMNOPQRSTUV';
  String base32(int value) {
    var result = '';
    while (value > 0) {
      result = alphabet[value & 31] + result;
      value >>= 5;
    }
    return result.padLeft(4, '0');
  }
  fragment = fragment.replaceAllMapped(imagePattern, (match) {
    return 'src="kindle:embed:' + base32(indexes[match[1]]!) + '?mime=' + match[2]! + '"';
  });
  const skeleton = '<html><head></head><body></body></html>';
  final skel = ascii.encode(skeleton), frag = utf8.encode(fragment.isEmpty ? '<p></p>' : fragment);
  if (skel.length + frag.length > maxBytes) throw const FormatException('KF8 text exceeds the safety limit.');
  final insert = skeleton.indexOf('</body>');
  final flow = BytesBuilder(copy: false)..add(skel)..add(frag);
  final raw = flow.takeBytes();
  final fdst = Uint8List(20);
  fdst.setRange(0, 4, ascii.encode('FDST'));
  final fd = ByteData.sublistView(fdst);
  fd.setUint32(4, 20);
  fd.setUint32(8, 1);
  fd.setUint32(16, raw.length);
  final skelIndex = _index([[1, 1, 1, 0], [6, 2, 2, 0], [0, 0, 0, 1]],
      {1: [1], 6: [0, skel.length]}, '0');
  final fragIndex = _index([[2, 1, 1, 0], [3, 1, 2, 0], [4, 1, 4, 0], [6, 2, 8, 0], [0, 0, 0, 1]],
      {2: [0], 3: [0], 4: [0], 6: [0, frag.length]}, insert.toString());
  final textCount = (raw.length + 4095) ~/ 4096;
  final fdstIndex = 1 + textCount, resourceStart = fdstIndex + 5;
  final actualTitle = title.trim().isEmpty ? 'Untitled' : title.trim();
  final titleBytes = utf8.encode(actualTitle);
  if (titleBytes.length > 65535) throw const FormatException('KF8 title is too long.');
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
  for (final field in <int, String>{100: author, 101: publisher, 103: description,
    104: identifier, 106: date, 503: actualTitle, 524: language}.entries) {
    addExth(field.key, utf8.encode(field.value));
  }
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
  h.setUint32(244, 0xffffffff);
  h.setUint32(248, fdstIndex + 3);
  h.setUint32(252, fdstIndex + 1);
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
  records.addAll([fdst, skelIndex.$1, skelIndex.$2, fragIndex.$1, fragIndex.$2, ...images.values]);
  if (records.length > 65535) throw const FormatException('Too many KF8 records.');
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
    if (offset > maxBytes) throw const FormatException('KF8 output exceeds the safety limit.');
  }
  final output = BytesBuilder(copy: false)..add(pdb);
  for (final record in records) {
    output.add(record);
  }
  return output.takeBytes();
}
