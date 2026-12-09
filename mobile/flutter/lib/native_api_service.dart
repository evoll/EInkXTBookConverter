import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'conversion_service.dart';

class NativeApiCapabilities {
  const NativeApiCapabilities({
    required this.outputFormats,
    required this.availableBackends,
    required this.inputExtensions,
    required this.maxUploadBytes,
    required this.kfxEnabled,
    required this.version,
  });

  final Map<String, String> outputFormats;
  final Set<String> availableBackends;
  final Set<String> inputExtensions;
  final int maxUploadBytes;
  final bool kfxEnabled;
  final String version;
}

class _ApiResponse {
  const _ApiResponse(this.bytes, this.headers);
  final Uint8List bytes;
  final HttpHeaders headers;
}

class NativeApiService {
  NativeApiService();

  HttpClient? _client;

  HttpClient get _httpClient {
    final current = _client;
    if (current != null) return current;
    final created = HttpClient()..connectionTimeout = const Duration(seconds: 12);
    _client = created;
    return created;
  }

  Uri _endpoint(String baseUrl, String endpoint) {
    final uri = Uri.tryParse(baseUrl.trim());
    if (uri == null ||
        !const {'http', 'https'}.contains(uri.scheme.toLowerCase()) ||
        uri.host.isEmpty ||
        uri.userInfo.isNotEmpty ||
        uri.hasQuery ||
        uri.hasFragment) {
      throw const FormatException('Введите корректный URL сервера (http/https, без логина и пароля).');
    }
    if (uri.scheme.toLowerCase() == 'http' && !isPrivateNetworkHost(uri.host)) {
      throw const FormatException('Для публичного сервера используйте HTTPS. HTTP разрешён только для localhost и локальной сети.');
    }
    final prefix = uri.path.replaceFirst(RegExp(r'/+$'), '');
    return uri.replace(path: '$prefix/api/$endpoint', query: null, fragment: null);
  }

  static bool isPrivateNetworkHost(String host) {
    final value = host.toLowerCase();
    if (value == 'localhost' || value == '10.0.2.2') return true;
    final address = InternetAddress.tryParse(value);
    if (address == null) return false;
    if (address.type == InternetAddressType.IPv6) {
      final bytes = address.rawAddress;
      final uniqueLocal = (bytes[0] & 0xfe) == 0xfc; // fc00::/7
      final linkLocal = bytes[0] == 0xfe && (bytes[1] & 0xc0) == 0x80; // fe80::/10
      return address.isLoopback || uniqueLocal || linkLocal;
    }
    final bytes = address.rawAddress;
    if (bytes.length != 4) return false;
    final first = bytes[0];
    final second = bytes[1];
    return first == 10 ||
        first == 127 ||
        (first == 192 && second == 168) ||
        (first == 172 && second >= 16 && second <= 31) ||
        (first == 169 && second == 254);
  }

  Future<Map<String, dynamic>> _getJson(Uri uri) async {
    final request = await _httpClient.getUrl(uri).timeout(const Duration(seconds: 20));
    request.headers.set(HttpHeaders.acceptHeader, 'application/json');
    final response = await request.close().timeout(const Duration(seconds: 30));
    final bytes = await _readBytes(response);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw HttpException(_errorMessage(bytes, response.statusCode), uri: uri);
    }
    final decoded = jsonDecode(utf8.decode(bytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Сервер вернул некорректный JSON.');
    }
    return decoded;
  }

