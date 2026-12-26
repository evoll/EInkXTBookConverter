import 'dart:convert';
import 'dart:typed_data';

/// Writes an unencrypted MOBI6 Palm database with uncompressed text records.
Uint8List writeMobi6({
  required String html, required String title, required String author,
  required String language, required String publisher, required String description,
  required String identifier, List<String> identifiers = const [], required List<String> subjects, required String date,
  Uint8List? cover, String? coverMediaType,
}) {
  const maxBytes = 128 * 1024 * 1024;
  final actualTitle = title.trim().isEmpty ? 'Untitled' : title.trim();
  final titleBytes = utf8.encode(actualTitle);
  if (titleBytes.length > 65535) throw const FormatException('MOBI title is too long.');
  if (html.length > maxBytes * 2) throw const FormatException('MOBI HTML exceeds the safety limit.');
  final imageData = <String, Uint8List>{};
  var imageBytes = 0;
  final imagePattern = RegExp(r'src="(data:(image/(?:png|jpeg|gif|webp));base64,([A-Za-z0-9+/=]+))"');
  for (final match in imagePattern.allMatches(html)) {
    final key = match[1]!;
    if (!imageData.containsKey(key)) {
      final encoded = match[3]!;
      if (encoded.length > ((maxBytes - imageBytes) * 4 ~/ 3) + 4) {
        throw const FormatException('MOBI images exceed the safety limit.');
      }
      final bytes = base64.decode(encoded);
      imageBytes += bytes.length;
      if (imageBytes > maxBytes) throw const FormatException('MOBI images exceed the safety limit.');
      imageData[key] = bytes;
    }
  }
  String? coverKey;
  if (cover != null && const {'image/png', 'image/jpeg', 'image/gif', 'image/webp'}.contains(coverMediaType)) {
    coverKey = 'data:${coverMediaType!};base64,${base64.encode(cover)}';
    imageData.putIfAbsent(coverKey, () => cover);
  }
  final imageKeys = imageData.keys.toList(growable: false);
  final imageIndexes = <String, int>{for (var i = 0; i < imageKeys.length; i++) imageKeys[i]: i};
  Uint8List textBytes = Uint8List(0);
  var textCount = 1;
  for (var attempt = 0; attempt < 8; attempt++) {
    final rendered = html.replaceAllMapped(imagePattern, (match) {
      final index = imageIndexes[match[1]]!;
      return 'recindex="${1 + index}"';
    });
    textBytes = Uint8List.fromList(utf8.encode(rendered));
    if (textBytes.length > maxBytes) throw const FormatException('MOBI text exceeds the 128 MiB limit.');
    final next = textBytes.isEmpty ? 1 : (textBytes.length + 4095) ~/ 4096;
    if (next == textCount) break;
    textCount = next;
    if (attempt == 7) throw const FormatException('MOBI record layout did not converge.');
  }
  final exthParts = BytesBuilder(copy: false);
  var exthCount = 0;
  void addMetadata(int type, List<int> value) {
    if (value.isEmpty) return;
    if (value.length > 1024 * 1024 || exthCount >= 4096) {
      throw const FormatException('MOBI metadata exceeds the safety limit.');
    }
    final record = Uint8List(8 + value.length);
    final data = ByteData.sublistView(record);
    data.setUint32(0, type);
    data.setUint32(4, record.length);
    record.setRange(8, record.length, value);
    exthParts.add(record);
    exthCount++;
  }
  for (final name in author.split(';').map((s) => s.trim()).where((s) => s.isNotEmpty)) {
    addMetadata(100, utf8.encode(name));
  }
  for (final field in <int, String>{101: publisher, 103: description,
    106: date, 503: actualTitle, 524: language}.entries) {
    addMetadata(field.key, utf8.encode(field.value));
  }
  for (final id in identifiers.isEmpty ? [identifier] : identifiers) { addMetadata(104, utf8.encode(id)); }
  for (final subject in subjects) { addMetadata(105, utf8.encode(subject)); }
  if (coverKey != null) {
    final bytes = Uint8List(4);
    ByteData.sublistView(bytes).setUint32(0, imageIndexes[coverKey]!);
    addMetadata(201, bytes);
  }
  final exthBody = exthParts.takeBytes();
  final exth = Uint8List(12 + exthBody.length);
  exth.setRange(0, 4, ascii.encode('EXTH'));
  final exthData = ByteData.sublistView(exth);
  exthData.setUint32(4, exth.length);
  exthData.setUint32(8, exthCount);
  exth.setRange(12, exth.length, exthBody);
  final header = Uint8List(248 + exth.length + titleBytes.length);
  final h = ByteData.sublistView(header);
  h.setUint16(0, 1);
  h.setUint32(4, textBytes.length);
  h.setUint16(8, textCount);
  h.setUint16(10, 4096);
  header.setRange(16, 20, ascii.encode('MOBI'));
  h.setUint32(20, 232);
  h.setUint32(24, 2);
  h.setUint32(28, 65001);
  h.setUint32(32, 1);
  h.setUint32(36, 6);
  h.setUint32(0x28, 0xffffffff);
  h.setUint32(0x2c, 0xffffffff);
  h.setUint32(0x54, 248 + exth.length);
  h.setUint32(0x58, titleBytes.length);
  h.setUint32(0x50, 1 + textCount);
  h.setUint32(0x6c, imageKeys.isEmpty ? 0xffffffff : 1 + textCount);
  h.setUint32(0x80, 0x40);
  h.setUint32(0xf4, 0xffffffff); // No NCX index is written.
  header.setRange(248, 248 + exth.length, exth);
  header.setRange(248 + exth.length, header.length, titleBytes);
  final records = <Uint8List>[header];
  for (var offset = 0; offset < textBytes.length; offset += 4096) {
    final end = offset + 4096 < textBytes.length ? offset + 4096 : textBytes.length;
    records.add(Uint8List.sublistView(textBytes, offset, end));
  }
  if (records.length == 1) records.add(Uint8List(0));
  for (final key in imageKeys) { records.add(imageData[key]!); }
  if (records.length > 65535) throw const FormatException('Too many MOBI records.');
  final pdb = Uint8List(78 + records.length * 8);
  pdb.setRange(0, titleBytes.length < 31 ? titleBytes.length : 31, titleBytes);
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
    if (offset > maxBytes) throw const FormatException('MOBI output exceeds the 128 MiB limit.');
  }
  final output = BytesBuilder(copy: false)..add(pdb);
  for (final record in records) { output.add(record); }
  return output.takeBytes();
}
