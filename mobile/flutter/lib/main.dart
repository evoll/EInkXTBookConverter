import 'dart:convert';
import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/services.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'conversion_service.dart';
import 'batch_output_service.dart';
import 'folder_import_service.dart';
import 'native_api_service.dart';
import 'preference_values.dart';

final ValueNotifier<ThemeMode> appThemeMode = ValueNotifier<ThemeMode>(ThemeMode.system);

void main() => runApp(const EInkXtApp());

class EInkXtApp extends StatelessWidget {
  const EInkXtApp({super.key});
  @override
  Widget build(BuildContext context) => ValueListenableBuilder<ThemeMode>(
    valueListenable: appThemeMode,
    builder: (context, themeMode, _) => MaterialApp(
      title: 'EInkXT Book Converter',
      debugShowCheckedModeBanner: false,
      themeMode: themeMode,
      theme: ThemeData(
        brightness: Brightness.light,
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF5C8F2B), brightness: Brightness.light),
        useMaterial3: true,
      ),
      darkTheme: ThemeData(
        brightness: Brightness.dark,
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFFA8E063), brightness: Brightness.dark),
        scaffoldBackgroundColor: const Color(0xFF10141C),
        useMaterial3: true,
      ),
      home: const ConverterHome(),
    ),
  );
}

class SelectedBook {
  const SelectedBook(this.name, this.bytes);
  final String name;
  final Uint8List bytes;
}

String inputExtensionForName(String name) {
  final lower = name.toLowerCase();
  for (final compound in ['.fb2.zip', '.fb3.zip', '.kepub.epub', '.fbz']) {
    if (lower.endsWith(compound)) return compound;
  }
  final dot = lower.lastIndexOf('.');
  return dot < 0 ? '' : lower.substring(dot);
}

bool isSupportedInputName(String name, Set<String> allowedExtensions) =>
    allowedExtensions.contains(inputExtensionForName(name));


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
  const ConverterHome({super.key, this.initialBooks = const <SelectedBook>[], this.initialLanguage = 'system'});
  final List<SelectedBook> initialBooks;
  final String initialLanguage;
  @override
  State<ConverterHome> createState() => _ConverterHomeState();
}

class _ConverterHomeState extends State<ConverterHome> with WidgetsBindingObserver {
  final _service = const ConversionService();
  final _batchOutputService = const BatchOutputService();
  final _folderImportService = const FolderImportService();
  final _apiService = NativeApiService();
  final _serverUrlController = TextEditingController();
  final _apiKeyController = TextEditingController();
  static const _settingsChannel = MethodChannel('einkxt/settings');
  static const _directoryChannel = MethodChannel('einkxt/directory');
  final List<SelectedBook> _books = [];
  final List<String> _messages = [];
  static const int _maxInputFileBytes = 128 * 1024 * 1024;
  static const int _maxQueuedBytes = 256 * 1024 * 1024;
  static const int _maxQueuedBooks = 1000;
  String _language = 'system';
  String _themeMode = 'system';
  int _selectedTab = 0;
  String _output = 'epub3';
  String _profile = 'generic';
  bool _busy = false;
  bool _optimizeImages = false;
  bool _grayscaleImages = false;
  bool _atkinsonDither = false;
  double _jpegQuality = 84;
  int _imageMaxSide = 1200;
  Map<String, dynamic>? _epubAudit;
  Map<String, dynamic>? _chapterPreview;
  bool _previewBusy = false;
  final Map<String, String> _epubRepairChoices = {};
  bool _epubBusy = false;
  NativeApiCapabilities? _serverCapabilities;
  bool _serverBusy = false;
  bool _serverEnabled = true;
  bool _showApiKey = false;
  bool _saveToSelectedFolder = true;
  bool _overwriteExisting = false;
  bool _openAfterConversion = true;
  String? _outputFolderLabel;
  bool _preferServer = true;
  String _serverBackend = 'native';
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
    _language = const {'system', 'ru', 'en'}.contains(widget.initialLanguage) ? widget.initialLanguage : 'system';
    WidgetsBinding.instance.addObserver(this);
    _restorePreferences();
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

  bool get _useEnglish => _language == 'en' ||
      (_language == 'system' && !Platform.localeName.toLowerCase().startsWith('ru'));

  String _t(String russian, String english) => _useEnglish ? english : russian;

  String _readerProfileName(_ReaderProfile profile) {
    if (!_useEnglish) return profile.name;
    switch (profile.id) {
      case 'generic': return 'Generic';
      case 'x4': return 'Xteink X4 / X4 Classic / X4 Pro';
      case 'xteink_x3': return 'Xteink X3';
      case 'kobo_clara_bw': return 'Kobo Clara BW';
      case 'pocketbook_era': return 'PocketBook Era';
      case 'kindle_paperwhite': return 'Kindle Paperwhite';
      case 'custom': return 'Custom';
      default: return profile.name;
    }
  }


  Map<String, Object?> _conversionSettingsSnapshot() => {
    'language': _language,
    'theme_mode': _themeMode,
    'api_key': _apiKeyController.text,
    'server_enabled': _serverEnabled,
    'save_to_selected_folder': _saveToSelectedFolder,
    'overwrite_existing': _overwriteExisting,
    'open_after_conversion': _openAfterConversion,
    'output': _output,
    'profile': _profile,
    'optimize_images': _optimizeImages,
    'grayscale_images': _grayscaleImages,
    'atkinson_dither': _atkinsonDither,
    'jpeg_quality': _jpegQuality.round(),
    'image_max_side': _imageMaxSide,
    'prefer_server': _preferServer,
    'server_backend': _serverBackend,
    'preset': _preset,
    'cleanup': _cleanup,
    'repair_resources': _repairResources,
    'rebuild_toc': _rebuildToc,
    'preserve_metadata': _preserveMetadata,
    'preserve_styles': _preserveStyles,
    'preserve_internal_links': _preserveInternalLinks,
    'preserve_footnotes': _preserveFootnotes,
    'preserve_cover': _preserveCover,
    'embed_fonts': _embedFonts,
    'split_chapters': _splitChapters,
    'suggest_chapter_splits': _suggestChapterSplits,
    'split_target_kb': _splitTargetKb,
    'long_section_threshold_words': _longSectionThresholdWords,
    'output_compression': _outputCompression,
    'paragraph_detection': _paragraphDetection,
    'txt_encoding': _txtEncoding,
    'txt_line_mode': _txtLineMode,
    'pdf_page_size': _pdfPageSize,
  };

  Future<void> _saveConversionSettings() async {
    try {
      await _settingsChannel.invokeMethod<void>(
        'setConversionSettings',
        {'settings': jsonEncode(_conversionSettingsSnapshot())},
      );
    } catch (_) {
      // Settings persistence is supplied by the Android host.
    }
  }

