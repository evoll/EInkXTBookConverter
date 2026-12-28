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
  String withoutComment(String raw) {
    String? quote;
    for (var i = 0; i < raw.length; i++) {
      final c = raw[i];
      if (quote != null) {
        if (quote == '"' && c == r'\') { i++; continue; }
        if (c == quote) {
          if (quote == "'" && i + 1 < raw.length && raw[i + 1] == "'") { i++; continue; }
          quote = null;
        }
      } else if (c == '"' || c == "'") {
        quote = c;
      } else if (c == '#' && (i == 0 || RegExp(r'\s').hasMatch(raw[i - 1]))) {
        return raw.substring(0, i).trim();
      }
    }
    return raw.trim();
  }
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
  List<String> flowList(String raw) {
    if (!raw.endsWith(']')) throw const FormatException();
    final inner = raw.substring(1, raw.length - 1).trim();
    if (inner.isEmpty) return <String>[];
    final items = <String>[];
    var start = 0;
    String? quote;
    for (var i = 0; i < inner.length; i++) {
      final c = inner[i];
      if (quote != null) {
        if (quote == '"' && c == r'\') { i++; continue; }
        if (c == quote) {
          if (quote == "'" && i + 1 < inner.length && inner[i + 1] == "'") { i++; continue; }
          quote = null;
        }
      } else if (c == '"' || c == "'") {
        quote = c;
      } else if (c == ',') {
        items.add(scalar(inner.substring(start, i)));
        start = i + 1;
      }
    }
    if (quote != null) throw const FormatException();
    items.add(scalar(inner.substring(start)));
    return items;
  }
  try {
    for (var index = 0; index < lines.length; index++) {
      final line = lines[index];
      if (line.trim().isEmpty || RegExp(r'^\s*#').hasMatch(line)) continue;
      final item = RegExp(r'^\s*-\s+(.+)$').firstMatch(line);
      if (item != null && list != null) {
        list.add(scalar(withoutComment(item[1]!)));
        continue;
      }
      final pair = RegExp(r'^([A-Za-z_][A-Za-z_0-9]*):(?:\s+(.*)|\s*)$').firstMatch(line);
      if (pair == null || values.containsKey(pair[1])) return null;
      final raw = withoutComment(pair[2] ?? '');
      list = null;
      if (raw == '|' || raw == '|-' || raw == '>' || raw == '>-') {
        final block = <String>[];
        int? indent;
        while (index + 1 < lines.length) {
          final next = lines[index + 1];
          final spaces = RegExp(r'^ *').firstMatch(next)!.end;
          if (next.trim().isNotEmpty && spaces == 0) break;
          if (next.trim().isNotEmpty) indent ??= spaces;
          if (next.trim().isNotEmpty && spaces < indent!) return null;
          block.add(next.trim().isEmpty ? '' : next.substring(indent!));
          index++;
        }
        if (indent == null) return null;
        if (raw.startsWith('>')) {
          if (block.any((line) => line.isNotEmpty && RegExp(r'^\s').hasMatch(line))) return null;
          var value = '';
          var breaks = 0;
          for (final line in block) {
            if (line.isEmpty) { breaks++; continue; }
            if (value.isNotEmpty) value += breaks > 0 ? List.filled(breaks, '\n').join() : ' ';
            value += line;
            breaks = 0;
          }
          values[pair[1]!] = value;
        } else {
          values[pair[1]!] = block.join('\n');
        }
      } else if (raw.isEmpty) {
        list = <String>[];
        values[pair[1]!] = list;
      } else if (raw.startsWith('[')) {
        values[pair[1]!] = flowList(raw);
      } else {
        values[pair[1]!] = scalar(raw);
      }
    }
  } on FormatException {
    return null;
  }
  final result = <String, dynamic>{};
  for (final key in ['title', 'language', 'description', 'publisher', 'date', 'series', 'series_index', 'rights']) {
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
