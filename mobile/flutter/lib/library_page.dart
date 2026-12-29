import 'dart:io';

// ignore: deprecated_member_use
import 'package:flutter/material.dart';

import 'book_library.dart';

class LibraryPage extends StatefulWidget {
  const LibraryPage({
    super.key,
    required this.books,
    required this.english,
    required this.busy,
    required this.onImport,
    required this.onAddQueue,
    required this.onRead,
    required this.onQueue,
    required this.onRemove,
    required this.onRefresh,
    this.error,
  });
  final List<LibraryBook> books;
  final bool english, busy;
  final String? error;
  final VoidCallback onImport, onAddQueue, onRefresh;
  final ValueChanged<LibraryBook> onRead, onQueue, onRemove;
  @override
  State<LibraryPage> createState() => _LibraryPageState();
}

class _LibraryPageState extends State<LibraryPage> {
  String _query = '';
  String _sort = 'recent';
  bool _grid = true;
  String t(String ru, String en) => widget.english ? en : ru;
  @override
  Widget build(BuildContext context) {
    final query = _query.trim().toLowerCase();
    final books = widget.books
        .where(
          (b) =>
              '${b.title} ${b.author} ${b.name}'.toLowerCase().contains(query),
        )
        .toList();
    if (_sort == 'title') {
      books.sort(
        (a, b) => a.title.toLowerCase().compareTo(b.title.toLowerCase()),
      );
    }
    if (_sort == 'author') {
      books.sort(
        (a, b) => a.author.toLowerCase().compareTo(b.author.toLowerCase()),
      );
    }
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      t('Библиотека', 'Library'),
                      style: Theme.of(context).textTheme.headlineSmall,
                    ),
                  ),
                  IconButton(
                    tooltip: _grid
                        ? t('Показать списком', 'Show list')
                        : t('Показать сеткой', 'Show grid'),
                    onPressed: () => setState(() => _grid = !_grid),
                    icon: Icon(
                      _grid
                          ? Icons.view_list_outlined
                          : Icons.grid_view_outlined,
                    ),
                  ),
                  IconButton(
                    onPressed: widget.busy ? null : widget.onRefresh,
                    tooltip: t('Обновить', 'Refresh'),
                    icon: const Icon(Icons.refresh),
                  ),
                  IconButton(
                    onPressed: widget.busy ? null : widget.onImport,
                    tooltip: t(
                      'Добавить книги в библиотеку',
                      'Import books to library',
                    ),
                    icon: const Icon(Icons.add),
                  ),
                ],
              ),
              TextField(
                onChanged: (v) => setState(() => _query = v),
                decoration: InputDecoration(
                  prefixIcon: const Icon(Icons.search),
                  hintText: t('Название или автор', 'Title or author'),
                  border: const OutlineInputBorder(),
                ),
              ),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      t(
                        'Книг: ${widget.books.length}',
                        'Books: ${widget.books.length}',
                      ),
                    ),
                  ),
                  DropdownButton<String>(
                    value: _sort,
                    onChanged: (v) {
                      if (v != null) setState(() => _sort = v);
                    },
                    items: [
                      DropdownMenuItem(
                        value: 'recent',
                        child: Text(t('Недавние', 'Recent')),
                      ),
                      DropdownMenuItem(
                        value: 'title',
                        child: Text(t('По названию', 'By title')),
                      ),
                      DropdownMenuItem(
                        value: 'author',
                        child: Text(t('По автору', 'By author')),
                      ),
                    ],
                  ),
                ],
              ),
              OutlinedButton.icon(
                onPressed: widget.busy ? null : widget.onAddQueue,
                icon: const Icon(Icons.playlist_add),
                label: Text(
                  t('Добавить книги из очереди', 'Add books from queue'),
                ),
              ),
              if (widget.busy) const LinearProgressIndicator(),
              if (widget.error != null)
                Text(
                  widget.error!,
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
            ],
          ),
        ),
        Expanded(
          child: books.isEmpty
              ? Center(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Text(
                      query.isEmpty
                          ? t(
                              'Добавьте книги, чтобы читать их без интернета.',
                              'Import books to read offline.',
                            )
                          : t('Ничего не найдено', 'No matching books'),
                      textAlign: TextAlign.center,
                    ),
                  ),
                )
              : _grid
              ? GridView.builder(
                  padding: const EdgeInsets.symmetric(horizontal: 12),
                  gridDelegate: SliverGridDelegateWithMaxCrossAxisExtent(
                    maxCrossAxisExtent: 195,
                    mainAxisExtent:
                        260 *
                        MediaQuery.textScalerOf(context)
                            .scale(14)
                            .clamp(14, 22) /
                        14,
                    crossAxisSpacing: 8,
                    mainAxisSpacing: 8,
                  ),
                  itemCount: books.length,
                  itemBuilder: (context, index) {
                    final book = books[index];
                    return Card(
                      clipBehavior: Clip.antiAlias,
                      child: InkWell(
                        onTap: widget.busy ? null : () => widget.onRead(book),
                        child: Padding(
                          padding: const EdgeInsets.all(8),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              Expanded(child: _cover(book)),
                              const SizedBox(height: 4),
                              Text(
                                book.title,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                                style: Theme.of(context).textTheme.titleSmall,
                              ),
                              Text(
                                book.author,
                                maxLines: 1,
                                overflow: TextOverflow.ellipsis,
                              ),
                              Row(
                                children: [
                                  Expanded(
                                    child: Text(
                                      book.position > 0
                                          ? t('Читаю', 'Reading')
                                          : book.name
                                                .split('.')
                                                .last
                                                .toUpperCase(),
                                      maxLines: 1,
                                      overflow: TextOverflow.ellipsis,
                                    ),
                                  ),
                                  _menu(book),
                                ],
                              ),
                            ],
                          ),
                        ),
                      ),
                    );
                  },
                )
              : ListView.builder(
                  itemCount: books.length,
                  itemBuilder: (context, index) {
                    final book = books[index];
                    return ListTile(
                      leading: SizedBox(
                        width: 40,
                        height: 56,
                        child: _cover(book),
                      ),
                      title: Text(
                        book.title,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                      subtitle: Text(
                        [
                          if (book.author.isNotEmpty) book.author,
                          book.name,
                          if (book.position > 0)
                            t('Продолжить чтение', 'Continue reading'),
                        ].join(' · '),
                      ),
                      onTap: widget.busy ? null : () => widget.onRead(book),
                      trailing: _menu(book),
                    );
                  },
                ),
        ),
      ],
    );
  }

  Widget _cover(LibraryBook book) {
    final fallback = DecoratedBox(
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.secondaryContainer,
        borderRadius: BorderRadius.circular(6),
      ),
      child: const Center(child: Icon(Icons.menu_book_outlined, size: 32)),
    );
    final path = book.coverPath;
    return path == null
        ? fallback
        : Image.file(
            File(path),
            fit: BoxFit.contain,
            errorBuilder: (_, _, _) => fallback,
          );
  }

  Widget _menu(LibraryBook book) => PopupMenuButton<String>(
    enabled: !widget.busy,
    onSelected: (action) {
      if (action == 'queue') widget.onQueue(book);
      if (action == 'remove') widget.onRemove(book);
    },
    itemBuilder: (_) => [
      PopupMenuItem(
        value: 'queue',
        child: Text(t('В очередь конвертации', 'Add to conversion queue')),
      ),
      PopupMenuItem(
        value: 'remove',
        child: Text(t('Удалить копию из библиотеки', 'Remove library copy')),
      ),
    ],
  );
}