  Future<NativeApiCapabilities> connect(String baseUrl) async {
    final health = await _getJson(_endpoint(baseUrl, 'health'));
    if (health['status'] != 'ok') {
      throw const FormatException('Сервер EInkXT не подтвердил готовность.');
    }
    final catalog = await _getJson(_endpoint(baseUrl, 'formats'));
    final formats = <String, String>{};
    final rawFormats = catalog['formats'];
    final formatIdPattern = RegExp(r'^[a-z0-9][a-z0-9_-]{0,31}');
    if (rawFormats is List) {
      for (final item in rawFormats) {
        if (item is! Map || item['id'] is! String) continue;
        final id = (item['id'] as String).trim().toLowerCase();
        final idMatch = formatIdPattern.matchAsPrefix(id);
        if (idMatch == null || idMatch.end != id.length) continue;
        final rawLabel = item['label'] is String ? item['label'] as String : '';
        final label = rawLabel.trim();
        final safeLabel = label.codeUnits.every((unit) => unit >= 0x20 && unit != 0x7f);
        formats[id] = safeLabel && label.isNotEmpty && label.length <= 80
            ? label
            : id.toUpperCase();
      }
    }
    if (formats.isEmpty) {
      throw const FormatException('Сервер не сообщил поддерживаемые форматы.');
    }
    final rawBackends = catalog['available_backends'];
    const allowedBackends = {'native', 'calibre', 'auto'};
    final availableBackends = rawBackends is List
        ? rawBackends
            .whereType<String>()
            .map((value) => value.trim().toLowerCase())
            .where(allowedBackends.contains)
            .toSet()
        : <String>{'native'};
    availableBackends.add('native');
    final rawInputs = catalog['input_extensions'];
    final inputExtensionPattern = RegExp(r'^\\.[a-z0-9]+(?:\\.[a-z0-9]+)*');
    final inputExtensions = rawInputs is List
        ? rawInputs
            .whereType<String>()
            .map((value) => value.trim().toLowerCase())
            .where((value) {
              final match = inputExtensionPattern.matchAsPrefix(value);
              return value.length <= 32 && match != null && match.end == value.length;
            })
            .toSet()
        : <String>{};
    final features = health['features'];
    final kfxEnabled = features is Map && features['kfx'] == true && formats.containsKey('kfx');
    final version = health['version'] is String ? health['version'] as String : 'unknown';
    const defaultMaxUploadBytes = 64 * 1024 * 1024;
    final rawMaxUploadBytes = catalog['max_upload_bytes'];
    final int maxUploadBytes;
    if (!catalog.containsKey('max_upload_bytes')) {
      maxUploadBytes = defaultMaxUploadBytes;
    } else if (rawMaxUploadBytes is num &&
        rawMaxUploadBytes.isFinite &&
        rawMaxUploadBytes >= 1 &&
        rawMaxUploadBytes <= 2147483647 &&
        rawMaxUploadBytes == rawMaxUploadBytes.truncateToDouble()) {
      maxUploadBytes = rawMaxUploadBytes.toInt();
    } else {
      throw const FormatException('Сервер сообщил некорректный лимит размера загрузки.');
    }
    return NativeApiCapabilities(
      outputFormats: Map.unmodifiable(formats),
      availableBackends: Set.unmodifiable(availableBackends),
      inputExtensions: Set.unmodifiable(inputExtensions),
      maxUploadBytes: maxUploadBytes,
      kfxEnabled: kfxEnabled,
      version: version,
    );
  }

  Future<ConvertedBook> convert({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
    required String outputFormat,
    required String backend,
    required Map<String, Object?> options,
  }) async {
    if (!const {'native', 'calibre', 'auto'}.contains(backend)) {
      throw const FormatException('Выбран неизвестный движок конвертации.');
    }
    if ((fileName.toLowerCase().endsWith('.kfx') || outputFormat == 'kfx') && backend != 'native') {
      throw const FormatException('KFX доступен только через нативный движок.');
    }
    final response = await _postMultipart(
      _endpoint(baseUrl, 'convert'),
      fileName: fileName,
      input: input,
      fields: {
        'output_format': outputFormat,
        'backend': backend,
        'options': jsonEncode(options),
      },
      accept: 'application/octet-stream',
      timeout: const Duration(minutes: 20),
    );
    return _convertedBook(response, fileName, outputFormat);
  }

  Future<Map<String, dynamic>> previewChapterSplit({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
    required Map<String, Object?> options,
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'chapter-split/preview'),
      fileName: fileName,
      input: input,
      fields: {'options': jsonEncode(options)},
      accept: 'application/json',
      timeout: const Duration(minutes: 5),
    );
    final decoded = jsonDecode(utf8.decode(response.bytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Сервер вернул некорректный предпросмотр разделения глав.');
    }
    return decoded;
  }

  Future<Map<String, dynamic>> auditEpub({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'epub/audit'),
      fileName: fileName,
      input: input,
      fields: const {},
      accept: 'application/json',
      timeout: const Duration(minutes: 5),
    );
    final decoded = jsonDecode(utf8.decode(response.bytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Сервер вернул некорректный отчёт EPUB.');
    }
    return decoded;
  }

