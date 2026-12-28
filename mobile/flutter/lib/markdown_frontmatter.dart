import 'dart:convert';

/// Reads the simple YAML subset supported by the browser. Unsupported headers
/// remain part of the Markdown body.
({Map<String, dynamic> metadata, String body})? readMarkdownFrontmatter(String source) {
  final normalized = source.replaceAll('\r\n', '\n').replaceAll('\r', '\n');
  if (!normalized.startsWith('---\n')) return null;
  final end = normalized.indexOf('\n---', 4);
  if (end < 0 || end > 65540) return null;
  final lineEnd = normalized.indexOf('\n', end + 1);
  final stop = lineEnd < 0 ? normalized.length : lineEnd;
  if (normalized.substring(end + 1, stop).trim() != '---') return null;
  final lines = normalized.substring(4, end).split('\n');
  if (lines.length > 2048) return null;
  final values = <String, dynamic>{};
  List<String>? list;
  String scalar(String raw) {
    final s = raw.trim();
    if (s.isEmpty || RegExp(r'^[!&*|>\[\]{}%@`]').hasMatch(s)) throw const FormatException();
    if (s.startsWith('"')) {
      final value = jsonDecode(s);
      if (value is! String) throw const FormatException();
      return value;
    }
    if (s.startsWith("'")) {
      if (!RegExp(r"^'(?:[^']|'')*'$").hasMatch(s)) throw const FormatException();
      return s.substring(1, s.length - 1).replaceAll("''", "'");
    }
    if (RegExp(r':\s|\s#|[\[\]{}]').hasMatch(s)) throw const FormatException();
    return s;
  }
  try {
    for (final line in lines) {
      if (line.trim().isEmpty || RegExp(r'^\s*#').hasMatch(line)) continue;
      final item = RegExp(r'^\s*-\s+(.+)$').firstMatch(line);
      if (item != null && list != null) {
        list.add(scalar(item[1]!));
        continue;
      }
      final pair = RegExp(r'^([A-Za-z_][A-Za-z_0-9]*):(?:\s+(.*)|\s*)$').firstMatch(line);
      if (pair == null || values.containsKey(pair[1])) return null;
      final raw = (pair[2] ?? '').trim();
      list = null;
      if (raw.isEmpty) {
        list = <String>[];
        values[pair[1]!] = list;
      } else if (raw.startsWith('[')) {
        final array = jsonDecode(raw);
        if (array is! List || array.any((item) => item is! String)) return null;
        values[pair[1]!] = array;
      } else {
        values[pair[1]!] = scalar(raw);
      }
    }
  } on FormatException {
    return null;
  }
  final result = <String, dynamic>{};
  for (final key in ['title', 'language', 'description', 'publisher', 'date', 'series', 'series_index']) {
    final value = values[key];
    if (value is String && value.trim().isNotEmpty) result[key] = value.trim();
  }
  if (!result.containsKey('language') && values['lang'] is String) {
    result['language'] = values['lang'];
  }
  for (final entry in {
    'authors': ['authors', 'author'],
    'subjects': ['subjects', 'subject', 'tags'],
    'identifiers': ['identifiers', 'identifier'],
  }.entries) {
    final items = <String>[];
    for (final alias in entry.value) {
      final value = values[alias];
      for (final item in value is List ? value : [value]) {
        if (item is String && item.trim().isNotEmpty && !items.contains(item.trim())) items.add(item.trim());
      }
    }
    if (items.isNotEmpty) result[entry.key] = items;
  }
  if (result.isEmpty) return null;
  return (metadata: result, body: lineEnd < 0 ? '' : normalized.substring(lineEnd + 1));
}
