import 'package:xml/xml.dart';

const editableMetadata = {
  'title': 'title',
  'authors': 'creator',
  'language': 'language',
  'identifiers': 'identifier',
  'subjects': 'subject',
  'description': 'description',
  'publisher': 'publisher',
  'date': 'date',
  'rights': 'rights',
  'series': '',
  'series_index': '',
};
const metadataLists = {'authors', 'identifiers', 'subjects'};
const _dc = 'http://purl.org/dc/elements/1.1/';
const _opf = 'http://www.idpf.org/2007/opf';

Map<String, Object> validateMetadataEdits(Map<String, Object> values) {
  final invalid = RegExp(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]');
  String text(Object? value, int limit) {
    if (value is! String || value.length > limit || invalid.hasMatch(value)) {
      throw FormatException(
        'Metadata text must contain at most $limit characters and valid XML content.',
      );
    }
    return value.trim();
  }

  final edits = <String, Object>{};
  for (final entry in values.entries) {
    final name = entry.key;
    final value = entry.value;
    if (!editableMetadata.containsKey(name)) {
      throw const FormatException('Unsupported metadata field.');
    }
    if (metadataLists.contains(name)) {
      if (value is! List || value.length > 100) {
        throw const FormatException(
          'Metadata lists may contain at most 100 entries.',
        );
      }
      edits[name] = value
          .map((item) => text(item, 2048))
          .where((item) => item.isNotEmpty)
          .toList();
    } else {
      edits[name] = text(value, name == 'description' ? 20000 : 2048);
    }
  }
  final seriesIndex = edits['series_index'] as String?;
  if (seriesIndex != null &&
      seriesIndex.isNotEmpty &&
      !RegExp(r'^[+-]?[0-9]+(?:\.[0-9]+)?$').hasMatch(seriesIndex)) {
    throw const FormatException('The series index must be a number.');
  }
  return edits;
}

bool _property(XmlElement node, String name) =>
    node.name.local == 'meta' && node.getAttribute('property') == name;
bool _legacy(XmlElement node, String name) =>
    node.name.local == 'meta' && node.getAttribute('name') == name;
String? _id(XmlElement node) => node.getAttribute('id');

Set<String> _seriesIds(Iterable<XmlElement> nodes) => nodes
    .where(
      (node) =>
          _property(node, 'collection-type') &&
          node.innerText.trim() == 'series',
    )
    .map((node) => node.getAttribute('refines') ?? '')
    .where((value) => value.startsWith('#'))
    .map((value) => value.substring(1))
    .toSet();

List<XmlElement> _dcNodes(Iterable<XmlElement> nodes, String name) => nodes
    .where(
      (node) =>
          node.name.namespaceUri == _dc &&
          node.name.local == name &&
          node.innerText.trim().isNotEmpty,
    )
    .toList();

class EpubSourceMetadata {
  EpubSourceMetadata(XmlElement metadata, {required this.uidId, this.prefix})
    : nodes = metadata.childElements.toList(),
      namespaces = {
        for (final node in [metadata.parentElement, metadata].nonNulls)
          for (final attribute in node.attributes)
            if (attribute.name.qualified.startsWith('xmlns:') &&
                !const {
                  'xmlns:dc',
                  'xmlns:dcterms',
                }.contains(attribute.name.qualified))
              attribute.name.qualified: attribute.value,
      };

  final String uidId;
  final String? prefix;
  final List<XmlElement> nodes;
  final Map<String, String> namespaces;

  Map<String, Object> inspect() {
    final values = <String, Object>{};
    for (final entry in editableMetadata.entries.where(
      (entry) => entry.value.isNotEmpty,
    )) {
      final elements = _dcNodes(nodes, entry.value);
      if (entry.key == 'identifiers') {
        final primary = elements.indexWhere((node) => _id(node) == uidId);
        if (primary > 0) elements.insert(0, elements.removeAt(primary));
      }
      if (elements.isNotEmpty) {
        values[entry.key] = metadataLists.contains(entry.key)
            ? elements.map((node) => node.innerText.trim()).toList()
            : elements.first.innerText.trim();
      }
    }
    final collectionIds = _seriesIds(nodes);
    final series = nodes
        .where(
          (node) =>
              _property(node, 'belongs-to-collection') &&
              collectionIds.contains(_id(node)),
        )
        .firstOrNull;
    final position = series == null
        ? null
        : nodes
              .where(
                (node) =>
                    _property(node, 'group-position') &&
                    node.getAttribute('refines') == '#${_id(series)}',
              )
              .firstOrNull;
    String legacy(String name) =>
        nodes
            .where((node) => _legacy(node, name))
            .firstOrNull
            ?.getAttribute('content')
            ?.trim() ??
        '';
    values['series'] = series?.innerText.trim() ?? legacy('calibre:series');
    values['series_index'] = series == null
        ? legacy('calibre:series_index')
        : position?.innerText.trim() ?? '';
    return values;
  }
}

typedef EpubMetadataOutput = ({
  String elements,
  String title,
  String language,
  String uid,
  String uidId,
  String declarations,
});

