import 'dart:typed_data';
import 'dart:io';
import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/services.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'conversion_service.dart';
import 'native_api_service.dart';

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
  const _ReaderProfile(this.id, this.name, this.screen, this.maxImageSide, this.jpegQuality, this.optimizeImages);
  final String id;
  final String name;
  final String screen;
  final int maxImageSide;
  final int jpegQuality;
  final bool optimizeImages;
}

class ConverterHome extends StatefulWidget {
  const ConverterHome({super.key, this.initialBooks = const <SelectedBook>[]});
  final List<SelectedBook> initialBooks;
  @override
  State<ConverterHome> createState() => _ConverterHomeState();
}

class _ConverterHomeState extends State<ConverterHome> {
  final _service = const ConversionService();
  final _apiService = NativeApiService();
  final _serverUrlController = TextEditingController();
  static const _settingsChannel = MethodChannel('einkxt/settings');
  final List<SelectedBook> _books = [];
  final List<String> _messages = [];
  String _output = 'fb2';
  String _profile = 'generic';
  bool _busy = false;
  bool _optimizeImages = false;
  bool _grayscaleImages = false;
  bool _atkinsonDither = true;
  double _jpegQuality = 84;
  int _imageMaxSide = 1200;
  NativeApiCapabilities? _serverCapabilities;
  bool _serverBusy = false;
  bool _preferServer = true;
  String _serverStatus = 'Не подключён';
  String _preset = 'balanced';
  bool _cleanup = true;
  bool _repairResources = false;
  bool _rebuildToc = true;
  bool _preserveMetadata = true;
  bool _preserveStyles = true;
  bool _preserveInternalLinks = true;
  bool _preserveFootnotes = true;
  bool _preserveCover = true;
  bool _embedFonts = false;
  bool _splitChapters = false;
  bool _suggestChapterSplits = true;
  int _splitTargetKb = 30;
  int _longSectionThresholdWords = 8000;
  String _outputCompression = 'standard';
  String _paragraphDetection = 'auto';
  String _txtEncoding = 'auto';
  String _txtLineMode = 'paragraphs';
  String _pdfPageSize = 'A4';

  @override
  void initState() {
    super.initState();
    _books.addAll(widget.initialBooks);
    _restoreServerUrl();
  }

  static const _profiles = <_ReaderProfile>[
    _ReaderProfile('generic', 'Универсальный', 'Максимальная сторона 1200 px', 1200, 84, false),
    _ReaderProfile('x4', 'Xteink X4/X4C/X4 Pro', '800 × 480', 800, 88, true),
    _ReaderProfile('xteink_x3', 'Xteink X3', '792 × 528', 792, 86, true),
    _ReaderProfile('kobo_clara_bw', 'Kobo Clara BW', '1072 × 1448', 1448, 90, true),
    _ReaderProfile('pocketbook_era', 'PocketBook Era', '1264 × 1680', 1680, 90, true),
    _ReaderProfile('kindle_paperwhite', 'Kindle Paperwhite', '1236 × 1648', 1648, 88, true),
    _ReaderProfile('custom', 'Пользовательский', 'Ручные параметры', 0, 84, false),
  ];

  _ReaderProfile selectedProfileFor(String id) => _profiles.firstWhere((profile) => profile.id == id);

