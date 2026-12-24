import 'dart:convert';

import 'package:xml/xml.dart';

const _prefix = '\uE000EINKXT_TABLE:';
const _suffix = '\uE001';

bool isOfficeTable(String value) => value.startsWith(_prefix) && value.endsWith(_suffix);

String _encodeTable(Map<String, Object> table) =>
    '$_prefix${base64.encode(utf8.encode(jsonEncode(table)))}$_suffix';

/// Read FictionBook's HTML-like table cells into the same representation as
/// Office tables. FictionBook cells contain inline content rather than blocks.
String encodeFb2Table(XmlElement table, String Function(XmlNode) inline) {
  int span(XmlElement cell, String name) {
    final value = _attribute(cell, name);
    final parsed = value.isEmpty ? 1 : int.tryParse(value);
    if (parsed == null || parsed < 1 || parsed > 4096) {
      throw const FormatException('Invalid FictionBook table span.');
    }
    return parsed;
  }
  final rows = <List<Map<String, Object>>>[];
  final occupied = <int, int>{};
  for (final row in table.childElements.where((e) => e.name.local == 'tr')) {
    final cells = <Map<String, Object>>[];
    var column = 0;
    for (final cell in row.childElements.where((e) => e.name.local == 'td' || e.name.local == 'th')) {
      while ((occupied[column] ?? 0) > 0) { column++; }
      final width = span(cell, 'colspan'), height = span(cell, 'rowspan');
      if (column + width > 4096 ||
          List.generate(width, (i) => occupied[column + i] ?? 0).any((n) => n > 0)) {
        throw const FormatException('Invalid FictionBook table grid.');
      }
      final value = inline(cell).trim();
      cells.add(<String, Object>{
        'width': width, 'height': height, 'header': cell.name.local == 'th',
        'blocks': <Object>[if (value.isNotEmpty) value],
      });
      if (height > 1) {
        for (var i = 0; i < width; i++) { occupied[column + i] = height; }
      }
      column += width;
    }
    rows.add(cells);
    occupied.updateAll((_, remaining) => remaining - 1);
    occupied.removeWhere((_, remaining) => remaining <= 0);
  }
  return _encodeTable(<String, Object>{'rows': rows});
}

String _attribute(XmlElement element, String name) {
  for (final attribute in element.attributes) {
    if (attribute.name.local == name) return attribute.value;
  }
  return '';
}

XmlElement? _child(XmlElement element, String name) =>
    element.childElements.where((child) => child.name.local == name).firstOrNull;

/// Store only semantic table blocks in the paragraph stream. The payload is
/// generated from XML nodes, never emitted as raw markup.
String encodeOfficeTable(XmlElement table, String Function(XmlElement) paragraph, [int depth = 0]) {
  if (depth > 64) throw const FormatException('DOCX table nesting exceeds 64 levels.');
  Map<String, Object> parseTable(XmlElement source, int level) {
    if (level > 64) throw const FormatException('DOCX table nesting exceeds 64 levels.');
    final rows = <List<Map<String, Object>>>[];
    var active = <int, Map<String, Object>>{};
    for (final row in source.childElements.where((e) => e.name.local == 'tr')) {
      final cells = <Map<String, Object>>[];
      final next = <int, Map<String, Object>>{};
      final before = _child(row, 'trPr');
      final headerNode = before == null ? null : _child(before, 'tblHeader');
      final header = headerNode != null && !const {'0', 'false', 'off'}.contains(_attribute(headerNode, 'val'));
      var column = int.tryParse(before == null ? '' : _attribute(_child(before, 'gridBefore') ?? before, 'val')) ?? 0;
      if (column < 0 || column > 4096) throw const FormatException('Invalid DOCX table grid.');
      final extended = <Map<String, Object>>{};
      for (final cell in row.childElements.where((e) => e.name.local == 'tc')) {
        final props = _child(cell, 'tcPr');
        final spanNode = props == null ? null : _child(props, 'gridSpan');
        final merge = props == null ? null : _child(props, 'vMerge');
        final span = (spanNode == null ? 1 : int.tryParse(_attribute(spanNode, 'val')) ?? 1).clamp(1, 4096).toInt();
        if (column + span > 4096) throw const FormatException('DOCX table exceeds 4096 columns.');
        final blocks = <Object>[];
        for (final block in cell.childElements) {
          if (block.name.local == 'p') {
            final text = paragraph(block).trim();
            if (text.isNotEmpty) blocks.add(text);
          } else if (block.name.local == 'tbl') {
            blocks.add(parseTable(block, level + 1));
          }
        }
        final origin = merge != null && _attribute(merge, 'val') != 'restart' ? active[column] : null;
        final continuation = origin != null &&
            List.generate(span, (i) => active[column + i]).every((item) => identical(item, origin));
        if (origin != null && continuation) {
          if (extended.add(origin)) origin['height'] = (origin['height'] as int) + 1;
          (origin['blocks'] as List<Object>).addAll(blocks);
          for (var i = 0; i < span; i++) { next[column + i] = origin; }
        } else {
          final item = <String, Object>{'width': span, 'height': 1, 'header': header, 'blocks': blocks};
          cells.add(item);
          if (merge != null && _attribute(merge, 'val') == 'restart') {
            for (var i = 0; i < span; i++) { next[column + i] = item; }
          }
        }
        column += span;
      }
      rows.add(cells);
      active = next;
    }
    return <String, Object>{'rows': rows};
  }
  return _encodeTable(parseTable(table, depth));
}

