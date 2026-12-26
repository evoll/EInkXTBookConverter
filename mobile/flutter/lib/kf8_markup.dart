import 'package:html/parser.dart' as html_parser;

/// Opening-tag and attribute scanners used for KF8 UTF-8 byte positioning.
/// Quoted values can contain '>' without ending the tag.
final kf8OpeningTag = RegExp(
  r"""<[a-z](?:[^<>"']|"[^"]*"|'[^']*')*>""",
  caseSensitive: false,
);
final _tagName = RegExp(r'^<[a-z][^\s/>]*', caseSensitive: false);
final _attribute = RegExp(
  r"""\s+([^\s=/>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?""",
);

({String value, int start, int end})? kf8Attribute(String tag, String name) {
  final opening = _tagName.firstMatch(tag);
  if (opening == null) return null;
  for (final match in _attribute.allMatches(tag, opening.end)) {
    if (match.group(1)!.toLowerCase() != name) continue;
    final value = match.group(2) ?? match.group(3) ?? match.group(4);
    if (value == null || value.isEmpty) return null;
    final start = match.start + match.group(0)!.lastIndexOf(value);
    return (value: value, start: start, end: start + value.length);
  }
  return null;
}

String kf8DecodeAttribute(String value) {
  if (!value.contains('&')) return value;
  final escaped = value.replaceAll('"', '&quot;');
  return html_parser.parseFragment('<span data-v="$escaped"></span>')
      .querySelector('span')?.attributes['data-v'] ?? value;
}

String kf8Base32(int value, [int width = 4]) {
  const alphabet = '0123456789ABCDEFGHIJKLMNOPQRSTUV';
  var result = '';
  while (value > 0) {
    result = alphabet[value & 31] + result;
    value >>= 5;
  }
  return result.padLeft(width, '0');
}

String kf8PositionUri(int fid, int offset) =>
    'kindle:pos:fid:${kf8Base32(fid)}:off:${kf8Base32(offset, 10)}';
