import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:file_picker/file_picker.dart';
import 'package:flutter/services.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'conversion_service.dart';
import 'conversion_error_message.dart';
import 'batch_output_service.dart';
import 'folder_cache_handoff.dart';
import 'folder_import_service.dart';
import 'image_preview_sheet.dart';
import 'metadata_editor_sheet.dart';
import 'native_api_service.dart';
import 'preference_values.dart';
import 'raster_tone.dart';

const MethodChannel _pdfOcrChannel = MethodChannel('einkxt/pdf_ocr');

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
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF5144C7), brightness: Brightness.light),
        useMaterial3: true,
      ),
      darkTheme: ThemeData(
        brightness: Brightness.dark,
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF8C82F2), brightness: Brightness.dark),
        scaffoldBackgroundColor: const Color(0xFF10141C),
        useMaterial3: true,
      ),
      home: const ConverterHome(),
    ),
  );
}

class SelectedBook {
  SelectedBook(this.name, this.bytes, {
    this.displayName,
    this.relativePath,
    this.sourcePath,
    this.sizeBytes,
    String? deduplicationKey,
  }) : deduplicationKey = deduplicationKey ??
           (bytes != null ? bookDeduplicationKey(name, bytes) : 'path:${sourcePath ?? name}');

  final String name;
  final String? displayName;
  final String? relativePath;
  String get relativeOutputDirectory {
    final path = relativePath;
    if (path == null || !path.contains('/')) return '';
    return path.substring(0, path.lastIndexOf('/'));
  }
  String get queueLabel => displayName ?? name;
  final Uint8List? bytes;
  final String? sourcePath;
  final int? sizeBytes;
  /// Computed once when the queue entry is created.
  final String deduplicationKey;

  int get queuedSizeBytes => bytes?.length ?? sizeBytes ?? 0;

  SelectedBook withDeduplicationKey(String value) => SelectedBook(
    name,
    bytes,
    displayName: displayName,
    relativePath: relativePath,
    sourcePath: sourcePath,
    sizeBytes: sizeBytes,
    deduplicationKey: value,
  );

  Future<Uint8List> loadBytes({
    int maxBytes = 128 * 1024 * 1024,
    bool english = true,
  }) async {
    String message(String russian, String englishText) => english ? englishText : russian;
    final cached = bytes;
    if (cached != null) {
      if (cached.length > maxBytes) {
        throw FormatException(message(
          'Выбранная книга превышает лимит 128 МиБ на файл.',
          'The selected book exceeds the 128 MiB per-file limit.',
        ));
      }
      return cached;
    }
    final path = sourcePath;
    if (path == null || path.isEmpty) {
      throw StateError(message(
        'У выбранной книги нет доступного исходного файла.',
        'The selected book has no readable source path.',
      ));
    }
    final file = File(path);
    final int length;
    try {
      length = await file.length();
    } on FileSystemException {
      throw FormatException(message(
        'Исходный файл больше недоступен. Проверьте доступ к нему и добавьте книгу в очередь снова.',
        'The source file is no longer readable. Check file access and add the book to the queue again.',
      ));
    }
    if (length > maxBytes) {
      throw FormatException(message(
        'Выбранная книга превышает лимит 128 МиБ на файл.',
        'The selected book exceeds the 128 MiB per-file limit.',
      ));
    }
    final queuedLength = sizeBytes;
    if (queuedLength != null && length != queuedLength) {
      throw FormatException(message(
        'Файл изменился после добавления в очередь.',
        'The selected book changed after it was added to the queue.',
      ));
    }
    final builder = BytesBuilder(copy: false);
    var total = 0;
    var firstFingerprint = 0x811c9dc5;
    var secondFingerprint = 0x9e3779b9;
    try {
      await for (final chunk in file.openRead()) {
        if (chunk.length > maxBytes - total) {
          throw FormatException(message(
            'Выбранная книга превышает лимит 128 МиБ на файл.',
            'The selected book exceeds the 128 MiB per-file limit.',
          ));
        }
        for (final byte in chunk) {
          firstFingerprint = ((firstFingerprint ^ byte) * 0x01000193) & 0xffffffff;
          secondFingerprint = ((secondFingerprint * 33) ^ (byte + 0x9d)) & 0xffffffff;
        }
        builder.add(chunk);
        total += chunk.length;
      }
    } on FileSystemException {
      throw FormatException(message(
        'Не удалось прочитать исходный файл. Проверьте доступ к нему и добавьте книгу в очередь снова.',
        'Could not read the source file. Check file access and add the book to the queue again.',
      ));
    }
    if (total != length || (queuedLength != null && total != queuedLength)) {
      throw FormatException(message(
        'Файл изменился во время чтения.',
        'The selected book changed while it was being read.',
      ));
    }
    final fingerprint = '${firstFingerprint.toRadixString(16).padLeft(8, '0')}'
        '${secondFingerprint.toRadixString(16).padLeft(8, '0')}';
    final identityName = (relativePath ?? name).toLowerCase();
    final keyPrefix = '$identityName|$total|';
    if (deduplicationKey.startsWith(keyPrefix)) {
      final queuedFingerprint = deduplicationKey.substring(keyPrefix.length);
      if (RegExp(r'^[0-9a-f]{16}$').hasMatch(queuedFingerprint) &&
          queuedFingerprint != fingerprint) {
        throw FormatException(message(
          'Файл изменился после добавления в очередь.',
          'The selected book changed after it was added to the queue.',
        ));
      }
    }
    return builder.takeBytes();
  }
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

String _collisionOutputFileName(String fileName, int index) {
  final lower = fileName.toLowerCase();
  const compoundExtensions = ['.kepub.epub', '.fb2.zip', '.fb3.zip'];
  String? compound;
  for (final candidate in compoundExtensions) {
    if (lower.endsWith(candidate)) {
      compound = candidate;
      break;
    }
  }
  final separator = fileName.lastIndexOf('.');
  final simple = separator > 0 ? fileName.substring(separator) : '';
  final validSimple = simple.length >= 2 && simple.length <= 40 &&
      RegExp(r'^[A-Za-z0-9+-]+$').hasMatch(simple.substring(1));
  final extension = compound == null
      ? (validSimple ? simple : '')
      : fileName.substring(fileName.length - compound.length);
  final stem = extension.isEmpty
      ? fileName
      : fileName.substring(0, fileName.length - extension.length);
  final suffix = '_$index';
  const maxOutputNameLength = 180;
  final maxStemLength = (maxOutputNameLength - extension.length - suffix.length)
      .clamp(1, maxOutputNameLength);
  final bounded = StringBuffer();
  var length = 0;
  for (final rune in stem.runes) {
    final width = rune > 0xffff ? 2 : 1;
    if (length + width > maxStemLength) break;
    bounded.writeCharCode(rune);
    length += width;
  }
  final boundedStem = bounded.toString();
  return '${boundedStem.isEmpty ? 'b' : boundedStem}$suffix$extension';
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
  const ConverterHome({super.key, this.initialBooks = const <SelectedBook>[], this.initialLanguage = 'system'});
  final List<SelectedBook> initialBooks;
  final String initialLanguage;
  @override
  State<ConverterHome> createState() => _ConverterHomeState();
}

class _ConverterHomeState extends State<ConverterHome> with WidgetsBindingObserver {
  final _service = const ConversionService();
  final _batchOutputService = const BatchOutputService();
  final _folderCacheHandoff = const FolderCacheHandoffService();
  final _folderImportService = const FolderImportService();
  final _apiService = NativeApiService();
  final _serverUrlController = TextEditingController();
  final _apiKeyController = TextEditingController();
  static const _settingsChannel = MethodChannel('einkxt/settings');
  static const _directoryChannel = MethodChannel('einkxt/directory');
  final List<SelectedBook> _books = [];
  final Map<SelectedBook, Map<String, Object>> _metadataEdits = {};
  final Map<SelectedBook, Map<String, Object>> _coverEdits = {};
  final Map<SelectedBook, Set<String>> _imageOptimizationEdits = {};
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
  bool _optimizeCoverImages = true;
  bool _optimizeInteriorImages = true;
  bool _grayscaleImages = false;
  ImageProcessingPreset _imagePreset = ImageProcessingPreset.custom;
  int _imageBrightness = 100;
  int _imageContrast = 100;
  int _imageWhitening = 0;
  int _imageGrayLevels = 0;
  ImageDither _imageDither = ImageDither.none;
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
  int _concurrentBooks = 1;
  String _outputCompression = 'standard';
  String _paragraphDetection = 'auto';
  String _txtEncoding = 'auto';
  String _txtLineMode = 'paragraphs';
  String _pdfPageSize = 'A4';
  String _pdfOcrMode = 'auto';
  String _pdfOcrLanguage = 'rus+eng';
  int _pdfOcrDpi = 300;