  Future<void> _restorePreferences() async {
    String? restoredOutput;
    try {
      final raw = await _settingsChannel.invokeMethod<String>('getConversionSettings');
      if (raw != null && raw.isNotEmpty) {
        final decoded = jsonDecode(raw);
        if (decoded is Map<String, dynamic> && mounted) {
          setState(() {
            String? stringValue(String key) => decoded[key] is String ? decoded[key] as String : null;
            bool boolValue(String key, bool fallback) => restoreBoolValue(decoded[key], fallback);
            int intValue(String key, int fallback, {required int min, required int max}) =>
                restoreIntValue(decoded[key], fallback, min: min, max: max);
            String restoredChoice(String key, String fallback, Set<String> allowed) =>
                restoreChoiceValue(decoded[key], fallback, allowed);
            _language = stringValue('language') ?? _language;
            _themeMode = stringValue('theme_mode') ?? _themeMode;
            _apiKeyController.text = stringValue('api_key') ?? '';
            _serverEnabled = boolValue('server_enabled', _serverEnabled);
            _saveToSelectedFolder = boolValue('save_to_selected_folder', _saveToSelectedFolder);
            _overwriteExisting = boolValue('overwrite_existing', _overwriteExisting);
            _openAfterConversion = boolValue('open_after_conversion', _openAfterConversion);
            if (!const {'system', 'light', 'dark'}.contains(_themeMode)) _themeMode = 'system';
            appThemeMode.value = switch (_themeMode) { 'light' => ThemeMode.light, 'dark' => ThemeMode.dark, _ => ThemeMode.system };
            if (!const {'system', 'ru', 'en'}.contains(_language)) _language = 'system';
            final profile = stringValue('profile');
            if (profile != null && _profiles.any((item) => item.id == profile)) _profile = profile;
            restoredOutput = stringValue('output');
            _output = restoreOutputFormat(
              restoredOutput,
              _output,
              localFormats: _localOutputIds.toSet(),
            );
            _optimizeImages = boolValue('optimize_images', _optimizeImages);
            _grayscaleImages = boolValue('grayscale_images', _grayscaleImages);
            _atkinsonDither = boolValue('atkinson_dither', _atkinsonDither);
            _jpegQuality = intValue('jpeg_quality', _jpegQuality.round(), min: 1, max: 100).toDouble();
            _imageMaxSide = intValue('image_max_side', _imageMaxSide, min: 64, max: 10000);
            _preferServer = boolValue('prefer_server', _preferServer);
            _serverBackend = stringValue('server_backend') ?? _serverBackend;
            if (!const {'native', 'calibre', 'auto'}.contains(_serverBackend)) _serverBackend = 'native';
            _preset = restoredChoice('preset', _preset, const {'balanced', 'eink_x4', 'xteink_x3', 'archive', 'compact'});
            _cleanup = boolValue('cleanup', _cleanup);
            _repairResources = boolValue('repair_resources', _repairResources);
            _rebuildToc = boolValue('rebuild_toc', _rebuildToc);
            _preserveMetadata = boolValue('preserve_metadata', _preserveMetadata);
            _preserveStyles = boolValue('preserve_styles', _preserveStyles);
            _preserveInternalLinks = boolValue('preserve_internal_links', _preserveInternalLinks);
            _preserveFootnotes = boolValue('preserve_footnotes', _preserveFootnotes);
            _preserveCover = boolValue('preserve_cover', _preserveCover);
            _embedFonts = boolValue('embed_fonts', _embedFonts);
            _splitChapters = boolValue('split_chapters', _splitChapters);
            _suggestChapterSplits = boolValue('suggest_chapter_splits', _suggestChapterSplits);
            _splitTargetKb = intValue('split_target_kb', _splitTargetKb, min: 1, max: 5000);
            _longSectionThresholdWords = intValue('long_section_threshold_words', _longSectionThresholdWords, min: 100, max: 100000);
            _outputCompression = restoredChoice(
              'output_compression', _outputCompression, const {'standard', 'maximum', 'fast'});
            _paragraphDetection = restoredChoice(
              'paragraph_detection', _paragraphDetection, const {'auto', 'blank-lines', 'single-line', 'none'});
            _txtEncoding = restoredChoice(
              'txt_encoding', _txtEncoding, const {
                'auto', 'utf-8', 'utf-8-sig', 'cp1251', 'cp1252', 'latin-1',
                'utf-16', 'utf-16-le', 'utf-16-be', 'utf-32', 'utf-32-le', 'utf-32-be',
              });
            _txtLineMode = restoredChoice(
              'txt_line_mode', _txtLineMode, const {'paragraphs', 'lines'});
            _pdfPageSize = restoredChoice(
              'pdf_page_size', _pdfPageSize, const {'A4', 'A5', 'A6', 'LETTER', 'LEGAL'});
          });
        }
      }
    } catch (_) {
      // Corrupt or unavailable preferences fall back to safe defaults.
    }
    await _restoreServerUrl();
    if (mounted && restoredOutput != null) {
      final validatedOutput = restoreOutputFormat(
        restoredOutput,
        _output,
        localFormats: _localOutputIds.toSet(),
        serverFormats: _serverCapabilities?.outputFormats.keys.toSet() ?? const {},
      );
      if (validatedOutput != _output) setState(() => _output = validatedOutput);
    }
    if (mounted && _serverCapabilities == null && !_localOutputIds.contains(_output)) {
      setState(() => _output = 'fb2');
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.inactive || state == AppLifecycleState.paused) {
      _saveConversionSettings();
    }
  }

  Future<void> _restoreServerUrl() async {
    try {
      final saved = await _settingsChannel.invokeMethod<String>('getServerUrl');
      if (!mounted || saved == null || saved.trim().isEmpty) return;
      _serverUrlController.text = saved.trim();
      if (_serverEnabled) await _connectServer(silent: true);
    } catch (_) {
      // The settings channel is only installed in the Android host application.
    }
  }

  Future<void> _saveServerUrl(String value) async {
    try {
      await _settingsChannel.invokeMethod<void>('setServerUrl', {'url': value});
    } catch (_) {
      // Widget tests and non-Android hosts may not install the Android channel.
    }
  }

