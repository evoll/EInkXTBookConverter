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
import 'book_batch_runner.dart';
import 'book_library.dart';
import 'library_page.dart';
import 'library_pdf_reader.dart';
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
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF315B58), brightness: Brightness.light),
        scaffoldBackgroundColor: const Color(0xFFF5F2EA),
        appBarTheme: const AppBarTheme(backgroundColor: Color(0xFFF5F2EA), elevation: 0, scrolledUnderElevation: 0),
        cardTheme: CardThemeData(color: const Color(0xFFFFFCF5), elevation: 0, margin: EdgeInsets.zero,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18), side: const BorderSide(color: Color(0xFFE6E1D5)))),
        useMaterial3: true,
      ),
      darkTheme: ThemeData(
        brightness: Brightness.dark,
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF87C9BB), brightness: Brightness.dark),
        scaffoldBackgroundColor: const Color(0xFF10141C),
        appBarTheme: const AppBarTheme(backgroundColor: Color(0xFF10141C), elevation: 0, scrolledUnderElevation: 0),
        cardTheme: CardThemeData(elevation: 0, margin: EdgeInsets.zero,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18), side: const BorderSide(color: Color(0xFF323E44)))),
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

String localEngineInputFormat(String name) => switch (inputExtensionForName(name)) {
  '.kepub.epub' || '.kepub' => 'kepub',
  '.fb2.zip' || '.fbz' => 'fb2zip',
  '.fb3.zip' => 'fb3zip',
  '.epub2' || '.epub3' => 'epub',
  final extension => extension.replaceFirst('.', ''),
};

bool isOfflineEngineInput(String name) =>
    ConversionService.supportedInputs.contains(localEngineInputFormat(name));

bool isEpubInput(String name) =>
    const {'epub', 'kepub'}.contains(localEngineInputFormat(name));


/// Derive the picker catalog from the actual offline import engine, with
/// aliases for container suffixes and the Android platform PDF bridge.
final Set<String> localInputExtensions = Set<String>.unmodifiable({
  '.pdf',
  for (final extension in ConversionService.supportedInputs)
    ...(switch (extension) {
      'fb2zip' => const {'.fb2.zip', '.fbz'},
      'fb3zip' => const {'.fb3.zip'},
      'epub' => const {'.epub', '.epub2', '.epub3'},
      'kepub' => const {'.kepub', '.kepub.epub'},
      _ => {'.$extension'},
    }),
});