  @override
  void initState() {
    super.initState();
    _books.addAll(widget.initialBooks);
    _language = const {'system', 'ru', 'en'}.contains(widget.initialLanguage) ? widget.initialLanguage : 'system';
    WidgetsBinding.instance.addObserver(this);
    _restorePreferences();
    _restoreOutputFolder();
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
    'optimize_cover_images': _optimizeCoverImages,
    'optimize_interior_images': _optimizeInteriorImages,
    'grayscale_images': _grayscaleImages,
    'image_processing_preset': _imagePreset.name,
    'image_brightness_percent': _imageBrightness,
    'image_contrast_percent': _imageContrast,
    'image_whiten_background': _imageWhitening,
    'image_gray_levels': _imageGrayLevels,
    'image_dither': _imageDither.id,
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
    'concurrent_books': _concurrentBooks,
    'output_compression': _outputCompression,
    'paragraph_detection': _paragraphDetection,
    'txt_encoding': _txtEncoding,
    'txt_line_mode': _txtLineMode,
    'pdf_page_size': _pdfPageSize,
    'pdf_ocr_mode': _pdfOcrMode,
    'pdf_ocr_language': _pdfOcrLanguage,
    'pdf_ocr_dpi': _pdfOcrDpi,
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
            _optimizeCoverImages = boolValue('optimize_cover_images', true);
            _optimizeInteriorImages = boolValue('optimize_interior_images', true);
            _grayscaleImages = boolValue('grayscale_images', _grayscaleImages);
            _imageBrightness = intValue('image_brightness_percent', 100, min: 0, max: 400);
            _imageContrast = intValue('image_contrast_percent', 100, min: 0, max: 400);
            _imageWhitening = intValue('image_whiten_background', 0, min: 0, max: 100);
            final levels = intValue('image_gray_levels', 0, min: 0, max: 256);
            _imageGrayLevels = const {2, 4, 16, 256}.contains(levels) ? levels : 0;
            _imageDither = ImageDither.values.firstWhere(
              (algorithm) => algorithm.id == stringValue('image_dither'),
              orElse: () => boolValue('atkinson_dither', false) ? ImageDither.atkinson : ImageDither.none,
            );
            _applyImageProcessingPreset(ImageProcessingPreset.values.firstWhere(
              (preset) => preset.name == stringValue('image_processing_preset'),
              orElse: () => ImageProcessingPreset.custom,
            ));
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
            _concurrentBooks = intValue('concurrent_books', _concurrentBooks, min: 1, max: 4);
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
            _pdfOcrMode = restoredChoice(
              'pdf_ocr_mode', _pdfOcrMode, const {'off', 'auto', 'all'});
            _pdfOcrLanguage = restoredChoice(
              'pdf_ocr_language', _pdfOcrLanguage,
              const {'rus+eng', 'rus', 'eng', 'deu+eng', 'fra+eng', 'spa+eng'});
            _pdfOcrDpi = intValue('pdf_ocr_dpi', _pdfOcrDpi, min: 150, max: 600);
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

  Future<void> _restoreOutputFolder() async {
    try {
      final label = await _settingsChannel.invokeMethod<String>('getOutputDirectoryName');
      if (mounted && label != null && label.isNotEmpty) setState(() => _outputFolderLabel = label);
    } catch (_) {
      // Output-folder access is provided by the Android host.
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
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _serverCapabilities = null;
        _serverBusy = false;
        _serverStatus = NativeApiService.connectionFailureMessage(_useEnglish);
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
    '.txt', '.md', '.markdown', '.fb2', '.fb2.zip', '.fbz', '.fb3', '.fb3.zip', '.epub', '.epub2', '.epub3', '.kepub', '.kepub.epub', '.docx', '.odt', '.rtf', '.html', '.htm', '.xhtml',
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
    } else if (rawExtension == '.epub2' || rawExtension == '.epub3') {
      extension = 'epub';
    } else {
      extension = rawExtension.replaceFirst('.', '');
    }
    return (ConversionService.supportedInputs.contains(extension) || extension == 'pdf') &&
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
    'optimize_cover_images': _optimizeCoverImages,
    'optimize_interior_images': _optimizeInteriorImages,
    'image_profile': _profile,
    'image_max_side': _imageMaxSide,
    'image_grayscale': _grayscaleImages,
    'atkinson_dither': _imageDither == ImageDither.atkinson,
    'image_brightness': _imageBrightness / 100,
    'image_contrast': _imageContrast / 100,
    'image_whiten_background': _imageWhitening,
    'image_gray_levels': _imageGrayLevels == 0 ? null : _imageGrayLevels,
    'image_dither': _imageDither.id,
    'jpeg_quality': _jpegQuality.round(),
    'split_chapters': _splitChapters,
    'split_target_kb': _splitTargetKb,
    'long_section_threshold_words': _longSectionThresholdWords,
    'suggest_chapter_splits': _suggestChapterSplits,
    'paragraph_detection': _paragraphDetection,
    'txt_encoding': _txtEncoding,
    'txt_line_mode': _txtLineMode,
    'pdf_page_size': _pdfPageSize,
    'pdf_ocr_mode': _pdfOcrMode,
    'pdf_ocr_language': _pdfOcrLanguage,
    'pdf_ocr_dpi': _pdfOcrDpi,
    'output_version': _output == 'epub2' ? 'epub2' : 'epub3',
    'output_compression': _outputCompression,
  };

  Future<void> _addBooks(List<SelectedBook> picked) async {
    if (picked.isEmpty) return;
    final existing = _books.map((book) => book.deduplicationKey).toSet();
    final allowedExtensions = _allowedInputExtensions;
    var unsupported = 0;
    final additions = picked.where((book) {
      if (!isSupportedInputName(book.name, allowedExtensions)) {
        unsupported++;
        return false;
      }
      return existing.add(book.deduplicationKey);
    }).toList();
    var queuedBytes = _books.fold<int>(0, (total, book) => total + book.queuedSizeBytes);
    final accepted = <SelectedBook>[];
    var rejected = 0;
    for (final book in additions) {
      if (book.queuedSizeBytes > _maxInputFileBytes ||
          accepted.length + _books.length >= _maxQueuedBooks ||
          queuedBytes + book.queuedSizeBytes > _maxQueuedBytes) {
        rejected++;
        continue;
      }
      accepted.add(book);
      queuedBytes += book.queuedSizeBytes;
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

  Future<void> _cleanupFolderHandoff(SelectedBook book) async {
    final path = book.sourcePath;
    if (path == null) return;
    try {
      final cacheRoot = await _directoryChannel.invokeMethod<String>('getFolderImportCacheRoot');
      if (cacheRoot == null || cacheRoot.isEmpty) return;
      final root = await Directory(cacheRoot).resolveSymbolicLinks();
      final file = File(path);
      if (await FileSystemEntity.type(path, followLinks: false) != FileSystemEntityType.file) return;
      final canonical = await file.resolveSymbolicLinks();
      final resolved = File(canonical);
      final name = resolved.uri.pathSegments.last;
      const prefix = 'einkxt-folder-';
      const suffix = '.bin';
      if (resolved.parent.path != root || !name.startsWith(prefix) || !name.endsWith(suffix)) return;
      final identity = name.substring(prefix.length, name.length - suffix.length).split('-');
      if (identity.length != 2 || identity.any((part) => int.tryParse(part) == null)) return;
      await resolved.delete();
    } catch (_) {
      // Android startup cleanup removes abandoned native folder handoffs.
    }
  }

  Future<void> _removeQueuedBook(int index) async {
    if (_busy || index < 0 || index >= _books.length) return;
    final book = _books[index];
    setState(() { _books.removeAt(index); _metadataEdits.remove(book); _coverEdits.remove(book); _imageOptimizationEdits.remove(book); _messages.clear(); });
    await _cleanupFolderHandoff(book);
  }

  Future<void> _clearQueue() async {
    if (_busy || _books.isEmpty) return;
    final queued = List<SelectedBook>.from(_books);
    setState(() { _books.clear(); _metadataEdits.clear(); _coverEdits.clear(); _imageOptimizationEdits.clear(); _messages.clear(); });
    for (final book in queued) { await _cleanupFolderHandoff(book); }
  }
  Future<void> _pickBooks() async {
    final allowed = _allowedInputExtensions.map((extension) => extension.replaceFirst('.', '')).toList()..sort();
    final List<PlatformFile> files;
    try {
      files = await FilePicker.pickFiles(
        type: FileType.custom,
        allowedExtensions: allowed,
      );
    } catch (_) {
      _showMessage(_t(
        'Не удалось открыть выбор файлов. Проверьте разрешение на доступ и попробуйте снова.',
        'Could not open the file picker. Check access permission and try again.',
      ));
      return;
    }
    if (files.isEmpty) return;
    final picked = <SelectedBook>[];
    for (final file in files) {
      try {
        final reportedLength = file.lengthSync();
        if (reportedLength != null && reportedLength > _maxInputFileBytes) {
          _showMessage(_t('Пропущен файл ${file.name}: превышен лимит 128 МиБ.', 'Skipped ${file.name}: exceeds the 128 MiB file limit.'));
          continue;
        }
        final sourcePath = file.path;
        if (sourcePath != null && sourcePath.isNotEmpty) {
          final length = await File(sourcePath).length();
          if (length > _maxInputFileBytes) {
            _showMessage(_t('Пропущен файл ${file.name}: превышен лимит 128 МиБ.', 'Skipped ${file.name}: exceeds the 128 MiB file limit.'));
            continue;
          }
          final selectedBook = SelectedBook(file.name, null, sourcePath: sourcePath, sizeBytes: length);
          final deduplicationKey = await bookDeduplicationKeyForFile(
            file.name,
            File(sourcePath),
            expectedLength: length,
            maxBytes: _maxInputFileBytes,
            english: _useEnglish,
          );
          picked.add(selectedBook.withDeduplicationKey(deduplicationKey));
        } else {
          final bytes = await file.readAsBytes();
          if (bytes.length > _maxInputFileBytes) {
            _showMessage(_t('Пропущен файл ${file.name}: превышен лимит 128 МиБ.', 'Skipped ${file.name}: exceeds the 128 MiB file limit.'));
            continue;
          }
          picked.add(SelectedBook(file.name, bytes));
        }
      } catch (error) {
        final detail = error is FormatException
            ? error.message
            : _t(
                'Исходный файл больше недоступен. Проверьте доступ к нему и выберите его снова.',
                'The source file is no longer readable. Check file access and select it again.',
              );
        _showMessage(_t(
          'Не удалось прочитать файл ${file.name}: $detail',
          'Could not read ${file.name}: $detail',
        ));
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
          .map((book) => book.deduplicationKey)
          .toSet();
      final initialQueuedBytes = _books.fold<int>(0, (total, book) => total + book.queuedSizeBytes);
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
          .map((book) => SelectedBook(
                book.name,
                null,
                displayName: book.displayName,
                relativePath: book.relativePath,
                sourcePath: book.path,
                sizeBytes: book.sizeBytes,
                deduplicationKey: book.deduplicationKey,
              ))
          .toList(growable: false);
      await _addBooks(picked);
      await _folderCacheHandoff.cleanupUnusedEntries(
        entries,
        cacheRootPath: cacheRootPath,
        retainedPaths: _books.map((book) => book.sourcePath).whereType<String>().toSet(),
      );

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
    } catch (_) {
      _showMessage(_t(
        'Не удалось открыть папку. Проверьте разрешение на доступ и попробуйте выбрать её снова.',
        'Could not open the folder. Check access permission and try selecting it again.',
      ));
    }
  }

  Future<ConvertedBook> _convertOneBook(SelectedBook book) async {
    final capabilities = _serverCapabilities;
    final metadataEdits = _metadataEdits[book] ?? const <String, Object>{};
    final coverEdits = _coverEdits[book] ?? const <String, Object>{};
    final imageExclusions = _imageOptimizationEdits[book] ?? const <String>{};
    const serverCoverFormats = {
      'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip',
      'mobi', 'azw', 'azw3', 'azw8',
    };
    final serverCanApplyCover = coverEdits.isNotEmpty &&
        _serverBackend != 'calibre' &&
        capabilities?.bookImages == true &&
        serverCoverFormats.contains(_output);
    final useServer = (coverEdits.isEmpty || serverCanApplyCover) &&
        !(imageExclusions.isNotEmpty && _serverBackend == 'calibre' && _canUseLocal(book)) &&
        _canUseServer(book) && (_preferServer || !_canUseLocal(book));
    if (metadataEdits.isNotEmpty && useServer && _serverBackend == 'calibre') {
      throw FormatException(_t('Для изменения метаданных выберите встроенный движок.', 'Choose the native engine to apply the metadata edits.'));
    }
    final inputBytes = await book.loadBytes(english: _useEnglish);
    final sourceIsPdf = _extensionOf(book.name) == '.pdf';
    var conversionBytes = inputBytes;
    var conversionFileName = book.name;
    if (sourceIsPdf && !useServer) {
      if (!const {'rus+eng', 'rus', 'eng'}.contains(_pdfOcrLanguage)) {
        throw FormatException(_t('Офлайн OCR поддерживает только русский и английский языки.', 'Offline OCR supports Russian and English only.'));
      }
      if (_pdfOcrMode == 'off') {
        throw FormatException(_t('Для офлайн-обработки PDF включите OCR.', 'Enable OCR to process a PDF offline.'));
      }
      final pages = await _pdfOcrChannel.invokeListMethod<String>('recognize', {
        'bytes': inputBytes,
        'language': _pdfOcrLanguage,
        'dpi': _pdfOcrDpi,
      });
      if (pages == null) {
        throw FormatException(_t('Не удалось получить текст из PDF.', 'Could not extract text from the PDF.'));
      }
      final text = pages.asMap().entries
          .map((entry) => 'Page ${entry.key + 1}\n${entry.value.trim()}')
          .join('\n\n');
      if (text.trim().isEmpty) {
        throw FormatException(_t('OCR не распознал текст в PDF.', 'OCR did not recognize text in the PDF.'));
      }
      conversionBytes = Uint8List.fromList(utf8.encode(text));
      conversionFileName = book.name.replaceFirst(RegExp(r'\\.pdf
      if (capabilities != null && inputBytes.length > capabilities.maxUploadBytes) {
        throw FormatException(_t('Файл превышает лимит сервера ${(capabilities.maxUploadBytes / (1024 * 1024)).toStringAsFixed(0)} МБ.', 'File exceeds the server limit of ${(capabilities.maxUploadBytes / (1024 * 1024)).toStringAsFixed(0)} MiB.'));
      }
      return _apiService.convert(
        baseUrl: _serverUrlController.text.trim(), fileName: book.name, input: inputBytes,
        outputFormat: _output, backend: _serverBackend,
        options: {..._serverOptions(), if (metadataEdits.isNotEmpty) 'metadata_overrides': metadataEdits,
          if (coverEdits.isNotEmpty) 'cover_override': coverEdits,
          if (imageExclusions.isNotEmpty) 'image_optimization_exclusions': imageExclusions.toList()},
      );
    }
    if (_canUseLocal(book)) {
      return _service.convert(
        fileName: conversionFileName,
        input: conversionBytes,
        outputFormat: _localOutput,
        optimizeImages: _optimizeImages,
        optimizeCoverImages: _optimizeCoverImages,
        optimizeInteriorImages: _optimizeInteriorImages,
        imageMaxSide: _imageMaxSide,
        grayscaleImages: _grayscaleImages,
        rasterTone: _rasterTone,
        jpegQuality: _jpegQuality.round(),
        txtEncoding: _txtEncoding,
        txtLineMode: _txtLineMode,
        paragraphDetection: _paragraphDetection,
        splitChapters: _splitChapters,
        splitTargetKb: _splitTargetKb,
        metadataEdits: metadataEdits,
        coverOverride: coverEdits,
        imageOptimizationExclusions: imageExclusions.toList(),
      );
    }
    throw FormatException(_t('Для этого файла или формата требуется подключить нативный сервер.', 'This file or format requires a connected native server.'));
  }

  RasterTone get _rasterTone => RasterTone(
    brightness: _imageBrightness / 100,
    contrast: _imageContrast / 100,
    whitening: _imageWhitening,
    grayLevels: _imageGrayLevels == 0 ? null : _imageGrayLevels,
    dither: _imageDither,
  );

  void _applyImageProcessingPreset(ImageProcessingPreset preset) {
    _imagePreset = preset;
    if (preset == ImageProcessingPreset.custom) return;
    final tone = preset.tone;
    _optimizeImages = preset.optimize;
    _grayscaleImages = tone.grayLevels != null;
    _imageBrightness = (tone.brightness * 100).round();
    _imageContrast = (tone.contrast * 100).round();
    _imageWhitening = tone.whitening;
    _imageGrayLevels = tone.grayLevels ?? 0;
    _imageDither = tone.dither ?? ImageDither.none;
  }

  void _applyReaderProfile(String value) {
    _profile = value;
    if (value == 'custom') return;
    final selected = selectedProfileFor(value);
    _jpegQuality = selected.jpegQuality.toDouble();
    _imageMaxSide = selected.maxImageSide;
    if (_imagePreset == ImageProcessingPreset.custom) {
      _optimizeImages = selected.optimizeImages;
      _grayscaleImages = false;
      _imageGrayLevels = 0;
      _imageDither = ImageDither.none;
    }
  }

  void _editImageTone(VoidCallback change) {
    setState(() {
      change();
      _imagePreset = ImageProcessingPreset.custom;
    });
  }

  Future<void> _showImagePreview(SelectedBook book) async {
    final encoding = _txtEncoding;
    final optimize = _optimizeImages;
    final maxSide = _imageMaxSide;
    final grayscale = _grayscaleImages;
    final tone = _rasterTone;
    final quality = _jpegQuality.round();
    final extension = _extensionOf(book.name);
    final localImageExtension = switch (extension) {
      '.kepub.epub' || '.kepub' => 'kepub',
      '.fb2.zip' || '.fbz' => 'fb2zip',
      '.fb3.zip' => 'fb3zip',
      '.epub2' || '.epub3' => 'epub',
      _ => extension.replaceFirst('.', ''),
    };
    final serverCanInspect = _serverCapabilities?.bookImages == true &&
        (_serverCapabilities?.inputExtensions.contains(extension) ?? false);
    final useServerPreview =
        !ConversionService.supportedInputs.contains(localImageExtension) &&
            serverCanInspect;
    final localCoverFormats = const {
      'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip',
    };
    final serverCoverFormats = const {
      'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip',
      'mobi', 'azw', 'azw3', 'azw8',
    };
    final serverCanEditCover = _serverBackend != 'calibre' &&
        _serverCapabilities?.bookImages == true &&
        (_serverCapabilities?.outputFormats.containsKey(_output) ?? false) &&
        serverCoverFormats.contains(_output);
    final coverEditingEnabled =
        (localCoverFormats.contains(_output) && _canUseLocal(book)) ||
            serverCanEditCover;
    Uint8List? serverInput;
    final edits = await showModalBottomSheet<Map<String, Object?>>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (context) => ImagePreviewSheet(
        load: () async {
          final input = await book.loadBytes(english: _useEnglish);
          if (useServerPreview) {
            serverInput = input;
            return _apiService.inspectBookImages(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: input,
              options: _serverOptions(),
              english: _useEnglish,
            );
          }
          return _service.inspectBookImages(
            fileName: book.name, input: input, txtEncoding: encoding,
          );
        },
        english: _useEnglish,
        optimizationEnabled: optimize,
        optimizeCoverImages: _optimizeCoverImages,
        optimizeInteriorImages: _optimizeInteriorImages,
        coverEditingEnabled: coverEditingEnabled,
        coverOverride: _coverEdits[book] ?? const <String, Object>{},
        imageOptimizationExclusions: _imageOptimizationEdits[book] ?? const <String>{},
        render: (asset, optimizeAsset) {
          if (asset.remoteIndex != null) {
            final input = serverInput;
            if (input == null) {
              throw StateError(_t(
                'Исходная книга недоступна для предпросмотра на сервере.',
                'The source book is unavailable for server preview.',
              ));
            }
            final exclusions = Set<String>.of(_imageOptimizationEdits[book] ?? const {});
            final key = asset.optimizationKey;
            if (optimizeAsset) exclusions.remove(key);
            return _apiService.previewBookImage(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: input,
              asset: asset,
              optimize: optimize && optimizeAsset,
              english: _useEnglish,
              options: {
                ..._serverOptions(),
                'image_optimization_exclusions': exclusions.toList(),
              },
            );
          }
          return _service.previewImage(
            asset, optimize: optimize && optimizeAsset, maxSide: maxSide,
            grayscale: grayscale, rasterTone: tone, jpegQuality: quality,
          );
        },
      ),
    );
    if (!mounted || edits == null) return;
    setState(() {
      final cover = (edits['coverOverride'] as Map?)?.cast<String, Object>() ?? const <String, Object>{};
      if (cover.isEmpty) {
        _coverEdits.remove(book);
      } else {
        _coverEdits[book] = cover;
      }
      final exclusions = (edits['imageOptimizationExclusions'] as List?)?.whereType<String>().toSet() ?? <String>{};
      if (exclusions.isEmpty) { _imageOptimizationEdits.remove(book); }
      else { _imageOptimizationEdits[book] = exclusions; }
    });
  }

  Future<void> _convert() async {
    if (_books.isEmpty || _busy || !_canConvertAll) return;
    if (_books.any((book) => book.relativeOutputDirectory.isNotEmpty) &&
        (!_saveToSelectedFolder || _outputFolderLabel == null)) {
      _showMessage(_t(
        'Для сохранения структуры подпапок выберите папку назначения и включите сохранение в неё.',
        'To preserve subfolders, choose an output folder and enable saving to it.',
      ));
      return;
    }
    final localMetadataFormats = const {'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip'};
    final serverMetadataFormat = _serverBackend != 'calibre' &&
        (_serverCapabilities?.outputFormats.containsKey(_output) ?? false);
    if (_metadataEdits.isNotEmpty &&
        !localMetadataFormats.contains(_output) &&
        !serverMetadataFormat) {
      _showMessage(_t(
        'Для применения изменений выберите EPUB, FB2 или FB3 офлайн либо MOBI/AZW3 на подключённом сервере.',
        'Choose EPUB, FB2 or FB3 offline, or MOBI/AZW3 through a connected server, to apply the metadata edits.',
      ));
      return;
    }
    final localCoverFormats = localMetadataFormats;
    const serverCoverFormats = {
      'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip',
      'mobi', 'azw', 'azw3', 'azw8',
    };
    final serverCoverFormat = _serverBackend != 'calibre' &&
        _serverCapabilities?.bookImages == true &&
        serverCoverFormats.contains(_output) &&
        (_serverCapabilities?.outputFormats.containsKey(_output) ?? false);
    final coverEditsSupported = _coverEdits.keys.every((book) =>
        (localCoverFormats.contains(_output) && _canUseLocal(book)) ||
        (serverCoverFormat && _canUseServer(book)));
    if (_coverEdits.isNotEmpty && !coverEditsSupported) {
      _showMessage(_t(
        'Офлайн изменение обложки доступно для EPUB, FB2 и FB3. Для других поддерживаемых форматов выберите подключённый встроенный сервер.',
        'Offline cover editing is available for EPUB, FB2 and FB3. Choose a connected native server for other supported formats.',
      ));
      return;
    }
    if (_serverBackend == 'calibre' && _books.any((book) =>
        (_imageOptimizationEdits[book]?.isNotEmpty ?? false) && !_canUseLocal(book))) {
      _showMessage(_t(
        'Исключения обработки изображений требуют офлайн- или встроенного движка.',
        'Per-image optimization exclusions require the offline or native engine.',
      ));
      return;
    }
    await _saveConversionSettings();
    setState(() { _busy = true; _messages.clear(); });
    try {
      String? outputFolder = _saveToSelectedFolder ? _outputFolderLabel : null;
      final writtenOutputNames = <String>{};
      for (var offset = 0; offset < _books.length; offset += _concurrentBooks) {
        final batch = _books.skip(offset).take(_concurrentBooks).toList(growable: false);
        final failures = <SelectedBook, Object>{};
        final convertedBooks = await Future.wait<ConvertedBook?>(batch.map((book) async {
          try { return await _convertOneBook(book); }
          catch (error) { failures[book] = error; return null; }
        }));
        for (var index = 0; index < batch.length; index++) {
          final book = batch[index];
          final converted = convertedBooks[index];
          String message;
          if (converted == null) {
            final error = failures[book];
            message = localizedConversionFailureMessage(
              queueLabel: book.queueLabel,
              error: error,
              english: _useEnglish,
            );
          } else {
            try {
              String? savedPath;
              var requestedFileName = converted.fileName;
              final relativeDirectory = book.relativeOutputDirectory;
              String outputIdentity(String name) => '$relativeDirectory/$name'.toLowerCase();
              if (!writtenOutputNames.add(outputIdentity(requestedFileName))) {
                for (var index = 2;; index++) {
                  final candidate = _collisionOutputFileName(converted.fileName, index);
                  if (writtenOutputNames.add(outputIdentity(candidate))) {
                    requestedFileName = candidate;
                    break;
                  }
                }
              }
              final overwriteExisting = _overwriteExisting &&
                  requestedFileName.toLowerCase() == converted.fileName.toLowerCase();
              if (outputFolder != null) {
                try {
                  savedPath = await _batchOutputService.saveFile(fileName: requestedFileName, bytes: converted.bytes, mimeType: converted.mimeType, overwrite: overwriteExisting, relativeDirectory: relativeDirectory);
                } catch (_) {
                  if (relativeDirectory.isNotEmpty) rethrow;
                  // A revoked SAF grant invalidates the batch destination for every remaining book.
                  outputFolder = null;
                  _outputFolderLabel = null;
                  _messages.add(_t(
                    'Не удалось сохранить файл в выбранную папку. Выберите место сохранения в открывшемся диалоге.',
                    'Could not save to the selected folder. Choose a save location in the file dialog.',
                  ));
                  final savedUri = await FilePicker.saveFile(fileName: requestedFileName, bytes: converted.bytes, mimeType: converted.mimeType);
                  savedPath = savedUri?.toString();
                }
              } else {
                if (relativeDirectory.isNotEmpty) {
                  throw StateError(_t(
                    'Доступ к папке назначения потерян. Выберите папку повторно и запустите пакетную конвертацию ещё раз.',
                    'Output folder access was lost. Choose the folder again and restart batch conversion.',
                  ));
                }
                final savedUri = await FilePicker.saveFile(fileName: requestedFileName, bytes: converted.bytes, mimeType: converted.mimeType);
                savedPath = savedUri?.toString();
              }
              var savedFileName = requestedFileName;
              if (savedPath != null) {
                try {
                  final actualName = await _directoryChannel.invokeMethod<String>(
                    'queryOutputFileName',
                    {'uri': savedPath},
                  );
                  if (actualName != null && actualName.isNotEmpty) savedFileName = actualName;
                } catch (_) {
                  // Keep the requested filename if a provider cannot report the saved display name.
                }
              }
              if (savedPath != null && _openAfterConversion) {
                try { await _directoryChannel.invokeMethod<void>('openOutputFile', {'uri': savedPath, 'mimeType': converted.mimeType}); }
                catch (_) {
                  _messages.add(_t(
                    'Файл сохранён, но открыть его не удалось. Откройте его вручную в приложении для чтения.',
                    'The file was saved but could not be opened. Open it manually in a reading app.',
                  ));
                }
              }
              final savedDisplayPath = relativeDirectory.isEmpty ? savedFileName : '$relativeDirectory/$savedFileName';
              message = savedPath == null ? _t('${book.queueLabel}: сохранение отменено.', '${book.queueLabel}: saving was cancelled.') : _t('${book.queueLabel} → $savedDisplayPath: готово.', '${book.queueLabel} → $savedDisplayPath: complete.');
            } catch (error) {
              final detail = error is FormatException
                  ? error.message
                  : error is StateError
                      ? error.message
                      : null;
              message = detail == null
                  ? _t(
                      '${book.queueLabel}: не удалось сохранить файл. Проверьте доступ к месту сохранения и попробуйте снова.',
                      '${book.queueLabel}: could not save the file. Check access to the save location and try again.',
                    )
                  : '${book.queueLabel}: $detail';
            }
          }
          _messages.add(message);
          if (mounted) setState(() {});
        }
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _editMetadata(SelectedBook book) async {
    final encoding = _txtEncoding;
    late final metadataRequest = _readMetadata(book, encoding);
    final changes = await showDialog<Map<String, Object>>(
      context: context,
      builder: (context) => FutureBuilder<Map<String, Object>>(
        future: metadataRequest,
        builder: (context, snapshot) {
          if (snapshot.data case final metadata?) {
            return MetadataEditor(source: metadata, edits: _metadataEdits[book] ?? {}, english: _useEnglish);
          }
          if (snapshot.hasError) {
            return AlertDialog(
              content: Text(_t(
                'Не удалось прочитать метаданные книги. Проверьте файл и повторите попытку.',
                'Could not read the book metadata. Check the file and try again.',
              )),
              actions: [TextButton(onPressed: () => Navigator.pop(context), child: Text(_t('Закрыть', 'Close')))],
            );
          }
          return AlertDialog(content: Text(_t('Чтение метаданных…', 'Reading book metadata…')));
        },
      ),
    );
    if (changes == null || !mounted || !_books.contains(book)) return;
    setState(() {
      if (changes.isEmpty) {
        _metadataEdits.remove(book);
      } else {
        _metadataEdits[book] = changes;
      }
    });
  }

  Future<Map<String, Object>> _readMetadata(SelectedBook book, String encoding) async =>
      _service.inspectBookMetadata(fileName: book.name, input: await book.loadBytes(english: _useEnglish), txtEncoding: encoding);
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
      final inputBytes = await book.loadBytes(english: _useEnglish);
      final report = canUseServer
          ? await _apiService.previewChapterSplit(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: inputBytes,
              options: _serverOptions(),
            )
          : await _service.analyzeStructure(
              fileName: book.name,
              input: inputBytes,
              targetKb: _splitTargetKb,
              longSectionThresholdWords: _longSectionThresholdWords,
            );
      if (mounted) setState(() => _chapterPreview = report);
    } catch (_) {
      if (mounted) {
        setState(() => _messages.add(_t(
          'Не удалось проанализировать структуру книги. Проверьте файл и повторите попытку.',
          'Could not analyze the book structure. Check the file and try again.',
        )));
      }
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
      final inputBytes = await book.loadBytes(english: _useEnglish);
      final report = _serverCapabilities == null
          ? await _service.auditEpub(fileName: book.name, input: inputBytes)
          : await _apiService.auditEpub(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: inputBytes,
            );
      if (mounted) setState(() => _epubAudit = report);
    } catch (_) {
      if (mounted) {
        setState(() => _messages.add(_t(
          'Не удалось проверить EPUB. Проверьте файл и повторите попытку.',
          'Could not audit the EPUB. Check the file and try again.',
        )));
      }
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
      final inputBytes = await book.loadBytes(english: _useEnglish);
      final repaired = offline
          ? await _service.repairEpub(
              fileName: book.name,
              input: inputBytes,
              approvals: approvals,
            )
          : await _apiService.repairEpub(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: inputBytes,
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
    } catch (_) {
      if (mounted) {
        setState(() => _messages.add(_t(
          'Не удалось исправить EPUB. Исходная книга не изменена; проверьте файл и место сохранения.',
          'Could not repair the EPUB. The source book was not changed; check the file and save location.',
        )));
      }
    } finally {
      if (mounted) setState(() => _epubBusy = false);
    }
  }

  bool get _canRepairAuditedEpub {
    final unique = (_epubAudit?['unique_repairs'] as List?) ?? const [];
    return unique.isNotEmpty || _epubRepairChoices.isNotEmpty;
  }

  String _localizedEpubAuditWarning(String warning) {
    if (warning.startsWith('Некорректный или повторяющийся элемент manifest')) {
      return _t('В EPUB есть некорректная запись manifest.', 'The EPUB has an invalid manifest entry.');
    }
    if (warning.startsWith('Небезопасная ссылка manifest')) {
      return _t('В EPUB есть небезопасная ссылка manifest.', 'The EPUB has an unsafe manifest link.');
    }
    if (warning.startsWith('Небезопасная ссылка на ресурс')) {
      return _t('В EPUB есть небезопасная ссылка на ресурс.', 'The EPUB has an unsafe resource link.');
    }
    if (warning.startsWith('Не удалось проверить ресурсы XML')) {
      return _t('Не удалось проверить ссылки в XML-ресурсе EPUB.', 'Could not check links in an EPUB XML resource.');
    }
    if (warning.startsWith('Не удалось проверить CSS')) {
      return _t('Не удалось проверить ссылки в CSS-ресурсе EPUB.', 'Could not check links in an EPUB CSS resource.');
    }
    if (warning.startsWith('Не удалось разобрать XML-ресурс')) {
      return _t('Не удалось разобрать XML-ресурс EPUB.', 'Could not parse an EPUB XML resource.');
    }
    return _t('Анализатор EPUB обнаружил предупреждение.', 'The EPUB analyzer reported a warning.');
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
              final issueMessage = issue['kind'] == 'invalid-link'
                  ? _t('Некорректная ссылка EPUB.', 'Invalid EPUB link.')
                  : issue['message'] ?? issue['target'] ?? '';
              return Padding(
                padding: const EdgeInsets.only(top: 5),
                child: Text(
                  '• ${issue['kind'] ?? 'issue'}: $issueMessage',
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
              child: Text('• ${_localizedEpubAuditWarning(warning)}', style: const TextStyle(color: Colors.orangeAccent, fontSize: 12)),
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
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(Icons.dns_rounded, color: Theme.of(context).colorScheme.primary),
          const SizedBox(width: 12),
          Expanded(child: Text(_t('Сервер', 'Server'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))),
        ]),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: Text(_t('Использовать сервер', 'Use server')),
          secondary: const Icon(Icons.storage_rounded),
          value: _serverEnabled,
          onChanged: _busy || _serverBusy ? null : _toggleServer,
        ),
        TextField(
          controller: _serverUrlController,
          enabled: _serverEnabled && !_busy && !_serverBusy,
          keyboardType: TextInputType.url,
          decoration: InputDecoration(
            labelText: _t('Адрес сервера', 'Server address'),
            hintText: 'https://converter.example.com',
            prefixIcon: const Icon(Icons.link_rounded),
          ),
          onSubmitted: (_) => _connectServer(),
        ),
        const SizedBox(height: 10),
        TextField(
          controller: _apiKeyController,
          enabled: _serverEnabled && !_busy && !_serverBusy,
          obscureText: !_showApiKey,
          decoration: InputDecoration(
            labelText: _t('Ключ API (опционально)', 'API key (optional)'),
            prefixIcon: const Icon(Icons.lock_outline_rounded),
            suffixIcon: IconButton(
              tooltip: _showApiKey ? _t('Скрыть ключ', 'Hide key') : _t('Показать ключ', 'Show key'),
              icon: Icon(_showApiKey ? Icons.visibility_off_outlined : Icons.visibility_outlined),
              onPressed: () => setState(() => _showApiKey = !_showApiKey),
            ),
          ),
          onChanged: (value) { _apiService.apiKey = value.trim(); _saveConversionSettings(); },
        ),
        const SizedBox(height: 12),
        Wrap(spacing: 10, runSpacing: 8, crossAxisAlignment: WrapCrossAlignment.center, children: [
          OutlinedButton.icon(
            onPressed: !_serverEnabled || _busy || _serverBusy ? null : _connectServer,
            icon: _serverBusy ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.link_rounded),
            label: Text(_serverBusy ? _t('Проверка…', 'Checking…') : _t('Проверить соединение', 'Test connection')),
          ),
          Row(mainAxisSize: MainAxisSize.min, children: [
            Icon(_serverCapabilities == null ? Icons.info_outline : Icons.check_circle, color: _serverCapabilities == null ? Theme.of(context).colorScheme.onSurfaceVariant : const Color(0xFF16833B), size: 20),
            const SizedBox(width: 6),
            Text(_serverStatus, style: TextStyle(color: _serverCapabilities == null ? Theme.of(context).colorScheme.onSurfaceVariant : const Color(0xFF16833B), fontWeight: FontWeight.w600)),
          ]),
        ]),
        if (_serverCapabilities != null && _serverCapabilities!.availableBackends.length > 1)
          _optionDropdown(_t('Движок конвертации', 'Conversion engine'), _serverBackend, {
            'native': 'EInkXT Native',
            'calibre': 'Calibre',
            'auto': _t('Авто (сначала Native)', 'Auto (Native first)'),
          }, (value) { setState(() => _serverBackend = value); _saveConversionSettings(); }),
        if (_serverCapabilities != null)
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(_t('Предпочитать серверную конвертацию', 'Prefer server conversion')),
            value: _preferServer,
            onChanged: _busy ? null : (value) { setState(() => _preferServer = value); _saveConversionSettings(); },
          ),
        Text(_t('Для публичных адресов используйте HTTPS. API-ключ отправляется в заголовке X-API-Key.', 'Use HTTPS for public addresses. The API key is sent in the X-API-Key header.'), style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
      ]),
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

  String _formatBadge(String fileName) {
    final extension = _extensionOf(fileName);
    if (extension == '.fb2.zip' || extension == '.fbz') return 'FB2.ZIP';
    if (extension == '.fb3.zip') return 'FB3.ZIP';
    if (extension == '.kepub.epub' || extension == '.kepub') return 'KEPUB';
    return extension.replaceFirst('.', '').toUpperCase();
  }

  Color _fileAccent(String fileName) {
    final extension = _extensionOf(fileName);
    if (extension == '.pdf') return const Color(0xFFD94343);
    if (extension == '.md' || extension == '.markdown' || extension == '.txt') return const Color(0xFF65738A);
    if (extension.contains('fb')) return const Color(0xFF5948D1);
    return Theme.of(context).colorScheme.primary;
  }

  Future<void> _chooseOutputFolder() async {
    try {
      final label = await _batchOutputService.pickOutputDirectory();
      if (!mounted || label == null || label.isEmpty) return;
      setState(() => _outputFolderLabel = label);
      await _saveConversionSettings();
    } catch (_) {
      _showMessage(_t(
        'Не удалось выбрать папку вывода. Проверьте разрешение на доступ и попробуйте снова.',
        'Could not select the output folder. Check access permission and try again.',
      ));
    }
  }

  Future<void> _showAdvancedSettings() async {
    String presetLabel(ImageProcessingPreset preset) => switch (preset) {
      ImageProcessingPreset.custom => _t('Пользовательский', 'Custom'),
      ImageProcessingPreset.original => _t('Оригинал', 'Original'),
      ImageProcessingPreset.photo => _t('Фото', 'Photo'),
      ImageProcessingPreset.gray4 => _t('4 уровня серого', '4 gray levels'),
      ImageProcessingPreset.gray16 => _t('16 уровней серого', '16 gray levels'),
      ImageProcessingPreset.engraving => _t('Монохромная гравюра', 'Monochrome engraving'),
      ImageProcessingPreset.document => _t('Документ', 'Document'),
    };

    String ditherLabel(ImageDither algorithm) => switch (algorithm) {
      ImageDither.none => _t('Нет', 'None'),
      ImageDither.atkinson => _t('Аткинсон', 'Atkinson'),
      ImageDither.floydSteinberg => _t('Флойд — Стейнберг', 'Floyd–Steinberg'),
    };

    Widget percentSlider(String label, int value, int max, int divisions, ValueChanged<double>? onChanged) =>
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('$label: $value%'),
            Slider(
              value: value.toDouble(),
              max: max.toDouble(),
              divisions: divisions,
              semanticFormatterCallback: (value) => _t('$label: ${value.round()} процентов', '$label: ${value.round()} percent'),
              onChanged: onChanged,
            ),
          ],
        );

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (sheetContext) => StatefulBuilder(
        builder: (context, updateSheet) => Padding(
          padding: EdgeInsets.fromLTRB(20, 8, 20, MediaQuery.of(context).viewInsets.bottom + 24),
          child: SingleChildScrollView(child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(_t('Параметры обработки книги', 'Book processing parameters'), style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: 12),
              DropdownButtonFormField<ImageProcessingPreset>(
                key: ValueKey(_imagePreset),
                initialValue: _imagePreset,
                isExpanded: true,
                decoration: InputDecoration(labelText: _t('Пресет обработки изображений', 'Image processing preset')),
                items: ImageProcessingPreset.values.map((preset) => DropdownMenuItem(
                  value: preset, child: Text(presetLabel(preset), overflow: TextOverflow.ellipsis),
                )).toList(),
                onChanged: (value) {
                  if (value == null) return;
                  setState(() => _applyImageProcessingPreset(value));
                  updateSheet(() {});
                  _saveConversionSettings();
                },
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(_t('Оптимизировать изображения', 'Optimize images')),
                value: _optimizeImages,
                onChanged: (value) { _editImageTone(() => _optimizeImages = value); updateSheet(() {}); _saveConversionSettings(); },
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(_t('Оптимизировать обложку', 'Optimize cover')),
                value: _optimizeCoverImages,
                onChanged: !_optimizeImages ? null : (value) { setState(() => _optimizeCoverImages = value); updateSheet(() {}); _saveConversionSettings(); },
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(_t('Оптимизировать изображения внутри книги', 'Optimize interior images')),
                value: _optimizeInteriorImages,
                onChanged: !_optimizeImages ? null : (value) { setState(() => _optimizeInteriorImages = value); updateSheet(() {}); _saveConversionSettings(); },
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(_t('Оттенки серого', 'Grayscale')),
                value: _grayscaleImages,
                onChanged: !_optimizeImages ? null : (value) { _editImageTone(() => _grayscaleImages = value); updateSheet(() {}); _saveConversionSettings(); },
              ),
              percentSlider(
                _t('Яркость', 'Brightness'), _imageBrightness, 400, 80,
                !_optimizeImages ? null : (value) {
                  _editImageTone(() => _imageBrightness = value.round());
                  updateSheet(() {});
                },
              ),
              percentSlider(
                _t('Контраст', 'Contrast'), _imageContrast, 400, 80,
                !_optimizeImages ? null : (value) {
                  _editImageTone(() => _imageContrast = value.round());
                  updateSheet(() {});
                },
              ),
              percentSlider(
                _t('Осветление фона', 'Background whitening'), _imageWhitening, 100, 100,
                !_optimizeImages ? null : (value) {
                  _editImageTone(() => _imageWhitening = value.round());
                  updateSheet(() {});
                },
              ),
              if (_grayscaleImages) ...[
                DropdownButtonFormField<int>(
                  initialValue: _imageGrayLevels,
                  decoration: InputDecoration(labelText: _t('Уровни серого', 'Gray levels')),
                  items: [0, 2, 4, 16, 256].map((levels) => DropdownMenuItem(
                    value: levels, child: Text(levels == 0 ? _t('Авто', 'Automatic') : '$levels'),
                  )).toList(),
                  onChanged: !_optimizeImages ? null : (value) {
                    if (value == null) return;
                    _editImageTone(() => _imageGrayLevels = value);
                    updateSheet(() {});
                    _saveConversionSettings();
                  },
                ),
                DropdownButtonFormField<ImageDither>(
                  initialValue: _imageDither,
                  decoration: InputDecoration(labelText: _t('Дизеринг', 'Dithering')),
                  items: ImageDither.values.map((algorithm) => DropdownMenuItem(
                    value: algorithm, child: Text(ditherLabel(algorithm)),
                  )).toList(),
                  onChanged: !_optimizeImages || _imageGrayLevels == 256 ? null : (value) {
                    if (value == null) return;
                    _editImageTone(() => _imageDither = value);
                    updateSheet(() {});
                    _saveConversionSettings();
                  },
                ),
              ],
              Text(_t('Качество JPEG: ${_jpegQuality.round()}', 'JPEG quality: ${_jpegQuality.round()}')),
              Slider(value: _jpegQuality, min: 1, max: 100, divisions: 99, semanticFormatterCallback: (value) => _t('Качество JPEG: ${value.round()} процентов', 'JPEG quality: ${value.round()} percent'), onChanged: (value) { setState(() => _jpegQuality = value); updateSheet(() {}); }),
              Text(_t('Максимальная сторона изображения: $_imageMaxSide px', 'Maximum image side: $_imageMaxSide px')),
              Slider(value: _imageMaxSide.toDouble().clamp(64, 10000).toDouble(), min: 64, max: 10000, divisions: 248, semanticFormatterCallback: (value) => _t('Максимальная сторона изображения: ${value.round()} пикселей', 'Maximum image side: ${value.round()} pixels'), onChanged: (value) { setState(() { _imageMaxSide = value.round(); _profile = 'custom'; }); updateSheet(() {}); }),
              const SizedBox(height: 12),
              SizedBox(width: double.infinity, child: FilledButton(onPressed: () { _saveConversionSettings(); Navigator.pop(sheetContext); }, child: Text(_t('Готово', 'Done')))),
            ],
          )),
        ),
      ),
    );
  }