Map<String, dynamic> _decode(String marker) =>
    jsonDecode(utf8.decode(base64.decode(marker.substring(_prefix.length, marker.length - _suffix.length)))) as Map<String, dynamic>;

String officeTableText(String marker) {
  if (!isOfficeTable(marker)) return marker;
  String flatten(Map<String, dynamic> table) => (table['rows'] as List).map((row) =>
    (row as List).map((cell) => (cell['blocks'] as List).map((block) =>
      block is String ? block : flatten(block as Map<String, dynamic>)).join('\n')).join('\t')).join('\n');
  return flatten(_decode(marker));
}

/// Apply text-only transformations to cells without altering their geometry.
String mapOfficeTableText(String marker, String Function(String) transform) {
  if (!isOfficeTable(marker)) return transform(marker);
  Map<String, Object> mapTable(Map<String, dynamic> table) => <String, Object>{
    'rows': (table['rows'] as List).map((row) => (row as List).map((cell) => <String, Object>{
      'width': cell['width'] as int,
      'height': cell['height'] as int,
      'header': cell['header'] == true,
      'blocks': (cell['blocks'] as List).map((block) =>
          block is String ? transform(block) : mapTable(block as Map<String, dynamic>)).toList(),
    }).toList()).toList(),
  };
  return _encodeTable(mapTable(_decode(marker)));
}

/// Render paragraphs through the caller's existing image/link/note renderer.
String officeTableHtml(String marker, String Function(String) inline) {
  String render(Map<String, dynamic> table) {
    final rows = (table['rows'] as List).map((row) {
      final cells = (row as List).map((cell) {
        final width = cell['width'] as int, height = cell['height'] as int;
        final tag = cell['header'] == true ? 'th' : 'td';
        final spans = (width > 1 ? ' colspan="$width"' : '') + (height > 1 ? ' rowspan="$height"' : '');
        final blocks = (cell['blocks'] as List).map((block) => block is String
            ? '<p>${inline(block)}</p>' : render(block as Map<String, dynamic>)).join();
        return '<$tag$spans>$blocks</$tag>';
      }).join();
      return '<tr>$cells</tr>';
    }).join();
    return '<table>$rows</table>';
  }
  return render(_decode(marker));
}

/// FB2 cells accept inline elements only. Separate multiple paragraphs and
/// nested tables with spaces so that their text remains readable and valid.
String officeTableFb2(String marker, String Function(String) inline) {
  String cellText(Map<String, dynamic> table) => (table['rows'] as List).map((row) =>
      (row as List).map((cell) => (cell['blocks'] as List).map((block) =>
          block is String ? inline(block) : cellText(block as Map<String, dynamic>)).join(' ')).join(' ')).join(' ');
  final rows = (_decode(marker)['rows'] as List).map((row) {
    final cells = (row as List).map((cell) {
      final width = cell['width'] as int, height = cell['height'] as int;
      final tag = cell['header'] == true ? 'th' : 'td';
      final spans = (width > 1 ? ' colspan="$width"' : '') + (height > 1 ? ' rowspan="$height"' : '');
      final content = (cell['blocks'] as List).map((block) =>
          block is String ? inline(block) : cellText(block as Map<String, dynamic>)).join(' ');
      return '<$tag$spans>$content</$tag>';
    }).join();
    return '<tr>${cells.isEmpty ? '<td/>' : cells}</tr>';
  }).join();
  return '<table>$rows</table>';
}

String officeTableDocx(String marker, String Function(String) paragraph) {
  String render(Map<String, dynamic> table) {
    final active = <int, ({int width, int remaining})>{};
    final rows = StringBuffer();
    var columns = 0;
    for (final row in table['rows'] as List) {
      final rowCells = row as List;
      final next = <int, ({int width, int remaining})>{};
      final cells = StringBuffer();
      var column = 0;
      void continuations() {
        while (active.containsKey(column)) {
          final item = active[column]!;
          cells.write('<w:tc><w:tcPr>${item.width > 1 ? '<w:gridSpan w:val="${item.width}"/>' : ''}'
              '<w:vMerge/></w:tcPr><w:p/></w:tc>');
          if (item.remaining > 1) next[column] = (width: item.width, remaining: item.remaining - 1);
          column += item.width;
        }
      }
      for (final cell in rowCells) {
        continuations();
        final width = cell['width'] as int, height = cell['height'] as int;
        final props = (width > 1 ? '<w:gridSpan w:val="$width"/>' : '') +
            (height > 1 ? '<w:vMerge w:val="restart"/>' : '');
        final blocks = (cell['blocks'] as List).map((block) => block is String
            ? paragraph(block) : render(block as Map<String, dynamic>)).join();
        cells.write('<w:tc>${props.isEmpty ? '' : '<w:tcPr>$props</w:tcPr>'}'
            '$blocks${blocks.isEmpty || blocks.endsWith('</w:tbl>') ? '<w:p/>' : ''}</w:tc>');
        if (height > 1) next[column] = (width: width, remaining: height - 1);
        column += width;
      }
      continuations();
      if (column > columns) columns = column;
      active..clear()..addAll(next);
      final header = rowCells.isNotEmpty && rowCells.every((cell) => cell['header'] == true);
      rows.write('<w:tr>${header ? '<w:trPr><w:tblHeader/></w:trPr>' : ''}$cells</w:tr>');
    }
    final grid = List<String>.filled(columns, '<w:gridCol w:w="2400"/>').join();
    return '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr><w:tblGrid>$grid</w:tblGrid>$rows</w:tbl>';
  }
  return render(_decode(marker));
}