  Future<void> _pickBooks() async {
    final files = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: const ['txt', 'md', 'markdown', 'fb2', 'epub', 'docx', 'odt', 'html', 'htm', 'xhtml'],
    );
    if (files.isEmpty) return;
    final picked = <SelectedBook>[];
    for (final file in files) {
      try {
        final bytes = await file.readAsBytes();
        picked.add(SelectedBook(file.name, bytes));
      } catch (error) {
        _showMessage('Не удалось прочитать файл ${file.name}: $error');
      }
    }
    setState(() {
      _books..clear()..addAll(picked);
      _messages.clear();
    });
  }

  Future<void> _convert() async {
    if (_books.isEmpty || _busy) return;
    final selectedProfile = _profiles.firstWhere((profile) => profile.id == _profile);
    setState(() { _busy = true; _messages.clear(); });
    try {
      for (final book in _books) {
        String message;
        try {
          final converted = await _service.convert(
            fileName: book.name,
            input: book.bytes,
            outputFormat: _output,
            optimizeImages: _optimizeImages,
            imageMaxSide: selectedProfile.maxImageSide,
            grayscaleImages: _grayscaleImages,
            atkinsonDither: _atkinsonDither,
            jpegQuality: _jpegQuality.round(),
          );
          final savedPath = await FilePicker.saveFile(
            fileName: converted.fileName,
            bytes: converted.bytes,
            mimeType: converted.mimeType,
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
  void dispose() {
    _serverUrlController.dispose();
    _apiService.close();
    super.dispose();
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
                  onChanged: _busy ? null : (value) => setState(() {
                    _profile = value ?? 'generic';
                    if (_profile != 'custom') {
                      _optimizeImages = selectedProfileFor(_profile).optimizeImages;
                      _jpegQuality = selectedProfileFor(_profile).jpegQuality.toDouble();
                      _imageMaxSide = selectedProfileFor(_profile).maxImageSide;
                      _grayscaleImages = false;
                    }
                  }),
                ),
                const SizedBox(height: 6),
                Text('Экран: ${selectedProfile.screen}', style: Theme.of(context).textTheme.bodySmall),
                const SizedBox(height: 4),
                if (_output == 'fb2' || _output == 'epub') ...[
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Подготавливать изображения для устройства'),
                  subtitle: Text(selectedProfile.maxImageSide > 0
                      ? 'Ограничение максимальной стороны: ${selectedProfile.maxImageSide} px'
                      : 'Без ограничения размера; можно сжать JPEG'),
                  value: _optimizeImages,
                  onChanged: _busy ? null : (value) => setState(() => _optimizeImages = value),
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('Преобразовать изображения в оттенки серого'),
                  subtitle: const Text('Для статичных PNG/JPEG; GIF, WebP и APNG сохраняются без изменений.'),
                  value: _grayscaleImages,
                  onChanged: _busy || !_optimizeImages
                      ? null
                      : (value) => setState(() => _grayscaleImages = value),
                ),
                if (_grayscaleImages && _optimizeImages)
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: const Text('Дизеринг Atkinson (16 уровней)'),
                    value: _atkinsonDither,
                    onChanged: _busy ? null : (value) => setState(() => _atkinsonDither = value),
                  ),
                if (_optimizeImages)
                  Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text('Качество JPEG: ${_jpegQuality.round()}'),
                    Slider(
                      value: _jpegQuality,
                      min: 60,
                      max: 100,
                      divisions: 40,
                      label: _jpegQuality.round().toString(),
                      onChanged: _busy ? null : (value) => setState(() => _jpegQuality = value),
                    ),
                  ]),
                ],
                if (_output != 'fb2' && _output != 'epub')
                  const Text('Профиль и оптимизация изображений применяются только при экспорте FB2 и EPUB.', style: TextStyle(color: Colors.white60, fontSize: 12)),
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
                    DropdownMenuItem(value: 'docx', child: Text('DOCX')),
                    DropdownMenuItem(value: 'odt', child: Text('ODT')),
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
              'Мобильный движок импортирует TXT, Markdown, HTML/XHTML, FB2, EPUB 3, DOCX и ODT; экспортирует TXT, Markdown, FB2, EPUB 3, DOCX и ODT. DOCX/ODT экспорт сохраняет базовую структуру абзацев, заголовков и метаданные; изображения заменяются альтернативным текстом. Сложное форматирование, таблицы, сноски, вложенные ресурсы, DRM, MOBI/AZW/KFX и PDF пока не входят в мобильную реализацию. Для статичных PNG/JPEG доступны ограничение размера, grayscale и Atkinson-дизеринг.',
              style: TextStyle(color: Colors.white60, fontSize: 12),
            ),
          ],
        ),
      ),
    );
  }
}