  Future<void> _showBookParameters() async {
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
          child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(_t('Параметры книги', 'Book information'), style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 8),
            if (_books.isEmpty) Text(_t('Сначала добавьте книги в очередь.', 'Add books to the queue first.'))
            else ..._books.map((book) => ListTile(
              contentPadding: EdgeInsets.zero,
              leading: Icon(Icons.menu_book_outlined, color: _fileAccent(book.name)),
              title: Text(book.queueLabel, maxLines: 2, overflow: TextOverflow.ellipsis),
              subtitle: Text('${_formatBadge(book.name)} · ${(book.queuedSizeBytes / (1024 * 1024)).toStringAsFixed(2)} MiB'),
            )),
            const SizedBox(height: 8),
            SizedBox(width: double.infinity, child: FilledButton(onPressed: () => Navigator.pop(sheetContext), child: Text(_t('Закрыть', 'Close')))),
          ]),
        ),
      ),
    );
  }

  Widget _buildConverterPage(BuildContext context) {
    final selectedProfile = _profiles.firstWhere((profile) => profile.id == _profile);
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 24),
      children: [
        CustomPaint(
          foregroundPainter: _DashedRoundedBorderPainter(
            color: Theme.of(context).colorScheme.outlineVariant,
          ),
          child: Card(
            margin: EdgeInsets.zero,
            clipBehavior: Clip.antiAlias,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            color: Theme.of(context).colorScheme.surface,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(14, 20, 14, 14),
              child: Column(children: [
                Icon(Icons.note_add_outlined, size: 48, color: Theme.of(context).colorScheme.primary),
                const SizedBox(height: 10),
                Text(_t('Добавьте файлы или папку', 'Add files or a folder'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
                const SizedBox(height: 6),
                Text(_t('Поддерживаются: EPUB, FB2, MOBI, AZW3, TXT, RTF, HTML, MD, PDF и др.', 'Supported: EPUB, FB2, MOBI, AZW3, TXT, RTF, HTML, MD, PDF and more.'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
                const SizedBox(height: 16),
                LayoutBuilder(builder: (context, constraints) {
                  final addFile = OutlinedButton.icon(
                    onPressed: _busy ? null : _pickBooks,
                    icon: const Icon(Icons.insert_drive_file_outlined),
                    label: Text(_t('Добавить файл', 'Add file')),
                  );
                  final addFolder = OutlinedButton.icon(
                    onPressed: _busy ? null : _pickFolder,
                    icon: const Icon(Icons.folder_outlined),
                    label: Text(_t('Добавить папку', 'Add folder')),
                  );
                  if (constraints.maxWidth < 400) {
                    return Column(children: [
                      SizedBox(width: double.infinity, child: addFile),
                      const SizedBox(height: 8),
                      SizedBox(width: double.infinity, child: addFolder),
                    ]);
                  }
                  return Row(children: [
                    Expanded(child: addFile),
                    const SizedBox(width: 10),
                    Expanded(child: addFolder),
                  ]);
                }),
              ]),
            ),
          ),
        ),
        if (_books.isNotEmpty) ...[
          const SizedBox(height: 12),
          Card(
            clipBehavior: Clip.antiAlias,
            child: Column(children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 10, 8, 6),
                child: Row(children: [
                  Expanded(child: Text(_t('Список файлов (${_books.length})', 'File list (${_books.length})'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))),
                  Semantics(
                    button: true,
                    enabled: !_busy,
                    label: _t('Очистить очередь файлов', 'Clear file queue'),
                    child: ExcludeSemantics(
                      child: TextButton(onPressed: _busy ? null : _clearQueue, child: Text(_t('Очистить', 'Clear'))),
                    ),
                  ),
                ]),
              ),
              const Divider(height: 1),
              ..._books.asMap().entries.map((entry) {
                final index = entry.key;
                final book = entry.value;
                final accent = _fileAccent(book.name);
                return Column(children: [
                  Semantics(
                    container: true,
                    explicitChildNodes: true,
                    label: _t('Файл ${book.queueLabel}', 'File ${book.queueLabel}'),
                    child: ListTile(
                      dense: false,
                      leading: Container(
                        width: 42, height: 42,
                        decoration: BoxDecoration(color: accent.withValues(alpha: 0.10), borderRadius: BorderRadius.circular(10)),
                        child: Icon(Icons.description_outlined, color: accent),
                      ),
                      title: Text(book.queueLabel, maxLines: 1, overflow: TextOverflow.ellipsis),
                      subtitle: Text(_useEnglish ? '${(book.queuedSizeBytes / 1024).toStringAsFixed(1)} KB' : '${(book.queuedSizeBytes / 1024).toStringAsFixed(1)} КБ'),
                      trailing: Row(mainAxisSize: MainAxisSize.min, children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                          decoration: BoxDecoration(color: accent.withValues(alpha: 0.13), borderRadius: BorderRadius.circular(8)),
                          child: Text(_formatBadge(book.name), style: TextStyle(color: accent, fontSize: 11, fontWeight: FontWeight.w700)),
                        ),
                        PopupMenuButton<String>(
                          tooltip: _t('Действия с файлом ${book.queueLabel}', 'Actions for ${book.queueLabel}'),
                          onSelected: (value) {
                            if (value == 'remove') _removeQueuedBook(index);
                            if (value == 'images') _showImagePreview(book);
                            if (value == 'metadata') _editMetadata(book);
                          },
                          itemBuilder: (_) => [
                            if (!_busy && isSupportedInputName(book.name, _localInputExtensions))
                              PopupMenuItem(
                                value: 'images',
                                child: Text(_t('Предпросмотр изображений', 'Preview images')),
                              ),
                            if (!_busy && isSupportedInputName(book.name, _localInputExtensions))
                              PopupMenuItem(
                                value: 'metadata',
                                child: Text(_t('Изменить метаданные', 'Edit metadata')),
                              ),
                            PopupMenuItem(
                            value: 'remove',
                            child: Text(_t('Удалить файл ${book.queueLabel}', 'Remove ${book.queueLabel}')),
                          )],
                        ),
                      ]),
                    ),
                  ),
                  if (index != _books.length - 1) const Divider(height: 1, indent: 64),
                ]);
              }),
            ]),
          ),
        ],
        const SizedBox(height: 12),
        Card(child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(_t('Параметры конвертации', 'Conversion settings'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
            const SizedBox(height: 10),
            Row(children: [
              Expanded(child: DropdownButtonFormField<String>(
                key: ValueKey('output-$_output'),
                initialValue: _output,
                isExpanded: true,
                decoration: InputDecoration(labelText: _t('Формат вывода', 'Output format')),
                items: _outputItems(),
                onChanged: _busy ? null : (value) { if (value != null) { setState(() => _output = value); _saveConversionSettings(); } },
              )),
              const SizedBox(width: 10),
              Expanded(child: DropdownButtonFormField<String>(
                key: ValueKey('profile-$_profile'),
                initialValue: _profile,
                isExpanded: true,
                decoration: InputDecoration(labelText: _t('Профиль', 'Profile')),
                items: _profiles.map((profile) => DropdownMenuItem(value: profile.id, child: Text(_readerProfileName(profile), overflow: TextOverflow.ellipsis))).toList(),
                onChanged: _busy ? null : (value) {
                  if (value == null) return;
                  setState(() => _applyReaderProfile(value));
                  _saveConversionSettings();
                },
              )),
            ]),
            const SizedBox(height: 10),
            Row(children: [
              Expanded(child: OutlinedButton.icon(onPressed: _busy ? null : _showAdvancedSettings, icon: const Icon(Icons.tune_rounded), label: Text(_t('Доп. настройки', 'Advanced')))),
              const SizedBox(width: 10),
              Expanded(child: OutlinedButton.icon(onPressed: _busy ? null : _showBookParameters, icon: const Icon(Icons.menu_book_outlined), label: Text(_t('Параметры книги', 'Book options')))),
            ]),
            const SizedBox(height: 8),
            Text(_t('Экран: ${selectedProfile.screen}', 'Screen: ${selectedProfile.screen}'), style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
          ]),
        )),
        const SizedBox(height: 12),
        Card(child: ExpansionTile(
          leading: Icon(Icons.tune_rounded, color: Theme.of(context).colorScheme.primary),
          title: Text(_t('Расширенные параметры', 'Advanced conversion options')),
          subtitle: Text(_t('Структура, ресурсы, EPUB и текстовые параметры', 'Structure, resources, EPUB and text options')),
          childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
          children: [
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Очистка и нормализация', 'Cleanup and normalization')), value: _cleanup, onChanged: _busy ? null : (v) { setState(() => _cleanup = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Исправлять однозначные ресурсы EPUB', 'Repair unambiguous EPUB resources')), value: _repairResources, onChanged: _busy ? null : (v) { setState(() => _repairResources = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Перестроить оглавление', 'Rebuild table of contents')), value: _rebuildToc, onChanged: _busy ? null : (v) { setState(() => _rebuildToc = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять метаданные', 'Preserve metadata')), value: _preserveMetadata, onChanged: _busy ? null : (v) { setState(() => _preserveMetadata = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять стили', 'Preserve styles')), value: _preserveStyles, onChanged: _busy ? null : (v) { setState(() => _preserveStyles = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять внутренние ссылки', 'Preserve internal links')), value: _preserveInternalLinks, onChanged: _busy ? null : (v) { setState(() => _preserveInternalLinks = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять сноски', 'Preserve footnotes')), value: _preserveFootnotes, onChanged: _busy ? null : (v) { setState(() => _preserveFootnotes = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять обложку', 'Preserve cover')), value: _preserveCover, onChanged: _busy ? null : (v) { setState(() => _preserveCover = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Встраивать шрифты', 'Embed fonts')), value: _embedFonts, onChanged: _busy ? null : (v) { setState(() => _embedFonts = v); _saveConversionSettings(); }),
             ListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Одновременно загружать и конвертировать книг', 'Books loaded and converted simultaneously')), subtitle: Text(_t('Больше потоков ускоряет пакетную обработку, но увеличивает расход памяти.', 'More workers can speed up batches but use more memory.')), trailing: DropdownButton<int>(value: _concurrentBooks, items: [1, 2, 3, 4].map((value) => DropdownMenuItem<int>(value: value, child: Text('$value'))).toList(), onChanged: _busy ? null : (value) { if (value == null) return; setState(() => _concurrentBooks = value); _saveConversionSettings(); })),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Разделять длинные главы', 'Split long chapters')), value: _splitChapters, onChanged: _busy ? null : (v) { setState(() => _splitChapters = v); _saveConversionSettings(); }),
            if (_splitChapters) Slider(value: _splitTargetKb.toDouble(), min: 1, max: 5000, divisions: 499, semanticFormatterCallback: (value) => _t('Целевой размер главы: ${value.round()} КБ', 'Chapter target size: ${value.round()} KB'), onChanged: _busy ? null : (v) => setState(() => _splitTargetKb = v.round())),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Предлагать разделение длинных глав', 'Suggest long chapter splits')), value: _suggestChapterSplits, onChanged: _busy ? null : (v) { setState(() => _suggestChapterSplits = v); _saveConversionSettings(); }),
            const SizedBox(height: 8),
            Text(_t('Распознавание PDF (OCR)', 'PDF text recognition (OCR)'), style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700)),
            _optionDropdown(_t('Режим OCR', 'OCR mode'), _pdfOcrMode, {
              'auto': _t('Сканированные или почти пустые страницы', 'Scanned or nearly empty pages'),
              'all': _t('Все страницы', 'All pages'),
              'off': _t('Выключено', 'Off'),
            }, (v) { setState(() => _pdfOcrMode = v); _saveConversionSettings(); }),
            _optionDropdown(_t('Языки OCR', 'OCR languages'), _pdfOcrLanguage, {
              'rus+eng': _t('Русский + английский', 'Russian + English'),
              'rus': _t('Русский', 'Russian'),
              'eng': _t('Английский', 'English'),
              'deu+eng': _t('Немецкий + английский', 'German + English'),
              'fra+eng': _t('Французский + английский', 'French + English'),
              'spa+eng': _t('Испанский + английский', 'Spanish + English'),
            }, (v) { setState(() => _pdfOcrLanguage = v); _saveConversionSettings(); }),
            Text(_t('Разрешение OCR: $_pdfOcrDpi DPI', 'OCR resolution: $_pdfOcrDpi DPI')),
            Slider(
              value: _pdfOcrDpi.toDouble(),
              min: 150,
              max: 600,
              divisions: 45,
              semanticFormatterCallback: (value) => _t(
                'Разрешение OCR: ${value.round()} DPI',
                'OCR resolution: ${value.round()} DPI',
              ),
              onChanged: _busy ? null : (value) => setState(() => _pdfOcrDpi = value.round()),
              onChangeEnd: (_) { _saveConversionSettings(); },
            ),
            Text(
              _t(
                'PDF OCR выполняется на подключённом сервере EInkXT Native; файл отправляется на настроенный вами сервер. Без сервера Android PDF не обрабатывает.',
                'PDF OCR runs on your configured EInkXT Native server, which receives the file. Android does not process PDF when offline.',
              ),
              style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant),
            ),
            const SizedBox(height: 8),
            _optionDropdown(_t('Сжатие EPUB', 'EPUB compression'), _outputCompression, {'standard': _t('Стандартное', 'Standard'), 'maximum': _t('Максимальное', 'Maximum'), 'fast': _t('Быстрое', 'Fast')}, (v) { setState(() => _outputCompression = v); _saveConversionSettings(); }),
            _optionDropdown(_t('Кодировка TXT/Markdown', 'TXT/Markdown encoding'), _txtEncoding, {'auto': 'Auto', 'utf-8': 'UTF-8', 'utf-8-sig': 'UTF-8 BOM', 'cp1251': 'Windows-1251', 'cp1252': 'Windows-1252', 'latin-1': 'Latin-1', 'utf-16': 'UTF-16', 'utf-16-le': 'UTF-16 LE', 'utf-16-be': 'UTF-16 BE', 'utf-32': 'UTF-32', 'utf-32-le': 'UTF-32 LE', 'utf-32-be': 'UTF-32 BE'}, (v) { setState(() => _txtEncoding = v); _saveConversionSettings(); }),
            if (_books.isNotEmpty) OutlinedButton.icon(onPressed: _previewBusy || _busy ? null : _previewSelectedBook, icon: const Icon(Icons.preview_outlined), label: Text(_previewBusy ? _t('Анализ…', 'Analyzing…') : _t('Предпросмотр структуры', 'Preview structure'))),
            if (_chapterPreview != null) _buildChapterPreview(),
          ],
        )),
        if (_books.any((book) => book.name.toLowerCase().endsWith('.epub') || book.name.toLowerCase().endsWith('.kepub')))
          Card(child: ExpansionTile(
            leading: Icon(Icons.fact_check_outlined, color: Theme.of(context).colorScheme.primary),
            title: Text(_t('Аудит и исправление EPUB', 'EPUB audit and repair')),
            children: [
              Wrap(spacing: 8, children: [
                OutlinedButton.icon(onPressed: _epubBusy || _busy ? null : _auditSelectedEpub, icon: const Icon(Icons.fact_check_outlined), label: Text(_t('Проверить EPUB', 'Audit EPUB'))),
                FilledButton.tonalIcon(onPressed: _epubBusy || _busy || !_canRepairAuditedEpub ? null : _repairSelectedEpub, icon: const Icon(Icons.build_circle_outlined), label: Text(_t('Исправить', 'Repair'))),
              ]),
              if (_epubAudit != null) Padding(padding: const EdgeInsets.all(12), child: _buildEpubAuditReport()),
            ],
          )),
        if (_messages.isNotEmpty)
          Card(child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: _messages.map((message) => Padding(padding: const EdgeInsets.symmetric(vertical: 4), child: Text(message))).toList()),
          )),
      ],
    );
  }

  Widget _buildSettingsPage(BuildContext context) => ListView(
    padding: const EdgeInsets.fromLTRB(16, 14, 16, 28),
    children: [
      _buildServerCard(),
      const SizedBox(height: 12),
      Card(child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [Icon(Icons.phone_android_rounded, color: Theme.of(context).colorScheme.primary), const SizedBox(width: 12), Text(_t('Приложение', 'Application'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))]),
          const SizedBox(height: 10),
          _optionDropdown(_t('Язык интерфейса', 'Interface language'), _language, {'system': _t('Система', 'System'), 'ru': _t('Русский', 'Russian'), 'en': 'English'}, (value) { setState(() => _language = value); _saveConversionSettings(); }),
          _optionDropdown(_t('Тема оформления', 'Appearance'), _themeMode, {'system': _t('Как в системе', 'System default'), 'light': _t('Светлая', 'Light'), 'dark': _t('Тёмная', 'Dark')}, (value) {
            setState(() => _themeMode = value);
            appThemeMode.value = switch (value) { 'light' => ThemeMode.light, 'dark' => ThemeMode.dark, _ => ThemeMode.system };
            _saveConversionSettings();
          }),
        ]),
      )),
      const SizedBox(height: 12),
      Card(child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [Icon(Icons.tune_rounded, color: Theme.of(context).colorScheme.primary), const SizedBox(width: 12), Text(_t('Конвертация', 'Conversion'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))]),
          const SizedBox(height: 10),
          _optionDropdown(_t('Профиль по умолчанию', 'Default profile'), _profile, {for (final p in _profiles) p.id: _readerProfileName(p)}, (value) { setState(() => _applyReaderProfile(value)); _saveConversionSettings(); }),
          _optionDropdown(_t('Формат по умолчанию', 'Default format'), _output, {for (final item in _outputItems()) item.value!: (item.child as Text).data ?? item.value!}, (value) { setState(() => _output = value); _saveConversionSettings(); }),
          SwitchListTile(contentPadding: EdgeInsets.zero, secondary: const Icon(Icons.folder_outlined), title: Text(_t('Сохранять в выбранную папку', 'Save to selected folder')), value: _saveToSelectedFolder, onChanged: (value) { setState(() => _saveToSelectedFolder = value); _saveConversionSettings(); }),
          if (_saveToSelectedFolder) Padding(
            padding: const EdgeInsets.only(left: 44, bottom: 8),
            child: OutlinedButton.icon(onPressed: _busy ? null : _chooseOutputFolder, icon: const Icon(Icons.folder_open_outlined), label: Text(_outputFolderLabel ?? _t('Выбрать папку', 'Choose folder'))),
          ),
          SwitchListTile(contentPadding: EdgeInsets.zero, secondary: const Icon(Icons.sync_rounded), title: Text(_t('Перезаписывать существующие файлы', 'Overwrite existing files')), value: _overwriteExisting, onChanged: (value) { setState(() => _overwriteExisting = value); _saveConversionSettings(); }),
          Padding(padding: const EdgeInsets.only(left: 44, bottom: 8), child: Text(_t('Работает при сохранении в выбранную папку. Если папка не выбрана, Android предложит сохранить каждый файл отдельно.', 'Applies when saving to the selected folder. Without a selected folder, Android asks where to save each file.'), style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant))),
          SwitchListTile(contentPadding: EdgeInsets.zero, secondary: const Icon(Icons.open_in_new_rounded), title: Text(_t('Открывать результат после конвертации', 'Open result after conversion')), value: _openAfterConversion, onChanged: (value) { setState(() => _openAfterConversion = value); _saveConversionSettings(); }),
        ]),
      )),
    ],
  );

  Widget _buildTopTabs() => Container(
    decoration: BoxDecoration(
      color: Theme.of(context).colorScheme.surface,
      border: Border(bottom: BorderSide(color: Theme.of(context).dividerColor.withValues(alpha: 0.45))),
    ),
    child: Row(children: [
      _topTab(0, Icons.sync_rounded, _t('Конвертер', 'Converter')),
      _topTab(1, Icons.settings_outlined, _t('Настройки', 'Settings')),
    ]),
  );

  Widget _topTab(int index, IconData icon, String label) {
    final selected = _selectedTab == index;
    final primary = Theme.of(context).colorScheme.primary;
    return Expanded(child: Semantics(
      container: true,
      button: true,
      selected: selected,
      label: label,
      child: InkWell(
      excludeFromSemantics: true,
      onTap: () => setState(() => _selectedTab = index),
      child: Container(
        height: 56,
        decoration: BoxDecoration(border: Border(bottom: BorderSide(color: selected ? primary : Colors.transparent, width: 3))),
        child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
          Icon(icon, size: 22, color: selected ? primary : Theme.of(context).colorScheme.onSurfaceVariant),
          const SizedBox(width: 6),
          Flexible(child: Text(
            label,
            maxLines: 1,
            softWrap: false,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(color: selected ? primary : Theme.of(context).colorScheme.onSurfaceVariant, fontWeight: selected ? FontWeight.w700 : FontWeight.w500),
          )),
        ]),
      ),
      ),
    ));
  }

  Widget _buildConverterFooter() => SafeArea(
    top: false,
    child: Container(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 10),
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.surface,
        border: Border(top: BorderSide(color: Theme.of(context).dividerColor.withValues(alpha: 0.45))),
      ),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Semantics(
          container: true,
          liveRegion: true,
          label: _t('Файлов в очереди: ${_books.length}', 'Files in queue: ${_books.length}'),
          child: const SizedBox.shrink(),
        ),
        SizedBox(
          width: double.infinity,
          height: 54,
          child: FilledButton.icon(
            onPressed: _books.isEmpty || _busy || !_canConvertAll ? null : _convert,
            icon: _busy ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Icon(Icons.sync_rounded),
            label: Text(_busy ? _t('Конвертация…', 'Converting…') : _t('Конвертировать (${_books.length})', 'Convert (${_books.length})'), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
          ),
        ),
        const SizedBox(height: 8),
        Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
          decoration: BoxDecoration(color: Theme.of(context).colorScheme.surfaceContainerHighest, borderRadius: BorderRadius.circular(12)),
          child: Row(children: [
            Icon(_busy ? Icons.hourglass_top_rounded : Icons.note_add_outlined, size: 20, color: Theme.of(context).colorScheme.onSurfaceVariant),
            const SizedBox(width: 8),
            Expanded(child: Semantics(
              liveRegion: true,
              label: _busy ? _t('Выполняется конвертация', 'Conversion in progress') : (_books.isEmpty ? _t('Добавьте книги для начала', 'Add books to get started') : (_canConvertAll ? _t('Готово к конвертации', 'Ready to convert') : _t('Для части файлов требуется сервер', 'A server is required for some files'))),
              child: ExcludeSemantics(child: Text(
                _busy ? _t('Выполняется конвертация', 'Conversion in progress') : (_books.isEmpty ? _t('Добавьте книги для начала', 'Add books to get started') : (_canConvertAll ? _t('Готово к конвертации', 'Ready to convert') : _t('Для части файлов требуется сервер', 'A server is required for some files'))),
                style: Theme.of(context).textTheme.bodySmall,
              )),
            )),
            IconButton(
              visualDensity: VisualDensity.compact,
              tooltip: _t('Состояние конвертации', 'Conversion status'),
              onPressed: _messages.isEmpty ? null : () => _showMessage(_messages.join('\n')),
              icon: const Icon(Icons.info_outline_rounded, size: 20),
            ),
          ]),
        ),
      ]),
    ),
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      titleSpacing: 16,
      title: Row(children: [
        Icon(Icons.menu_book_rounded, color: Theme.of(context).colorScheme.primary, size: 30),
        const SizedBox(width: 10),
        const Flexible(child: Text('EInkXT Book Converter', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700), overflow: TextOverflow.ellipsis)),
      ]),
      actions: [
        if (_selectedTab == 0)
          IconButton(
            tooltip: _t('Добавить папку', 'Add folder'),
            onPressed: _busy ? null : _pickFolder,
            icon: const Icon(Icons.folder_outlined),
          ),
        PopupMenuButton<String>(
          tooltip: _t('Дополнительные действия', 'More actions'),
          onSelected: (value) {
            if (value == 'settings') setState(() => _selectedTab = 1);
            if (value == 'clear' && !_busy) _clearQueue();
          },
          itemBuilder: (_) => [
            PopupMenuItem(value: 'settings', child: Text(_t('Настройки', 'Settings'))),
            PopupMenuItem(
              value: 'clear',
              enabled: !_busy,
              child: Text(_t('Очистить список', 'Clear list')),
            ),
          ],
        ),
      ],
      bottom: PreferredSize(preferredSize: const Size.fromHeight(56), child: _buildTopTabs()),
    ),
    body: SafeArea(
      top: false,
      child: IndexedStack(
        index: _selectedTab,
        children: [_buildConverterPage(context), _buildSettingsPage(context)],
      ),
    ),
    bottomNavigationBar: _selectedTab == 0 ? _buildConverterFooter() : null,
  );
}

