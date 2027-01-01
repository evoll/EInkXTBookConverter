import 'dart:io';

// ignore: deprecated_member_use
import 'package:flutter/material.dart';

import 'book_library.dart';
import 'reader_page_gestures.dart';
import 'reader_pagination.dart';
import 'reader_document.dart';
import 'reader_hardware_keys.dart';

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
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(
                            fontFamily: 'serif',
                            fontWeight: FontWeight.w700,
                          ),
                    ),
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
                  filled: true,
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(16),
                    borderSide: BorderSide.none,
                  ),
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
              Row(
                children: [
                  Expanded(
                    child: Text(
                      t('Вид', 'View'),
                      style: Theme.of(context).textTheme.labelLarge,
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
    this.onReadingPosition,
    this.chapters = const [],
    this.notes = const [],
    this.illustrations = const [],
    this.appearance = const ReaderAppearance(),
    this.onAppearance,
    this.bookmarks = const [],
    this.onBookmarks,
  });
  final LibraryBook book;
  final String text;
  final bool english;
  final Future<void> Function(int) onPosition;
  final Future<void> Function(int, int)? onReadingPosition;
  final List<ReaderChapter> chapters;
  final List<ReaderNote> notes;
  final List<ReaderIllustration> illustrations;
  final ReaderAppearance appearance;
  final Future<void> Function(ReaderAppearance)? onAppearance;
  final List<int> bookmarks;
  final Future<void> Function(List<int>)? onBookmarks;
  @override
  State<LibraryReader> createState() => _LibraryReaderState();
}

class _LibraryReaderState extends State<LibraryReader> {
  late final List<String> _sections;
  final _sectionOffsets = <int>[];
  late int _part;
  late Set<int> _bookmarks;
  double _fontSize = 19;
  double _lineHeight = 1.55, _margin = 22;
  String _paper = "system", _font = "serif";
  bool _justify = false, _volumeKeys = true;
  ReaderHardwareKeys? _hardwareKeys;
  bool _chrome = true;
  late int _offset;
  List<int> _starts = [0];
  int _screen = 0;
  Object? _paginationKey;
  bool _saving = false;
  String? _error;
  final _scroll = ScrollController();
  String t(String ru, String en) => widget.english ? en : ru;
  @override
  void initState() {
    super.initState();
    _sections = splitReaderText(widget.text);
    var base = 0;
    for (final section in _sections) {
      _sectionOffsets.add(base);
      base += section.length;
    }
    _fontSize = widget.appearance.fontSize;
    _lineHeight = widget.appearance.lineHeight;
    _margin = widget.appearance.margin;
    _paper = widget.appearance.paper;
    _font = widget.appearance.font;
    _justify = widget.appearance.justify;
    _volumeKeys = widget.appearance.volumeKeys;
    _hardwareKeys = ReaderHardwareKeys((forward) {
      if (mounted && ModalRoute.of(context)?.isCurrent == true) _turn(forward);
    });
    _hardwareKeys!.enable(_volumeKeys);

    _part = widget.book.position.clamp(0, _sections.length - 1).toInt();
    _offset = widget.book.textOffset.clamp(0, _sections[_part].length).toInt();
    _bookmarks = widget.bookmarks
        .where((i) => i >= 0 && i < _sections.length)
        .toSet();
  }

  @override
  void dispose() {
    _hardwareKeys?.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _go(int index, {int offset = 0}) async {
    if (_saving ||
        (index == _part && offset == _offset) ||
        index < 0 ||
        index >= _sections.length) {
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      final save = widget.onReadingPosition;
      if (save != null) {
        await save(index, offset);
      } else if (index != _part) {
        await widget.onPosition(index);
      }
      if (mounted) {
        setState(() {
          _part = index;
          _offset = offset;
        });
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

  void _turn(bool forward) {
    if (_saving) return;
    if (forward) {
      if (_screen + 1 < _starts.length) {
        _go(_part, offset: _starts[_screen + 1]);
      } else if (_part + 1 < _sections.length) {
        _go(_part + 1);
      }
    } else if (_screen > 0) {
      _go(_part, offset: _starts[_screen - 1]);
    } else if (_part > 0) {
      _go(_part - 1, offset: _sections[_part - 1].length);
    }
  }

  Future<void> _contents() async {
    final chapter = await showModalBottomSheet<ReaderChapter>(
      context: context,
      showDragHandle: true,
      builder: (context) => SafeArea(
        child: DefaultTabController(
          length:
              1 +
              (widget.notes.isEmpty ? 0 : 1) +
              (widget.illustrations.isEmpty ? 0 : 1),
          child: Column(
            children: [
              TabBar(
                tabs: [
                  Tab(text: t('Главы', 'Chapters')),
                  if (widget.notes.isNotEmpty) Tab(text: t('Сноски', 'Notes')),
                  if (widget.illustrations.isNotEmpty)
                    Tab(
                      icon: Icon(
                        Icons.photo_library_outlined,
                        semanticLabel: t('Иллюстрации', 'Illustrations'),
                      ),
                    ),
                ],
              ),
              Expanded(
                child: TabBarView(
                  children: [
                    if (widget.chapters.isEmpty)
                      Center(
                        child: Text(
                          t('В книге нет глав', 'No chapters in this book'),
                        ),
                      )
                    else
                      ListView.builder(
                        itemCount: widget.chapters.length,
                        itemBuilder: (context, index) {
                          final item = widget.chapters[index];
                          return ListTile(
                            contentPadding: EdgeInsets.only(
                              left: 16.0 + 12 * (item.level - 1).clamp(0, 5),
                              right: 16,
                            ),
                            title: Text(item.title),
                            onTap: () => Navigator.pop(context, item),
                          );
                        },
                      ),
                    if (widget.notes.isNotEmpty)
                      ListView.builder(
                        itemCount: widget.notes.length,
                        itemBuilder: (context, index) {
                          final note = widget.notes[index];
                          return ListTile(
                            leading: Text(note.label),
                            title: SelectableText(note.body),
                          );
                        },
                      ),
                    if (widget.illustrations.isNotEmpty)
                      ListView.builder(
                        itemCount: widget.illustrations.length,
                        itemBuilder: (context, index) {
                          final image = widget.illustrations[index];
                          return Padding(
                            padding: const EdgeInsets.all(12),
                            child: Column(
                              children: [
                                InteractiveViewer(
                                  child: Image.memory(
                                    image.bytes,
                                    cacheWidth: 1200,
                                    fit: BoxFit.contain,
                                    errorBuilder: (_, _, _) => Text(
                                      t(
                                        'Не удалось открыть изображение',
                                        'Cannot display image',
                                      ),
                                    ),
                                  ),
                                ),
                                if (image.caption.isNotEmpty)
                                  Text(image.caption),
                              ],
                            ),
                          );
                        },
                      ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
    if (!mounted || chapter == null) return;
    var offset = chapter.offset;
    for (var index = 0; index < _sections.length; index++) {
      if (offset < _sections[index].length || index == _sections.length - 1) {
        await _go(
          index,
          offset: offset.clamp(0, _sections[index].length).toInt(),
        );
        return;
      }
      offset -= _sections[index].length;
    }
  }

  Future<void> _appearance() async {
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (context) => StatefulBuilder(
        builder: (context, update) => SafeArea(
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  t('Оформление чтения', 'Reading appearance'),
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                Text(
                  '${t('Размер текста', 'Text size')} · ${_fontSize.round()}',
                ),
                Slider(
                  value: _fontSize,
                  min: 14,
                  max: 32,
                  divisions: 18,
                  onChanged: (v) {
                    setState(() => _fontSize = v);
                    update(() {});
                  },
                ),
                Text(t('Межстрочный интервал', 'Line spacing')),
                Slider(
                  value: _lineHeight,
                  min: 1.15,
                  max: 1.95,
                  onChanged: (v) {
                    setState(() => _lineHeight = v);
                    update(() {});
                  },
                ),
                Text(t('Поля', 'Margins')),
                Slider(
                  value: _margin,
                  min: 12,
                  max: 36,
                  onChanged: (v) {
                    setState(() => _margin = v);
                    update(() {});
                  },
                ),
                Wrap(
                  spacing: 8,
                  children: [
                    for (final mode in ['system', 'light', 'sepia', 'night'])
                      ChoiceChip(
                        label: Text(switch (mode) {
                          'light' => t('Светлая', 'Light'),
                          'sepia' => t('Сепия', 'Sepia'),
                          'night' => t('Ночная', 'Night'),
                          _ => t('Системная', 'System'),
                        }),
                        selected: _paper == mode,
                        onSelected: (_) {
                          setState(() => _paper = mode);
                          update(() {});
                        },
                      ),
                  ],
                ),
                Wrap(
                  spacing: 8,
                  children: [
                    ChoiceChip(
                      label: Text(t('С засечками', 'Serif')),
                      selected: _font == 'serif',
                      onSelected: (_) {
                        setState(() => _font = 'serif');
                        update(() {});
                      },
                    ),
                    ChoiceChip(
                      label: Text(t('Без засечек', 'Sans serif')),
                      selected: _font == 'sans-serif',
                      onSelected: (_) {
                        setState(() => _font = 'sans-serif');
                        update(() {});
                      },
                    ),
                  ],
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(t('Выравнивание по ширине', 'Justify text')),
                  value: _justify,
                  onChanged: (value) {
                    setState(() => _justify = value);
                    update(() {});
                  },
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(
                    t('Листать клавишами громкости', 'Volume keys turn pages'),
                  ),
                  value: _volumeKeys,
                  onChanged: (value) {
                    setState(() => _volumeKeys = value);
                    update(() {});
                    _hardwareKeys?.enable(value);
                  },
                ),
                const SizedBox(height: 12),
                Text(
                  t(
                    'Свайп или касание по краям — перелистывание. Касание центра — панель чтения.',
                    'Swipe or tap an edge to turn pages. Tap the center to show reading controls.',
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
    try {
      await widget.onAppearance?.call(
        ReaderAppearance(
          fontSize: _fontSize,
          lineHeight: _lineHeight,
          margin: _margin,
          paper: _paper,
          font: _font,
          justify: _justify,
          volumeKeys: _volumeKeys,
        ),
      );
    } catch (_) {
      if (mounted) {
        setState(
          () => _error = t(
            'Не удалось сохранить оформление.',
            'Could not save reading appearance.',
          ),
        );
      }
    }
  }

  Widget _readingPage(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final background = switch (_paper) {
      'light' => const Color(0xFFFFFEFA),
      'sepia' => const Color(0xFFF1E4CA),
      'night' => const Color(0xFF171B21),
      _ => Theme.of(context).scaffoldBackgroundColor,
    };
    final foreground = switch (_paper) {
      'light' => const Color(0xFF252522),
      'sepia' => const Color(0xFF453428),
      'night' => const Color(0xFFE1E3E4),
      _ => colors.onSurface,
    };
    final style = DefaultTextStyle.of(context).style.merge(
      TextStyle(
        fontSize: _fontSize,
        height: _lineHeight,
        fontFamily: _font,
        color: foreground,
      ),
    );
    return ColoredBox(
      color: background,
      child: ReaderPageGestures(
        key: const ValueKey('text-page-gestures'),
        canTurn: () => !_saving,
        onPrevious: () => _turn(false),
        onNext: () => _turn(true),
        onCenter: () => setState(() => _chrome = !_chrome),
        child: Padding(
          padding: EdgeInsets.fromLTRB(_margin, 12, _margin, 12),
          child: LayoutBuilder(
            builder: (context, constraints) {
              final width = constraints.maxWidth.clamp(1.0, 740.0).toDouble();
              final height = (constraints.maxHeight - 4)
                  .clamp(1.0, double.infinity)
                  .toDouble();
              final scaler = MediaQuery.textScalerOf(context);
              final direction = Directionality.of(context);
              final section = _sections[_part];
              final base = _sectionOffsets[_part];
              final headings = widget.chapters
                  .where(
                    (chapter) =>
                        chapter.offset < base + section.length &&
                        chapter.offset + chapter.title.length > base,
                  )
                  .toList();
              TextSpan styledRange(int start, int end) {
                final spans = <TextSpan>[];
                var cursor = start;
                for (final heading in headings) {
                  final from = (heading.offset - base)
                      .clamp(cursor, end)
                      .toInt();
                  final to = (heading.offset + heading.title.length - base)
                      .clamp(from, end)
                      .toInt();
                  if (to <= from) continue;
                  if (cursor < from) {
                    spans.add(TextSpan(text: section.substring(cursor, from)));
                  }
                  spans.add(
                    TextSpan(
                      text: section.substring(from, to),
                      style: TextStyle(
                        fontWeight: FontWeight.bold,
                        fontSize:
                            (style.fontSize ?? 19) *
                            (heading.level <= 1 ? 1.25 : 1.1),
                      ),
                    ),
                  );
                  cursor = to;
                }
                if (cursor < end) {
                  spans.add(TextSpan(text: section.substring(cursor, end)));
                }
                return TextSpan(style: style, children: spans);
              }

              final key = (_part, width, height, style, scaler, direction);
              if (_paginationKey != key) {
                _starts = readerPageStarts(
                  _sections[_part],
                  width: width,
                  height: height,
                  style: style,
                  scaler: scaler,
                  direction: direction,
                  styledRange: headings.isEmpty ? null : styledRange,
                );
                _paginationKey = key;
              }
              _screen = _starts
                  .lastIndexWhere((start) => start <= _offset)
                  .clamp(0, _starts.length - 1)
                  .toInt();
              final end = _screen + 1 < _starts.length
                  ? _starts[_screen + 1]
                  : _sections[_part].length;
              return Align(
                alignment: Alignment.topCenter,
                child: SizedBox(
                  width: width,
                  child: SingleChildScrollView(
                    key: ValueKey((_part, _screen)),
                    controller: _scroll,
                    child: headings.isNotEmpty
                        ? SelectableText.rich(
                            styledRange(_starts[_screen], end),
                            style: style,
                            textAlign: _justify
                                ? TextAlign.justify
                                : TextAlign.start,
                          )
                        : SelectableText(
                            _sections[_part].substring(_starts[_screen], end),
                            style: style,
                            textAlign: _justify
                                ? TextAlign.justify
                                : TextAlign.start,
                          ),
                  ),
                ),
              );
            },
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: _chrome
        ? AppBar(
            title: Text(widget.book.title, overflow: TextOverflow.ellipsis),
            actions: [
              if (widget.chapters.isNotEmpty ||
                  widget.notes.isNotEmpty ||
                  widget.illustrations.isNotEmpty)
                IconButton(
                  tooltip: t('Оглавление', 'Contents'),
                  onPressed: _saving ? null : _contents,
                  icon: const Icon(Icons.format_list_bulleted),
                ),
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
                tooltip: t('Оформление чтения', 'Reading appearance'),
                onPressed: _appearance,
                icon: const Icon(Icons.text_fields),
              ),
            ],
          )
        : null,
    body: SafeArea(
      child: Column(
        children: [
          Expanded(child: _readingPage(context)),
          if (_error != null) Text(_error!),
          if (_chrome)
            LinearProgressIndicator(
              value:
                  (_part +
                      (_offset /
                          (_sections[_part].isEmpty
                              ? 1
                              : _sections[_part].length))) /
                  _sections.length,
            ),
          if (_chrome)
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                IconButton(
                  tooltip: t('Назад', 'Previous'),
                  onPressed: _saving ? null : () => _turn(false),
                  icon: const Icon(Icons.chevron_left),
                ),
                TextButton(
                  onPressed: _saving || _sections.length <= 1 ? null : _jump,
                  child: Text('${_part + 1} / ${_sections.length}'),
                ),
                IconButton(
                  tooltip: t('Далее', 'Next'),
                  onPressed: _saving ? null : () => _turn(true),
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