  Future<void> _connectServer({bool silent = false}) async {
    final url = _serverUrlController.text.trim();
    if (!_serverEnabled || url.isEmpty || _serverBusy || _busy) return;
    setState(() {
      _serverBusy = true;
      _serverStatus = _t('Подключение…', 'Connecting…');
    });
    try {
      final capabilities = await _apiService.connect(url, apiKey: _apiKeyController.text);
      if (!mounted) return;
      setState(() {
        _serverCapabilities = capabilities;
        if (!capabilities.availableBackends.contains(_serverBackend)) _serverBackend = 'native';
        _serverBusy = false;
        _serverStatus = _useEnglish ? 'Connected · v${capabilities.version} · ${(capabilities.maxUploadBytes / (1024 * 1024)).toStringAsFixed(0)} MB' : 'Подключён · v${capabilities.version} · ${(capabilities.maxUploadBytes / (1024 * 1024)).toStringAsFixed(0)} МБ';
        if (!_outputItems().any((item) => item.value == _output)) _output = 'fb2';
      });
      await _saveServerUrl(url);
      if (!silent) _showMessage(_useEnglish ? 'Conversion server connected. Available formats: ${capabilities.outputFormats.length}.' : 'Подключён сервер конвертации. Доступно форматов: ${capabilities.outputFormats.length}.');
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _serverCapabilities = null;
        _serverBusy = false;
        _serverStatus = _useEnglish ? 'Connection error: $error' : 'Ошибка подключения: $error';
        if (!_localOutputIds.contains(_output)) _output = 'fb2';
      });
    }
  }

  Future<void> _disconnectServer({bool clearSavedUrl = true}) async {
    if (_busy || _serverBusy) return;
    setState(() {
      _serverCapabilities = null;
      _serverBackend = 'native';
      _serverStatus = _t('Не подключён', 'Not connected');
      if (!_localOutputIds.contains(_output)) _output = 'fb2';
    });
    if (clearSavedUrl) await _saveServerUrl('');
  }

  Future<void> _toggleServer(bool enabled) async {
    setState(() => _serverEnabled = enabled);
    await _saveConversionSettings();
    if (enabled) {
      await _connectServer();
    } else {
      await _disconnectServer(clearSavedUrl: false);
    }
  }

  static const _localInputExtensions = <String>{
    '.txt', '.md', '.markdown', '.fb2', '.fb2.zip', '.fbz', '.fb3', '.fb3.zip', '.epub', '.kepub', '.kepub.epub', '.docx', '.odt', '.rtf', '.html', '.htm', '.xhtml',
  };

  String _extensionOf(String name) => inputExtensionForName(name);

  Set<String> get _allowedInputExtensions =>
      {..._localInputExtensions, ...?_serverCapabilities?.inputExtensions};

  List<String> get _localOutputIds => const ['fb2', 'fb2zip', 'fb3', 'fb3zip', 'epub3', 'epub2', 'kepub', 'txt', 'md', 'html', 'docx', 'odt', 'rtf'];

  List<DropdownMenuItem<String>> _outputItems() {
    final labels = <String, String>{
      'fb2': 'FB2',
      'fb2zip': 'FB2.zip',
      'fb3': 'FB3',
      'fb3zip': 'FB3.zip',
      'epub3': 'EPUB 3',
      'epub2': 'EPUB 2',
      'kepub': 'KEPUB (Kobo)',
      'txt': 'TXT',
      'md': 'Markdown',
      'html': 'HTML',
      'docx': 'DOCX',
      'odt': 'ODT',
      'rtf': 'RTF',
    };
    labels.addAll(_serverCapabilities?.outputFormats ?? const {});
    return labels.entries.map((entry) => DropdownMenuItem(
      value: entry.key,
      child: Text(entry.value),
    )).toList();
  }

  String get _localOutput => _output == 'epub3' ? 'epub' : _output;

  bool _canUseLocal(SelectedBook book) {
    final rawExtension = _extensionOf(book.name);
    final String extension;
    if (rawExtension == '.kepub.epub' || rawExtension == '.kepub') {
      extension = 'kepub';
    } else if (rawExtension == '.fb2.zip' || rawExtension == '.fbz') {
      extension = 'fb2zip';
    } else if (rawExtension == '.fb3.zip') {
      extension = 'fb3zip';
    } else {
      extension = rawExtension.replaceFirst('.', '');
    }
    return ConversionService.supportedInputs.contains(extension) &&
        ConversionService.supportedOutputs.contains(_localOutput);
  }

  bool _canUseServer(SelectedBook book) {
    final capabilities = _serverCapabilities;
    final kfxRoute = _output == 'kfx' || _extensionOf(book.name) == '.kfx';
    return capabilities != null &&
        capabilities.inputExtensions.contains(_extensionOf(book.name)) &&
        capabilities.outputFormats.containsKey(_output) &&
        (!kfxRoute || _serverBackend == 'native') &&
        capabilities.availableBackends.contains(_serverBackend);
  }

  bool get _canConvertAll =>
      _books.isNotEmpty && _books.every((book) => _canUseServer(book) || _canUseLocal(book));

  Map<String, Object?> _serverOptions() => {
    'cleanup': _cleanup,
    'repair_resources': _repairResources,
    'rebuild_toc': _rebuildToc,
    'preserve_metadata': _preserveMetadata,
    'preserve_styles': _preserveStyles,
    'preserve_internal_links': _preserveInternalLinks,
    'preserve_footnotes': _preserveFootnotes,
    'preserve_cover': _preserveCover,
    'embed_fonts': _embedFonts,
    'optimize_images': _optimizeImages,
    'image_profile': _profile,
    'image_max_side': _imageMaxSide,
    'image_grayscale': _grayscaleImages,
    'atkinson_dither': _atkinsonDither,
    'jpeg_quality': _jpegQuality.round(),
    'split_chapters': _splitChapters,
    'split_target_kb': _splitTargetKb,
    'long_section_threshold_words': _longSectionThresholdWords,
    'suggest_chapter_splits': _suggestChapterSplits,
    'paragraph_detection': _paragraphDetection,
    'txt_encoding': _txtEncoding,
    'txt_line_mode': _txtLineMode,
    'pdf_page_size': _pdfPageSize,
    'output_version': _output == 'epub2' ? 'epub2' : 'epub3',
    'output_compression': _outputCompression,
  };

  void _applyPreset(String preset) {
    setState(() {
      _preset = preset;
      _cleanup = preset != 'archive';
      _repairResources = false;
      _rebuildToc = true;
      _preserveMetadata = true;
      _preserveStyles = true;
      _preserveInternalLinks = true;
      _preserveFootnotes = true;
      _preserveCover = true;
      _embedFonts = false;
      _splitChapters = false;
      _suggestChapterSplits = true;
      _splitTargetKb = 30;
      _longSectionThresholdWords = 8000;
      _outputCompression = 'standard';
      // Every preset starts from the same deterministic image-processing baseline.
      // Do not carry Atkinson dithering over from a previously selected profile.
      _atkinsonDither = false;
      switch (preset) {
        case 'eink_x4':
          _profile = 'x4';
          _imageMaxSide = 800;
          _optimizeImages = true;
          _jpegQuality = 88;
          _grayscaleImages = false;
          break;
        case 'xteink_x3':
          _profile = 'xteink_x3';
          _imageMaxSide = 792;
          _optimizeImages = true;
          _jpegQuality = 86;
          _grayscaleImages = false;
          break;
        case 'archive':
          _cleanup = false;
          _profile = 'generic';
          _imageMaxSide = 1200;
          _optimizeImages = false;
          _jpegQuality = 84;
          _embedFonts = true;
          break;
        case 'compact':
          _profile = 'generic';
          _imageMaxSide = 1000;
          _optimizeImages = true;
          _jpegQuality = 75;
          _grayscaleImages = false;
          break;
        default:
          _profile = 'generic';
          _imageMaxSide = 1200;
          _optimizeImages = false;
          _jpegQuality = 84;
          _grayscaleImages = false;
      }
    });
  }

  Future<void> _addBooks(List<SelectedBook> picked) async {
    if (picked.isEmpty) return;
    final existing = _books.map((book) => '${book.name}|${book.bytes.length}').toSet();
    final allowedExtensions = _allowedInputExtensions;
    var unsupported = 0;
    final additions = picked.where((book) {
      if (!isSupportedInputName(book.name, allowedExtensions)) {
        unsupported++;
        return false;
      }
      return existing.add('${book.name}|${book.bytes.length}');
    }).toList();
    var queuedBytes = _books.fold<int>(0, (total, book) => total + book.bytes.length);
    final accepted = <SelectedBook>[];
    var rejected = 0;
    for (final book in additions) {
      if (book.bytes.length > _maxInputFileBytes ||
          accepted.length + _books.length >= _maxQueuedBooks ||
          queuedBytes + book.bytes.length > _maxQueuedBytes) {
        rejected++;
        continue;
      }
      accepted.add(book);
      queuedBytes += book.bytes.length;
    }
    if (!mounted) return;
    setState(() {
      _books.addAll(accepted);
      _messages.clear();
      if (unsupported > 0) {
        _messages.add(_t('Пропущено неподдерживаемых файлов: $unsupported.', 'Skipped unsupported files: $unsupported.'));
      }
      if (rejected > 0) {
        _messages.add(_t('Пропущено файлов: $rejected. Лимит: 128 МиБ на файл, 256 МиБ и 1000 книг в очереди.', 'Skipped files: $rejected. Limits: 128 MiB per file, 256 MiB and 1,000 queued books.'));
      }
    });
  }

  Future<void> _pickBooks() async {
    final allowed = _allowedInputExtensions.map((extension) => extension.replaceFirst('.', '')).toList()..sort();
    final files = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: allowed,
    );
    if (files.isEmpty) return;
    final picked = <SelectedBook>[];
    for (final file in files) {
      try {
        final reportedLength = file.lengthSync();
        if (reportedLength != null && reportedLength > _maxInputFileBytes) {
          _showMessage(_t('Пропущен файл ${file.name}: превышен лимит 128 МиБ.', 'Skipped ${file.name}: exceeds the 128 MiB file limit.'));
          continue;
        }
        final bytes = await file.readAsBytes();
        if (bytes.length > _maxInputFileBytes) {
          _showMessage(_t('Пропущен файл ${file.name}: превышен лимит 128 МиБ.', 'Skipped ${file.name}: exceeds the 128 MiB file limit.'));
          continue;
        }
        picked.add(SelectedBook(file.name, bytes));
      } catch (error) {
        _showMessage(_t('Не удалось прочитать файл ${file.name}: $error', 'Could not read ${file.name}: $error'));
      }
    }
    await _addBooks(picked);
  }

  Future<void> _pickFolder() async {
    if (_busy || _serverBusy) return;
    try {
      final allowed = _allowedInputExtensions.map((extension) => extension.replaceFirst('.', '')).toList()..sort();
      final entries = await _directoryChannel.invokeMethod<List<dynamic>>(
        'pickBooks',
        {'extensions': allowed},
      );
      if (entries == null || entries.isEmpty) return;

      final existingKeys = _books
          .map((book) => '${book.name}|${book.bytes.length}')
          .toSet();
      final initialQueuedBytes = _books.fold<int>(0, (total, book) => total + book.bytes.length);
      final cacheRootPath = await _directoryChannel.invokeMethod<String>(
        'getFolderImportCacheRoot',
      );
      if (cacheRootPath == null || cacheRootPath.isEmpty) {
        throw StateError('Android folder-import cache root is unavailable.');
      }
      final imported = await _folderImportService.readEntries(
        entries,
        cacheRootPath: cacheRootPath,
        allowedExtensions: _allowedInputExtensions,
        existingKeys: existingKeys,
        initialQueuedBytes: initialQueuedBytes,
        initialQueuedBooks: _books.length,
      );
      final picked = imported.books
          .map((book) => SelectedBook(book.name, book.bytes))
          .toList(growable: false);
      await _addBooks(picked);

      if (imported.skippedUnsupported > 0) {
        _showMessage(_t(
          'Пропущено неподдерживаемых файлов в папке: ${imported.skippedUnsupported}.',
          'Skipped unsupported files in folder: ${imported.skippedUnsupported}.',
        ));
      }
      if (imported.skippedDuplicates > 0) {
        _showMessage(_t(
          'Пропущено повторяющихся файлов: ${imported.skippedDuplicates}.',
          'Skipped duplicate files: ${imported.skippedDuplicates}.',
        ));
      }
      if (imported.skippedLimits > 0) {
        _showMessage(_t(
          'Пропущено файлов из-за лимитов очереди или размера: ${imported.skippedLimits}.',
          'Skipped files due to queue or file-size limits: ${imported.skippedLimits}.',
        ));
      }
      if (imported.readFailures > 0) {
        _showMessage(_t(
          'Не удалось прочитать файлов из папки: ${imported.readFailures}.',
          'Could not read files from folder: ${imported.readFailures}.',
        ));
      }
      if (picked.isEmpty &&
          imported.skippedUnsupported == 0 &&
          imported.skippedDuplicates == 0 &&
          imported.skippedLimits == 0 &&
          imported.readFailures == 0) {
        _showMessage(_t('В папке не найдено поддерживаемых книг.', 'No supported books were found in the folder.'));
      }
    } catch (error) {
      _showMessage(_t('Не удалось открыть папку: $error', 'Could not open folder: $error'));
    }
  }

  Future<void> _convert() async {
    if (_books.isEmpty || _busy || !_canConvertAll) return;
    await _saveConversionSettings();
    setState(() { _busy = true; _messages.clear(); });
    try {
      String? outputFolder;
      if (_books.length > 1) {
        try {
          outputFolder = await _batchOutputService.pickOutputDirectory();
        } catch (error) {
          _messages.add(_t('Не удалось выбрать папку вывода: $error. Будет предложено сохранить каждый файл отдельно.', 'Could not select an output folder: $error. Each file will be offered for individual saving.'));
        }
      }
      for (final book in _books) {
        String message;
        try {
          final capabilities = _serverCapabilities;
          final useServer = _canUseServer(book) && (_preferServer || !_canUseLocal(book));
          final ConvertedBook converted;
          if (useServer) {
            if (capabilities != null && book.bytes.length > capabilities.maxUploadBytes) {
              throw FormatException(_t('Файл превышает лимит сервера ${(capabilities.maxUploadBytes / (1024 * 1024)).toStringAsFixed(0)} МБ.', 'File exceeds the server limit of ${(capabilities.maxUploadBytes / (1024 * 1024)).toStringAsFixed(0)} MiB.'));
            }
            converted = await _apiService.convert(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: book.bytes,
              outputFormat: _output,
              backend: _serverBackend,
              options: _serverOptions(),
            );
          } else if (_canUseLocal(book)) {
            converted = await _service.convert(
              fileName: book.name,
              input: book.bytes,
              outputFormat: _localOutput,
              optimizeImages: _optimizeImages,
              imageMaxSide: _imageMaxSide,
              grayscaleImages: _grayscaleImages,
              atkinsonDither: _atkinsonDither,
              jpegQuality: _jpegQuality.round(),
              txtEncoding: _txtEncoding,
              txtLineMode: _txtLineMode,
              paragraphDetection: _paragraphDetection,
              splitChapters: _splitChapters,
              splitTargetKb: _splitTargetKb,
            );
          } else {
            throw FormatException(_t('Для этого файла или формата требуется подключить нативный сервер.', 'This file or format requires a connected native server.'));
          }
          String? savedPath;
          if (outputFolder != null) {
            try {
              final savedName = await _batchOutputService.saveFile(
                fileName: converted.fileName,
                bytes: converted.bytes,
                mimeType: converted.mimeType,
              );
              if (savedName != null) savedPath = '$outputFolder/$savedName';
            } catch (error) {
              // A revoked SAF grant invalidates the batch destination for every remaining book.
              outputFolder = null;
              _messages.add(_t('Не удалось сохранить ${converted.fileName} в выбранную папку: $error. Откройте диалог сохранения файла.', 'Could not save ${converted.fileName} to the selected folder: $error. The file save dialog will open.'));
              final savedUri = await FilePicker.saveFile(
                fileName: converted.fileName,
                bytes: converted.bytes,
                mimeType: converted.mimeType,
              );
              savedPath = savedUri?.toString();
            }
          } else {
            final savedUri = await FilePicker.saveFile(
              fileName: converted.fileName,
              bytes: converted.bytes,
              mimeType: converted.mimeType,
            );
            savedPath = savedUri?.toString();
          }
          message = savedPath == null
              ? _t('${book.name}: сохранение отменено.', '${book.name}: saving was cancelled.')
              : _t('${book.name} → $savedPath: готово.', '${book.name} → $savedPath: complete.');
        } on FormatException catch (error) {
          message = '${book.name}: ${error.message}';
        } catch (error) {
          message = _t('${book.name}: ошибка конвертации или сохранения: $error', '${book.name}: conversion or save failed: $error');
        }
        _messages.add(message);
        if (mounted) setState(() {});
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  bool _canAnalyzeOffline(SelectedBook book) {
    final rawExtension = _extensionOf(book.name);
    final extension = rawExtension == '.kepub.epub' || rawExtension == '.kepub'
        ? 'kepub'
        : rawExtension == '.fb3.zip'
            ? 'fb3zip'
            : rawExtension.replaceFirst('.', '');
    return ConversionService.supportedInputs.contains(extension);
  }

  Future<void> _previewSelectedBook() async {
    if (_previewBusy || _busy || _books.isEmpty) return;
    final book = _books.first;
    final extension = _extensionOf(book.name);
    final canUseServer = _serverCapabilities != null &&
        _serverCapabilities!.inputExtensions.contains(extension);
    final canUseOffline = _canAnalyzeOffline(book);
    if (!canUseServer && !canUseOffline) {
      _showMessage(_t('Для анализа этого формата подключите нативный сервер.', 'Connect a native server to analyze this format.'));
      return;
    }
    setState(() { _previewBusy = true; _chapterPreview = null; });
    try {
      final report = canUseServer
          ? await _apiService.previewChapterSplit(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: book.bytes,
              options: _serverOptions(),
            )
          : await _service.analyzeStructure(
              fileName: book.name,
              input: book.bytes,
              targetKb: _splitTargetKb,
              longSectionThresholdWords: _longSectionThresholdWords,
            );
      if (mounted) setState(() => _chapterPreview = report);
    } catch (error) {
      if (mounted) setState(() => _messages.add(_t('Предпросмотр структуры: $error', 'Structure preview: $error')));
    } finally {
      if (mounted) setState(() => _previewBusy = false);
    }
  }

  Future<void> _auditSelectedEpub() async {
    if (_epubBusy || _busy) return;
    final book = _books.firstWhere(
      (item) => item.name.toLowerCase().endsWith('.epub') || item.name.toLowerCase().endsWith('.kepub'),
      orElse: () => throw FormatException(_t('Выберите EPUB-файл.', 'Select an EPUB file.')),
    );
    setState(() { _epubBusy = true; _epubAudit = null; _epubRepairChoices.clear(); });
    try {
      final report = _serverCapabilities == null
          ? await _service.auditEpub(fileName: book.name, input: book.bytes)
          : await _apiService.auditEpub(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: book.bytes,
            );
      if (mounted) setState(() => _epubAudit = report);
    } catch (error) {
      if (mounted) setState(() => _messages.add(_t('Проверка EPUB: $error', 'EPUB audit: $error')));
    } finally {
      if (mounted) setState(() => _epubBusy = false);
    }
  }

  Future<void> _repairSelectedEpub() async {
    if (_epubBusy || _busy) return;
    final book = _books.firstWhere(
      (item) => item.name.toLowerCase().endsWith('.epub') || item.name.toLowerCase().endsWith('.kepub'),
      orElse: () => throw FormatException(_t('Выберите EPUB-файл.', 'Select an EPUB file.')),
    );
    final offline = _serverCapabilities == null;
    setState(() => _epubBusy = true);
    try {
      final ambiguous = (_epubAudit?['ambiguous_repairs'] as List?) ?? const [];
      final approvals = <Map<String, Object?>>[];
      for (var index = 0; index < ambiguous.length; index++) {
        final issue = ambiguous[index];
        final candidate = _epubRepairChoices['$index'];
        if (issue is! Map || candidate == null) continue;
        approvals.add({
          'source': issue['source'],
          'target': issue['target'],
          'kind': issue['kind'],
          'attribute': issue['attribute'],
          'body_index': issue['body_index'],
          'candidate': candidate,
        });
      }
      final repaired = offline
          ? await _service.repairEpub(
              fileName: book.name,
              input: book.bytes,
              approvals: approvals,
            )
          : await _apiService.repairEpub(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: book.bytes,
              approvals: approvals,
            );
      final savedPath = await FilePicker.saveFile(
        fileName: repaired.fileName,
        bytes: repaired.bytes,
        mimeType: repaired.mimeType,
      );
      final report = offline
          ? await _service.auditEpub(fileName: repaired.fileName, input: repaired.bytes)
          : await _apiService.verifyEpub(
              baseUrl: _serverUrlController.text.trim(),
              fileName: repaired.fileName,
              input: repaired.bytes,
            );
      if (mounted) {
        setState(() {
          _epubAudit = report;
          _epubRepairChoices.clear();
          _messages.add(savedPath == null
              ? _t('EPUB исправлен и проверен, но сохранение отменено.', 'The EPUB was repaired and verified, but saving was cancelled.')
              : _t('EPUB исправлен и повторно проверен: ${repaired.fileName}', 'EPUB repaired and re-audited: ${repaired.fileName}'));
        });
      }
    } catch (error) {
      if (mounted) setState(() => _messages.add(_t('Исправление EPUB: $error', 'EPUB repair: $error')));
    } finally {
      if (mounted) setState(() => _epubBusy = false);
    }
  }

  bool get _canRepairAuditedEpub {
    final unique = (_epubAudit?['unique_repairs'] as List?) ?? const [];
    return unique.isNotEmpty || _epubRepairChoices.isNotEmpty;
  }

  Widget _buildEpubAuditReport() {
    final report = _epubAudit ?? const <String, dynamic>{};
    final navigation = report['navigation'] is Map
        ? Map<String, dynamic>.from(report['navigation'] as Map)
        : <String, dynamic>{};
    int count(Object? value) => value is List ? value.length : value is num ? value.toInt() : 0;
    final issues = (navigation['issues'] as List?) ?? const [];
    final resourceMissing = count(report['missing']);
    final manifestMissing = count(report['missing_manifest']);
    final spineMissing = count(report['missing_spine']);
    final unique = count(report['unique_repairs']);
    final ambiguous = count(report['ambiguous_repairs']);
    final navMissing = count(navigation['missing_fragments']);
    final duplicateIds = count(navigation['duplicate_ids']);
    final orphanNotes = count(navigation['orphan_footnotes']);
    final missingBacklinks = count(navigation['missing_backlinks']);
    final brokenBacklinks = count(navigation['broken_backlinks']);
    final navHealthy = navigation['healthy'] == true;
    final offlineAudit = report['analysis_mode'] == 'offline_flutter';
    Widget metric(String value, String label) => Expanded(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(value, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 17)),
        Text(label, style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, fontSize: 11)),
      ]),
    );
    return Card(
      margin: const EdgeInsets.symmetric(vertical: 10),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Icon(
              resourceMissing == 0 && manifestMissing == 0 && spineMissing == 0 && (navigation.isEmpty || navHealthy)
                  ? Icons.verified_outlined
                  : Icons.warning_amber_rounded,
              color: resourceMissing == 0 && manifestMissing == 0 && (navigation.isEmpty || navHealthy)
                  ? const Color(0xFFA8E063)
                  : Colors.orangeAccent,
            ),
            const SizedBox(width: 8),
            Expanded(child: Text(_t('Результат проверки EPUB', 'EPUB audit result'), style: const TextStyle(fontWeight: FontWeight.w700))),
          ]),
          const SizedBox(height: 10),
          Row(children: [
            metric('$resourceMissing', _t('битых ресурсов', 'broken resources')),
            metric('$manifestMissing', _t('отсутствует в manifest', 'missing from manifest')),
            metric('$unique', _t('однозначных исправлений', 'unique repair suggestions')),
          ]),
          const Divider(height: 20),
          if (offlineAudit) ...[
            Text(
              report['offline_scope']?.toString() ?? _t('Выполнена ограниченная офлайн-проверка.', 'A limited offline audit was performed.'),
              style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, fontSize: 12),
            ),
            const SizedBox(height: 8),
            Row(children: [
              metric('${navigation['internal_links'] ?? 0}', _t(_t('внутренних ссылок', 'internal links'), 'internal links')),
              metric('${navigation['footnotes'] ?? 0}', _t(_t('сносок', 'footnotes'), 'footnotes')),
              metric('${navigation['note_backlinks'] ?? 0}', _t(_t('обратных ссылок', 'backlinks'), 'backlinks')),
            ]),
            const SizedBox(height: 8),
            Wrap(spacing: 8, runSpacing: 6, children: [
              _auditBadge(_t('Проблемы spine: $spineMissing', 'Spine issues: $spineMissing'), spineMissing == 0),
              _auditBadge(_t(_t('Битые фрагменты: $navMissing', 'Broken fragments: $navMissing'), 'Broken fragments: $navMissing'), navMissing == 0),
              _auditBadge(_t(_t('Дубли ID: $duplicateIds', 'Duplicate IDs: $duplicateIds'), 'Duplicate IDs: $duplicateIds'), duplicateIds == 0),
              _auditBadge(_t(_t('Сиротские сноски: $orphanNotes', 'Orphaned footnotes: $orphanNotes'), 'Orphaned footnotes: $orphanNotes'), orphanNotes == 0),
              _auditBadge(_t(_t('Нет обратных ссылок: $missingBacklinks', 'Missing backlinks: $missingBacklinks'), 'Missing backlinks: $missingBacklinks'), missingBacklinks == 0),
            ]),
          ]
          else ...[
            Text(_t('Навигация и сноски', 'Navigation and footnotes'), style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 8),
            Row(children: [
              metric('${navigation['internal_links'] ?? 0}', _t('внутренних ссылок', 'internal links')),
              metric('${navigation['footnotes'] ?? 0}', _t('сносок', 'footnotes')),
              metric('${navigation['note_backlinks'] ?? 0}', _t('обратных ссылок', 'backlinks')),
            ]),
            const SizedBox(height: 8),
            Wrap(spacing: 8, runSpacing: 6, children: [
              _auditBadge(_t('Битые фрагменты: $navMissing', 'Broken fragments: $navMissing'), navMissing == 0),
              _auditBadge(_t('Дубли ID: $duplicateIds', 'Duplicate IDs: $duplicateIds'), duplicateIds == 0),
              _auditBadge(_t('Сиротские сноски: $orphanNotes', 'Orphaned footnotes: $orphanNotes'), orphanNotes == 0),
              _auditBadge(_t('Нет обратных ссылок: $missingBacklinks', 'Missing backlinks: $missingBacklinks'), missingBacklinks == 0),
              _auditBadge(_t('Ошибочные обратные ссылки: $brokenBacklinks', 'Invalid backlinks: $brokenBacklinks'), brokenBacklinks == 0),
              _auditBadge(_t('Неоднозначные ресурсы: $ambiguous', 'Ambiguous resources: $ambiguous'), ambiguous == 0),
            ]),
          ],
          if (issues.isNotEmpty) ...[
            const Divider(height: 20),
            Text(_t('Проблемы навигации', 'Navigation issues'), style: const TextStyle(fontWeight: FontWeight.w600)),
            ...issues.take(12).map((issue) {
              if (issue is! Map) return const SizedBox.shrink();
              return Padding(
                padding: const EdgeInsets.only(top: 5),
                child: Text(
                  '• ${issue['kind'] ?? 'issue'}: ${issue['message'] ?? issue['target'] ?? ''}',
                  style: const TextStyle(color: Colors.orangeAccent, fontSize: 12),
                ),
              );
            }),
            if (issues.length > 12)
              Text(_t('И ещё ${issues.length - 12} проблем…', 'And ${issues.length - 12} more issues…'), style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, fontSize: 11)),
          ],
          ExpansionTile(
            tilePadding: EdgeInsets.zero,
            title: Text(_t('Полный JSON-отчёт', 'Full JSON report')),
            children: [
              SelectableText(const JsonEncoder.withIndent('  ').convert(report)),
            ],
          ),
        ]),
      ),
    );
  }

  Widget _auditBadge(String label, bool healthy) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 6),
    decoration: BoxDecoration(
      borderRadius: BorderRadius.circular(14),
      color: healthy ? const Color(0x1FA8E063) : const Color(0x1FFFAB40),
    ),
    child: Text(label, style: TextStyle(
      fontSize: 11,
      color: healthy ? const Color(0xFFA8E063) : Colors.orangeAccent,
    )),
  );

  Widget _buildChapterPreview() {
    final report = _chapterPreview;
    if (report == null) return const SizedBox.shrink();
    final chapters = (report['proposed_splits'] as List?) ?? const [];
    final longSections = (report['long_sections'] as List?) ?? const [];
    final targetKb = report['target_kb'];
    Widget metric(String value, String label) => Expanded(
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Text(value, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
        Text(label, style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, fontSize: 11)),
      ]),
    );
    return Card(
      margin: const EdgeInsets.only(top: 10),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(_t('Результат анализа', 'Analysis result'), style: Theme.of(context).textTheme.titleSmall),
          if (report['analysis_mode'] == 'offline_flutter')
            Text(_t('Локальный анализатор Flutter · без отправки файла на сервер', 'Local Flutter analyzer · file is not uploaded to a server'), style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, fontSize: 11)),
          const SizedBox(height: 8),
          Row(children: [
            metric('${report['chapter_count'] ?? chapters.length}', _t('разделов', 'sections')),
            metric(targetKb == null ? '—' : (_useEnglish ? '$targetKb KB' : '$targetKb КБ'), _t('целевой размер', 'target size')),
            metric('${longSections.length}', _t('длинных разделов', 'long sections')),
          ]),
          const SizedBox(height: 8),
          Text(_useEnglish ? 'Words: ${report['word_count'] ?? '—'} · Paragraphs: ${report['paragraph_count'] ?? '—'} · Top-level headings: ${report['top_level_heading_count'] ?? '—'} · Resources: ${report['asset_count'] ?? '—'} · Links: ${report['link_count'] ?? '—'}' : 'Слов: ${report['word_count'] ?? '—'} · Абзацев: ${report['paragraph_count'] ?? '—'} · Заголовков верхнего уровня: ${report['top_level_heading_count'] ?? '—'} · Ресурсов: ${report['asset_count'] ?? '—'} · Ссылок: ${report['link_count'] ?? '—'}', style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, fontSize: 11)),
          const Divider(height: 20),
          if (chapters.isEmpty)
            Text(_t('Заголовки для разделения не найдены.', 'No split headings found.'), style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant))
          else
            ...chapters.asMap().entries.map((entry) {
              final item = entry.value;
              if (item is! Map) return const SizedBox.shrink();
              final title = item['title'] is String && (item['title'] as String).isNotEmpty
                  ? item['title'] as String
                  : _t('Раздел ${entry.key + 1}', 'Section ${entry.key + 1}');
              final kb = item['estimated_kb'] is num
                  ? (item['estimated_kb'] as num).toStringAsFixed(1)
                  : item['estimated_text_bytes'] is num
                      ? ((item['estimated_text_bytes'] as num) / 1024).toStringAsFixed(1)
                      : '—';
              final words = item['words'] is num ? item['words'].toString() : '—';
              final first = item['first_node_index'];
              final last = item['last_node_index'];
              final boundary = first is num && last is num
                  ? _t('Узлы ${first + 1}–${last + 1}', 'Nodes ${first + 1}–${last + 1}')
                  : _t('Граница главы по заголовку', 'Chapter boundary by heading');
              final oversized = item['exceeds_target'] == true || item['exceeds_long_section_threshold'] == true;
              return ListTile(
                dense: true,
                contentPadding: EdgeInsets.zero,
                leading: CircleAvatar(
                  radius: 15,
                  child: Text('${entry.key + 1}', style: const TextStyle(fontSize: 12)),
                ),
                title: Text(title, maxLines: 2, overflow: TextOverflow.ellipsis),
                subtitle: Text(_useEnglish ? '$boundary · $kb KB · $words words' : '$boundary · $kb КБ · $words слов'),
                trailing: oversized
                    ? Tooltip(message: _t('Превышает целевой размер или порог слов', 'Exceeds target size or word threshold'), child: const Icon(Icons.warning_amber_rounded, color: Colors.orangeAccent))
                    : const Icon(Icons.check_circle_outline, color: Color(0xFFA8E063)),
              );
            }),
          if ((report['warnings'] as List?)?.isNotEmpty == true) ...[
            const Divider(height: 20),
            ...((report['warnings'] as List).whereType<String>().map((warning) => Padding(
              padding: const EdgeInsets.only(bottom: 4),
              child: Text('• $warning', style: const TextStyle(color: Colors.orangeAccent, fontSize: 12)),
            ))),
          ],
          if (longSections.isNotEmpty) ...[
            const Divider(height: 20),
            Text(_t('Длинные разделы', 'Long sections'), style: const TextStyle(fontWeight: FontWeight.w600)),
            ...longSections.map((item) {
              if (item is! Map) return const SizedBox.shrink();
              final title = item['title'] ?? _t('Без названия', 'Untitled');
              final kb = item['estimated_kb'] is num ? item['estimated_kb'] : '—';
              return Padding(
                padding: const EdgeInsets.only(top: 5),
                child: Text(_useEnglish ? '• $title — $kb KB' : '• $title — $kb КБ', style: const TextStyle(color: Colors.orangeAccent)),
              );
            }),
          ],
        ]),
      ),
    );
  }

  Widget _buildServerCard() => Card(
    child: ExpansionTile(
      initiallyExpanded: false,
      title: Text(_t('Сервер конвертации Desktop', 'Desktop conversion server')),
      subtitle: Text(_serverCapabilities == null ? ((_serverStatus == 'Не подключён' || _serverStatus == 'Not connected') ? _t('Не подключён', 'Not connected') : _serverStatus) : (_useEnglish ? 'Connected · ${_serverCapabilities!.outputFormats.length} formats · ${_serverCapabilities!.availableBackends.length} engines' : 'Подключён · ${_serverCapabilities!.outputFormats.length} форматов · ${_serverCapabilities!.availableBackends.length} движков')),
      childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
      children: [
        Align(
          alignment: Alignment.centerLeft,
          child: Text(_t('Подключите собственный EInkXT сервер для полного каталога форматов и расширенных параметров. При серверной конвертации исходные книги отправляются на указанный адрес — используйте только доверенный сервер.', 'Connect your own EInkXT server for the full format catalog and advanced options. During server conversion, source books are sent to the configured address — use a server you trust.')),
        ),
        const SizedBox(height: 10),
        TextField(
          controller: _serverUrlController,
          enabled: !_busy && !_serverBusy,
          keyboardType: TextInputType.url,
          decoration: InputDecoration(
            labelText: _t('URL сервера', 'Server URL'),
            hintText: 'https://converter.example.com',
            border: const OutlineInputBorder(),
          ),
        ),
        const SizedBox(height: 8),
        Row(children: [
          Expanded(child: FilledButton(
            onPressed: _busy || _serverBusy ? null : _connectServer,
            child: Text(_serverBusy ? _t('Подключение…', 'Connecting…') : _t('Подключить', 'Connect')),
          )),
          if (_serverCapabilities != null) ...[
            const SizedBox(width: 8),
            OutlinedButton(
              onPressed: _busy || _serverBusy ? null : _disconnectServer,
              child: Text(_t('Отключить', 'Disconnect')),
            ),
          ],
        ]),
        const SizedBox(height: 6),
        Align(
          alignment: Alignment.centerLeft,
          child: Text((_serverStatus == 'Не подключён' || _serverStatus == 'Not connected') ? _t('Не подключён', 'Not connected') : _serverStatus, style: TextStyle(color: _serverCapabilities == null ? Theme.of(context).colorScheme.onSurfaceVariant : const Color(0xFFA8E063))),
        ),
        if (_serverCapabilities != null && _serverCapabilities!.availableBackends.length > 1)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 8),
            child: DropdownButtonFormField<String>(
              key: ValueKey(_serverBackend),
              initialValue: _serverBackend,
              decoration: InputDecoration(
                labelText: _t('Движок конвертации', 'Conversion engine'),
                border: const OutlineInputBorder(),
              ),
              items: [
                if (_serverCapabilities!.availableBackends.contains('native'))
                  const DropdownMenuItem(value: 'native', child: Text('EInkXT Native')),
                if (_serverCapabilities!.availableBackends.contains('calibre'))
                  const DropdownMenuItem(value: 'calibre', child: Text('Calibre')),
                if (_serverCapabilities!.availableBackends.contains('auto'))
                  DropdownMenuItem(value: 'auto', child: Text(_t('Авто (сначала Native)', 'Auto (Native first)'))),
              ],
              onChanged: _busy ? null : (value) {
                if (value == null) return;
                setState(() => _serverBackend = value);
                _saveConversionSettings();
              },
            ),
          ),
        if (_serverCapabilities != null)
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(_t('Предпочитать серверную конвертацию', 'Prefer server conversion')),
            subtitle: Text(_t('При выключении локальные форматы обрабатываются на устройстве.', 'When disabled, supported formats are processed locally on the device.')),
            value: _preferServer,
            onChanged: _busy ? null : (value) => setState(() => _preferServer = value),
          ),
        Align(
          alignment: Alignment.centerLeft,
          child: Text(_t('Для публичных адресов используйте HTTPS. HTTP разрешён только для localhost и частных адресов локальной сети.', 'Use HTTPS for public addresses. HTTP is allowed only for localhost and private local-network addresses.'), style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, fontSize: 11)),
        ),
      ],
    ),
  );

  Widget _optionDropdown(
    String label,
    String value,
    Map<String, String> options,
    ValueChanged<String> onChanged,
  ) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 6),
    child: DropdownButtonFormField<String>(
      initialValue: value,
      isExpanded: true,
      decoration: InputDecoration(labelText: label),
      items: options.entries.map((entry) => DropdownMenuItem(value: entry.key, child: Text(entry.value))).toList(),
      onChanged: _busy ? null : (next) { if (next != null) onChanged(next); },
    ),
  );

  void _showMessage(String message) {
    if (mounted) setState(() => _messages.add(message));
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _serverUrlController.dispose();
    _apiKeyController.dispose();
    _apiService.close();
    super.dispose();
  }

  Widget _buildConverterPage(BuildContext context) {
    final selectedProfile = _profiles.firstWhere((profile) => profile.id == _profile);
    return ListView(
          padding: const EdgeInsets.fromLTRB(18, 12, 18, 28),
          children: [
            Text(_t('Конвертация книг прямо на устройстве', 'Convert books on your device'),
              style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
            const SizedBox(height: 8),
            Text(_t('Нативный интерфейс Flutter. Офлайн-конвертация доступна на устройстве; подключение к собственному серверу открывает расширенные форматы Desktop.', 'Native Flutter interface. Offline conversion runs on-device; connect your own server to unlock the extended Desktop format catalog.'),
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
            const SizedBox(height: 22),
            Row(children: [
              Expanded(child: OutlinedButton.icon(
                onPressed: _busy ? null : _pickBooks,
                icon: const Icon(Icons.add_to_drive_outlined),
                label: Padding(padding: const EdgeInsets.symmetric(vertical: 15), child: Text(_t('Выбрать книги', 'Add books'))),
              )),
              const SizedBox(width: 8),
              OutlinedButton.icon(
                onPressed: _busy ? null : _pickFolder,
                icon: const Icon(Icons.folder_open_outlined),
                label: Text(_t('Папка', 'Folder')),
              ),
            ]),
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(
                _t(
                  'Для выбора папки откройте нужную существующую подпапку и нажмите «Использовать эту папку». Android блокирует выбор корня внутренней памяти, корня Downloads и системных каталогов.',
                  'Open the existing subfolder you want and tap “Use this folder”. Android blocks selecting the internal-storage root, the Downloads root and protected system folders.',
                ),
                style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant),
              ),
            ),
            const SizedBox(height: 12),
            if (_books.isEmpty)
              Card(child: Padding(
                padding: const EdgeInsets.all(22),
                child: Text(_t('Файлы ещё не выбраны. Офлайн: TXT, Markdown, FB2/FB2.zip/FBZ, FB3/FB3.zip, EPUB/KEPUB, RTF, DOCX, ODT, HTML/XHTML (импорт и экспорт). Подключите сервер для PDF, MOBI/AZW и других расширенных форматов Desktop.', 'No files selected. Offline: TXT, Markdown, FB2/FB2.zip/FBZ, FB3/FB3.zip, EPUB/KEPUB, RTF, DOCX, ODT and HTML/XHTML import/export. Connect a server for PDF, MOBI/AZW and other extended Desktop formats.')),
              ))
            else ...[
              Row(
                children: [
                  Expanded(child: Text(_t('Выбрано книг: ${_books.length}', 'Books selected: ${_books.length}'),
                    style: Theme.of(context).textTheme.titleSmall)),
                  TextButton.icon(
                    onPressed: _busy ? null : () => setState(() {
                      _books.clear();
                      _messages.clear();
                    }),
                    icon: const Icon(Icons.delete_sweep_outlined, size: 18),
                    label: Text(_t('Очистить', 'Clear')),
                  ),
                ],
              ),
              ..._books.asMap().entries.map((entry) {
                final index = entry.key;
                final book = entry.value;
                return Card(child: ListTile(
                  leading: const Icon(Icons.menu_book_outlined),
                  title: Text(book.name, maxLines: 2, overflow: TextOverflow.ellipsis),
                  subtitle: Text(_useEnglish ? '${(book.bytes.length / 1024).toStringAsFixed(1)} KB' : '${(book.bytes.length / 1024).toStringAsFixed(1)} КБ'),
                  trailing: IconButton(
                    tooltip: _useEnglish ? 'Remove ${book.name}' : _t('Удалить ${book.name}', 'Remove ${book.name}'),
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
                Text(_t('Профиль устройства', 'Reader profile'), style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 8),
                DropdownButtonFormField<String>(
                  initialValue: _preset,
                  isExpanded: true,
                  decoration: InputDecoration(labelText: _t('Пресет обработки', 'Processing preset')),
                  items: [
                    DropdownMenuItem(value: 'balanced', child: Text(_t('Сбалансированный', 'Balanced'))),
                    const DropdownMenuItem(value: 'eink_x4', child: Text('E-Ink X4 / X4 Pro')),
                    const DropdownMenuItem(value: 'xteink_x3', child: Text('Xteink X3')),
                    DropdownMenuItem(value: 'archive', child: Text(_t('Архив', 'Archive'))),
                    DropdownMenuItem(value: 'compact', child: Text(_t('Компактный', 'Compact'))),
                  ],
                  onChanged: _busy ? null : (value) => _applyPreset(value ?? 'balanced'),
                ),
                const SizedBox(height: 8),
                DropdownButtonFormField<String>(
                  initialValue: _profile,
                  isExpanded: true,
                  items: _profiles.map((profile) => DropdownMenuItem(
                    value: profile.id, child: Text(_readerProfileName(profile)),
                  )).toList(),
                  onChanged: _busy ? null : (value) => setState(() {
                    _profile = value ?? 'generic';
                    if (_profile != 'custom') {
                      _optimizeImages = selectedProfileFor(_profile).optimizeImages;
                      _jpegQuality = selectedProfileFor(_profile).jpegQuality.toDouble();
                      _imageMaxSide = selectedProfileFor(_profile).maxImageSide;
                      _grayscaleImages = false;
                      _atkinsonDither = false;
                    }
                  }),
                ),
                const SizedBox(height: 6),
                Text(_t('Экран: ${selectedProfile.screen}', 'Screen: ${selectedProfile.screen}'), style: Theme.of(context).textTheme.bodySmall),
                if (_profile == 'custom') ...[
                  Text(_t('Максимальная сторона изображения: $_imageMaxSide px', 'Maximum image side: $_imageMaxSide px')),
                  Slider(
                    value: _imageMaxSide.toDouble().clamp(64, 10000),
                    min: 64,
                    max: 10000,
                    divisions: 248,
                    onChanged: _busy ? null : (value) => setState(() => _imageMaxSide = value.round()),
                  ),
                ],
                const SizedBox(height: 4),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(_t('Подготавливать изображения для устройства', 'Optimize images for the device')),
                  subtitle: Text(_imageMaxSide > 0
                      ? _t('Ограничение максимальной стороны: $_imageMaxSide px', 'Maximum image side: $_imageMaxSide px')
                      : _t('Без ограничения размера; можно сжать JPEG', 'No size limit; JPEG compression can still be applied')),
                  value: _optimizeImages,
                  onChanged: _busy ? null : (value) => setState(() => _optimizeImages = value),
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(_t('Преобразовать изображения в оттенки серого', 'Convert images to grayscale')),
                  subtitle: Text(_t('Для статичных PNG/JPEG; GIF, WebP и APNG сохраняются без изменений.', 'For static PNG/JPEG; GIF, WebP and APNG remain unchanged.')),
                  value: _grayscaleImages,
                  onChanged: _busy || !_optimizeImages
                      ? null
                      : (value) => setState(() => _grayscaleImages = value),
                ),
                if (_grayscaleImages && _optimizeImages)
                  SwitchListTile(
                    contentPadding: EdgeInsets.zero,
                    title: Text(_t('Дизеринг Atkinson (16 уровней)', 'Atkinson dithering (16 levels)')),
                    value: _atkinsonDither,
                    onChanged: _busy ? null : (value) => setState(() => _atkinsonDither = value),
                  ),
                if (_optimizeImages)
                  Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(_useEnglish ? 'JPEG quality: ${_jpegQuality.round()}' : _t('Качество JPEG: ${_jpegQuality.round()}', 'JPEG quality: ${_jpegQuality.round()}')),
                    Slider(
                      value: _jpegQuality,
                      min: 1,
                      max: 100,
                      divisions: 99,
                      label: _jpegQuality.round().toString(),
                      onChanged: _busy ? null : (value) => setState(() => _jpegQuality = value),
                    ),
                  ]),
                const SizedBox(height: 18),
                 ExpansionTile(
                   tilePadding: EdgeInsets.zero,
                   title: Text(_t('Расширенные параметры Desktop', 'Advanced Desktop options')),
                   subtitle: Text(_t('Структура, сохранение ресурсов, EPUB и текстовые параметры', 'Structure, resource preservation, EPUB and text options')),
                   children: [
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Очистка и нормализация', 'Cleanup and normalization')), value: _cleanup, onChanged: _busy ? null : (v) => setState(() => _cleanup = v)),
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Исправление однозначных ресурсов EPUB', 'Repair uniquely identifiable EPUB resources')), value: _repairResources, onChanged: _busy ? null : (v) => setState(() => _repairResources = v)),
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Перестроить оглавление', 'Rebuild table of contents')), value: _rebuildToc, onChanged: _busy ? null : (v) => setState(() => _rebuildToc = v)),
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять метаданные', 'Preserve metadata')), value: _preserveMetadata, onChanged: _busy ? null : (v) => setState(() => _preserveMetadata = v)),
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять стили', 'Preserve stylesheets')), value: _preserveStyles, onChanged: _busy ? null : (v) => setState(() => _preserveStyles = v)),
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять внутренние ссылки', 'Preserve internal links')), value: _preserveInternalLinks, onChanged: _busy ? null : (v) => setState(() => _preserveInternalLinks = v)),
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять сноски', 'Preserve footnotes')), value: _preserveFootnotes, onChanged: _busy ? null : (v) => setState(() => _preserveFootnotes = v)),
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять обложку', 'Preserve cover')), value: _preserveCover, onChanged: _busy ? null : (v) => setState(() => _preserveCover = v)),
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Встраивать шрифты', 'Embed fonts')), value: _embedFonts, onChanged: _busy ? null : (v) => setState(() => _embedFonts = v)),
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Разделять длинные главы', 'Split long chapters')), value: _splitChapters, onChanged: _busy ? null : (v) => setState(() => _splitChapters = v)),
                     if (_splitChapters) Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                       Text(_t('Целевой размер раздела: $_splitTargetKb КБ', 'Target section size: $_splitTargetKb KB')),
                       Slider(value: _splitTargetKb.toDouble(), min: 1, max: 5000, divisions: 499, onChanged: _busy ? null : (v) => setState(() => _splitTargetKb = v.round())),
                     ]),
                     SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Предлагать места разделения длинных глав', 'Suggest long-chapter split points')), value: _suggestChapterSplits, onChanged: _busy ? null : (v) => setState(() => _suggestChapterSplits = v)),
                     Text(_t('Порог длинной главы: $_longSectionThresholdWords слов', 'Long chapter threshold: $_longSectionThresholdWords words')),
                     Slider(value: _longSectionThresholdWords.toDouble(), min: 100, max: 100000, divisions: 999, onChanged: _busy ? null : (v) => setState(() => _longSectionThresholdWords = v.round())),
                     _optionDropdown(_t('Сжатие EPUB', 'EPUB compression'), _outputCompression, {'standard': _t('Стандартное', 'Standard'), 'maximum': _t('Максимальное', 'Maximum'), 'fast': _t('Быстрое', 'Fast')}, (v) => setState(() => _outputCompression = v)),
                     _optionDropdown(_t('Обнаружение абзацев', 'Paragraph detection'), _paragraphDetection, {'auto': _t('Автоматически', 'Automatic'), 'blank-lines': _t('По пустым строкам', 'By blank lines'), 'single-line': _t('Каждая строка', 'Every line'), 'none': _t('Без преобразования', 'No transformation')}, (v) => setState(() => _paragraphDetection = v)),
                     _optionDropdown(_t('Кодировка TXT/Markdown', 'TXT/Markdown encoding'), _txtEncoding, {'auto': _t('Авто', 'Auto'), 'utf-8': 'UTF-8', 'utf-8-sig': 'UTF-8 BOM', 'cp1251': 'Windows-1251', 'cp1252': 'Windows-1252', 'latin-1': 'Latin-1', 'utf-16': 'UTF-16', 'utf-16-le': 'UTF-16 LE', 'utf-16-be': 'UTF-16 BE', 'utf-32': 'UTF-32', 'utf-32-le': 'UTF-32 LE', 'utf-32-be': 'UTF-32 BE'}, (v) => setState(() => _txtEncoding = v)),
                     _optionDropdown(_t('Интерпретация строк TXT', 'TXT line handling'), _txtLineMode, {'paragraphs': _t('Абзацы', 'Paragraphs'), 'lines': _t('Отдельные строки', 'Separate lines')}, (v) => setState(() => _txtLineMode = v)),
                     _optionDropdown(_t('Размер страницы PDF', 'PDF page size'), _pdfPageSize, {'A4': 'A4', 'A5': 'A5', 'A6': 'A6', 'LETTER': 'Letter', 'LEGAL': 'Legal'}, (v) => setState(() => _pdfPageSize = v)),
                     if (_books.isNotEmpty) ...[
                       const SizedBox(height: 8),
                       OutlinedButton.icon(
                         onPressed: _previewBusy || _busy ? null : _previewSelectedBook,
                         icon: const Icon(Icons.preview_outlined),
                         label: Text(_previewBusy ? _t('Анализ структуры…', 'Analyzing structure…') : _t('Предпросмотр структуры и разделения глав', 'Preview structure and chapter splitting')),
                       ),
                       if (_chapterPreview != null) _buildChapterPreview(),
                     ],
                     Padding(padding: const EdgeInsets.only(top: 8), child: Text(_t('Большинство расширенных параметров применяется через нативный сервер. Офлайн-режим также поддерживает выбранные кодировки TXT/Markdown и режимы разбиения TXT на абзацы.', 'Most advanced options are applied through the native server. Offline mode also supports selected TXT/Markdown encodings and TXT paragraph handling.'), style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, fontSize: 12))),
                   ],
                 ),
                 const SizedBox(height: 12),
                if (_books.any((book) => book.name.toLowerCase().endsWith('.epub') || book.name.toLowerCase().endsWith('.kepub'))) ...[
                  const SizedBox(height: 12),
                  ExpansionTile(
                    tilePadding: EdgeInsets.zero,
                    title: Text(_t('Аудит и исправление EPUB', 'EPUB audit and repair')),
                    subtitle: Text(_serverCapabilities == null ? _t('Офлайн: ZIP/OPF, ресурсы, ссылки, фрагменты и сноски; исправление путей ресурсов доступно локально. Сервер добавляет расширенные операции.', 'Offline: ZIP/OPF, resources, links, fragments and footnotes; resource path repair is available locally. The server adds advanced operations.') : _t('Ресурсы, внутренние ссылки, фрагменты, сноски и повторная проверка', 'Resources, internal links, fragments, footnotes and re-audit')),
                    children: [
                      Wrap(spacing: 8, runSpacing: 8, children: [
                        OutlinedButton.icon(
                          onPressed: _epubBusy || _busy ? null : _auditSelectedEpub,
                          icon: const Icon(Icons.fact_check_outlined),
                          label: Text(_epubBusy ? _t('Проверка…', 'Checking…') : _t('Проверить EPUB', 'Audit EPUB')),
                        ),
                        FilledButton.tonalIcon(
                          onPressed: _epubBusy || _busy || !_canRepairAuditedEpub ? null : _repairSelectedEpub,
                          icon: const Icon(Icons.build_circle_outlined),
                          label: Text(_t('Исправить и проверить', 'Repair and verify')),
                        ),
                      ]),
                      if (_epubAudit != null) ...[
                        Padding(
                          padding: const EdgeInsets.symmetric(vertical: 10),
                          child: _buildEpubAuditReport(),
                        ),
                        ...(((_epubAudit!['ambiguous_repairs'] as List?) ?? const [])
                          .asMap().entries.map((entry) {
                            final issue = entry.value;
                            if (issue is! Map) return const SizedBox.shrink();
                            final target = issue['target'];
                            final candidates = (issue['candidates'] as List?)?.whereType<String>().toList() ?? const <String>[];
                            if (candidates.isEmpty) return const SizedBox.shrink();
                            final selected = _epubRepairChoices[entry.key.toString()];
                            return Padding(
                              padding: const EdgeInsets.only(bottom: 10),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(_useEnglish ? 'Ambiguous resource: $target' : _t('Неоднозначный ресурс: $target', 'Ambiguous resource: $target')),
                                  const SizedBox(height: 4),
                                  DropdownButtonFormField<String>(
                                    initialValue: candidates.contains(selected) ? selected : null,
                                    decoration: InputDecoration(labelText: _t('Выберите файл ресурса', 'Select resource file'), border: const OutlineInputBorder()),
                                    items: [
                                      DropdownMenuItem<String>(value: '', child: Text(_t('Пропустить', 'Skip'))),
                                      ...candidates.map((candidate) => DropdownMenuItem<String>(value: candidate, child: Text(candidate, overflow: TextOverflow.ellipsis))),
                                    ],
                                    onChanged: _epubBusy || _busy ? null : (value) => setState(() {
                                      if (value == null || value.isEmpty) {
                                        _epubRepairChoices.remove(entry.key.toString());
                                      } else {
                                        _epubRepairChoices[entry.key.toString()] = value;
                                      }
                                    }),
                                  ),
                                ],
                              ),
                            );
                          })),
                      ],
                    ],
                  ),
                ],
                Text(_t('Формат результата', 'Output format'), style: Theme.of(context).textTheme.titleMedium),
                const SizedBox(height: 8),
                DropdownButtonFormField<String>(
                  initialValue: _output,
                  items: _outputItems(),
                  onChanged: _busy ? null : (value) => setState(() => _output = value ?? 'fb2'),
                ),
                const SizedBox(height: 18),
                SizedBox(width: double.infinity, child: FilledButton.icon(
                  onPressed: _books.isEmpty || _busy || !_canConvertAll ? null : _convert,
                  icon: _busy
                    ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                    : const Icon(Icons.transform),
                  label: Text(_busy ? _t('Конвертация…', 'Converting…') : (_serverCapabilities != null && _preferServer ? _t('Конвертировать через сервер', 'Convert using server') : _t('Конвертировать', 'Convert'))),
                )),
                if (_books.length > 1)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      _t('Для пакетной конвертации можно выбрать одну папку вывода; если отменить выбор, появится диалог сохранения для каждого файла.', 'For batch conversion, choose one output folder; if folder selection is cancelled, a save dialog appears for each file.'),
                      style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, fontSize: 12),
                    ),
                  ),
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
            Text(
              _t('Офлайн-движок сохраняет конвертацию без сети. При подключении к нативному серверу Android использует тот же серверный каталог форматов, что и Web/Desktop, включая PDF, RTF, MOBI/AZW, FB3 и KEPUB. KFX появляется только если явно включён на сервере. Поддержка конкретных форматов определяется каталогом возможностей сервера.', 'The offline engine converts books without a network connection. When connected to a native server, Android uses the same server format catalog as Web/Desktop, including PDF, RTF, MOBI/AZW, FB3 and KEPUB. KFX appears only when explicitly enabled on the server. Actual format support is determined by the server capability catalog.'),
              style: TextStyle(color: Theme.of(context).colorScheme.onSurfaceVariant, fontSize: 12),
            ),
          ],
        );
  }

  Widget _buildSettingsPage(BuildContext context) => ListView(
    padding: const EdgeInsets.fromLTRB(18, 12, 18, 28),
    children: [
      Text(_t('Настройки приложения', 'Application settings'),
        style: Theme.of(context).textTheme.headlineSmall?.copyWith(fontWeight: FontWeight.w700)),
      const SizedBox(height: 18),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(_t('Интерфейс', 'Interface'), style: Theme.of(context).textTheme.titleMedium),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              key: ValueKey('language-$_language'),
              initialValue: _language,
              decoration: InputDecoration(labelText: _t('Язык приложения', 'Application language')),
              items: [
                DropdownMenuItem(value: 'system', child: Text(_t('Система', 'System default'))),
                DropdownMenuItem(value: 'ru', child: Text(_t('Русский', 'Russian'))),
                const DropdownMenuItem(value: 'en', child: Text('English')),
              ],
              onChanged: _busy ? null : (value) {
                if (value == null) return;
                setState(() => _language = value);
                _saveConversionSettings();
              },
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              key: ValueKey('theme-$_themeMode'),
              initialValue: _themeMode,
              decoration: InputDecoration(labelText: _t('Тема оформления', 'Appearance')),
              items: [
                DropdownMenuItem(value: 'system', child: Text(_t('Как в системе', 'System default'))),
                DropdownMenuItem(value: 'light', child: Text(_t('Светлая', 'Light'))),
                DropdownMenuItem(value: 'dark', child: Text(_t('Тёмная', 'Dark'))),
              ],
              onChanged: (value) {
                if (value == null) return;
                setState(() => _themeMode = value);
                appThemeMode.value = switch (value) {
                  'light' => ThemeMode.light,
                  'dark' => ThemeMode.dark,
                  _ => ThemeMode.system,
                };
                _saveConversionSettings();
              },
            ),
          ]),
        ),
      ),
      const SizedBox(height: 12),
      _buildServerCard(),
    ],
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: const Row(children: [
        Icon(Icons.menu_book_rounded, color: Color(0xFFA8E063)),
        SizedBox(width: 10),
        Flexible(child: Text('EInkXT Book Converter', overflow: TextOverflow.ellipsis)),
      ]),
    ),
    body: SafeArea(
      child: IndexedStack(
        index: _selectedTab,
        children: [
          _buildConverterPage(context),
          _buildSettingsPage(context),
        ],
      ),
    ),
    bottomNavigationBar: NavigationBar(
      selectedIndex: _selectedTab,
      onDestinationSelected: (index) => setState(() => _selectedTab = index),
      destinations: [
        NavigationDestination(
          icon: const Icon(Icons.swap_horiz_rounded),
          selectedIcon: const Icon(Icons.swap_horiz_rounded),
          label: _t('Конвертер', 'Converter'),
        ),
        NavigationDestination(
          icon: const Icon(Icons.settings_outlined),
          selectedIcon: const Icon(Icons.settings),
          label: _t('Настройки', 'Settings'),
        ),
      ],
    ),
  );
}
