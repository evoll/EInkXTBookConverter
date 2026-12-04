import 'dart:typed_data';
import 'package:file_picker/file_picker.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'conversion_service.dart';

void main() => runApp(const EInkXtApp());

class EInkXtApp extends StatelessWidget {
  const EInkXtApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'EInkXT Book Converter',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      brightness: Brightness.dark,
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFFA8E063), brightness: Brightness.dark),
      scaffoldBackgroundColor: const Color(0xFF10141C),
      useMaterial3: true,
    ),
    home: const ConverterHome(),
  );
}

class SelectedBook {
  const SelectedBook(this.name, this.bytes);
  final String name;
  final Uint8List bytes;
}

class _ReaderProfile {
  const _ReaderProfile(
    this.id,
    this.name,
    this.screen, {
    this.maxWidth,
    this.maxHeight,
  });

  final String id;
  final String name;
  final String screen;
  final int? maxWidth;
  final int? maxHeight;
}

class ConverterHome extends StatefulWidget {
  const ConverterHome({super.key, this.initialBooks = const <SelectedBook>[]});
  final List<SelectedBook> initialBooks;
  @override
  State<ConverterHome> createState() => _ConverterHomeState();
}

class _ConverterHomeState extends State<ConverterHome> {
  final _service = const ConversionService();
  final List<SelectedBook> _books = [];
  final List<String> _messages = [];
  String _output = 'fb2';
  String _profile = 'x4';
  bool _grayscale = true;
  ImageDitherMode _ditherMode = ImageDitherMode.atkinson;
  bool _busy = false;

  @override
  void initState() {
    super.initState();
    _books.addAll(widget.initialBooks);
  }

  static const _profiles = <_ReaderProfile>[
    _ReaderProfile('x4', 'Xteink X4/X4C/X4 Pro', '800 × 480', maxWidth: 800, maxHeight: 480),
    _ReaderProfile('x3', 'Xteink X3', '792 px class', maxWidth: 792),
    _ReaderProfile('kobo', 'Kobo Clara BW', '1072 × 1448', maxWidth: 1072, maxHeight: 1448),
    _ReaderProfile('pocketbook', 'PocketBook Era', '1264 × 1680', maxWidth: 1264, maxHeight: 1680),
    _ReaderProfile('kindle', 'Kindle Paperwhite', '1236 × 1648', maxWidth: 1236, maxHeight: 1648),
    _ReaderProfile('generic', 'Универсальный', 'Без ограничений профиля'),
  ];

  Future<void> _pickBooks() async {
    final result = await FilePicker.platform.pickFiles(
      type: FileType.custom,
      allowedExtensions: const ['txt', 'md', 'markdown', 'fb2', 'epub', 'docx', 'odt', 'html', 'htm', 'xhtml'],
      allowMultiple: true,
      withData: true,
    );
    if (result == null) return;
    final picked = <SelectedBook>[];
    for (final file in result.files) {
      final bytes = file.bytes;
      if (bytes == null) {
        _showMessage('Не удалось прочитать файл ${file.name}.');
      } else {
        picked.add(SelectedBook(file.name, bytes));
      }
    }
    setState(() {
      _books..clear()..addAll(picked);
      _messages.clear();
    });
  }