bool canUseLocalSearchablePdf(String name, String output, {
  required bool searchablePdfOutput,
  required String pdfOcrMode,
  required String pdfOcrLanguage,
}) => inputExtensionForName(name) == '.pdf' && output == 'pdf' &&
    searchablePdfOutput && const {'auto', 'all'}.contains(pdfOcrMode) &&
    const {'rus+eng', 'rus', 'eng'}.contains(pdfOcrLanguage);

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
  const _ReaderProfile(
    this.id,
    this.name,
    this.screen,
    this.maxImageSide,
    this.maxImageWidth,
    this.maxImageHeight,
    this.jpegQuality,
    this.optimizeImages,
  );
  final String id;
  final String name;
  final String screen;
  final int maxImageSide;
  final int maxImageWidth;
  final int maxImageHeight;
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
  BookLibrary? _library;
  List<LibraryBook> _libraryBooks = [];
  bool _libraryBusy = false;
  String? _libraryError;
  bool _saveToLibrary = true;
  String _output = 'epub3';
  String _profile = 'generic';
  bool _busy = false;
  bool _cancelRequested = false;
  bool _batchCancelled = false;
  String? _runSettingsSignature;
  Set<String> _batchWrittenNames = <String>{};
  int _completedBooks = 0;
  int _savedBooks = 0;
  int _runTotal = 0;
  bool _hasRun = false;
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
  bool _serverEnabled = false;
  bool _showApiKey = false;
  bool _saveToSelectedFolder = true;
  bool _overwriteExisting = false;
  bool _openAfterConversion = true;
  String? _outputFolderLabel;
  bool _preferServer = false;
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
  bool _searchablePdfOutput = false;
  bool _preservePdfPagesInEpub = true;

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
    _ReaderProfile('generic', 'Универсальный', 'Максимальная сторона 1200 px', 1200, 1200, 1200, 84, false),
    _ReaderProfile('x4', 'Xteink X4/X4C/X4 Pro', '800 × 480', 800, 800, 480, 88, true),
    _ReaderProfile('xteink_x3', 'Xteink X3', '792 × 528', 792, 792, 528, 86, true),
    _ReaderProfile('metalio_eink4', 'Metalio E-Ink 4', '800 × 480', 800, 800, 480, 88, true),
    _ReaderProfile('metalio_eink4_plus', 'Metalio E-Ink 4 Plus', '684 × 1216', 1216, 684, 1216, 90, true),
    _ReaderProfile('kobo_clara_bw', 'Kobo Clara BW', '1072 × 1448', 1448, 1072, 1448, 90, true),
    _ReaderProfile('pocketbook_era', 'PocketBook Era', '1264 × 1680', 1680, 1264, 1680, 90, true),
    _ReaderProfile('kindle_paperwhite', 'Kindle Paperwhite', '1236 × 1648', 1648, 1236, 1648, 88, true),
    _ReaderProfile('custom', 'Пользовательский', 'Ручные параметры', 0, 0, 0, 84, false),
  ];

  _ReaderProfile selectedProfileFor(String id) => _profiles.firstWhere((profile) => profile.id == id);

  (int, int) get _imageResizeBounds {
    if (_profile == 'custom') return (_imageMaxSide, _imageMaxSide);
    final profile = selectedProfileFor(_profile);
    return (profile.maxImageWidth, profile.maxImageHeight);
  }

  bool get _useEnglish => _language == 'en' ||
      (_language == 'system' && !Platform.localeName.toLowerCase().startsWith('ru'));

  String _t(String russian, String english) => _useEnglish ? english : russian;

  String _readerProfileName(_ReaderProfile profile) {
    if (!_useEnglish) return profile.name;
    switch (profile.id) {
      case 'generic': return 'Generic';
      case 'x4': return 'Xteink X4 / X4 Classic / X4 Pro';
      case 'xteink_x3': return 'Xteink X3';
      case 'metalio_eink4': return 'Metalio E-Ink 4';
      case 'metalio_eink4_plus': return 'Metalio E-Ink 4 Plus';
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
    'server_opt_in': _serverEnabled,
    'save_to_selected_folder': _saveToSelectedFolder,
    'overwrite_existing': _overwriteExisting,
    'open_after_conversion': _openAfterConversion,
    'save_to_library': _saveToLibrary,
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
    'pdf_searchable_output': _searchablePdfOutput,
    'pdf_preserve_pages_epub': _preservePdfPagesInEpub,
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
            // Older builds enabled the server by default. Require a fresh explicit opt-in.
            _serverEnabled = restoreServerOptIn(decoded);
            _saveToSelectedFolder = boolValue('save_to_selected_folder', _saveToSelectedFolder);
            _overwriteExisting = boolValue('overwrite_existing', _overwriteExisting);
            _openAfterConversion = boolValue('open_after_conversion', _openAfterConversion);
            _saveToLibrary = boolValue('save_to_library', true);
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
            _preferServer = _serverEnabled && boolValue('prefer_server', false);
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
            _searchablePdfOutput = boolValue('pdf_searchable_output', _searchablePdfOutput);
            _preservePdfPagesInEpub = boolValue('pdf_preserve_pages_epub', _preservePdfPagesInEpub);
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

  String _extensionOf(String name) => inputExtensionForName(name);

  Set<String> get _allowedInputExtensions =>
      {...localInputExtensions, ...?_serverCapabilities?.inputExtensions};

  List<String> get _localOutputIds => const ['fb2', 'fb2zip', 'fb3', 'fb3zip', 'epub3', 'epub2', 'kepub', 'txt', 'md', 'html', 'docx', 'odt', 'rtf', 'mobi', 'azw', 'azw3', 'azw8', 'pdf'];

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
      'mobi': 'MOBI',
      'azw': 'AZW (MOBI6)',
      'azw3': 'AZW3 (KF8)',
      'azw8': 'AZW8 (KF8)',
      'pdf': 'PDF',
    };
    labels.addAll(_serverCapabilities?.outputFormats ?? const {});
    return labels.entries.map((entry) => DropdownMenuItem(
      value: entry.key,
      child: Text(entry.value),
    )).toList();
  }

  String get _localOutput => _output == 'epub3' ? 'epub' : _output;

  bool _canUseLocal(SelectedBook book) {
    if (_output == 'pdf') {
      return canUseLocalSearchablePdf(book.name, _output,
          searchablePdfOutput: _searchablePdfOutput,
          pdfOcrMode: _pdfOcrMode, pdfOcrLanguage: _pdfOcrLanguage);
    }
    return (isOfflineEngineInput(book.name) || localEngineInputFormat(book.name) == 'pdf') &&
        ConversionService.supportedOutputs.contains(_localOutput);
  }

  bool _canUseServer(SelectedBook book) {
    // The explicit page-preserving PDF option selects the offline Android
    // bridge; never silently replace it with a reflowed server PDF.
    if (_extensionOf(book.name) == '.pdf' && _output == 'pdf' && _searchablePdfOutput) return false;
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

  Future<BookLibrary> _getLibrary() async {
    if (_library != null) return _library!;
    final root = await _directoryChannel.invokeMethod<String>('getBookLibraryRoot');
    if (root == null || root.isEmpty) throw StateError('Library storage unavailable');
    return _library = BookLibrary(Directory(root));
  }

  Future<void> _withLibrary(Future<void> Function(BookLibrary) action) async {
    if (_libraryBusy) return;
    if (mounted) setState(() { _libraryBusy = true; _libraryError = null; });
    try {
      final library = await _getLibrary();
      await action(library);
      final books = await library.list();
      if (mounted) setState(() => _libraryBooks = books);
    } catch (_) {
      if (mounted) { setState(() => _libraryError = _t(
        'Не удалось выполнить операцию с библиотекой. Проверьте доступ и свободное место.',
        'Library operation failed. Check access and available storage.')); }
    } finally { if (mounted) setState(() => _libraryBusy = false); }
  }

  Future<void> _refreshLibrary() => _withLibrary((_) async {});

  Future<void> _storeLibraryBook(BookLibrary library, String name, Uint8List bytes) async {
    Map<String, Object> metadata = {};
    Uint8List? cover;
    try { (metadata, cover) = await _service.inspectLibraryBook(fileName: name, input: bytes); }
    catch (_) { /* Keep the original file even if metadata is unavailable. */ }
    await library.add(name, bytes, title: metadata['title'] as String?,
      author: (metadata['authors'] as List?)?.whereType<String>().join('; ') ?? '', cover: cover);
  }

  Future<void> _addToLibrary(List<SelectedBook> books) => _withLibrary((library) async {
    var failed = 0;
    for (final book in books) {
      try { await _storeLibraryBook(library, book.name, await book.loadBytes(english: _useEnglish)); }
      catch (_) { failed++; }
    }
    if (failed > 0 && mounted) { setState(() => _libraryError = _t(
      'Не удалось добавить книг: $failed.', 'Could not import $failed book(s).')); }
  });

  Future<void> _openLibraryBook(LibraryBook book) async {
    if (_libraryBusy) return;
    await _withLibrary((library) async {
      if (book.name.toLowerCase().endsWith('.pdf')) {
        const channel = MethodChannel('einkxt/library_pdf');
        final count = await channel.invokeMethod<int>('pageCount', {'id': book.id});
        if (count == null || count <= 0) throw const FormatException('PDF has no pages.');
        final position = await library.readPdfPosition(book);
        final appearance = await library.readReaderAppearance();
        if (!mounted) return;
        await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) =>
          LibraryPdfReader(title: book.title, pageCount: count, position: position,
            english: _useEnglish, volumeKeys: appearance.volumeKeys, loadPage: (page) async {
              final bytes = await channel.invokeMethod<Uint8List>('renderPage', {'id': book.id, 'page': page});
              if (bytes == null || bytes.isEmpty) throw const FormatException('Cannot render PDF page.');
              return bytes;
            }, onPosition: (page) => library.savePdfPosition(book, page))));
        return;
      }
      final document = await _service.readBookForReader(fileName: book.name, input: await library.read(book));
      final appearance = await library.readReaderAppearance();
      final bookmarks = await library.readBookmarks(book);
      if (!mounted) return;
      await Navigator.of(context).push(MaterialPageRoute<void>(builder: (_) =>
        LibraryReader(book: book, text: document.text, english: _useEnglish,
          chapters: document.chapters, notes: document.notes, illustrations: document.illustrations, appearance: appearance, onAppearance: library.saveReaderAppearance,
          bookmarks: bookmarks,
          onBookmarks: (positions) => library.saveBookmarks(book, positions),
          onPosition: (position) => library.savePosition(book, position),
          onReadingPosition: (section, offset) => library.savePosition(book, section, textOffset: offset))));
    });
  }

  Future<void> _toggleLibraryFavorite(LibraryBook book) => _withLibrary(
    (library) => library.setFavorite(book, !book.favorite));

  Future<void> _queueLibraryBook(LibraryBook book) => _withLibrary((library) async {
    await _addBooks([SelectedBook(book.name, await library.read(book))]);
    if (mounted) setState(() => _selectedTab = 0);
  });

  Future<void> _removeLibraryBook(LibraryBook book) async {
    final confirmed = await showDialog<bool>(context: context, builder: (context) => AlertDialog(
      title: Text(_t('Удалить копию?', 'Remove library copy?')),
      content: Text(_t('Исходные файлы вне библиотеки останутся без изменений.',
        'Original files outside the library will remain unchanged.')),
      actions: [TextButton(onPressed: () => Navigator.pop(context, false), child: Text(_t('Отмена', 'Cancel'))),
        TextButton(onPressed: () => Navigator.pop(context, true), child: Text(_t('Удалить', 'Remove')))]));
    if (confirmed == true) await _withLibrary((library) => library.remove(book));
  }

  void _selectTab(int index) {
    setState(() => _selectedTab = index);
    if (index == 2) _refreshLibrary();
  }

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
      _hasRun = false;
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
    setState(() { _books.removeAt(index); _metadataEdits.remove(book); _coverEdits.remove(book); _imageOptimizationEdits.remove(book); _messages.clear(); _hasRun = false; });
    await _cleanupFolderHandoff(book);
  }

  Future<void> _clearQueue() async {
    if (_busy || _books.isEmpty) return;
    final queued = List<SelectedBook>.from(_books);
    setState(() { _books.clear(); _metadataEdits.clear(); _coverEdits.clear(); _imageOptimizationEdits.clear(); _messages.clear(); _hasRun = false; });
    for (final book in queued) { await _cleanupFolderHandoff(book); }
  }
  Future<void> _pickBooks({bool toLibrary = false}) async {
    final allowed = _allowedInputExtensions.map((extension) => extension.replaceFirst('.', '')).toList()..sort();
    if (Platform.isAndroid) {
      try {
        final entries = await _directoryChannel.invokeMethod<List<dynamic>>('pickBookFiles', {'extensions': allowed});
        if (entries != null && entries.isNotEmpty) await _importSafEntries(entries, toLibrary: toLibrary);
      } catch (_) {
        _showMessage(_t('Не удалось прочитать выбранные файлы. Проверьте доступ и выберите их снова.',
            'Could not read the selected files. Check access and select them again.'));
      }
      return;
    }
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
    if (toLibrary) { await _addToLibrary(picked); } else { await _addBooks(picked); }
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

      await _importSafEntries(entries, fromFolder: true);
    } catch (_) {
      _showMessage(_t(
        'Не удалось открыть папку. Проверьте разрешение на доступ и попробуйте выбрать её снова.',
        'Could not open the folder. Check access permission and try selecting it again.',
      ));
    }
  }

  Future<void> _importSafEntries(List<dynamic> entries, {bool fromFolder = false, bool toLibrary = false}) async {
    final existingKeys = _books
        .map((book) => book.deduplicationKey)
        .toSet();
    final initialQueuedBytes = _books.fold<int>(0, (total, book) => total + book.queuedSizeBytes);
    final cacheRootPath = await _directoryChannel.invokeMethod<String>('getFolderImportCacheRoot');
    if (cacheRootPath == null || cacheRootPath.isEmpty) {
      throw StateError('Android book-import cache root is unavailable.');
    }
    final imported = await _folderImportService.readEntries(
      entries,
      cacheRootPath: cacheRootPath,
      allowedExtensions: _allowedInputExtensions,
      existingKeys: toLibrary ? <String>{} : existingKeys,
      initialQueuedBytes: toLibrary ? 0 : initialQueuedBytes,
      initialQueuedBooks: toLibrary ? 0 : _books.length,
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
    if (toLibrary) { await _addToLibrary(picked); } else { await _addBooks(picked); }
    await _folderCacheHandoff.cleanupUnusedEntries(
      entries,
      cacheRootPath: cacheRootPath,
      retainedPaths: _books.map((book) => book.sourcePath).whereType<String>().toSet(),
    );

    if (imported.skippedUnsupported > 0) {
      _showMessage(_t(
        'Пропущено неподдерживаемых файлов: ${imported.skippedUnsupported}.',
        'Skipped unsupported files: ${imported.skippedUnsupported}.',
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
        'Не удалось прочитать файлов: ${imported.readFailures}.',
        'Could not read files: ${imported.readFailures}.',
      ));
    }
    if (fromFolder && picked.isEmpty &&
        imported.skippedUnsupported == 0 &&
        imported.skippedDuplicates == 0 &&
        imported.skippedLimits == 0 &&
        imported.readFailures == 0) {
      _showMessage(_t('В папке не найдено поддерживаемых книг.', 'No supported books were found in the folder.'));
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
    final sourceIsPdf = _extensionOf(book.name) == '.pdf';
    final serverCanApplyCover = coverEdits.isNotEmpty &&
        _serverBackend != 'calibre' &&
        capabilities?.bookImages == true &&
        serverCoverFormats.contains(_output);
    final useServer = (coverEdits.isEmpty || serverCanApplyCover) &&
        !(imageExclusions.isNotEmpty && _serverBackend == 'calibre' && _canUseLocal(book)) &&
        _canUseServer(book) && (_preferServer || !_canUseLocal(book)) &&
        !(sourceIsPdf && _output == 'pdf' && _searchablePdfOutput);
    if (metadataEdits.isNotEmpty && useServer && _serverBackend == 'calibre') {
      throw FormatException(_t('Для изменения метаданных выберите встроенный движок.', 'Choose the native engine to apply the metadata edits.'));
    }
    final inputBytes = await book.loadBytes(english: _useEnglish);
    var conversionBytes = inputBytes;
    var conversionFileName = book.name;
    if (sourceIsPdf && !useServer && _output == 'pdf' && _searchablePdfOutput) {
      final bytes = await _pdfOcrChannel.invokeMethod<Uint8List>('searchablePdf', {
        'bytes': inputBytes,
        'language': _pdfOcrLanguage,
        'dpi': _pdfOcrDpi,
        'mode': _pdfOcrMode,
      });
      if (bytes == null || bytes.isEmpty) {
        throw FormatException(_t('Не удалось создать PDF с текстовым слоем.', 'Could not create the searchable PDF.'));
      }
      return ConvertedBook(
        fileName: book.name.replaceFirst(RegExp(r'\.pdf$', caseSensitive: false), '_searchable.pdf'),
        bytes: bytes,
        mimeType: 'application/pdf',
      );
    }
    if (sourceIsPdf &&
        _preservePdfPagesInEpub &&
        const {'epub3', 'epub2'}.contains(_output) &&
        (const {'rus+eng', 'rus', 'eng'}.contains(_pdfOcrLanguage) ||
            _pdfOcrMode == 'off' ||
            !useServer)) {
      if (_pdfOcrMode != 'off' &&
          !const {'rus+eng', 'rus', 'eng'}.contains(_pdfOcrLanguage)) {
        throw FormatException(_t(
          'Офлайн EPUB с сохранением страниц поддерживает OCR только на русском и английском языках.',
          'Offline page-preserving EPUB supports OCR in Russian and English only.',
        ));
      }
      final pages = await _pdfOcrChannel.invokeListMethod<Object?>('renderForEpub', {
        'bytes': inputBytes,
        'language': _pdfOcrLanguage,
        'dpi': _pdfOcrDpi,
        'mode': _pdfOcrMode,
      });
      if (pages == null || pages.isEmpty) {
        throw FormatException(_t('Не удалось подготовить страницы PDF для EPUB.', 'Could not prepare PDF pages for EPUB.'));
      }
      return _service.convertPdfPagesToEpub(
        sourceFileName: book.name,
        title: book.name.replaceFirst(RegExp(r'\.pdf$', caseSensitive: false), ''),
        pages: pages,
        pageLabel: _t('Страница', 'Page'),
        epub2: _output == 'epub2',
        metadataEdits: metadataEdits,
        coverOverride: coverEdits,
      );
    }
    if (sourceIsPdf && !useServer) {
      if (!const {'rus+eng', 'rus', 'eng'}.contains(_pdfOcrLanguage)) {
        throw FormatException(_t('Офлайн OCR поддерживает только русский и английский языки.', 'Offline OCR supports Russian and English only.'));
      }
      final pages = await _pdfOcrChannel.invokeListMethod<String>('recognize', {
        'bytes': inputBytes,
        'language': _pdfOcrLanguage,
        'dpi': _pdfOcrDpi,
        'mode': _pdfOcrMode,
      });
      if (pages == null) {
        throw FormatException(_t('Не удалось получить текст из PDF.', 'Could not extract text from the PDF.'));
      }
      final text = pages.asMap().entries
          .map((entry) => '${_t("Страница", "Page")} ${entry.key + 1}\n${entry.value.trim()}')
          .join('\n\n');
      if (text.trim().isEmpty) {
        throw FormatException(_t('OCR не распознал текст в PDF.', 'OCR did not recognize text in the PDF.'));
      }
      conversionBytes = Uint8List.fromList(utf8.encode(text));
      conversionFileName = book.name.replaceFirst(RegExp(r'\.pdf$', caseSensitive: false), '.txt');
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
      final (imageMaxWidth, imageMaxHeight) = _imageResizeBounds;
      return _service.convert(
        fileName: conversionFileName,
        input: conversionBytes,
        outputFormat: _localOutput,
        optimizeImages: _optimizeImages,
        optimizeCoverImages: _optimizeCoverImages,
        optimizeInteriorImages: _optimizeInteriorImages,
        imageMaxSide: _imageMaxSide,
        imageMaxWidth: imageMaxWidth,
        imageMaxHeight: imageMaxHeight,
        grayscaleImages: _grayscaleImages,
        rasterTone: _rasterTone,
        jpegQuality: _jpegQuality.round(),
        txtEncoding: sourceIsPdf && !useServer ? 'utf-8' : _txtEncoding,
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
    final (maxWidth, maxHeight) = _imageResizeBounds;
    final grayscale = _grayscaleImages;
    final tone = _rasterTone;
    final quality = _jpegQuality.round();
    final extension = _extensionOf(book.name);
    final serverCanInspect = _serverCapabilities?.bookImages == true &&
        (_serverCapabilities?.inputExtensions.contains(extension) ?? false);
    final useServerPreview = !isOfflineEngineInput(book.name) && serverCanInspect;
    final localCoverFormats = const {
      'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip', 'mobi', 'azw', 'azw3', 'azw8',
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
            maxWidth: maxWidth, maxHeight: maxHeight,
            grayscale: grayscale, rasterTone: tone, jpegQuality: quality,
          );
        },
      ),
    );
    if (!mounted || edits == null) return;
    setState(() {
      _hasRun = false;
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

  String _batchSettingsSignature() => jsonEncode([
    _conversionSettingsSnapshot(), _outputFolderLabel,
    _serverUrlController.text,
  ]);

  bool get _canResumeBatch => _hasRun && _batchCancelled &&
      _completedBooks < _runTotal && _runSettingsSignature == _batchSettingsSignature();

  Future<void> _convert() => _convertBatch();

  Future<void> _convertBatch({bool resume = false}) async {
    if (_books.isEmpty || _busy || !_canConvertAll) return;
    if (_books.any((book) => book.relativeOutputDirectory.isNotEmpty) &&
        (!_saveToSelectedFolder || _outputFolderLabel == null)) {
      _showMessage(_t(
        'Для сохранения структуры подпапок выберите папку назначения и включите сохранение в неё.',
        'To preserve subfolders, choose an output folder and enable saving to it.',
      ));
      return;
    }
    final localMetadataFormats = const {'epub3', 'epub2', 'kepub', 'fb2', 'fb2zip', 'fb3', 'fb3zip', 'mobi', 'azw', 'azw3', 'azw8'};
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
    final continueRun = resume && _canResumeBatch;
    await _saveConversionSettings();
    if (!mounted) return;
    setState(() {
      _busy = true;
      _cancelRequested = false;
      _batchCancelled = false;
      if (!continueRun) {
        _messages.clear();
        _completedBooks = 0;
        _savedBooks = 0;
        _runTotal = _books.length;
        _batchWrittenNames = <String>{};
        _runSettingsSignature = _batchSettingsSignature();
      }
      _hasRun = false;
    });
    try {
      String? outputFolder = _saveToSelectedFolder ? _outputFolderLabel : null;
      final writtenOutputNames = _batchWrittenNames;
      await runBookBatches<SelectedBook>(
        books: _books,
        concurrency: _concurrentBooks,
        startIndex: _completedBooks,
        shouldStop: () => _cancelRequested,
        runBatch: (batch) async {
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
                  } catch (error) {
                    if (error is PlatformException && error.code == 'output_backup_retained') rethrow;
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
                if (savedPath != null) {
                  _savedBooks++;
                  if (_saveToLibrary && Platform.isAndroid) {
                    try {
                      await _storeLibraryBook(await _getLibrary(), savedFileName, converted.bytes);
                    } catch (_) {
                      _messages.add(_t('Файл сохранён, но копию в библиотеке создать не удалось.',
                        'File saved, but the library copy could not be created.'));
                    }
                  }
                }
              } catch (error) {
                final detail = error is PlatformException && error.code == 'output_backup_retained'
                    ? _t(
                        'Замена не удалась. Предыдущий файл сохранён под именем ${error.details}.',
                        'Replacement failed. The previous file is retained as ${error.details}.',
                      )
                    : error is FormatException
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
            _completedBooks++;
            if (mounted) setState(() {});
          }
      });
    } finally {
      if (mounted) {
        setState(() {
          _busy = false;
          _hasRun = true;
          _batchCancelled = _cancelRequested && _completedBooks < _runTotal;
        });
      }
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
      _hasRun = false;
      if (changes.isEmpty) {
        _metadataEdits.remove(book);
      } else {
        _metadataEdits[book] = changes;
      }
    });
  }

  Future<Map<String, Object>> _readMetadata(SelectedBook book, String encoding) async =>
      _service.inspectBookMetadata(fileName: book.name, input: await book.loadBytes(english: _useEnglish), txtEncoding: encoding);
  bool _canAnalyzeOffline(SelectedBook book) => isOfflineEngineInput(book.name);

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
      (item) => isEpubInput(item.name),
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
      (item) => isEpubInput(item.name),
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
          subtitle: Text(_t('При включении выбранные книги могут отправляться на указанный сервер.', 'When enabled, selected books may be sent to the configured server.')),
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
      setState(() { _outputFolderLabel = label; _hasRun = false; });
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

  Widget _adaptivePair(Widget first, Widget second) => LayoutBuilder(
    builder: (context, constraints) {
      final minWidth = 350 * (MediaQuery.textScalerOf(context).scale(14) / 14);
      if (constraints.maxWidth < minWidth) {
        return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          first, const SizedBox(height: 10), second,
        ]);
      }
      return Row(children: [
        Expanded(child: first), const SizedBox(width: 10), Expanded(child: second),
      ]);
    },
  );

  Future<void> _addPastedText() async {
    if (_busy) return;
    final value = await showDialog<({String title, String text})>(
      context: context,
      builder: (context) => _TextSourceDialog(english: _useEnglish),
    );
    if (!mounted || value == null) return;
    final safeTitle = value.title.trim().replaceAll(RegExp(r'[\\/:*?"<>|\x00-\x1f]'), '_');
    final base = String.fromCharCodes(safeTitle.runes.take(120)).trim().replaceAll(RegExp(r'^\.+|\.+$'), '');
    final name = base.isEmpty ? 'Text.txt' : '$base.txt';
    await _addBooks([SelectedBook(name, Uint8List.fromList(utf8.encode(value.text)))]);
  }

  Widget _buildImportActions() => LayoutBuilder(builder: (context, constraints) {
    final files = FilledButton.icon(
      onPressed: _busy ? null : _pickBooks,
      icon: const Icon(Icons.add_rounded),
      label: Text(_t('Добавить файл', 'Add file')),
    );
    final folder = OutlinedButton.icon(
      onPressed: _busy ? null : _pickFolder,
      icon: const Icon(Icons.folder_open_outlined),
      label: Text(_t('Добавить папку', 'Add folder')),
    );
    // Allow room for translated labels and large system font sizes.
    final minWidth = 350 * (MediaQuery.textScalerOf(context).scale(14) / 14);
    final primary = constraints.maxWidth < minWidth
      ? Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
          files, const SizedBox(height: 8), folder,
        ])
      : Row(children: [Expanded(child: files), const SizedBox(width: 10), Expanded(child: folder)]);
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      primary,
      TextButton.icon(onPressed: _busy ? null : _addPastedText,
        icon: const Icon(Icons.text_snippet_outlined), label: Text(_t('Вставить текст', 'Paste text'))),
    ]);
  });

  Widget _buildImportCard() {
    final colors = Theme.of(context).colorScheme;
    return Card(
      key: const ValueKey('empty-import-card'),
      margin: EdgeInsets.zero,
      color: colors.surfaceContainerLow,
      clipBehavior: Clip.antiAlias,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 16, 16, 16),
        child: Column(children: [
          Container(
            width: 56, height: 56,
            decoration: BoxDecoration(color: colors.primaryContainer, borderRadius: BorderRadius.circular(20)),
            child: Icon(Icons.library_books_outlined, size: 28, color: colors.onPrimaryContainer),
          ),
          const SizedBox(height: 12),
          Text(_t('Добавьте файлы или папку', 'Add files or a folder'),
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700)),
          const SizedBox(height: 6),
          Text(_t('EPUB · FB2 · FB3 · PDF · DOCX · TXT и другие',
              'EPUB · FB2 · FB3 · PDF · DOCX · TXT and more'),
            textAlign: TextAlign.center,
            style: Theme.of(context).textTheme.bodyMedium?.copyWith(color: colors.onSurfaceVariant)),
          const SizedBox(height: 10),
          if (!_serverEnabled)
            Row(mainAxisAlignment: MainAxisAlignment.center, children: [
              Icon(Icons.phone_android_rounded, size: 16, color: colors.primary),
              const SizedBox(width: 6),
              Flexible(child: Text(_t('Локальная обработка', 'On-device processing'),
                style: Theme.of(context).textTheme.labelMedium?.copyWith(color: colors.primary))),
            ]),
          const SizedBox(height: 18),
          _buildImportActions(),
        ]),
      ),
    );
  }

  Widget _buildConverterPage(BuildContext context) {
    final selectedProfile = _profiles.firstWhere((profile) => profile.id == _profile);
    return ListView(
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 24),
      children: [
        Text(_t('Конвертер книг', 'Book converter'), style: Theme.of(context).textTheme.headlineMedium?.copyWith(fontFamily: 'serif', fontWeight: FontWeight.w700, letterSpacing: -0.5)),
        const SizedBox(height: 12),
        if (_books.isEmpty)
          _buildImportCard()
        else
          _buildImportActions(),
        if (_books.isNotEmpty) ...[
          const SizedBox(height: 12),
          Card(
            clipBehavior: Clip.antiAlias,
            child: Column(children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 10, 8, 6),
                child: Row(children: [
                  Icon(Icons.format_list_bulleted_rounded, color: Theme.of(context).colorScheme.primary, size: 20),
                  const SizedBox(width: 8),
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
                        child: Center(child: FittedBox(fit: BoxFit.scaleDown,
                          child: Padding(padding: const EdgeInsets.all(4),
                            child: Text(_formatBadge(book.name), style: TextStyle(color: accent, fontSize: 11, fontWeight: FontWeight.w800))))),
                      ),
                      title: Text(book.queueLabel, maxLines: 2, overflow: TextOverflow.ellipsis),
                      subtitle: Text(
                        '${_formatBadge(book.name)} · ${_bookSizeLabel(book.queuedSizeBytes)}',
                        style: Theme.of(context).textTheme.bodySmall?.copyWith(color: Theme.of(context).colorScheme.onSurfaceVariant),
                      ),
                      trailing:
                        PopupMenuButton<String>(
                          tooltip: _t('Действия с файлом ${book.queueLabel}', 'Actions for ${book.queueLabel}'),
                          onSelected: (value) {
                            if (value == 'remove') _removeQueuedBook(index);
                            if (value == 'images') _showImagePreview(book);
                            if (value == 'metadata') _editMetadata(book);
                          },
                          itemBuilder: (_) => [
                            if (!_busy && (isOfflineEngineInput(book.name) ||
                                (_serverCapabilities?.bookImages == true &&
                                 _serverCapabilities!.inputExtensions.contains(_extensionOf(book.name)))))
                              PopupMenuItem(
                                value: 'images',
                                child: Text(_t('Предпросмотр изображений', 'Preview images')),
                              ),
                            if (!_busy && isOfflineEngineInput(book.name))
                              PopupMenuItem(
                                value: 'metadata',
                                child: Text(_t('Изменить метаданные', 'Edit metadata')),
                              ),
                            PopupMenuItem(
                            value: 'remove',
                            child: Text(_t('Удалить файл ${book.queueLabel}', 'Remove ${book.queueLabel}')),
                          )],
                        ),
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
            Row(children: [
              Icon(Icons.tune_rounded, color: Theme.of(context).colorScheme.primary, size: 20),
              const SizedBox(width: 8),
              Expanded(child: Text(_t('Параметры конвертации', 'Conversion settings'), style: Theme.of(context).textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700))),
            ]),
            const SizedBox(height: 10),
            _adaptivePair(
              DropdownButtonFormField<String>(
                key: ValueKey('output-$_output'),
                initialValue: _output,
                isExpanded: true,
                decoration: InputDecoration(labelText: _t('Формат вывода', 'Output format')),
                items: _outputItems(),
                onChanged: _busy ? null : (value) { if (value != null) { setState(() => _output = value); _saveConversionSettings(); } },
              ),
              DropdownButtonFormField<String>(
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
              ),
            ),
            const SizedBox(height: 12),
            _adaptivePair(
              OutlinedButton.icon(onPressed: _busy ? null : _showAdvancedSettings, icon: const Icon(Icons.tune_rounded), label: Text(_t('Доп. настройки', 'Advanced'))),
              OutlinedButton.icon(onPressed: _busy ? null : _showBookParameters, icon: const Icon(Icons.menu_book_outlined), label: Text(_t('Параметры книги', 'Book options'))),
            ),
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
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(_t('Сохранять страницы PDF и добавить поиск', 'Keep PDF pages and add searchable text')),
              subtitle: Text(_t(
                'Для PDF → PDF на Android создаёт копию с исходным видом страниц и невидимым OCR-слоем.',
                'For PDF → PDF on Android, creates a copy with the original page appearance and an invisible OCR text layer.',
              )),
              value: _searchablePdfOutput,
              onChanged: _busy ? null : (value) {
                setState(() => _searchablePdfOutput = value);
                _saveConversionSettings();
              },
            ),
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(_t('Сохранять страницы в EPUB', 'Keep PDF pages in EPUB')),
              subtitle: Text(_t(
                'Android добавляет страницу PDF как изображение и помещает распознанный текст в тот же раздел EPUB.',
                'Android embeds each PDF page as an image and places its extracted or OCR text in the same EPUB section.',
              )),
              value: _preservePdfPagesInEpub,
              onChanged: _busy ? null : (value) {
                setState(() => _preservePdfPagesInEpub = value);
                _saveConversionSettings();
              },
            ),
            _optionDropdown(_t('Режим OCR', 'OCR mode'), _pdfOcrMode, {
              'auto': _t('Авто; Android офлайн — все страницы', 'Auto; Android offline — all pages'),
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
                'Без сервера Android распознаёт PDF на русском и английском языках. EPUB может сохранять страницы изображениями вместе с текстом. Лимиты: 1 000 страниц и 64 МиБ изображений.',
                'Without a server, Android recognizes PDFs in Russian and English. EPUB can preserve page images alongside text. Limits: 1,000 pages and 64 MiB of page images.',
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
        if (_books.any((book) => isEpubInput(book.name)))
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
      Text(_t('Настройки', 'Settings'), style: Theme.of(context).textTheme.headlineMedium?.copyWith(fontFamily: 'serif', fontWeight: FontWeight.w700)),
      const SizedBox(height: 12),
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
          SwitchListTile(contentPadding: EdgeInsets.zero, secondary: const Icon(Icons.library_add_outlined),
            title: Text(_t('Добавлять результат в библиотеку', 'Add results to library')),
            value: _saveToLibrary, onChanged: (value) { setState(() => _saveToLibrary = value); _saveConversionSettings(); }),
          SwitchListTile(contentPadding: EdgeInsets.zero, secondary: const Icon(Icons.open_in_new_rounded), title: Text(_t('Открывать результат после конвертации', 'Open result after conversion')), value: _openAfterConversion, onChanged: (value) { setState(() => _openAfterConversion = value); _saveConversionSettings(); }),
        ]),
      )),
    ],
  );

  Widget _buildNavigation({bool rail = false}) => SafeArea(top: false, child: Material(
    color: Theme.of(context).colorScheme.surfaceContainerLow,
    child: Flex(direction: rail ? Axis.vertical : Axis.horizontal,
      mainAxisSize: MainAxisSize.min, children: [
      _navigationTab(0, Icons.sync_rounded, _t('Конвертер', 'Converter'), rail: rail),
      _navigationTab(2, Icons.library_books_outlined, _t('Библиотека', 'Library'), rail: rail),
      _navigationTab(1, Icons.more_horiz_rounded, _t('Ещё', 'More'), rail: rail),
    ]),
  ));

  Widget _navigationTab(int index, IconData icon, String label, {bool rail = false}) {
    final selected = _selectedTab == index;
    final colors = Theme.of(context).colorScheme;
    final foreground = selected ? colors.primary : colors.onSurfaceVariant;
    final tab = Semantics(
      container: true, button: true, selected: selected, label: label,
      child: InkWell(excludeFromSemantics: true, onTap: () => _selectTab(index),
        child: ExcludeSemantics(child: Padding(padding: const EdgeInsets.symmetric(vertical: 8, horizontal: 2),
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            DecoratedBox(decoration: BoxDecoration(color: selected ? colors.secondaryContainer : Colors.transparent,
              borderRadius: BorderRadius.circular(20)),
              child: Padding(padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 3),
                child: Icon(icon, size: 22, color: foreground))),
            Text(label, maxLines: 1, overflow: TextOverflow.ellipsis,
              style: TextStyle(fontSize: 12, color: foreground, fontWeight: selected ? FontWeight.w700 : FontWeight.w500)),
          ]))),
        ),
      );
    return rail ? SizedBox(width: 104, child: tab) : Expanded(child: tab);
  }

  String _conversionStatus() {
    if (_busy && _cancelRequested) return _t('Остановка после текущей группы…', 'Stopping after the current batch…');
    if (_busy) return _t('Обработано: $_completedBooks из $_runTotal', 'Processed: $_completedBooks of $_runTotal');
    if (_hasRun && _batchCancelled) return _t('Остановлено. Сохранено: $_savedBooks из $_runTotal', 'Stopped. Saved: $_savedBooks of $_runTotal');
    if (_hasRun) return _t('Сохранено: $_savedBooks из $_runTotal', 'Saved: $_savedBooks of $_runTotal');
    if (_books.isEmpty) return _t('Добавьте книги для начала', 'Add books to get started');
    if (!_canConvertAll && _output == 'pdf' && _books.every((book) => _extensionOf(book.name) == '.pdf')) {
      return _t('Для PDF без сервера включите поиск, OCR авто/все и русский или английский язык.',
          'For offline PDF, enable searchable text, auto/all OCR and Russian or English.');
    }
    return _canConvertAll ? _t('Готово к конвертации', 'Ready to convert')
        : _t('Для части файлов требуется сервер', 'A server is required for some files');
  }

  String _bookSizeLabel(int bytes) {
    final megabytes = bytes >= 1024 * 1024;
    final size = (bytes / (megabytes ? 1024 * 1024 : 1024)).toStringAsFixed(1);
    final unit = megabytes ? _t('МБ', 'MB') : _t('КБ', 'KB');
    return '$size $unit';
  }

  Widget _buildConverterFooter() => SafeArea(
    top: false, bottom: false,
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
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 54),
            child: FilledButton.icon(
            onPressed: _busy
                ? (_cancelRequested ? null : () => setState(() => _cancelRequested = true))
                : (_books.isEmpty || !_canConvertAll ? null : () => _convertBatch(resume: _canResumeBatch)),
            icon: _busy ? const Icon(Icons.stop_circle_outlined) : const Icon(Icons.sync_rounded),
            label: Text(_busy
                ? (_cancelRequested ? _t('Останавливается…', 'Stopping…') : _t('Остановить после текущей группы', 'Stop after current batch'))
                : (_canResumeBatch ? _t('Продолжить конвертацию', 'Resume conversion')
                    : _t('Конвертировать (${_books.length})', 'Convert (${_books.length})')), textAlign: TextAlign.center, style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700)),
            ),
          ),
        ),
        if (!_busy && _canResumeBatch)
          TextButton(onPressed: () => _convert(), child: Text(_t('Начать заново', 'Start over'))),
        const SizedBox(height: 8),
        Container(
          width: double.infinity,
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
          decoration: BoxDecoration(color: Theme.of(context).colorScheme.surfaceContainerHighest, borderRadius: BorderRadius.circular(12)),
          child: Row(children: [
            Icon(_busy ? Icons.hourglass_top_rounded : _hasRun
                ? (_savedBooks == _runTotal ? Icons.task_alt_rounded : Icons.info_outline_rounded)
                : Icons.note_add_outlined,
              size: 20, color: Theme.of(context).colorScheme.onSurfaceVariant),
            const SizedBox(width: 8),
            Expanded(child: Semantics(
              liveRegion: true,
              label: _conversionStatus(),
              child: ExcludeSemantics(child: Text(_conversionStatus(), style: Theme.of(context).textTheme.bodySmall)),
            )),
            IconButton(
              visualDensity: VisualDensity.compact,
              tooltip: _t('Состояние конвертации', 'Conversion status'),
              onPressed: _messages.isEmpty ? null : () => _showMessage(_messages.join('\n')),
              icon: const Icon(Icons.info_outline_rounded, size: 20),
            ),
          ]),
        ),
        if (_busy && _runTotal > 0) Padding(
          padding: const EdgeInsets.only(top: 6),
          child: LinearProgressIndicator(
            value: _completedBooks / _runTotal,
            semanticsLabel: _t('Ход конвертации', 'Conversion progress'),
          ),
        ),
      ]),
    ),
  );

  @override
  Widget build(BuildContext context) {
    final rail = MediaQuery.sizeOf(context).width >= 900;
    return Scaffold(
    appBar: AppBar(
      titleSpacing: 16,
      title: Row(children: [
        Icon(Icons.menu_book_rounded, color: Theme.of(context).colorScheme.primary, size: 30),
        const SizedBox(width: 10),
        const Flexible(child: Text('EInkXT', semanticsLabel: 'EInkXT Book Converter', style: TextStyle(fontSize: 23, fontWeight: FontWeight.w800, letterSpacing: -0.5), overflow: TextOverflow.ellipsis)),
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
    ),
    body: SafeArea(
      top: false,
      child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
        if (rail) _buildNavigation(rail: true),
        Expanded(child: IndexedStack(
        index: _selectedTab,
        children: [_buildConverterPage(context), _buildSettingsPage(context),
          LibraryPage(books: _libraryBooks, english: _useEnglish, busy: _libraryBusy || _busy,
            error: _libraryError, onRefresh: _refreshLibrary,
            onImport: () => _pickBooks(toLibrary: true),
            onAddQueue: () => _addToLibrary(List.of(_books)),
            onRead: _openLibraryBook, onQueue: _queueLibraryBook, onRemove: _removeLibraryBook, onFavorite: _toggleLibraryFavorite)],
      )),
      ]),
    ),
    bottomNavigationBar: Column(mainAxisSize: MainAxisSize.min, children: [
      if (_selectedTab == 0) _buildConverterFooter(),
      if (!rail) _buildNavigation(),
    ]),
  );
  }
}