/// Draws the dotted upload target used by the Android reference layout.
class _DashedRoundedBorderPainter extends CustomPainter {
  const _DashedRoundedBorderPainter({required this.color});

  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    if (size.width <= 0 || size.height <= 0) return;
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..strokeCap = StrokeCap.round;
    final rect = Offset.zero & size;
    final path = Path()
      ..addRRect(RRect.fromRectAndRadius(
        rect.deflate(1.5),
        const Radius.circular(16),
      ));
    for (final metric in path.computeMetrics()) {
      var distance = 0.0;
      while (distance < metric.length) {
        final end = (distance + 7.0).clamp(0.0, metric.length).toDouble();
        canvas.drawPath(metric.extractPath(distance, end), paint);
        distance = end + 5.0;
      }
    }
  }

  @override
  bool shouldRepaint(covariant _DashedRoundedBorderPainter oldDelegate) =>
      oldDelegate.color != color;
}

, caseSensitive: false), '.txt');
    }
    if (useServer) {
      if (capabilities != null && inputBytes.length > capabilities.maxUploadBytes) {
        throw FormatException(_t('Файл превышает лимит сервера ${(capabilities.maxUploadBytes / (1024 * 1024)).toStringAsFixed(0)} МБ.', 'File exceeds the server limit of ${(capabilities.maxUploadBytes / (1024 * 1024)).toStringAsFixed(0)} MiB.'));
      }
      return _apiService.convert(
        baseUrl: _serverUrlController.text.trim(), fileName: book.name, input: inputBytes,
        outputFormat: _output, backend: _serverBackend,
        options: {..._serverOptions(), if (metadataEdits.isNotEmpty) 'metadata_overrides': metadataEdits,
          if (coverEdits.isNotEmpty) 'cover_override': coverEdits,
          if (imageExclusions.isNotEmpty) 'image_optimization_exclusions': imageExclusions.toList()},
      );
    }
    if (_canUseLocal(book)) {
      return _service.convert(
        fileName: book.name,
        input: inputBytes,
        outputFormat: _localOutput,
        optimizeImages: _optimizeImages,
        optimizeCoverImages: _optimizeCoverImages,
        optimizeInteriorImages: _optimizeInteriorImages,
        imageMaxSide: _imageMaxSide,
        grayscaleImages: _grayscaleImages,
        rasterTone: _rasterTone,
        jpegQuality: _jpegQuality.round(),
        txtEncoding: _txtEncoding,
        txtLineMode: _txtLineMode,
        paragraphDetection: _paragraphDetection,
        splitChapters: _splitChapters,
        splitTargetKb: _splitTargetKb,
        metadataEdits: metadataEdits,
        coverOverride: coverEdits,
        imageOptimizationExclusions: imageExclusions.toList(),
      );
    }
    throw FormatException(_t('Для этого файла или формата требуется подключить нативный сервер.', 'This file or format requires a connected native server.'));
  }

  RasterTone get _rasterTone => RasterTone(
    brightness: _imageBrightness / 100,
    contrast: _imageContrast / 100,
    whitening: _imageWhitening,
    grayLevels: _imageGrayLevels == 0 ? null : _imageGrayLevels,
    dither: _imageDither,
  );

  void _applyImageProcessingPreset(ImageProcessingPreset preset) {
    _imagePreset = preset;
    if (preset == ImageProcessingPreset.custom) return;
    final tone = preset.tone;
    _optimizeImages = preset.optimize;
    _grayscaleImages = tone.grayLevels != null;
    _imageBrightness = (tone.brightness * 100).round();
    _imageContrast = (tone.contrast * 100).round();
    _imageWhitening = tone.whitening;
    _imageGrayLevels = tone.grayLevels ?? 0;
    _imageDither = tone.dither ?? ImageDither.none;
  }

  void _applyReaderProfile(String value) {
    _profile = value;
    if (value == 'custom') return;
    final selected = selectedProfileFor(value);
    _jpegQuality = selected.jpegQuality.toDouble();
    _imageMaxSide = selected.maxImageSide;
    if (_imagePreset == ImageProcessingPreset.custom) {
      _optimizeImages = selected.optimizeImages;
      _grayscaleImages = false;
      _imageGrayLevels = 0;
      _imageDither = ImageDither.none;
    }
  }

  void _editImageTone(VoidCallback change) {
    setState(() {
      change();
      _imagePreset = ImageProcessingPreset.custom;
    });
  }

  Future<void> _showImagePreview(SelectedBook book) async {
    final encoding = _txtEncoding;
    final optimize = _optimizeImages;
    final maxSide = _imageMaxSide;
    final grayscale = _grayscaleImages;
    final tone = _rasterTone;
    final quality = _jpegQuality.round();
    final extension = _extensionOf(book.name);
    final localImageExtension = switch (extension) {
      '.kepub.epub' || '.kepub' => 'kepub',
      '.fb2.zip' || '.fbz' => 'fb2zip',
      '.fb3.zip' => 'fb3zip',
      '.epub2' || '.epub3' => 'epub',
      _ => extension.replaceFirst('.', ''),
    };
    final serverCanInspect = _serverCapabilities?.bookImages == true &&
        (_serverCapabilities?.inputExtensions.contains(extension) ?? false);
    final useServerPreview =
        !ConversionService.supportedInputs.contains(localImageExtension) &&
            serverCanInspect;
    final localCoverFormats = const {
      'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip',
    };
    final serverCoverFormats = const {
      'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip',
      'mobi', 'azw', 'azw3', 'azw8',
    };
    final serverCanEditCover = _serverBackend != 'calibre' &&
        _serverCapabilities?.bookImages == true &&
        (_serverCapabilities?.outputFormats.containsKey(_output) ?? false) &&
        serverCoverFormats.contains(_output);
    final coverEditingEnabled =
        (localCoverFormats.contains(_output) && _canUseLocal(book)) ||
            serverCanEditCover;
    Uint8List? serverInput;
    final edits = await showModalBottomSheet<Map<String, Object?>>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (context) => ImagePreviewSheet(
        load: () async {
          final input = await book.loadBytes(english: _useEnglish);
          if (useServerPreview) {
            serverInput = input;
            return _apiService.inspectBookImages(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: input,
              options: _serverOptions(),
              english: _useEnglish,
            );
          }
          return _service.inspectBookImages(
            fileName: book.name, input: input, txtEncoding: encoding,
          );
        },
        english: _useEnglish,
        optimizationEnabled: optimize,
        optimizeCoverImages: _optimizeCoverImages,
        optimizeInteriorImages: _optimizeInteriorImages,
        coverEditingEnabled: coverEditingEnabled,
        coverOverride: _coverEdits[book] ?? const <String, Object>{},
        imageOptimizationExclusions: _imageOptimizationEdits[book] ?? const <String>{},
        render: (asset, optimizeAsset) {
          if (asset.remoteIndex != null) {
            final input = serverInput;
            if (input == null) {
              throw StateError(_t(
                'Исходная книга недоступна для предпросмотра на сервере.',
                'The source book is unavailable for server preview.',
              ));
            }
            final exclusions = Set<String>.of(_imageOptimizationEdits[book] ?? const {});
            final key = asset.optimizationKey;
            if (optimizeAsset) exclusions.remove(key);
            return _apiService.previewBookImage(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: input,
              asset: asset,
              optimize: optimize && optimizeAsset,
              english: _useEnglish,
              options: {
                ..._serverOptions(),
                'image_optimization_exclusions': exclusions.toList(),
              },
            );
          }
          return _service.previewImage(
            asset, optimize: optimize && optimizeAsset, maxSide: maxSide,
            grayscale: grayscale, rasterTone: tone, jpegQuality: quality,
          );
        },
      ),
    );
    if (!mounted || edits == null) return;
    setState(() {
      final cover = (edits['coverOverride'] as Map?)?.cast<String, Object>() ?? const <String, Object>{};
      if (cover.isEmpty) {
        _coverEdits.remove(book);
      } else {
        _coverEdits[book] = cover;
      }
      final exclusions = (edits['imageOptimizationExclusions'] as List?)?.whereType<String>().toSet() ?? <String>{};
      if (exclusions.isEmpty) { _imageOptimizationEdits.remove(book); }
      else { _imageOptimizationEdits[book] = exclusions; }
    });
  }

  Future<void> _convert() async {
    if (_books.isEmpty || _busy || !_canConvertAll) return;
    if (_books.any((book) => book.relativeOutputDirectory.isNotEmpty) &&
        (!_saveToSelectedFolder || _outputFolderLabel == null)) {
      _showMessage(_t(
        'Для сохранения структуры подпапок выберите папку назначения и включите сохранение в неё.',
        'To preserve subfolders, choose an output folder and enable saving to it.',
      ));
      return;
    }
    final localMetadataFormats = const {'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip'};
    final serverMetadataFormat = _serverBackend != 'calibre' &&
        (_serverCapabilities?.outputFormats.containsKey(_output) ?? false);
    if (_metadataEdits.isNotEmpty &&
        !localMetadataFormats.contains(_output) &&
        !serverMetadataFormat) {
      _showMessage(_t(
        'Для применения изменений выберите EPUB, FB2 или FB3 офлайн либо MOBI/AZW3 на подключённом сервере.',
        'Choose EPUB, FB2 or FB3 offline, or MOBI/AZW3 through a connected server, to apply the metadata edits.',
      ));
      return;
    }
    final localCoverFormats = localMetadataFormats;
    const serverCoverFormats = {
      'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip',
      'mobi', 'azw', 'azw3', 'azw8',
    };
    final serverCoverFormat = _serverBackend != 'calibre' &&
        _serverCapabilities?.bookImages == true &&
        serverCoverFormats.contains(_output) &&
        (_serverCapabilities?.outputFormats.containsKey(_output) ?? false);
    final coverEditsSupported = _coverEdits.keys.every((book) =>
        (localCoverFormats.contains(_output) && _canUseLocal(book)) ||
        (serverCoverFormat && _canUseServer(book)));
    if (_coverEdits.isNotEmpty && !coverEditsSupported) {
      _showMessage(_t(
        'Офлайн изменение обложки доступно для EPUB, FB2 и FB3. Для других поддерживаемых форматов выберите подключённый встроенный сервер.',
        'Offline cover editing is available for EPUB, FB2 and FB3. Choose a connected native server for other supported formats.',
      ));
      return;
    }
    if (_serverBackend == 'calibre' && _books.any((book) =>
        (_imageOptimizationEdits[book]?.isNotEmpty ?? false) && !_canUseLocal(book))) {
      _showMessage(_t(
        'Исключения обработки изображений требуют офлайн- или встроенного движка.',
        'Per-image optimization exclusions require the offline or native engine.',
      ));
      return;
    }
    await _saveConversionSettings();
    setState(() { _busy = true; _messages.clear(); });
    try {
      String? outputFolder = _saveToSelectedFolder ? _outputFolderLabel : null;
      final writtenOutputNames = <String>{};
      for (var offset = 0; offset < _books.length; offset += _concurrentBooks) {
        final batch = _books.skip(offset).take(_concurrentBooks).toList(growable: false);
        final failures = <SelectedBook, Object>{};
        final convertedBooks = await Future.wait<ConvertedBook?>(batch.map((book) async {
          try { return await _convertOneBook(book); }
          catch (error) { failures[book] = error; return null; }
        }));
        for (var index = 0; index < batch.length; index++) {
          final book = batch[index];
          final converted = convertedBooks[index];
          String message;
          if (converted == null) {
            final error = failures[book];
            message = localizedConversionFailureMessage(
              queueLabel: book.queueLabel,
              error: error,
              english: _useEnglish,
            );
          } else {
            try {
              String? savedPath;
              var requestedFileName = converted.fileName;
              final relativeDirectory = book.relativeOutputDirectory;
              String outputIdentity(String name) => '$relativeDirectory/$name'.toLowerCase();
              if (!writtenOutputNames.add(outputIdentity(requestedFileName))) {
                for (var index = 2;; index++) {
                  final candidate = _collisionOutputFileName(converted.fileName, index);
                  if (writtenOutputNames.add(outputIdentity(candidate))) {
                    requestedFileName = candidate;
                    break;
                  }
                }
              }
              final overwriteExisting = _overwriteExisting &&
                  requestedFileName.toLowerCase() == converted.fileName.toLowerCase();
              if (outputFolder != null) {
                try {
                  savedPath = await _batchOutputService.saveFile(fileName: requestedFileName, bytes: converted.bytes, mimeType: converted.mimeType, overwrite: overwriteExisting, relativeDirectory: relativeDirectory);
                } catch (_) {
                  if (relativeDirectory.isNotEmpty) rethrow;
                  // A revoked SAF grant invalidates the batch destination for every remaining book.
                  outputFolder = null;
                  _outputFolderLabel = null;
                  _messages.add(_t(
                    'Не удалось сохранить файл в выбранную папку. Выберите место сохранения в открывшемся диалоге.',
                    'Could not save to the selected folder. Choose a save location in the file dialog.',
                  ));
                  final savedUri = await FilePicker.saveFile(fileName: requestedFileName, bytes: converted.bytes, mimeType: converted.mimeType);
                  savedPath = savedUri?.toString();
                }
              } else {
                if (relativeDirectory.isNotEmpty) {
                  throw StateError(_t(
                    'Доступ к папке назначения потерян. Выберите папку повторно и запустите пакетную конвертацию ещё раз.',
                    'Output folder access was lost. Choose the folder again and restart batch conversion.',
                  ));
                }
                final savedUri = await FilePicker.saveFile(fileName: requestedFileName, bytes: converted.bytes, mimeType: converted.mimeType);
                savedPath = savedUri?.toString();
              }
              var savedFileName = requestedFileName;
              if (savedPath != null) {
                try {
                  final actualName = await _directoryChannel.invokeMethod<String>(
                    'queryOutputFileName',
                    {'uri': savedPath},
                  );
                  if (actualName != null && actualName.isNotEmpty) savedFileName = actualName;
                } catch (_) {
                  // Keep the requested filename if a provider cannot report the saved display name.
                }
              }
              if (savedPath != null && _openAfterConversion) {
                try { await _directoryChannel.invokeMethod<void>('openOutputFile', {'uri': savedPath, 'mimeType': converted.mimeType}); }
                catch (_) {
                  _messages.add(_t(
                    'Файл сохранён, но открыть его не удалось. Откройте его вручную в приложении для чтения.',
                    'The file was saved but could not be opened. Open it manually in a reading app.',
                  ));
                }
              }
              final savedDisplayPath = relativeDirectory.isEmpty ? savedFileName : '$relativeDirectory/$savedFileName';
              message = savedPath == null ? _t('${book.queueLabel}: сохранение отменено.', '${book.queueLabel}: saving was cancelled.') : _t('${book.queueLabel} → $savedDisplayPath: готово.', '${book.queueLabel} → $savedDisplayPath: complete.');
            } catch (error) {
              final detail = error is FormatException
                  ? error.message
                  : error is StateError
                      ? error.message
                      : null;
              message = detail == null
                  ? _t(
                      '${book.queueLabel}: не удалось сохранить файл. Проверьте доступ к месту сохранения и попробуйте снова.',
                      '${book.queueLabel}: could not save the file. Check access to the save location and try again.',
                    )
                  : '${book.queueLabel}: $detail';
            }
          }
          _messages.add(message);
          if (mounted) setState(() {});
        }
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _editMetadata(SelectedBook book) async {
    final encoding = _txtEncoding;
    late final metadataRequest = _readMetadata(book, encoding);
    final changes = await showDialog<Map<String, Object>>(
      context: context,
      builder: (context) => FutureBuilder<Map<String, Object>>(
        future: metadataRequest,
        builder: (context, snapshot) {
          if (snapshot.data case final metadata?) {
            return MetadataEditor(source: metadata, edits: _metadataEdits[book] ?? {}, english: _useEnglish);
          }
          if (snapshot.hasError) {
            return AlertDialog(
              content: Text(_t(
                'Не удалось прочитать метаданные книги. Проверьте файл и повторите попытку.',
                'Could not read the book metadata. Check the file and try again.',
              )),
              actions: [TextButton(onPressed: () => Navigator.pop(context), child: Text(_t('Закрыть', 'Close')))],
            );
          }
          return AlertDialog(content: Text(_t('Чтение метаданных…', 'Reading book metadata…')));
        },
      ),
    );
    if (changes == null || !mounted || !_books.contains(book)) return;
    setState(() {
      if (changes.isEmpty) {
        _metadataEdits.remove(book);
      } else {
        _metadataEdits[book] = changes;
      }
    });
  }

  Future<Map<String, Object>> _readMetadata(SelectedBook book, String encoding) async =>
      _service.inspectBookMetadata(fileName: book.name, input: await book.loadBytes(english: _useEnglish), txtEncoding: encoding);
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
      final inputBytes = await book.loadBytes(english: _useEnglish);
      final report = canUseServer
          ? await _apiService.previewChapterSplit(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: inputBytes,
              options: _serverOptions(),
            )
          : await _service.analyzeStructure(
              fileName: book.name,
              input: inputBytes,
              targetKb: _splitTargetKb,
              longSectionThresholdWords: _longSectionThresholdWords,
            );
      if (mounted) setState(() => _chapterPreview = report);
    } catch (_) {
      if (mounted) {
        setState(() => _messages.add(_t(
          'Не удалось проанализировать структуру книги. Проверьте файл и повторите попытку.',
          'Could not analyze the book structure. Check the file and try again.',
        )));
      }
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
      final inputBytes = await book.loadBytes(english: _useEnglish);
      final report = _serverCapabilities == null
          ? await _service.auditEpub(fileName: book.name, input: inputBytes)
          : await _apiService.auditEpub(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: inputBytes,
            );
      if (mounted) setState(() => _epubAudit = report);
    } catch (_) {
      if (mounted) {
        setState(() => _messages.add(_t(
          'Не удалось проверить EPUB. Проверьте файл и повторите попытку.',
          'Could not audit the EPUB. Check the file and try again.',
        )));
      }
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
      final inputBytes = await book.loadBytes(english: _useEnglish);
      final repaired = offline
          ? await _service.repairEpub(
              fileName: book.name,
              input: inputBytes,
              approvals: approvals,
            )
          : await _apiService.repairEpub(
              baseUrl: _serverUrlController.text.trim(),
              fileName: book.name,
              input: inputBytes,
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
    } catch (_) {
      if (mounted) {
        setState(() => _messages.add(_t(
          'Не удалось исправить EPUB. Исходная книга не изменена; проверьте файл и место сохранения.',
          'Could not repair the EPUB. The source book was not changed; check the file and save location.',
        )));
      }
    } finally {
      if (mounted) setState(() => _epubBusy = false);
    }
  }

  bool get _canRepairAuditedEpub {
    final unique = (_epubAudit?['unique_repairs'] as List?) ?? const [];
    return unique.isNotEmpty || _epubRepairChoices.isNotEmpty;
  }

  String _localizedEpubAuditWarning(String warning) {
    if (warning.startsWith('Некорректный или повторяющийся элемент manifest')) {
      return _t('В EPUB есть некорректная запись manifest.', 'The EPUB has an invalid manifest entry.');
    }
    if (warning.startsWith('Небезопасная ссылка manifest')) {
      return _t('В EPUB есть небезопасная ссылка manifest.', 'The EPUB has an unsafe manifest link.');
    }
    if (warning.startsWith('Небезопасная ссылка на ресурс')) {
      return _t('В EPUB есть небезопасная ссылка на ресурс.', 'The EPUB has an unsafe resource link.');
    }
    if (warning.startsWith('Не удалось проверить ресурсы XML')) {
      return _t('Не удалось проверить ссылки в XML-ресурсе EPUB.', 'Could not check links in an EPUB XML resource.');
    }
    if (warning.startsWith('Не удалось проверить CSS')) {
      return _t('Не удалось проверить ссылки в CSS-ресурсе EPUB.', 'Could not check links in an EPUB CSS resource.');
    }
    if (warning.startsWith('Не удалось разобрать XML-ресурс')) {
      return _t('Не удалось разобрать XML-ресурс EPUB.', 'Could not parse an EPUB XML resource.');
    }
    return _t('Анализатор EPUB обнаружил предупреждение.', 'The EPUB analyzer reported a warning.');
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
              final issueMessage = issue['kind'] == 'invalid-link'
                  ? _t('Некорректная ссылка EPUB.', 'Invalid EPUB link.')
                  : issue['message'] ?? issue['target'] ?? '';
              return Padding(
                padding: const EdgeInsets.only(top: 5),
                child: Text(
                  '• ${issue['kind'] ?? 'issue'}: $issueMessage',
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
              child: Text('• ${_localizedEpubAuditWarning(warning)}', style: const TextStyle(color: Colors.orangeAccent, fontSize: 12)),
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
    child: Padding(
      padding: const EdgeInsets.all(16),
      child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        Row(children: [
          Icon(Icons.dns_rounded, color: Theme.of(context).colorScheme.primary),
          const SizedBox(width: 12),
          Expanded(child: Text(_t('Сервер', 'Server'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))),
        ]),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: Text(_t('Использовать сервер', 'Use server')),
          secondary: const Icon(Icons.storage_rounded),
          value: _serverEnabled,
          onChanged: _busy || _serverBusy ? null : _toggleServer,
        ),
        TextField(
          controller: _serverUrlController,
          enabled: _serverEnabled && !_busy && !_serverBusy,
          keyboardType: TextInputType.url,
          decoration: InputDecoration(
            labelText: _t('Адрес сервера', 'Server address'),
            hintText: 'https://converter.example.com',
            prefixIcon: const Icon(Icons.link_rounded),
          ),
          onSubmitted: (_) => _connectServer(),
        ),
        const SizedBox(height: 10),
        TextField(
          controller: _apiKeyController,
          enabled: _serverEnabled && !_busy && !_serverBusy,
          obscureText: !_showApiKey,
          decoration: InputDecoration(
            labelText: _t('Ключ API (опционально)', 'API key (optional)'),
            prefixIcon: const Icon(Icons.lock_outline_rounded),
            suffixIcon: IconButton(
              tooltip: _showApiKey ? _t('Скрыть ключ', 'Hide key') : _t('Показать ключ', 'Show key'),
              icon: Icon(_showApiKey ? Icons.visibility_off_outlined : Icons.visibility_outlined),
              onPressed: () => setState(() => _showApiKey = !_showApiKey),
            ),
          ),
          onChanged: (value) { _apiService.apiKey = value.trim(); _saveConversionSettings(); },
        ),
        const SizedBox(height: 12),
        Wrap(spacing: 10, runSpacing: 8, crossAxisAlignment: WrapCrossAlignment.center, children: [
          OutlinedButton.icon(
            onPressed: !_serverEnabled || _busy || _serverBusy ? null : _connectServer,
            icon: _serverBusy ? const SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.link_rounded),
            label: Text(_serverBusy ? _t('Проверка…', 'Checking…') : _t('Проверить соединение', 'Test connection')),
          ),
          Row(mainAxisSize: MainAxisSize.min, children: [
            Icon(_serverCapabilities == null ? Icons.info_outline : Icons.check_circle, color: _serverCapabilities == null ? Theme.of(context).colorScheme.onSurfaceVariant : const Color(0xFF16833B), size: 20),
            const SizedBox(width: 6),
            Text(_serverStatus, style: TextStyle(color: _serverCapabilities == null ? Theme.of(context).colorScheme.onSurfaceVariant : const Color(0xFF16833B), fontWeight: FontWeight.w600)),
          ]),
        ]),
        if (_serverCapabilities != null && _serverCapabilities!.availableBackends.length > 1)
          _optionDropdown(_t('Движок конвертации', 'Conversion engine'), _serverBackend, {
            'native': 'EInkXT Native',
            'calibre': 'Calibre',
            'auto': _t('Авто (сначала Native)', 'Auto (Native first)'),
          }, (value) { setState(() => _serverBackend = value); _saveConversionSettings(); }),
        if (_serverCapabilities != null)
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(_t('Предпочитать серверную конвертацию', 'Prefer server conversion')),
            value: _preferServer,
            onChanged: _busy ? null : (value) { setState(() => _preferServer = value); _saveConversionSettings(); },
          ),
        Text(_t('Для публичных адресов используйте HTTPS. API-ключ отправляется в заголовке X-API-Key.', 'Use HTTPS for public addresses. The API key is sent in the X-API-Key header.'), style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
      ]),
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

  String _formatBadge(String fileName) {
    final extension = _extensionOf(fileName);
    if (extension == '.fb2.zip' || extension == '.fbz') return 'FB2.ZIP';
    if (extension == '.fb3.zip') return 'FB3.ZIP';
    if (extension == '.kepub.epub' || extension == '.kepub') return 'KEPUB';
    return extension.replaceFirst('.', '').toUpperCase();
  }

  Color _fileAccent(String fileName) {
    final extension = _extensionOf(fileName);
    if (extension == '.pdf') return const Color(0xFFD94343);
    if (extension == '.md' || extension == '.markdown' || extension == '.txt') return const Color(0xFF65738A);
    if (extension.contains('fb')) return const Color(0xFF5948D1);
    return Theme.of(context).colorScheme.primary;
  }

  Future<void> _chooseOutputFolder() async {
    try {
      final label = await _batchOutputService.pickOutputDirectory();
      if (!mounted || label == null || label.isEmpty) return;
      setState(() => _outputFolderLabel = label);
      await _saveConversionSettings();
    } catch (_) {
      _showMessage(_t(
        'Не удалось выбрать папку вывода. Проверьте разрешение на доступ и попробуйте снова.',
        'Could not select the output folder. Check access permission and try again.',
      ));
    }
  }

  Future<void> _showAdvancedSettings() async {
    String presetLabel(ImageProcessingPreset preset) => switch (preset) {
      ImageProcessingPreset.custom => _t('Пользовательский', 'Custom'),
      ImageProcessingPreset.original => _t('Оригинал', 'Original'),
      ImageProcessingPreset.photo => _t('Фото', 'Photo'),
      ImageProcessingPreset.gray4 => _t('4 уровня серого', '4 gray levels'),
      ImageProcessingPreset.gray16 => _t('16 уровней серого', '16 gray levels'),
      ImageProcessingPreset.engraving => _t('Монохромная гравюра', 'Monochrome engraving'),
      ImageProcessingPreset.document => _t('Документ', 'Document'),
    };

    String ditherLabel(ImageDither algorithm) => switch (algorithm) {
      ImageDither.none => _t('Нет', 'None'),
      ImageDither.atkinson => _t('Аткинсон', 'Atkinson'),
      ImageDither.floydSteinberg => _t('Флойд — Стейнберг', 'Floyd–Steinberg'),
    };

    Widget percentSlider(String label, int value, int max, int divisions, ValueChanged<double>? onChanged) =>
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('$label: $value%'),
            Slider(
              value: value.toDouble(),
              max: max.toDouble(),
              divisions: divisions,
              semanticFormatterCallback: (value) => _t('$label: ${value.round()} процентов', '$label: ${value.round()} percent'),
              onChanged: onChanged,
            ),
          ],
        );

    await showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      showDragHandle: true,
      builder: (sheetContext) => StatefulBuilder(
        builder: (context, updateSheet) => Padding(
          padding: EdgeInsets.fromLTRB(20, 8, 20, MediaQuery.of(context).viewInsets.bottom + 24),
          child: SingleChildScrollView(child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(_t('Параметры обработки книги', 'Book processing parameters'), style: Theme.of(context).textTheme.titleLarge),
              const SizedBox(height: 12),
              DropdownButtonFormField<ImageProcessingPreset>(
                key: ValueKey(_imagePreset),
                initialValue: _imagePreset,
                isExpanded: true,
                decoration: InputDecoration(labelText: _t('Пресет обработки изображений', 'Image processing preset')),
                items: ImageProcessingPreset.values.map((preset) => DropdownMenuItem(
                  value: preset, child: Text(presetLabel(preset), overflow: TextOverflow.ellipsis),
                )).toList(),
                onChanged: (value) {
                  if (value == null) return;
                  setState(() => _applyImageProcessingPreset(value));
                  updateSheet(() {});
                  _saveConversionSettings();
                },
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(_t('Оптимизировать изображения', 'Optimize images')),
                value: _optimizeImages,
                onChanged: (value) { _editImageTone(() => _optimizeImages = value); updateSheet(() {}); _saveConversionSettings(); },
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(_t('Оптимизировать обложку', 'Optimize cover')),
                value: _optimizeCoverImages,
                onChanged: !_optimizeImages ? null : (value) { setState(() => _optimizeCoverImages = value); updateSheet(() {}); _saveConversionSettings(); },
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(_t('Оптимизировать изображения внутри книги', 'Optimize interior images')),
                value: _optimizeInteriorImages,
                onChanged: !_optimizeImages ? null : (value) { setState(() => _optimizeInteriorImages = value); updateSheet(() {}); _saveConversionSettings(); },
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: Text(_t('Оттенки серого', 'Grayscale')),
                value: _grayscaleImages,
                onChanged: !_optimizeImages ? null : (value) { _editImageTone(() => _grayscaleImages = value); updateSheet(() {}); _saveConversionSettings(); },
              ),
              percentSlider(
                _t('Яркость', 'Brightness'), _imageBrightness, 400, 80,
                !_optimizeImages ? null : (value) {
                  _editImageTone(() => _imageBrightness = value.round());
                  updateSheet(() {});
                },
              ),
              percentSlider(
                _t('Контраст', 'Contrast'), _imageContrast, 400, 80,
                !_optimizeImages ? null : (value) {
                  _editImageTone(() => _imageContrast = value.round());
                  updateSheet(() {});
                },
              ),
              percentSlider(
                _t('Осветление фона', 'Background whitening'), _imageWhitening, 100, 100,
                !_optimizeImages ? null : (value) {
                  _editImageTone(() => _imageWhitening = value.round());
                  updateSheet(() {});
                },
              ),
              if (_grayscaleImages) ...[
                DropdownButtonFormField<int>(
                  initialValue: _imageGrayLevels,
                  decoration: InputDecoration(labelText: _t('Уровни серого', 'Gray levels')),
                  items: [0, 2, 4, 16, 256].map((levels) => DropdownMenuItem(
                    value: levels, child: Text(levels == 0 ? _t('Авто', 'Automatic') : '$levels'),
                  )).toList(),
                  onChanged: !_optimizeImages ? null : (value) {
                    if (value == null) return;
                    _editImageTone(() => _imageGrayLevels = value);
                    updateSheet(() {});
                    _saveConversionSettings();
                  },
                ),
                DropdownButtonFormField<ImageDither>(
                  initialValue: _imageDither,
                  decoration: InputDecoration(labelText: _t('Дизеринг', 'Dithering')),
                  items: ImageDither.values.map((algorithm) => DropdownMenuItem(
                    value: algorithm, child: Text(ditherLabel(algorithm)),
                  )).toList(),
                  onChanged: !_optimizeImages || _imageGrayLevels == 256 ? null : (value) {
                    if (value == null) return;
                    _editImageTone(() => _imageDither = value);
                    updateSheet(() {});
                    _saveConversionSettings();
                  },
                ),
              ],
              Text(_t('Качество JPEG: ${_jpegQuality.round()}', 'JPEG quality: ${_jpegQuality.round()}')),
              Slider(value: _jpegQuality, min: 1, max: 100, divisions: 99, semanticFormatterCallback: (value) => _t('Качество JPEG: ${value.round()} процентов', 'JPEG quality: ${value.round()} percent'), onChanged: (value) { setState(() => _jpegQuality = value); updateSheet(() {}); }),
              Text(_t('Максимальная сторона изображения: $_imageMaxSide px', 'Maximum image side: $_imageMaxSide px')),
              Slider(value: _imageMaxSide.toDouble().clamp(64, 10000).toDouble(), min: 64, max: 10000, divisions: 248, semanticFormatterCallback: (value) => _t('Максимальная сторона изображения: ${value.round()} пикселей', 'Maximum image side: ${value.round()} pixels'), onChanged: (value) { setState(() { _imageMaxSide = value.round(); _profile = 'custom'; }); updateSheet(() {}); }),
              const SizedBox(height: 12),
              SizedBox(width: double.infinity, child: FilledButton(onPressed: () { _saveConversionSettings(); Navigator.pop(sheetContext); }, child: Text(_t('Готово', 'Done')))),
            ],
          )),
        ),
      ),
    );
  }

  Future<void> _showBookParameters() async {
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 8, 20, 24),
          child: Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(_t('Параметры книги', 'Book information'), style: Theme.of(context).textTheme.titleLarge),
            const SizedBox(height: 8),
            if (_books.isEmpty) Text(_t('Сначала добавьте книги в очередь.', 'Add books to the queue first.'))
            else ..._books.map((book) => ListTile(
              contentPadding: EdgeInsets.zero,
              leading: Icon(Icons.menu_book_outlined, color: _fileAccent(book.name)),
              title: Text(book.queueLabel, maxLines: 2, overflow: TextOverflow.ellipsis),
              subtitle: Text('${_formatBadge(book.name)} · ${(book.queuedSizeBytes / (1024 * 1024)).toStringAsFixed(2)} MiB'),
            )),
            const SizedBox(height: 8),
            SizedBox(width: double.infinity, child: FilledButton(onPressed: () => Navigator.pop(sheetContext), child: Text(_t('Закрыть', 'Close')))),
          ]),
        ),
      ),
    );
  }

  Widget _buildConverterPage(BuildContext context) {
    final selectedProfile = _profiles.firstWhere((profile) => profile.id == _profile);
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 14, 16, 24),
      children: [
        CustomPaint(
          foregroundPainter: _DashedRoundedBorderPainter(
            color: Theme.of(context).colorScheme.outlineVariant,
          ),
          child: Card(
            margin: EdgeInsets.zero,
            clipBehavior: Clip.antiAlias,
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
            color: Theme.of(context).colorScheme.surface,
            child: Padding(
              padding: const EdgeInsets.fromLTRB(14, 20, 14, 14),
              child: Column(children: [
                Icon(Icons.note_add_outlined, size: 48, color: Theme.of(context).colorScheme.primary),
                const SizedBox(height: 10),
                Text(_t('Добавьте файлы или папку', 'Add files or a folder'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
                const SizedBox(height: 6),
                Text(_t('Поддерживаются: EPUB, FB2, MOBI, AZW3, TXT, RTF, HTML, MD, PDF и др.', 'Supported: EPUB, FB2, MOBI, AZW3, TXT, RTF, HTML, MD, PDF and more.'), textAlign: TextAlign.center, style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
                const SizedBox(height: 16),
                LayoutBuilder(builder: (context, constraints) {
                  final addFile = OutlinedButton.icon(
                    onPressed: _busy ? null : _pickBooks,
                    icon: const Icon(Icons.insert_drive_file_outlined),
                    label: Text(_t('Добавить файл', 'Add file')),
                  );
                  final addFolder = OutlinedButton.icon(
                    onPressed: _busy ? null : _pickFolder,
                    icon: const Icon(Icons.folder_outlined),
                    label: Text(_t('Добавить папку', 'Add folder')),
                  );
                  if (constraints.maxWidth < 400) {
                    return Column(children: [
                      SizedBox(width: double.infinity, child: addFile),
                      const SizedBox(height: 8),
                      SizedBox(width: double.infinity, child: addFolder),
                    ]);
                  }
                  return Row(children: [
                    Expanded(child: addFile),
                    const SizedBox(width: 10),
                    Expanded(child: addFolder),
                  ]);
                }),
              ]),
            ),
          ),
        ),
        if (_books.isNotEmpty) ...[
          const SizedBox(height: 12),
          Card(
            clipBehavior: Clip.antiAlias,
            child: Column(children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 10, 8, 6),
                child: Row(children: [
                  Expanded(child: Text(_t('Список файлов (${_books.length})', 'File list (${_books.length})'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))),
                  Semantics(
                    button: true,
                    enabled: !_busy,
                    label: _t('Очистить очередь файлов', 'Clear file queue'),
                    child: ExcludeSemantics(
                      child: TextButton(onPressed: _busy ? null : _clearQueue, child: Text(_t('Очистить', 'Clear'))),
                    ),
                  ),
                ]),
              ),
              const Divider(height: 1),
              ..._books.asMap().entries.map((entry) {
                final index = entry.key;
                final book = entry.value;
                final accent = _fileAccent(book.name);
                return Column(children: [
                  Semantics(
                    container: true,
                    explicitChildNodes: true,
                    label: _t('Файл ${book.queueLabel}', 'File ${book.queueLabel}'),
                    child: ListTile(
                      dense: false,
                      leading: Container(
                        width: 42, height: 42,
                        decoration: BoxDecoration(color: accent.withValues(alpha: 0.10), borderRadius: BorderRadius.circular(10)),
                        child: Icon(Icons.description_outlined, color: accent),
                      ),
                      title: Text(book.queueLabel, maxLines: 1, overflow: TextOverflow.ellipsis),
                      subtitle: Text(_useEnglish ? '${(book.queuedSizeBytes / 1024).toStringAsFixed(1)} KB' : '${(book.queuedSizeBytes / 1024).toStringAsFixed(1)} КБ'),
                      trailing: Row(mainAxisSize: MainAxisSize.min, children: [
                        Container(
                          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                          decoration: BoxDecoration(color: accent.withValues(alpha: 0.13), borderRadius: BorderRadius.circular(8)),
                          child: Text(_formatBadge(book.name), style: TextStyle(color: accent, fontSize: 11, fontWeight: FontWeight.w700)),
                        ),
                        PopupMenuButton<String>(
                          tooltip: _t('Действия с файлом ${book.queueLabel}', 'Actions for ${book.queueLabel}'),
                          onSelected: (value) {
                            if (value == 'remove') _removeQueuedBook(index);
                            if (value == 'images') _showImagePreview(book);
                            if (value == 'metadata') _editMetadata(book);
                          },
                          itemBuilder: (_) => [
                            if (!_busy && isSupportedInputName(book.name, _localInputExtensions))
                              PopupMenuItem(
                                value: 'images',
                                child: Text(_t('Предпросмотр изображений', 'Preview images')),
                              ),
                            if (!_busy && isSupportedInputName(book.name, _localInputExtensions))
                              PopupMenuItem(
                                value: 'metadata',
                                child: Text(_t('Изменить метаданные', 'Edit metadata')),
                              ),
                            PopupMenuItem(
                            value: 'remove',
                            child: Text(_t('Удалить файл ${book.queueLabel}', 'Remove ${book.queueLabel}')),
                          )],
                        ),
                      ]),
                    ),
                  ),
                  if (index != _books.length - 1) const Divider(height: 1, indent: 64),
                ]);
              }),
            ]),
          ),
        ],
        const SizedBox(height: 12),
        Card(child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(_t('Параметры конвертации', 'Conversion settings'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700)),
            const SizedBox(height: 10),
            Row(children: [
              Expanded(child: DropdownButtonFormField<String>(
                key: ValueKey('output-$_output'),
                initialValue: _output,
                isExpanded: true,
                decoration: InputDecoration(labelText: _t('Формат вывода', 'Output format')),
                items: _outputItems(),
                onChanged: _busy ? null : (value) { if (value != null) { setState(() => _output = value); _saveConversionSettings(); } },
              )),
              const SizedBox(width: 10),
              Expanded(child: DropdownButtonFormField<String>(
                key: ValueKey('profile-$_profile'),
                initialValue: _profile,
                isExpanded: true,
                decoration: InputDecoration(labelText: _t('Профиль', 'Profile')),
                items: _profiles.map((profile) => DropdownMenuItem(value: profile.id, child: Text(_readerProfileName(profile), overflow: TextOverflow.ellipsis))).toList(),
                onChanged: _busy ? null : (value) {
                  if (value == null) return;
                  setState(() => _applyReaderProfile(value));
                  _saveConversionSettings();
                },
              )),
            ]),
            const SizedBox(height: 10),
            Row(children: [
              Expanded(child: OutlinedButton.icon(onPressed: _busy ? null : _showAdvancedSettings, icon: const Icon(Icons.tune_rounded), label: Text(_t('Доп. настройки', 'Advanced')))),
              const SizedBox(width: 10),
              Expanded(child: OutlinedButton.icon(onPressed: _busy ? null : _showBookParameters, icon: const Icon(Icons.menu_book_outlined), label: Text(_t('Параметры книги', 'Book options')))),
            ]),
            const SizedBox(height: 8),
            Text(_t('Экран: ${selectedProfile.screen}', 'Screen: ${selectedProfile.screen}'), style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant)),
          ]),
        )),
        const SizedBox(height: 12),
        Card(child: ExpansionTile(
          leading: Icon(Icons.tune_rounded, color: Theme.of(context).colorScheme.primary),
          title: Text(_t('Расширенные параметры', 'Advanced conversion options')),
          subtitle: Text(_t('Структура, ресурсы, EPUB и текстовые параметры', 'Structure, resources, EPUB and text options')),
          childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
          children: [
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Очистка и нормализация', 'Cleanup and normalization')), value: _cleanup, onChanged: _busy ? null : (v) { setState(() => _cleanup = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Исправлять однозначные ресурсы EPUB', 'Repair unambiguous EPUB resources')), value: _repairResources, onChanged: _busy ? null : (v) { setState(() => _repairResources = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Перестроить оглавление', 'Rebuild table of contents')), value: _rebuildToc, onChanged: _busy ? null : (v) { setState(() => _rebuildToc = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять метаданные', 'Preserve metadata')), value: _preserveMetadata, onChanged: _busy ? null : (v) { setState(() => _preserveMetadata = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять стили', 'Preserve styles')), value: _preserveStyles, onChanged: _busy ? null : (v) { setState(() => _preserveStyles = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять внутренние ссылки', 'Preserve internal links')), value: _preserveInternalLinks, onChanged: _busy ? null : (v) { setState(() => _preserveInternalLinks = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять сноски', 'Preserve footnotes')), value: _preserveFootnotes, onChanged: _busy ? null : (v) { setState(() => _preserveFootnotes = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Сохранять обложку', 'Preserve cover')), value: _preserveCover, onChanged: _busy ? null : (v) { setState(() => _preserveCover = v); _saveConversionSettings(); }),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Встраивать шрифты', 'Embed fonts')), value: _embedFonts, onChanged: _busy ? null : (v) { setState(() => _embedFonts = v); _saveConversionSettings(); }),
             ListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Одновременно загружать и конвертировать книг', 'Books loaded and converted simultaneously')), subtitle: Text(_t('Больше потоков ускоряет пакетную обработку, но увеличивает расход памяти.', 'More workers can speed up batches but use more memory.')), trailing: DropdownButton<int>(value: _concurrentBooks, items: [1, 2, 3, 4].map((value) => DropdownMenuItem<int>(value: value, child: Text('$value'))).toList(), onChanged: _busy ? null : (value) { if (value == null) return; setState(() => _concurrentBooks = value); _saveConversionSettings(); })),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Разделять длинные главы', 'Split long chapters')), value: _splitChapters, onChanged: _busy ? null : (v) { setState(() => _splitChapters = v); _saveConversionSettings(); }),
            if (_splitChapters) Slider(value: _splitTargetKb.toDouble(), min: 1, max: 5000, divisions: 499, semanticFormatterCallback: (value) => _t('Целевой размер главы: ${value.round()} КБ', 'Chapter target size: ${value.round()} KB'), onChanged: _busy ? null : (v) => setState(() => _splitTargetKb = v.round())),
            SwitchListTile(contentPadding: EdgeInsets.zero, title: Text(_t('Предлагать разделение длинных глав', 'Suggest long chapter splits')), value: _suggestChapterSplits, onChanged: _busy ? null : (v) { setState(() => _suggestChapterSplits = v); _saveConversionSettings(); }),
            const SizedBox(height: 8),
            Text(_t('Распознавание PDF (OCR)', 'PDF text recognition (OCR)'), style: Theme.of(context).textTheme.titleSmall?.copyWith(fontWeight: FontWeight.w700)),
            _optionDropdown(_t('Режим OCR', 'OCR mode'), _pdfOcrMode, {
              'auto': _t('Сканированные или почти пустые страницы', 'Scanned or nearly empty pages'),
              'all': _t('Все страницы', 'All pages'),
              'off': _t('Выключено', 'Off'),
            }, (v) { setState(() => _pdfOcrMode = v); _saveConversionSettings(); }),
            _optionDropdown(_t('Языки OCR', 'OCR languages'), _pdfOcrLanguage, {
              'rus+eng': _t('Русский + английский', 'Russian + English'),
              'rus': _t('Русский', 'Russian'),
              'eng': _t('Английский', 'English'),
              'deu+eng': _t('Немецкий + английский', 'German + English'),
              'fra+eng': _t('Французский + английский', 'French + English'),
              'spa+eng': _t('Испанский + английский', 'Spanish + English'),
            }, (v) { setState(() => _pdfOcrLanguage = v); _saveConversionSettings(); }),
            Text(_t('Разрешение OCR: $_pdfOcrDpi DPI', 'OCR resolution: $_pdfOcrDpi DPI')),
            Slider(
              value: _pdfOcrDpi.toDouble(),
              min: 150,
              max: 600,
              divisions: 45,
              semanticFormatterCallback: (value) => _t(
                'Разрешение OCR: ${value.round()} DPI',
                'OCR resolution: ${value.round()} DPI',
              ),
              onChanged: _busy ? null : (value) => setState(() => _pdfOcrDpi = value.round()),
              onChangeEnd: (_) { _saveConversionSettings(); },
            ),
            Text(
              _t(
                'PDF OCR выполняется на подключённом сервере EInkXT Native; файл отправляется на настроенный вами сервер. Без сервера Android PDF не обрабатывает.',
                'PDF OCR runs on your configured EInkXT Native server, which receives the file. Android does not process PDF when offline.',
              ),
              style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant),
            ),
            const SizedBox(height: 8),
            _optionDropdown(_t('Сжатие EPUB', 'EPUB compression'), _outputCompression, {'standard': _t('Стандартное', 'Standard'), 'maximum': _t('Максимальное', 'Maximum'), 'fast': _t('Быстрое', 'Fast')}, (v) { setState(() => _outputCompression = v); _saveConversionSettings(); }),
            _optionDropdown(_t('Кодировка TXT/Markdown', 'TXT/Markdown encoding'), _txtEncoding, {'auto': 'Auto', 'utf-8': 'UTF-8', 'utf-8-sig': 'UTF-8 BOM', 'cp1251': 'Windows-1251', 'cp1252': 'Windows-1252', 'latin-1': 'Latin-1', 'utf-16': 'UTF-16', 'utf-16-le': 'UTF-16 LE', 'utf-16-be': 'UTF-16 BE', 'utf-32': 'UTF-32', 'utf-32-le': 'UTF-32 LE', 'utf-32-be': 'UTF-32 BE'}, (v) { setState(() => _txtEncoding = v); _saveConversionSettings(); }),
            if (_books.isNotEmpty) OutlinedButton.icon(onPressed: _previewBusy || _busy ? null : _previewSelectedBook, icon: const Icon(Icons.preview_outlined), label: Text(_previewBusy ? _t('Анализ…', 'Analyzing…') : _t('Предпросмотр структуры', 'Preview structure'))),
            if (_chapterPreview != null) _buildChapterPreview(),
          ],
        )),
        if (_books.any((book) => book.name.toLowerCase().endsWith('.epub') || book.name.toLowerCase().endsWith('.kepub')))
          Card(child: ExpansionTile(
            leading: Icon(Icons.fact_check_outlined, color: Theme.of(context).colorScheme.primary),
            title: Text(_t('Аудит и исправление EPUB', 'EPUB audit and repair')),
            children: [
              Wrap(spacing: 8, children: [
                OutlinedButton.icon(onPressed: _epubBusy || _busy ? null : _auditSelectedEpub, icon: const Icon(Icons.fact_check_outlined), label: Text(_t('Проверить EPUB', 'Audit EPUB'))),
                FilledButton.tonalIcon(onPressed: _epubBusy || _busy || !_canRepairAuditedEpub ? null : _repairSelectedEpub, icon: const Icon(Icons.build_circle_outlined), label: Text(_t('Исправить', 'Repair'))),
              ]),
              if (_epubAudit != null) Padding(padding: const EdgeInsets.all(12), child: _buildEpubAuditReport()),
            ],
          )),
        if (_messages.isNotEmpty)
          Card(child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: _messages.map((message) => Padding(padding: const EdgeInsets.symmetric(vertical: 4), child: Text(message))).toList()),
          )),
      ],
    );
  }

  Widget _buildSettingsPage(BuildContext context) => ListView(
    padding: const EdgeInsets.fromLTRB(16, 14, 16, 28),
    children: [
      _buildServerCard(),
      const SizedBox(height: 12),
      Card(child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [Icon(Icons.phone_android_rounded, color: Theme.of(context).colorScheme.primary), const SizedBox(width: 12), Text(_t('Приложение', 'Application'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))]),
          const SizedBox(height: 10),
          _optionDropdown(_t('Язык интерфейса', 'Interface language'), _language, {'system': _t('Система', 'System'), 'ru': _t('Русский', 'Russian'), 'en': 'English'}, (value) { setState(() => _language = value); _saveConversionSettings(); }),
          _optionDropdown(_t('Тема оформления', 'Appearance'), _themeMode, {'system': _t('Как в системе', 'System default'), 'light': _t('Светлая', 'Light'), 'dark': _t('Тёмная', 'Dark')}, (value) {
            setState(() => _themeMode = value);
            appThemeMode.value = switch (value) { 'light' => ThemeMode.light, 'dark' => ThemeMode.dark, _ => ThemeMode.system };
            _saveConversionSettings();
          }),
        ]),
      )),
      const SizedBox(height: 12),
      Card(child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [Icon(Icons.tune_rounded, color: Theme.of(context).colorScheme.primary), const SizedBox(width: 12), Text(_t('Конвертация', 'Conversion'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))]),
          const SizedBox(height: 10),
          _optionDropdown(_t('Профиль по умолчанию', 'Default profile'), _profile, {for (final p in _profiles) p.id: _readerProfileName(p)}, (value) { setState(() => _applyReaderProfile(value)); _saveConversionSettings(); }),
          _optionDropdown(_t('Формат по умолчанию', 'Default format'), _output, {for (final item in _outputItems()) item.value!: (item.child as Text).data ?? item.value!}, (value) { setState(() => _output = value); _saveConversionSettings(); }),
          SwitchListTile(contentPadding: EdgeInsets.zero, secondary: const Icon(Icons.folder_outlined), title: Text(_t('Сохранять в выбранную папку', 'Save to selected folder')), value: _saveToSelectedFolder, onChanged: (value) { setState(() => _saveToSelectedFolder = value); _saveConversionSettings(); }),
          if (_saveToSelectedFolder) Padding(
            padding: const EdgeInsets.only(left: 44, bottom: 8),
            child: OutlinedButton.icon(onPressed: _busy ? null : _chooseOutputFolder, icon: const Icon(Icons.folder_open_outlined), label: Text(_outputFolderLabel ?? _t('Выбрать папку', 'Choose folder'))),
          ),
          SwitchListTile(contentPadding: EdgeInsets.zero, secondary: const Icon(Icons.sync_rounded), title: Text(_t('Перезаписывать существующие файлы', 'Overwrite existing files')), value: _overwriteExisting, onChanged: (value) { setState(() => _overwriteExisting = value); _saveConversionSettings(); }),
          Padding(padding: const EdgeInsets.only(left: 44, bottom: 8), child: Text(_t('Работает при сохранении в выбранную папку. Если папка не выбрана, Android предложит сохранить каждый файл отдельно.', 'Applies when saving to the selected folder. Without a selected folder, Android asks where to save each file.'), style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant))),
          SwitchListTile(contentPadding: EdgeInsets.zero, secondary: const Icon(Icons.open_in_new_rounded), title: Text(_t('Открывать результат после конвертации', 'Open result after conversion')), value: _openAfterConversion, onChanged: (value) { setState(() => _openAfterConversion = value); _saveConversionSettings(); }),
        ]),
      )),
    ],
  );

  Widget _buildTopTabs() => Container(
    decoration: BoxDecoration(
      color: Theme.of(context).colorScheme.surface,
      border: Border(bottom: BorderSide(color: Theme.of(context).dividerColor.withValues(alpha: 0.45))),
    ),
    child: Row(children: [
      _topTab(0, Icons.sync_rounded, _t('Конвертер', 'Converter')),
      _topTab(1, Icons.settings_outlined, _t('Настройки', 'Settings')),
    ]),
  );

  Widget _topTab(int index, IconData icon, String label) {
    final selected = _selectedTab == index;
    final primary = Theme.of(context).colorScheme.primary;
    return Expanded(child: Semantics(
      container: true,
      button: true,
      selected: selected,
      label: label,
      child: InkWell(
      excludeFromSemantics: true,
      onTap: () => setState(() => _selectedTab = index),
      child: Container(
        height: 56,
        decoration: BoxDecoration(border: Border(bottom: BorderSide(color: selected ? primary : Colors.transparent, width: 3))),
        child: Row(mainAxisAlignment: MainAxisAlignment.center, children: [
          Icon(icon, size: 22, color: selected ? primary : Theme.of(context).colorScheme.onSurfaceVariant),
          const SizedBox(width: 6),
          Flexible(child: Text(
            label,
            maxLines: 1,
            softWrap: false,
            overflow: TextOverflow.ellipsis,
            style: TextStyle(color: selected ? primary : Theme.of(context).colorScheme.onSurfaceVariant, fontWeight: selected ? FontWeight.w700 : FontWeight.w500),
          )),
        ]),
      ),
      ),
    ));
  }

  Widget _buildConverterFooter() => SafeArea(
    top: false,
    child: Container(
      padding: const EdgeInsets.fromLTRB(16, 8, 16, 10),
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.surface,
        border: Border(top: BorderSide(color: Theme.of(context).dividerColor.withValues(alpha: 0.45))),
      ),
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        Semantics(
          container: true,
          liveRegion: true,
          label: _t('Файлов в очереди: ${_books.length}', 'Files in queue: ${_books.length}'),
          child: const SizedBox.shrink(),
        ),
        SizedBox(
          width: double.infinity,
          height: 54,
          child: FilledButton.icon(
            onPressed: _books.isEmpty || _busy || !_canConvertAll ? null : _convert,
            icon: _busy ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)) : const Icon(Icons.sync_rounded),
            label: Text(_busy ? _t('Конвертация…', 'Converting…') : _t('Конвертировать (${_books.length})', 'Convert (${_books.length})'), style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
          ),
        ),
        const SizedBox(height: 8),
        Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
          decoration: BoxDecoration(color: Theme.of(context).colorScheme.surfaceContainerHighest, borderRadius: BorderRadius.circular(12)),
          child: Row(children: [
            Icon(_busy ? Icons.hourglass_top_rounded : Icons.note_add_outlined, size: 20, color: Theme.of(context).colorScheme.onSurfaceVariant),
            const SizedBox(width: 8),
            Expanded(child: Semantics(
              liveRegion: true,
              label: _busy ? _t('Выполняется конвертация', 'Conversion in progress') : (_books.isEmpty ? _t('Добавьте книги для начала', 'Add books to get started') : (_canConvertAll ? _t('Готово к конвертации', 'Ready to convert') : _t('Для части файлов требуется сервер', 'A server is required for some files'))),
              child: ExcludeSemantics(child: Text(
                _busy ? _t('Выполняется конвертация', 'Conversion in progress') : (_books.isEmpty ? _t('Добавьте книги для начала', 'Add books to get started') : (_canConvertAll ? _t('Готово к конвертации', 'Ready to convert') : _t('Для части файлов требуется сервер', 'A server is required for some files'))),
                style: Theme.of(context).textTheme.bodySmall,
              )),
            )),
            IconButton(
              visualDensity: VisualDensity.compact,
              tooltip: _t('Состояние конвертации', 'Conversion status'),
              onPressed: _messages.isEmpty ? null : () => _showMessage(_messages.join('\n')),
              icon: const Icon(Icons.info_outline_rounded, size: 20),
            ),
          ]),
        ),
      ]),
    ),
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      titleSpacing: 16,
      title: Row(children: [
        Icon(Icons.menu_book_rounded, color: Theme.of(context).colorScheme.primary, size: 30),
        const SizedBox(width: 10),
        const Flexible(child: Text('EInkXT Book Converter', style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700), overflow: TextOverflow.ellipsis)),
      ]),
      actions: [
        if (_selectedTab == 0)
          IconButton(
            tooltip: _t('Добавить папку', 'Add folder'),
            onPressed: _busy ? null : _pickFolder,
            icon: const Icon(Icons.folder_outlined),
          ),
        PopupMenuButton<String>(
          tooltip: _t('Дополнительные действия', 'More actions'),
          onSelected: (value) {
            if (value == 'settings') setState(() => _selectedTab = 1);
            if (value == 'clear' && !_busy) _clearQueue();
          },
          itemBuilder: (_) => [
            PopupMenuItem(value: 'settings', child: Text(_t('Настройки', 'Settings'))),
            PopupMenuItem(
              value: 'clear',
              enabled: !_busy,
              child: Text(_t('Очистить список', 'Clear list')),
            ),
          ],
        ),
      ],
      bottom: PreferredSize(preferredSize: const Size.fromHeight(56), child: _buildTopTabs()),
    ),
    body: SafeArea(
      top: false,
      child: IndexedStack(
        index: _selectedTab,
        children: [_buildConverterPage(context), _buildSettingsPage(context)],
      ),
    ),
    bottomNavigationBar: _selectedTab == 0 ? _buildConverterFooter() : null,
  );
}

/// Draws the dotted upload target used by the Android reference layout.
class _DashedRoundedBorderPainter extends CustomPainter {
  const _DashedRoundedBorderPainter({required this.color});

  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    if (size.width <= 0 || size.height <= 0) return;
    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5
      ..strokeCap = StrokeCap.round;
    final rect = Offset.zero & size;
    final path = Path()
      ..addRRect(RRect.fromRectAndRadius(
        rect.deflate(1.5),
        const Radius.circular(16),
      ));
    for (final metric in path.computeMetrics()) {
      var distance = 0.0;
      while (distance < metric.length) {
        final end = (distance + 7.0).clamp(0.0, metric.length).toDouble();
        canvas.drawPath(metric.extractPath(distance, end), paint);
        distance = end + 5.0;
      }
    }
  }

  @override
  bool shouldRepaint(covariant _DashedRoundedBorderPainter oldDelegate) =>
      oldDelegate.color != color;
}