/// A first reader mode uses scrollable text sections, with stable offsets into
/// the extracted text. Images and rich layout will get dedicated renderers.
class LibraryReader extends StatefulWidget {
  const LibraryReader({
    super.key,
    required this.book,
    required this.text,
    required this.english,
    required this.onPosition,
  });
  final LibraryBook book;
  final String text;
  final bool english;
  final Future<void> Function(int) onPosition;
  @override
  State<LibraryReader> createState() => _LibraryReaderState();
}

class _LibraryReaderState extends State<LibraryReader> {
  late final List<String> _sections;
  late int _part;
  double _fontSize = 19;
  bool _saving = false;
  String? _error;
  final _scroll = ScrollController();
  String t(String ru, String en) => widget.english ? en : ru;
  @override
  void initState() {
    super.initState();
    _sections = splitReaderText(widget.text);
    _part = widget.book.position.clamp(0, _sections.length - 1).toInt();
  }

  @override
  void dispose() {
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _go(int index) async {
    if (_saving || index == _part || index < 0 || index >= _sections.length) {
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await widget.onPosition(index);
      if (mounted) {
        setState(() => _part = index);
        if (_scroll.hasClients) _scroll.jumpTo(0);
      }
    } catch (_) {
      if (mounted) {
        setState(
          () => _error = t(
            'Не удалось сохранить позицию.',
            'Could not save reading position.',
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _jump() async {
    var selected = _part;
    final index = await showDialog<int>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, update) => AlertDialog(
          title: Text(t('Перейти к разделу', 'Go to section')),
          content: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text('${selected + 1} / ${_sections.length}'),
              Slider(
                value: selected.toDouble(),
                max: (_sections.length - 1).toDouble(),
                onChanged: (value) => update(() => selected = value.round()),
              ),
            ],
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context),
              child: Text(t('Отмена', 'Cancel')),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(context, selected),
              child: Text(t('Перейти', 'Go')),
            ),
          ],
        ),
      ),
    );
    if (mounted && index != null) await _go(index);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: Text(widget.book.title, overflow: TextOverflow.ellipsis),
      actions: [
        IconButton(
          tooltip: t('Уменьшить шрифт', 'Smaller text'),
          onPressed: _fontSize <= 14 ? null : () => setState(() => _fontSize--),
          icon: const Icon(Icons.text_decrease),
        ),
        IconButton(
          tooltip: t('Увеличить шрифт', 'Larger text'),
          onPressed: _fontSize >= 32 ? null : () => setState(() => _fontSize++),
          icon: const Icon(Icons.text_increase),
        ),
      ],
    ),
    body: SafeArea(
      child: Column(
        children: [
          Expanded(
            child: SingleChildScrollView(
              controller: _scroll,
              padding: const EdgeInsets.all(24),
              child: Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 740),
                  child: SelectableText(
                    _sections[_part],
                    style: TextStyle(
                      fontSize: _fontSize,
                      height: 1.65,
                      fontFamily: 'serif',
                    ),
                  ),
                ),
              ),
            ),
          ),
          if (_error != null) Text(_error!),
          LinearProgressIndicator(value: (_part + 1) / _sections.length),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              IconButton(
                tooltip: t('Назад', 'Previous'),
                onPressed: _saving || _part == 0 ? null : () => _go(_part - 1),
                icon: const Icon(Icons.chevron_left),
              ),
              TextButton(
                onPressed: _saving || _sections.length <= 1 ? null : _jump,
                child: Text('${_part + 1} / ${_sections.length}'),
              ),
              IconButton(
                tooltip: t('Далее', 'Next'),
                onPressed: _saving || _part + 1 == _sections.length
                    ? null
                    : () => _go(_part + 1),
                icon: const Icon(Icons.chevron_right),
              ),
            ],
          ),
        ],
      ),
    ),
  );
}

/// Split at Unicode scalar boundaries; prefer a nearby newline where possible.
List<String> splitReaderText(String text) {
  final result = <String>[];
  var part = StringBuffer();
  var length = 0;
  for (final rune in text.runes) {
    part.writeCharCode(rune);
    length++;
    if (length >= 4000 || (length >= 1800 && rune == 10)) {
      result.add(part.toString());
      part = StringBuffer();
      length = 0;
    }
  }
  if (length > 0 || result.isEmpty) result.add(part.toString());
  return result;
}