class _TextSourceDialog extends StatefulWidget {
  const _TextSourceDialog({required this.english});
  final bool english;
  @override
  State<_TextSourceDialog> createState() => _TextSourceDialogState();
}
class _TextSourceDialogState extends State<_TextSourceDialog> {
  final _title = TextEditingController();
  final _text = TextEditingController();
  String t(String ru, String en) => widget.english ? en : ru;
  @override
  void dispose() { _title.dispose(); _text.dispose(); super.dispose(); }
  @override
  Widget build(BuildContext context) => AlertDialog(
    title: Text(t('Текст для конвертации', 'Text to convert')),
    content: SingleChildScrollView(child: Column(mainAxisSize: MainAxisSize.min, children: [
      TextField(controller: _title, decoration: InputDecoration(labelText: t('Название', 'Title'))),
      const SizedBox(height: 12),
      TextField(controller: _text, minLines: 5, maxLines: 9,
        onChanged: (_) => setState(() {}),
        decoration: InputDecoration(labelText: t('Текст', 'Text'), alignLabelWithHint: true)),
    ])),
    actions: [
      TextButton(onPressed: () => Navigator.pop(context), child: Text(t('Отмена', 'Cancel'))),
      FilledButton(onPressed: _text.text.trim().isEmpty ? null : () =>
        Navigator.pop(context, (title: _title.text, text: _text.text)),
        child: Text(t('Добавить', 'Add'))),
    ],
  );
}