  Future<void> _convert() async {
    if (_books.isEmpty || _busy) return;
    final profile = _profiles.firstWhere((item) => item.id == _profile);
    final options = ConversionOptions(
      maxWidth: profile.maxWidth,
      maxHeight: profile.maxHeight,
      grayscale: _grayscale,
      ditherMode: _ditherMode,
    );
    setState(() { _busy = true; _messages.clear(); });
    try {
      for (final book in _books) {
        String message;
        try {
          final converted = await _service.convert(
            fileName: book.name,
            input: book.bytes,
            outputFormat: _output,
            options: options,
          );
          final savedPath = await FilePicker.platform.saveFile(
            fileName: converted.fileName,
            bytes: converted.bytes,
            type: FileType.custom,
            allowedExtensions: [_output],
          );
          message = savedPath == null
              ? '${book.name}: сохранение отменено.'
              : '${book.name} → ${converted.fileName}: готово.';
        } on FormatException catch (error) {
          message = '${book.name}: ${error.message}';
        } catch (error) {
          message = '${book.name}: ошибка конвертации или сохранения: $error';
        }
        _messages.add(message);
        if (mounted) setState(() {});
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  void _showMessage(String message) {
    if (mounted) setState(() => _messages.add(message));
  }

  @override
  Widget build(BuildContext context) {
    final selectedProfile = _profiles.firstWhere((profile) => profile.id == _profile);
    return Scaffold(
      appBar: AppBar(
        title: const Row(children: [
          Icon(Icons.menu_book_rounded, color: Color(0xFFA8E063)),
          SizedBox(width: 10),
          Text('EInkXT Book Converter'),
        ]),
      ),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.fromLTRB(18, 12, 18, 28),
          children: [
            Text('Конвертация книг прямо на устройстве',
              style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
            const SizedBox(height: 8),
            Text('Нативный интерфейс Flutter. Выбранные файлы обрабатываются локально; сетевое подключение не требуется.',
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: Colors.white70)),
            const SizedBox(height: 22),
            OutlinedButton.icon(
              onPressed: _busy ? null : _pickBooks,
              icon: const Icon(Icons.add_to_drive_outlined),
              label: const Padding(padding: EdgeInsets.symmetric(vertical: 15), child: Text('Выбрать книги')),
            ),
            const SizedBox(height: 12),
            if (_books.isEmpty)
              const Card(child: Padding(
                padding: EdgeInsets.all(22),
                child: Text('Файлы ещё не выбраны. Поддерживаются TXT, Markdown, FB2, EPUB, DOCX, ODT, HTML и XHTML.'),
              ))
            else ...[
              Row(
                children: [
                  Expanded(child: Text('Выбрано книг: ${_books.length}',
                    style: Theme.of(context).textTheme.titleSmall)),
                  TextButton.icon(
                    onPressed: _busy ? null : () => setState(() {
                      _books.clear();
                      _messages.clear();
                    }),
                    icon: const Icon(Icons.delete_sweep_outlined, size: 18),
                    label: const Text('Очистить'),
                  ),
                ],
              ),
              ..._books.asMap().entries.map((entry) {
                final index = entry.key;
                final book = entry.value;
                return Card(child: ListTile(
                  leading: const Icon(Icons.menu_book_outlined),
                  title: Text(book.name, maxLines: 2, overflow: TextOverflow.ellipsis),
                  subtitle: Text('${(book.bytes.length / 1024).toStringAsFixed(1)} КБ'),
                  trailing: IconButton(
                    tooltip: 'Удалить ${book.name}',
                    onPressed: _busy ? null : () => setState(() {
                      _books.removeAt(index);
                      _messages.clear();
                    }),
                    icon: const Icon(Icons.delete_outline),
                  ),
                ));
              }),
            ],
            const SizedBox(height: 18),
            Card(child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text('Профиль устройства', style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 8),
                DropdownButtonFormField<String>(
                  initialValue: _profile,
                  isExpanded: true,
                  items: _profiles.map((profile) => DropdownMenuItem(
                    value: profile.id, child: Text(profile.name),
                  )).toList(),
                  onChanged: _busy ? null : (value) => setState(() => _profile = value ?? 'generic'),
                ),
                const SizedBox(height: 6),
                Text('Экран: ${selectedProfile.screen}', style: Theme.of(context).textTheme.bodySmall),
                const SizedBox(height: 4),
                Text(
                  'Профиль ограничивает размеры встроенных изображений. Настройки применяются при конвертации; EPUB → EPUB и Markdown → Markdown сохраняют исходные файлы без изменений.',
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Colors.white60),
                ),
                SwitchListTile.adaptive(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Оттенки серого'),
                  subtitle: const Text('Преобразовывать изображения в grayscale'),
                  value: _grayscale,
                  onChanged: _busy ? null : (value) => setState(() => _grayscale = value),
                ),
                const SizedBox(height: 4),
                Text('Дизеринг', style: Theme.of(context).textTheme.titleSmall),
                const SizedBox(height: 6),
                DropdownButtonFormField<ImageDitherMode>(
                  initialValue: _ditherMode,
                  items: const [
                    DropdownMenuItem(value: ImageDitherMode.atkinson, child: Text('Atkinson')),
                    DropdownMenuItem(value: ImageDitherMode.floydSteinberg, child: Text('Floyd–Steinberg')),
                    DropdownMenuItem(value: ImageDitherMode.none, child: Text('Без дизеринга')),
                  ],
                  onChanged: _busy ? null : (value) => setState(() => _ditherMode = value ?? ImageDitherMode.none),
                ),
                const SizedBox(height: 18),
                Text('Формат результата', style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 8),
                DropdownButtonFormField<String>(
                  initialValue: _output,
                  items: const [
                    DropdownMenuItem(value: 'fb2', child: Text('FB2')),
                    DropdownMenuItem(value: 'epub', child: Text('EPUB')),
                    DropdownMenuItem(value: 'txt', child: Text('TXT')),
                    DropdownMenuItem(value: 'md', child: Text('Markdown')),
                  ],
                  onChanged: _busy ? null : (value) => setState(() => _output = value ?? 'fb2'),
                ),
                const SizedBox(height: 18),
                SizedBox(width: double.infinity, child: FilledButton.icon(
                  onPressed: _books.isEmpty || _busy ? null : _convert,
                  icon: _busy
                    ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.transform),
                  label: Text(_busy ? 'Конвертация…' : 'Конвертировать локально'),
                )),
              ]),
            )),
            if (_messages.isNotEmpty) ...[
              const SizedBox(height: 14),
              Card(child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start,
                  children: _messages.map((message) => Padding(
                    padding: const EdgeInsets.symmetric(vertical: 4), child: Text(message),
                  )).toList()),
              )),
            ],
            const SizedBox(height: 18),
            const Text(
              'Мобильный движок поддерживает TXT, Markdown, HTML/XHTML, FB2, EPUB 3, DOCX и ODT. HTML импорт сохраняет текстовую структуру, заголовки, списки, таблицы и альтернативные описания изображений; активное содержимое и встроенные объекты отбрасываются. Сложные стили, изображения, сноски, DRM, MOBI/AZW/KFX и PDF пока не входят в мобильную реализацию.',
              style: TextStyle(color: Colors.white60, fontSize: 12),
            ),
          ],
        ),
      ),
    );
  }
}
