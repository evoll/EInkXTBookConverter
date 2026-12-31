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
    required this.onFavorite,
    this.error,
  });
  final List<LibraryBook> books;
  final bool english, busy;
  final String? error;
  final VoidCallback onImport, onAddQueue, onRefresh;
  final ValueChanged<LibraryBook> onRead, onQueue, onRemove, onFavorite;
  @override
  State<LibraryPage> createState() => _LibraryPageState();
}

class _LibraryPageState extends State<LibraryPage> {
  String _query = '';
  String _sort = 'recent';
  bool _grid = true;
  bool _favoritesOnly = false;
  String t(String ru, String en) => widget.english ? en : ru;
  @override
  Widget build(BuildContext context) {
    final query = _query.trim().toLowerCase();
    final books = widget.books
        .where(
          (b) =>
              (!_favoritesOnly || b.favorite) &&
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
                    tooltip: _favoritesOnly
                        ? t('Все книги', 'Show all books')
                        : t('Только избранное', 'Show favorites only'),
                    onPressed: () =>
                        setState(() => _favoritesOnly = !_favoritesOnly),
                    icon: Icon(_favoritesOnly ? Icons.star : Icons.star_border),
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
                      t('Книг: ${books.length}', 'Books: ${books.length}'),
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
                      _favoritesOnly && query.isEmpty
                          ? t('Нет избранных книг', 'No favorite books')
                          : query.isEmpty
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
                                _title(book),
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
                                      book.readingPosition > 0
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
                        _title(book),
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                      subtitle: Text(
                        [
                          if (book.author.isNotEmpty) book.author,
                          book.name,
                          if (book.readingPosition > 0)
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

  String _title(LibraryBook book) =>
      book.favorite ? '★ ${book.title}' : book.title;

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
      if (action == 'favorite') widget.onFavorite(book);
    },
    itemBuilder: (_) => [
      PopupMenuItem(
        value: 'favorite',
        child: Text(
          book.favorite
              ? t('Убрать из избранного', 'Remove from favorites')
              : t('В избранное', 'Add to favorites'),
        ),
      ),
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
    this.bookmarks = const [],
    this.onBookmarks,
  });
  final LibraryBook book;
  final String text;
  final bool english;
  final Future<void> Function(int) onPosition;
  final List<int> bookmarks;
  final Future<void> Function(List<int>)? onBookmarks;
  @override
  State<LibraryReader> createState() => _LibraryReaderState();
}

class _LibraryReaderState extends State<LibraryReader> {
  late final List<String> _sections;
  late int _part;
  late Set<int> _bookmarks;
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
    _bookmarks = widget.bookmarks
        .where((i) => i >= 0 && i < _sections.length)
        .toSet();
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

  Future<void> _showBookmarks() async {
    final callback = widget.onBookmarks;
    if (callback == null) return;
    final ordered = _bookmarks.toList()..sort();
    final action = await showDialog<({String kind, int section})>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(t('Закладки', 'Bookmarks')),
        content: SizedBox(
          width: 460,
          height: 320,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              OutlinedButton.icon(
                onPressed: () =>
                    Navigator.pop(context, (kind: 'toggle', section: _part)),
                icon: Icon(
                  _bookmarks.contains(_part)
                      ? Icons.bookmark_remove
                      : Icons.bookmark_add_outlined,
                ),
                label: Text(
                  _bookmarks.contains(_part)
                      ? t('Убрать текущую закладку', 'Remove current bookmark')
                      : t(
                          'Добавить текущий раздел',
                          'Bookmark current section',
                        ),
                ),
              ),
              if (ordered.isEmpty)
                Expanded(
                  child: Center(child: Text(t('Нет закладок', 'No bookmarks'))),
                )
              else
                Expanded(
                  child: ListView.builder(
                    itemCount: ordered.length,
                    itemBuilder: (context, index) {
                      final section = ordered[index];
                      return ListTile(
                        title: Text(
                          t('Раздел ${section + 1}', 'Section ${section + 1}'),
                        ),
                        subtitle: Text(
                          String.fromCharCodes(
                            _sections[section].trim().runes.take(90),
                          ),
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                        onTap: () => Navigator.pop(context, (
                          kind: 'go',
                          section: section,
                        )),
                        trailing: IconButton(
                          tooltip: t('Удалить закладку', 'Remove bookmark'),
                          icon: const Icon(Icons.delete_outline),
                          onPressed: () => Navigator.pop(context, (
                            kind: 'remove',
                            section: section,
                          )),
                        ),
                      );
                    },
                  ),
                ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: Text(t('Закрыть', 'Close')),
          ),
        ],
      ),
    );
    if (!mounted || action == null) return;
    if (action.kind == 'go') {
      await _go(action.section);
      return;
    }
    final updated = {..._bookmarks};
    if (action.kind == 'remove' || updated.contains(action.section)) {
      updated.remove(action.section);
    } else {
      updated.add(action.section);
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await callback(updated.toList()..sort());
      if (mounted) setState(() => _bookmarks = updated);
    } catch (_) {
      if (mounted) {
        setState(
          () => _error = t(
            'Не удалось сохранить закладки.',
            'Could not save bookmarks.',
          ),
        );
      }
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  Future<void> _search() async {
    final index = await showDialog<int>(
      context: context,
      builder: (context) =>
          _ReaderSearchDialog(sections: _sections, english: widget.english),
    );
    if (mounted && index != null) await _go(index);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: Text(widget.book.title, overflow: TextOverflow.ellipsis),
      actions: [
        if (widget.onBookmarks != null)
          IconButton(
            tooltip: t('Закладки', 'Bookmarks'),
            onPressed: _saving ? null : _showBookmarks,
            icon: Icon(
              _bookmarks.contains(_part)
                  ? Icons.bookmark
                  : Icons.bookmark_border,
            ),
          ),
        IconButton(
          tooltip: t('Поиск по книге', 'Search book'),
          onPressed: _saving ? null : _search,
          icon: const Icon(Icons.search),
        ),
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

/// One result per matching text section, with a short excerpt around the match.
/// A literal Unicode case-insensitive search: user input is never a regex.
List<({int section, String excerpt})> searchReaderSections(
  List<String> sections,
  String query,
) {
  final needle = query.trim();
  if (needle.isEmpty) return [];
  final pattern = RegExp(
    RegExp.escape(needle),
    caseSensitive: false,
    unicode: true,
  );
  final hits = <({int section, String excerpt})>[];
  for (var i = 0; i < sections.length; i++) {
    final text = sections[i];
    final match = pattern.firstMatch(text);
    if (match == null) continue;
    final before = text.substring(0, match.start).runes.toList();
    final selected = text.substring(match.start, match.end).runes.toList();
    final after = text.substring(match.end).runes;
    final excerpt = [
      if (before.length > 40) '…',
      String.fromCharCodes(
        before.skip(before.length > 40 ? before.length - 40 : 0),
      ),
      String.fromCharCodes(selected.take(80)),
      if (selected.length > 80) '…',
      String.fromCharCodes(after.take(70)),
      if (after.length > 70) '…',
    ].join().replaceAll(RegExp(r'\s+'), ' ');
    hits.add((section: i, excerpt: excerpt));
  }
  return hits;
}

class _ReaderSearchDialog extends StatefulWidget {
  const _ReaderSearchDialog({required this.sections, required this.english});
  final List<String> sections;
  final bool english;

  @override
  State<_ReaderSearchDialog> createState() => _ReaderSearchDialogState();
}

class _ReaderSearchDialogState extends State<_ReaderSearchDialog> {
  final _query = TextEditingController();
  List<({int section, String excerpt})> _hits = [];
  bool _searched = false;
  String t(String ru, String en) => widget.english ? en : ru;

  void _run() {
    setState(() {
      _hits = searchReaderSections(widget.sections, _query.text);
      _searched = _query.text.trim().isNotEmpty;
    });
  }

  @override
  void dispose() {
    _query.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: Text(t('Поиск по книге', 'Search book')),
    content: SizedBox(
      width: 460,
      height: 360,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextField(
            controller: _query,
            textInputAction: TextInputAction.search,
            onSubmitted: (_) => _run(),
            decoration: InputDecoration(
              labelText: t('Слово или фраза', 'Word or phrase'),
              suffixIcon: IconButton(
                tooltip: t('Найти', 'Find'),
                icon: const Icon(Icons.search),
                onPressed: _run,
              ),
            ),
          ),
          const SizedBox(height: 8),
          if (_searched)
            Text(t('Разделов: ${_hits.length}', 'Sections: ${_hits.length}')),
          Expanded(
            child: ListView.builder(
              itemCount: _hits.length,
              itemBuilder: (context, index) {
                final hit = _hits[index];
                return ListTile(
                  title: Text(
                    t(
                      'Раздел ${hit.section + 1}',
                      'Section ${hit.section + 1}',
                    ),
                  ),
                  subtitle: Text(hit.excerpt),
                  onTap: () => Navigator.pop(context, hit.section),
                );
              },
            ),
          ),
        ],
      ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: Text(t('Закрыть', 'Close')),
      ),
    ],
  );
}
