// ignore: deprecated_member_use
import 'package:flutter/material.dart';

import 'epub_metadata.dart';

class MetadataEditor extends StatefulWidget {
  const MetadataEditor({
    super.key,
    required this.source,
    required this.edits,
    required this.english,
  });

  final Map<String, Object> source;
  final Map<String, Object> edits;
  final bool english;

  @override
  State<MetadataEditor> createState() => _MetadataEditorState();
}

class _MetadataEditorState extends State<MetadataEditor> {
  static const labels = {
    'title': ('Название', 'Title'),
    'authors': ('Авторы', 'Authors'),
    'language': ('Язык', 'Language'),
    'series': ('Серия', 'Series'),
    'series_index': ('Номер в серии', 'Series index'),
    'subjects': ('Темы', 'Subjects'),
    'description': ('Описание', 'Description'),
    'publisher': ('Издатель', 'Publisher'),
    'date': ('Дата', 'Date'),
    'rights': ('Авторские права', 'Rights'),
    'identifiers': ('Идентификаторы', 'Identifiers'),
  };
  late final _enabled = widget.edits.keys.toSet();
  late final _controllers = {
    for (final field in labels.keys)
      field: TextEditingController(
        text: switch (widget.edits[field] ?? widget.source[field]) {
          final List<String> values => values.join('\n'),
          final String value => value,
          _ => '',
        },
      ),
  };
  String? _error;

  String _t(String ru, String en) => widget.english ? en : ru;

  @override
  void dispose() {
    for (final controller in _controllers.values) {
      controller.dispose();
    }
    super.dispose();
  }

  void _save() {
    try {
      final edits = validateMetadataEdits({
        for (final field in _enabled)
          field: metadataLists.contains(field)
              ? _controllers[field]!.text.split(RegExp(r'\r?\n'))
              : _controllers[field]!.text,
      });
      if ((edits['series_index'] as String? ?? '').isNotEmpty &&
          ((edits['series'] ?? widget.source['series']) as String? ?? '')
              .isEmpty) {
        throw FormatException(
          _t('Укажите название серии.', 'Enter a series name.'),
        );
      }
      Navigator.pop(context, edits);
    } on FormatException catch (error) {
      setState(() => _error = error.message);
    }
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    scrollable: true,
    title: Text(_t('Метаданные книги', 'Book metadata')),
    content: Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          _t(
            'Отметьте поля для изменения при экспорте в EPUB, FB2, FB3, MOBI, AZW3 или AZW8. Серия не поддерживается FB3, MOBI, AZW3 и AZW8.',
            'Select the fields to change for EPUB, FB2, FB3, MOBI, AZW3 or AZW8 export. FB3, MOBI, AZW3 and AZW8 do not support series fields.',
          ),
        ),
        for (final entry in labels.entries) ...[
          CheckboxListTile(
            title: Text(_t(entry.value.$1, entry.value.$2)),
            value: _enabled.contains(entry.key),
            contentPadding: EdgeInsets.zero,
            onChanged: (enabled) => setState(() {
              if (enabled == true) {
                _enabled.add(entry.key);
              } else {
                _enabled.remove(entry.key);
              }
            }),
          ),
          TextField(
            controller: _controllers[entry.key],
            enabled: _enabled.contains(entry.key),
            minLines: 1,
            maxLines:
                metadataLists.contains(entry.key) || entry.key == 'description'
                ? 3
                : 1,
            decoration: InputDecoration(
              labelText: _t(entry.value.$1, entry.value.$2),
              hintText: metadataLists.contains(entry.key)
                  ? _t('По одному значению на строку', 'One value per line')
                  : null,
            ),
          ),
        ],
        if (_error case final error?) Text(error),
      ],
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: Text(_t('Отмена', 'Cancel')),
      ),
      FilledButton(onPressed: _save, child: Text(_t('Применить', 'Apply'))),
    ],
  );
}