  Future<ConvertedBook> repairEpub({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
    List<Map<String, Object?>> approvals = const [],
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'epub/repair'),
      fileName: fileName,
      input: input,
      fields: {'approvals': jsonEncode(approvals)},
      accept: 'application/epub+zip, application/octet-stream',
      timeout: const Duration(minutes: 5),
    );
    return _convertedBook(response, fileName, 'epub');
  }

  Future<Map<String, dynamic>> verifyEpub({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'epub/verify'),
      fileName: fileName,
      input: input,
      fields: const {},
      accept: 'application/json',
      timeout: const Duration(minutes: 5),
    );
    final decoded = jsonDecode(utf8.decode(response.bytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Сервер вернул некорректный отчёт проверки EPUB.');
    }
    return decoded;
  }

  Future<_ApiResponse> _postMultipart(
    Uri uri, {
    required String fileName,
    required Uint8List input,
    required Map<String, String> fields,
    required String accept,
    required Duration timeout,
  }) async {
    final boundary = '----EInkXT${DateTime.now().microsecondsSinceEpoch}';
    final request = await _httpClient.postUrl(uri).timeout(const Duration(seconds: 30));
    request.headers.set(HttpHeaders.acceptHeader, accept);
    request.headers.set(
      HttpHeaders.contentTypeHeader,
      'multipart/form-data; boundary=$boundary',
    );
    final safeName = fileName.replaceAll(RegExp(r'["\r\n]'), '_');
    request.write('--$boundary\r\n');
    request.write('Content-Disposition: form-data; name="file"; filename="$safeName"; filename*=UTF-8\'\'${Uri.encodeComponent(fileName)}\r\n');
    request.write('Content-Type: application/octet-stream\r\n\r\n');
    request.add(input);
    request.write('\r\n');
    for (final entry in fields.entries) {
      request.write('--$boundary\r\n');
      request.write('Content-Disposition: form-data; name="${entry.key}"\r\n\r\n');
      request.write(entry.value);
      request.write('\r\n');
    }
    request.write('--$boundary--\r\n');
    final response = await request.close().timeout(timeout);
    final bytes = await _readBytes(response);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw HttpException(_errorMessage(bytes, response.statusCode), uri: uri);
    }
    return _ApiResponse(bytes, response.headers);
  }

  ConvertedBook _convertedBook(_ApiResponse response, String sourceName, String format) {
    final extension = switch (format) {
      'epub2' || 'epub3' || 'epub' => 'epub',
      'kepub' => 'kepub.epub',
      'fb2zip' => 'fb2.zip',
      'fb3zip' => 'fb3.zip',
      _ => format,
    };
    final disposition = response.headers.value('content-disposition') ?? '';
    final encoded = RegExp(r"filename\*=UTF-8''([^;]+)", caseSensitive: false).firstMatch(disposition)?.group(1);
    final quoted = RegExp(r'filename="?([^";]+)"?', caseSensitive: false).firstMatch(disposition)?.group(1);
    final serverName = encoded != null
        ? Uri.decodeComponent(encoded)
        : quoted;
    final stem = sourceName.replaceFirst(RegExp(r'\.[^.]+$'), '');
    final name = serverName ?? '${stem.isEmpty ? 'book' : stem}.$extension';
    final contentType = response.headers.value(HttpHeaders.contentTypeHeader)?.split(';').first.trim();
    return ConvertedBook(
      fileName: name,
      bytes: response.bytes,
      mimeType: contentType == null || contentType.isEmpty ? _mimeType(extension) : contentType,
    );
  }

  String _mimeType(String extension) => switch (extension) {
    'epub' || 'kepub.epub' => 'application/epub+zip',
    'fb2' || 'fb2.zip' || 'fb3' || 'fb3.zip' => 'application/xml',
    'pdf' => 'application/pdf',
    'docx' => 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'odt' => 'application/vnd.oasis.opendocument.text',
    'rtf' => 'application/rtf',
    'html' => 'text/html',
    'txt' => 'text/plain',
    'md' => 'text/markdown',
    _ => 'application/octet-stream',
  };

  Future<Uint8List> _readBytes(HttpClientResponse response) async {
    final builder = BytesBuilder(copy: false);
    await for (final chunk in response) {
      builder.add(chunk);
    }
    return builder.takeBytes();
  }

  String _errorMessage(Uint8List bytes, int statusCode) {
    try {
      final decoded = jsonDecode(utf8.decode(bytes));
      if (decoded is Map && decoded['detail'] is String) return decoded['detail'] as String;
    } catch (_) {
      // The response may be plain text or binary.
    }
    return 'Ошибка сервера (HTTP $statusCode).';
  }

  void close() => _client?.close(force: true);
}
);
    final controlCharacters = RegExp(r'[\\x00-\\x1F\\x7F]');
    if (rawFormats is List) {
      for (final item in rawFormats) {
        if (item is! Map || item['id'] is! String) continue;
        final id = (item['id'] as String).trim().toLowerCase();
        if (!formatIdPattern.hasMatch(id)) continue;
        final rawLabel = item['label'] is String ? item['label'] as String : '';
        final label = rawLabel.replaceAll(controlCharacters, '').trim();
        formats[id] = label.isNotEmpty && label.length <= 80 ? label : id.toUpperCase();
      }
    }
    if (formats.isEmpty) {
      throw const FormatException('Сервер не сообщил поддерживаемые форматы.');
    }
    final rawBackends = catalog['available_backends'];
    const allowedBackends = {'native', 'calibre', 'auto'};
    final availableBackends = rawBackends is List
        ? rawBackends.whereType<String>().map((value) => value.trim().toLowerCase()).where(allowedBackends.contains).toSet()
        : <String>{'native'};
    availableBackends.add('native');
    final rawInputs = catalog['input_extensions'];
    final inputExtensionPattern = RegExp(r'^\\.[a-z0-9]+(?:\\.[a-z0-9]+)*
    return NativeApiCapabilities(
      outputFormats: Map.unmodifiable(formats),
      availableBackends: Set.unmodifiable(availableBackends),
      inputExtensions: Set.unmodifiable(inputExtensions),
      maxUploadBytes: maxUploadBytes,
      kfxEnabled: kfxEnabled,
      version: version,
    );
  }

  Future<ConvertedBook> convert({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
    required String outputFormat,
    required String backend,
    required Map<String, Object?> options,
  }) async {
    if (!const {'native', 'calibre', 'auto'}.contains(backend)) {
      throw const FormatException('Выбран неизвестный движок конвертации.');
    }
    if ((fileName.toLowerCase().endsWith('.kfx') || outputFormat == 'kfx') && backend != 'native') {
      throw const FormatException('KFX доступен только через нативный движок.');
    }
    final response = await _postMultipart(
      _endpoint(baseUrl, 'convert'),
      fileName: fileName,
      input: input,
      fields: {
        'output_format': outputFormat,
        'backend': backend,
        'options': jsonEncode(options),
      },
      accept: 'application/octet-stream',
      timeout: const Duration(minutes: 20),
    );
    return _convertedBook(response, fileName, outputFormat);
  }

  Future<Map<String, dynamic>> previewChapterSplit({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
    required Map<String, Object?> options,
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'chapter-split/preview'),
      fileName: fileName,
      input: input,
      fields: {'options': jsonEncode(options)},
      accept: 'application/json',
      timeout: const Duration(minutes: 5),
    );
    final decoded = jsonDecode(utf8.decode(response.bytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Сервер вернул некорректный предпросмотр разделения глав.');
    }
    return decoded;
  }

  Future<Map<String, dynamic>> auditEpub({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'epub/audit'),
      fileName: fileName,
      input: input,
      fields: const {},
      accept: 'application/json',
      timeout: const Duration(minutes: 5),
    );
    final decoded = jsonDecode(utf8.decode(response.bytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Сервер вернул некорректный отчёт EPUB.');
    }
    return decoded;
  }

  Future<ConvertedBook> repairEpub({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
    List<Map<String, Object?>> approvals = const [],
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'epub/repair'),
      fileName: fileName,
      input: input,
      fields: {'approvals': jsonEncode(approvals)},
      accept: 'application/epub+zip, application/octet-stream',
      timeout: const Duration(minutes: 5),
    );
    return _convertedBook(response, fileName, 'epub');
  }

  Future<Map<String, dynamic>> verifyEpub({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'epub/verify'),
      fileName: fileName,
      input: input,
      fields: const {},
      accept: 'application/json',
      timeout: const Duration(minutes: 5),
    );
    final decoded = jsonDecode(utf8.decode(response.bytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Сервер вернул некорректный отчёт проверки EPUB.');
    }
    return decoded;
  }

  Future<_ApiResponse> _postMultipart(
    Uri uri, {
    required String fileName,
    required Uint8List input,
    required Map<String, String> fields,
    required String accept,
    required Duration timeout,
  }) async {
    final boundary = '----EInkXT${DateTime.now().microsecondsSinceEpoch}';
    final request = await _httpClient.postUrl(uri).timeout(const Duration(seconds: 30));
    request.headers.set(HttpHeaders.acceptHeader, accept);
    request.headers.set(
      HttpHeaders.contentTypeHeader,
      'multipart/form-data; boundary=$boundary',
    );
    final safeName = fileName.replaceAll(RegExp(r'["\r\n]'), '_');
    request.write('--$boundary\r\n');
    request.write('Content-Disposition: form-data; name="file"; filename="$safeName"; filename*=UTF-8\'\'${Uri.encodeComponent(fileName)}\r\n');
    request.write('Content-Type: application/octet-stream\r\n\r\n');
    request.add(input);
    request.write('\r\n');
    for (final entry in fields.entries) {
      request.write('--$boundary\r\n');
      request.write('Content-Disposition: form-data; name="${entry.key}"\r\n\r\n');
      request.write(entry.value);
      request.write('\r\n');
    }
    request.write('--$boundary--\r\n');
    final response = await request.close().timeout(timeout);
    final bytes = await _readBytes(response);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw HttpException(_errorMessage(bytes, response.statusCode), uri: uri);
    }
    return _ApiResponse(bytes, response.headers);
  }

  ConvertedBook _convertedBook(_ApiResponse response, String sourceName, String format) {
    final extension = switch (format) {
      'epub2' || 'epub3' || 'epub' => 'epub',
      'kepub' => 'kepub.epub',
      'fb2zip' => 'fb2.zip',
      'fb3zip' => 'fb3.zip',
      _ => format,
    };
    final disposition = response.headers.value('content-disposition') ?? '';
    final encoded = RegExp(r"filename\*=UTF-8''([^;]+)", caseSensitive: false).firstMatch(disposition)?.group(1);
    final quoted = RegExp(r'filename="?([^";]+)"?', caseSensitive: false).firstMatch(disposition)?.group(1);
    final serverName = encoded != null
        ? Uri.decodeComponent(encoded)
        : quoted;
    final stem = sourceName.replaceFirst(RegExp(r'\.[^.]+$'), '');
    final name = serverName ?? '${stem.isEmpty ? 'book' : stem}.$extension';
    final contentType = response.headers.value(HttpHeaders.contentTypeHeader)?.split(';').first.trim();
    return ConvertedBook(
      fileName: name,
      bytes: response.bytes,
      mimeType: contentType == null || contentType.isEmpty ? _mimeType(extension) : contentType,
    );
  }

  String _mimeType(String extension) => switch (extension) {
    'epub' || 'kepub.epub' => 'application/epub+zip',
    'fb2' || 'fb2.zip' || 'fb3' || 'fb3.zip' => 'application/xml',
    'pdf' => 'application/pdf',
    'docx' => 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'odt' => 'application/vnd.oasis.opendocument.text',
    'rtf' => 'application/rtf',
    'html' => 'text/html',
    'txt' => 'text/plain',
    'md' => 'text/markdown',
    _ => 'application/octet-stream',
  };

  Future<Uint8List> _readBytes(HttpClientResponse response) async {
    final builder = BytesBuilder(copy: false);
    await for (final chunk in response) {
      builder.add(chunk);
    }
    return builder.takeBytes();
  }

  String _errorMessage(Uint8List bytes, int statusCode) {
    try {
      final decoded = jsonDecode(utf8.decode(bytes));
      if (decoded is Map && decoded['detail'] is String) return decoded['detail'] as String;
    } catch (_) {
      // The response may be plain text or binary.
    }
    return 'Ошибка сервера (HTTP $statusCode).';
  }

  void close() => _client?.close(force: true);
}
);
    final inputExtensions = rawInputs is List
        ? rawInputs
            .whereType<String>()
            .map((value) => value.trim().toLowerCase())
            .where((value) => value.length <= 32 && inputExtensionPattern.hasMatch(value))
            .toSet()
        : <String>{};
    final features = health['features'];
    final kfxEnabled = features is Map && features['kfx'] == true && formats.containsKey('kfx');
    final version = health['version'] is String ? health['version'] as String : 'unknown';
    const defaultMaxUploadBytes = 64 * 1024 * 1024;
    final rawMaxUploadBytes = catalog['max_upload_bytes'];
    final int maxUploadBytes;
    if (!catalog.containsKey('max_upload_bytes')) {
      maxUploadBytes = defaultMaxUploadBytes;
    } else if (rawMaxUploadBytes is num &&
        rawMaxUploadBytes.isFinite &&
        rawMaxUploadBytes >= 1 &&
        rawMaxUploadBytes <= 2147483647 &&
        rawMaxUploadBytes == rawMaxUploadBytes.truncateToDouble()) {
      maxUploadBytes = rawMaxUploadBytes.toInt();
    } else {
      throw const FormatException('Сервер сообщил некорректный лимит размера загрузки.');
    }
    return NativeApiCapabilities(
      outputFormats: Map.unmodifiable(formats),
      availableBackends: Set.unmodifiable(availableBackends),
      inputExtensions: Set.unmodifiable(inputExtensions),
      maxUploadBytes: maxUploadBytes,
      kfxEnabled: kfxEnabled,
      version: version,
    );
  }

  Future<ConvertedBook> convert({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
    required String outputFormat,
    required String backend,
    required Map<String, Object?> options,
  }) async {
    if (!const {'native', 'calibre', 'auto'}.contains(backend)) {
      throw const FormatException('Выбран неизвестный движок конвертации.');
    }
    if ((fileName.toLowerCase().endsWith('.kfx') || outputFormat == 'kfx') && backend != 'native') {
      throw const FormatException('KFX доступен только через нативный движок.');
    }
    final response = await _postMultipart(
      _endpoint(baseUrl, 'convert'),
      fileName: fileName,
      input: input,
      fields: {
        'output_format': outputFormat,
        'backend': backend,
        'options': jsonEncode(options),
      },
      accept: 'application/octet-stream',
      timeout: const Duration(minutes: 20),
    );
    return _convertedBook(response, fileName, outputFormat);
  }

  Future<Map<String, dynamic>> previewChapterSplit({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
    required Map<String, Object?> options,
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'chapter-split/preview'),
      fileName: fileName,
      input: input,
      fields: {'options': jsonEncode(options)},
      accept: 'application/json',
      timeout: const Duration(minutes: 5),
    );
    final decoded = jsonDecode(utf8.decode(response.bytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Сервер вернул некорректный предпросмотр разделения глав.');
    }
    return decoded;
  }

  Future<Map<String, dynamic>> auditEpub({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'epub/audit'),
      fileName: fileName,
      input: input,
      fields: const {},
      accept: 'application/json',
      timeout: const Duration(minutes: 5),
    );
    final decoded = jsonDecode(utf8.decode(response.bytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Сервер вернул некорректный отчёт EPUB.');
    }
    return decoded;
  }

  Future<ConvertedBook> repairEpub({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
    List<Map<String, Object?>> approvals = const [],
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'epub/repair'),
      fileName: fileName,
      input: input,
      fields: {'approvals': jsonEncode(approvals)},
      accept: 'application/epub+zip, application/octet-stream',
      timeout: const Duration(minutes: 5),
    );
    return _convertedBook(response, fileName, 'epub');
  }

  Future<Map<String, dynamic>> verifyEpub({
    required String baseUrl,
    required String fileName,
    required Uint8List input,
  }) async {
    final response = await _postMultipart(
      _endpoint(baseUrl, 'epub/verify'),
      fileName: fileName,
      input: input,
      fields: const {},
      accept: 'application/json',
      timeout: const Duration(minutes: 5),
    );
    final decoded = jsonDecode(utf8.decode(response.bytes));
    if (decoded is! Map<String, dynamic>) {
      throw const FormatException('Сервер вернул некорректный отчёт проверки EPUB.');
    }
    return decoded;
  }

  Future<_ApiResponse> _postMultipart(
    Uri uri, {
    required String fileName,
    required Uint8List input,
    required Map<String, String> fields,
    required String accept,
    required Duration timeout,
  }) async {
    final boundary = '----EInkXT${DateTime.now().microsecondsSinceEpoch}';
    final request = await _httpClient.postUrl(uri).timeout(const Duration(seconds: 30));
    request.headers.set(HttpHeaders.acceptHeader, accept);
    request.headers.set(
      HttpHeaders.contentTypeHeader,
      'multipart/form-data; boundary=$boundary',
    );
    final safeName = fileName.replaceAll(RegExp(r'["\r\n]'), '_');
    request.write('--$boundary\r\n');
    request.write('Content-Disposition: form-data; name="file"; filename="$safeName"; filename*=UTF-8\'\'${Uri.encodeComponent(fileName)}\r\n');
    request.write('Content-Type: application/octet-stream\r\n\r\n');
    request.add(input);
    request.write('\r\n');
    for (final entry in fields.entries) {
      request.write('--$boundary\r\n');
      request.write('Content-Disposition: form-data; name="${entry.key}"\r\n\r\n');
      request.write(entry.value);
      request.write('\r\n');
    }
    request.write('--$boundary--\r\n');
    final response = await request.close().timeout(timeout);
    final bytes = await _readBytes(response);
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw HttpException(_errorMessage(bytes, response.statusCode), uri: uri);
    }
    return _ApiResponse(bytes, response.headers);
  }

  ConvertedBook _convertedBook(_ApiResponse response, String sourceName, String format) {
    final extension = switch (format) {
      'epub2' || 'epub3' || 'epub' => 'epub',
      'kepub' => 'kepub.epub',
      'fb2zip' => 'fb2.zip',
      'fb3zip' => 'fb3.zip',
      _ => format,
    };
    final disposition = response.headers.value('content-disposition') ?? '';
    final encoded = RegExp(r"filename\*=UTF-8''([^;]+)", caseSensitive: false).firstMatch(disposition)?.group(1);
    final quoted = RegExp(r'filename="?([^";]+)"?', caseSensitive: false).firstMatch(disposition)?.group(1);
    final serverName = encoded != null
        ? Uri.decodeComponent(encoded)
        : quoted;
    final stem = sourceName.replaceFirst(RegExp(r'\.[^.]+$'), '');
    final name = serverName ?? '${stem.isEmpty ? 'book' : stem}.$extension';
    final contentType = response.headers.value(HttpHeaders.contentTypeHeader)?.split(';').first.trim();
    return ConvertedBook(
      fileName: name,
      bytes: response.bytes,
      mimeType: contentType == null || contentType.isEmpty ? _mimeType(extension) : contentType,
    );
  }

  String _mimeType(String extension) => switch (extension) {
    'epub' || 'kepub.epub' => 'application/epub+zip',
    'fb2' || 'fb2.zip' || 'fb3' || 'fb3.zip' => 'application/xml',
    'pdf' => 'application/pdf',
    'docx' => 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'odt' => 'application/vnd.oasis.opendocument.text',
    'rtf' => 'application/rtf',
    'html' => 'text/html',
    'txt' => 'text/plain',
    'md' => 'text/markdown',
    _ => 'application/octet-stream',
  };

  Future<Uint8List> _readBytes(HttpClientResponse response) async {
    final builder = BytesBuilder(copy: false);
    await for (final chunk in response) {
      builder.add(chunk);
    }
    return builder.takeBytes();
  }

  String _errorMessage(Uint8List bytes, int statusCode) {
    try {
      final decoded = jsonDecode(utf8.decode(bytes));
      if (decoded is Map && decoded['detail'] is String) return decoded['detail'] as String;
    } catch (_) {
      // The response may be plain text or binary.
    }
    return 'Ошибка сервера (HTTP $statusCode).';
  }

  void close() => _client?.close(force: true);
}