EpubMetadataOutput buildEpubMetadata({
  required Map<String, Object> source,
  required Map<String, Object> edits,
  required EpubSourceMetadata? epub,
  required bool epub2,
  required String? coverId,
  required String Function(String) escape,
}) {
  final values = {...source, ...edits};
  String value(String key) => (values[key] as String?) ?? '';
  final series = value('series');
  if (series.isEmpty && (edits['series_index'] as String? ?? '').isNotEmpty) {
    throw const FormatException('A series index requires a series name.');
  }
  final nodes = epub?.nodes ?? const <XmlElement>[];
  final seriesIds = _seriesIds(nodes);
  final editedTerms = edits.keys
      .map((field) => editableMetadata[field])
      .whereType<String>()
      .toSet();
  final editSeries =
      edits.containsKey('series') || edits.containsKey('series_index');
  final removed = nodes
      .where(
        (node) =>
            node.name.namespaceUri == _dc &&
                editedTerms.contains(node.name.local) ||
            _legacy(node, 'cover') ||
            _property(node, 'dcterms:modified') ||
            epub2 &&
                (node.getAttribute('property') != null ||
                    node.getAttribute('refines') != null) ||
            editSeries &&
                (_legacy(node, 'calibre:series') ||
                    _legacy(node, 'calibre:series_index') ||
                    _property(node, 'belongs-to-collection') &&
                        seriesIds.contains(_id(node))),
      )
      .toSet();
  final refinements = <String, List<XmlElement>>{};
  for (final node in nodes) {
    if (node.getAttribute('refines') case final refines?) {
      refinements.putIfAbsent(refines, () => []).add(node);
    }
  }
  final pending = removed.toList();
  while (pending.isNotEmpty) {
    final id = _id(pending.removeLast());
    if (id == null) continue;
    for (final node in refinements['#$id'] ?? const <XmlElement>[]) {
      if (removed.add(node)) pending.add(node);
    }
  }
  final kept = nodes
      .where(
        (node) =>
            !removed.contains(node) &&
            (node.name.namespaceUri == _dc ||
                node.name.namespaceUri == _opf &&
                    const {'meta', 'link'}.contains(node.name.local)),
      )
      .toList();
  final ids = kept.map(_id).nonNulls.toSet();
  String freshId(String base) {
    var id = base;
    for (var index = 2; !ids.add(id); index++) {
      id = '$base-$index';
    }
    return id;
  }

  final identifiers =
      (values['identifiers'] as List<String>?) ?? const <String>[];
  final dcIds = _dcNodes(kept, 'identifier');
  final previous =
      dcIds.where((node) => _id(node) == epub?.uidId).firstOrNull ??
      dcIds.firstOrNull;
  final uidId = (previous == null ? null : _id(previous)) ?? freshId('pub-id');
  final uid =
      previous?.innerText.trim() ??
      identifiers.firstOrNull ??
      'urn:einkxt:${DateTime.now().toUtc().microsecondsSinceEpoch}';
  final title = value('title').isEmpty ? 'Untitled' : value('title');
  final language = value('language').isEmpty ? 'und' : value('language');
  final xml = StringBuffer();
  for (final node in kept) {
    if (identical(node, previous) && _id(node) == null) {
      final copy = node.copy()..setAttribute('id', uidId);
      xml.write(copy.toXmlString());
    } else {
      xml.write(node.toXmlString());
    }
  }
  void addDc(String term, String value) =>
      xml.write('<dc:$term>${escape(value)}</dc:$term>');
  if (previous == null) {
    xml.write(
      '<dc:identifier id="${escape(uidId)}">${escape(uid)}</dc:identifier>',
    );
    for (final identifier in identifiers.skip(1)) {
      addDc('identifier', identifier);
    }
  }
  if (_dcNodes(kept, 'title').isEmpty) addDc('title', title);
  if (_dcNodes(kept, 'language').isEmpty) addDc('language', language);
  for (final field in [
    'authors',
    'description',
    'publisher',
    'subjects',
    'date',
  ]) {
    final term = editableMetadata[field]!;
    if (_dcNodes(kept, term).isNotEmpty) continue;
    if (values[field] case final List<String> items) {
      for (final item in items) {
        addDc(term, item);
      }
    } else if (value(field).isNotEmpty) {
      addDc(term, value(field));
    }
  }
  if (_dcNodes(kept, 'rights').isEmpty && value('rights').isNotEmpty) {
    addDc('rights', value('rights'));
  }
  if (series.isNotEmpty &&
      !kept.any((node) => _legacy(node, 'calibre:series')) &&
      _seriesIds(kept).isEmpty) {
    final index = value('series_index');
    if (epub2) {
      xml.write('<meta name="calibre:series" content="${escape(series)}"/>');
      if (index.isNotEmpty) {
        xml.write(
          '<meta name="calibre:series_index" content="${escape(index)}"/>',
        );
      }
    } else {
      final id = freshId('einkxt-series');
      xml.write(
        '<meta id="$id" property="belongs-to-collection">${escape(series)}</meta>'
        '<meta refines="#$id" property="collection-type">series</meta>',
      );
      if (index.isNotEmpty) {
        xml.write(
          '<meta refines="#$id" property="group-position">${escape(index)}</meta>',
        );
      }
    }
  }
  if (epub2 && coverId != null) {
    xml.write('<meta name="cover" content="$coverId"/>');
  }
  if (!epub2) {
    final modified = DateTime.now().toUtc().toIso8601String().replaceFirst(
      RegExp(r'\.\d+Z$'),
      'Z',
    );
    xml.write('<meta property="dcterms:modified">$modified</meta>');
  }
  final declarations = StringBuffer();
  epub?.namespaces.forEach(
    (name, value) => declarations.write(' $name="${escape(value)}"'),
  );
  if (!epub2 && (epub?.prefix?.isNotEmpty ?? false)) {
    declarations.write(' prefix="${escape(epub!.prefix!)}"');
  }
  return (
    elements: xml.toString(),
    title: title,
    language: language,
    uid: uid,
    uidId: uidId,
    declarations: declarations.toString(),
  );
}
