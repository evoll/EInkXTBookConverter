import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:einkxt_book_converter/native_api_service.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  late HttpServer server;
  late NativeApiService service;
  var kfxEnabled = false;
  var availableBackends = <String>['native'];
  List<dynamic> advertisedFormats = [];
  List<dynamic> advertisedInputExtensions = [];
  Object? advertisedMaxUploadBytes = 1024 * 1024;
  var includeUploadLimit = true;
  var postRequests = 0;
  var stallConvertResponse = false;
  var oversizedConvertResponse = false;
  var declareOversizedContentLength = false;
  var oversizedFormatsResponse = false;
  var declareOversizedFormatsLength = false;
  String? lastBackend;
  String? lastApiKeyGet;
  String? lastApiKeyPost;
  String? lastOptions;
  String responseContentDisposition = "attachment; filename*=UTF-8''converted.pdf";
  String responseContentType = 'application/pdf';

  test('server connection failure guidance follows the selected language', () {
    expect(
      NativeApiService.connectionFailureMessage(false),
      'Не удалось подключиться к серверу конвертации. Проверьте адрес сервера, ключ API и подключение к сети.',
    );
    expect(
      NativeApiService.connectionFailureMessage(true),
      'Could not connect to the conversion server. Check the server address, API key and network connection.',
    );
  });

  setUp(() async {
    kfxEnabled = false;
    availableBackends = <String>['native'];
    advertisedFormats = <dynamic>[
      {'id': 'fb2', 'label': 'FictionBook 2'},
      {'id': 'epub3', 'label': 'EPUB 3'},
      {'id': 'pdf', 'label': 'PDF'},
      if (kfxEnabled) {'id': 'kfx', 'label': 'KFX'},
    ];
    advertisedInputExtensions = <dynamic>[
      '.txt', '.fb2', '.pdf', if (kfxEnabled) '.kfx',
    ];
    advertisedMaxUploadBytes = 1024 * 1024;
    includeUploadLimit = true;
    postRequests = 0;
    stallConvertResponse = false;
    oversizedConvertResponse = false;
    declareOversizedContentLength = false;
    oversizedFormatsResponse = false;
    declareOversizedFormatsLength = false;
    lastBackend = null;
    lastApiKeyGet = null;
    lastApiKeyPost = null;
    lastOptions = null;
    responseContentDisposition = "attachment; filename*=UTF-8''converted.pdf";
    responseContentType = 'application/pdf';
    service = NativeApiService();
    server = await HttpServer.bind(InternetAddress.loopbackIPv4, 0);
    server.listen((request) async {
      if (request.method == 'POST') { postRequests++; lastApiKeyPost = request.headers.value('X-API-Key'); }
      if (request.method == 'GET') lastApiKeyGet = request.headers.value('X-API-Key');
      if (request.uri.path == '/api/health' && request.method == 'GET') {
        request.response.headers.contentType = ContentType.json;
        request.response.write(jsonEncode({
          'status': 'ok',
          'version': '0.4.230',
          'features': {'kfx': kfxEnabled},
        }));
      } else if (request.uri.path == '/api/formats' && request.method == 'GET') {
        request.response.headers.contentType = ContentType.json;
        if (oversizedFormatsResponse) {
          const responseBytes = 8 * 1024 * 1024 + 1;
          if (declareOversizedFormatsLength) {
            request.response.contentLength = responseBytes;
          } else {
            request.response.headers.chunkedTransferEncoding = true;
          }
          request.response.add(List<int>.filled(responseBytes, 0x20));
        } else {
          request.response.write(jsonEncode({
            'formats': advertisedFormats,
            'input_extensions': advertisedInputExtensions,
            'available_backends': availableBackends,
            if (includeUploadLimit) 'max_upload_bytes': advertisedMaxUploadBytes,
          }));
        }
      } else if (request.uri.path == '/api/convert' && request.method == 'POST') {
        final body = await request.fold<List<int>>(<int>[], (bytes, chunk) => bytes..addAll(chunk));
        final multipart = latin1.decode(body);
        expect(multipart, contains('name="file"'));
        expect(multipart, contains('name="output_format"'));
        expect(multipart, contains('name="backend"'));
        final optionsMatch = RegExp(r'name="options"\r\n\r\n([^\r]+)').firstMatch(multipart);
        lastOptions = optionsMatch?.group(1);
        final backendMatch = RegExp(r'name="backend"\r\n\r\n([^\r]+)').firstMatch(multipart);
        lastBackend = backendMatch?.group(1);
        request.response.headers
          ..set(HttpHeaders.contentTypeHeader, responseContentType)
          ..set('content-disposition', responseContentDisposition);
        if (oversizedConvertResponse && declareOversizedContentLength) {
          request.response.contentLength = 5;
        } else if (oversizedConvertResponse) {
          request.response.headers.chunkedTransferEncoding = true;
        }
        request.response.add(Uint8List.fromList(oversizedConvertResponse
            ? [0x25, 0x50, 0x44, 0x46, 0x00]
            : [0x25, 0x50, 0x44, 0x46]));
        if (stallConvertResponse) {
          await request.response.flush();
          await Completer<void>().future;
        }
      } else if (request.uri.path == '/api/chapter-split/preview' && request.method == 'POST') {
        final body = await request.fold<List<int>>(<int>[], (bytes, chunk) => bytes..addAll(chunk));
        final multipart = latin1.decode(body);
        expect(multipart, contains('name="file"'));
        expect(multipart, contains('name="options"'));
        expect(multipart, contains('split_target_kb'));
        request.response.headers.contentType = ContentType.json;
        request.response.write(jsonEncode({
          'chapter_count': 2,
          'proposed_splits': [
            {'title': 'Chapter One', 'estimated_text_bytes': 120},
            {'title': 'Chapter Two', 'estimated_text_bytes': 240},
          ],
          'long_sections': [],
        }));
      } else {
        request.response.statusCode = HttpStatus.notFound;
      }
      await request.response.close();
    });
  });

  tearDown(() async {
    service.close();
    await server.close(force: true);
  });


  test('sends an optional API key on capability and conversion requests', () async {
    final keyedService = NativeApiService();
    final baseUrl = 'http://127.0.0.1:${server.port}';
    try {
      await keyedService.connect(baseUrl, apiKey: '  test-secret  ');
      expect(lastApiKeyGet, 'test-secret');
      await keyedService.convert(
        baseUrl: baseUrl,
        fileName: 'source.txt',
        input: Uint8List.fromList(utf8.encode('Hello')),
        outputFormat: 'pdf',
        backend: 'native',
        options: const {},
      );
      expect(lastApiKeyPost, 'test-secret');
    } finally {
      keyedService.close();
    }
  });

  test('discovers the server format matrix and upload limit', () async {
    final capabilities = await service.connect('http://127.0.0.1:${server.port}');
    expect(capabilities.version, '0.4.230');
    expect(capabilities.kfxEnabled, isFalse);
    expect(capabilities.availableBackends, {'native'});
    expect(capabilities.outputFormats.keys, containsAll(['fb2', 'epub3', 'pdf']));
    expect(capabilities.inputExtensions, containsAll(['.txt', '.fb2', '.pdf']));
    expect(capabilities.maxUploadBytes, 1024 * 1024);
  });

  test('filters malformed server format IDs and input extensions', () async {
    advertisedFormats = <dynamic>[
      {'id': 'FB2', 'label': '  FictionBook 2  '},
      {'id': '../unsafe', 'label': 'Unsafe'},
      {'id': 'bad/id', 'label': 'Invalid'},
      {'id': 'pdf', 'label': '\u0000\n'},
      {'id': 'epub3', 'label': 'Spoof\u202eLabel'},
      {'id': 'rtf', 'label': 'Hidden\u0085break'},
      {'id': 42, 'label': 'Not a string'},
    ];
    advertisedInputExtensions = <dynamic>[
      '.TXT',
      ' .fb2.zip ',
      '../escape',
      '.pdf/../../x',
      '.',
      '.exe\\payload',
      42,
    ];

    final capabilities = await service.connect('http://127.0.0.1:${server.port}');

    expect(capabilities.outputFormats, {
      'fb2': 'FictionBook 2',
      'pdf': 'PDF',
      'epub3': 'EPUB3',
      'rtf': 'RTF',
    });
    expect(capabilities.inputExtensions, {'.txt', '.fb2.zip'});
  });

  test('uses the fallback upload limit only when the field is absent', () async {
    includeUploadLimit = false;
    final capabilities = await service.connect('http://127.0.0.1:${server.port}');
    expect(capabilities.maxUploadBytes, 64 * 1024 * 1024);
  });

  test('accepts the native server maximum of 2048 MiB', () async {
    advertisedMaxUploadBytes = 2 * 1024 * 1024 * 1024;
    final capabilities = await service.connect('http://127.0.0.1:${server.port}');
    expect(capabilities.maxUploadBytes, 2 * 1024 * 1024 * 1024);
  });

  test('rejects invalid advertised upload limits', () async {
    for (final invalid in <Object?>[null, 0, -1, 1.5, 2147483649, '1048576']) {
      advertisedMaxUploadBytes = invalid;
      await expectLater(
        service.connect('http://127.0.0.1:${server.port}'),
        throwsA(isA<FormatException>()),
      );
    }
  });

  test('does not expose KFX when its format is listed without the feature flag', () async {
    advertisedFormats.add({'id': 'kfx', 'label': 'KFX'});
    advertisedInputExtensions.add('.kfx');
    final capabilities = await service.connect('http://127.0.0.1:${server.port}');
    expect(capabilities.kfxEnabled, isFalse);
    expect(capabilities.outputFormats, isNot(contains('kfx')));
    expect(capabilities.inputExtensions, isNot(contains('.kfx')));
  });

  test('exposes KFX only when the server explicitly advertises the feature', () async {
    kfxEnabled = true;
    advertisedFormats.add({'id': 'kfx', 'label': 'KFX'});
    advertisedInputExtensions.add('.kfx');
    final capabilities = await service.connect('http://127.0.0.1:${server.port}');
    expect(capabilities.kfxEnabled, isTrue);
    expect(capabilities.outputFormats, contains('kfx'));
    expect(capabilities.inputExtensions, contains('.kfx'));
  });

  test('accepts a payload exactly at the advertised upload limit', () async {
    advertisedMaxUploadBytes = 4;
    await service.connect('http://127.0.0.1:${server.port}');
    final result = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList([1, 2, 3, 4]),
      outputFormat: 'pdf',
      backend: 'native',
      options: const {},
    );
    expect(result.bytes, [0x25, 0x50, 0x44, 0x46]);
    expect(postRequests, 1);
  });

  test('rejects oversized payloads before every native API upload', () async {
    advertisedMaxUploadBytes = 4;
    await service.connect('http://127.0.0.1:${server.port}');
    final baseUrl = 'http://127.0.0.1:${server.port}';
    final oversized = Uint8List.fromList([1, 2, 3, 4, 5]);

    await expectLater(
      service.convert(
        baseUrl: baseUrl,
        fileName: 'source.txt',
        input: oversized,
        outputFormat: 'pdf',
        backend: 'native',
        options: const {},
      ),
      throwsA(isA<FormatException>()),
    );
    await expectLater(
      service.previewChapterSplit(
        baseUrl: baseUrl,
        fileName: 'source.epub',
        input: oversized,
        options: const {},
      ),
      throwsA(isA<FormatException>()),
    );
    await expectLater(
      service.auditEpub(baseUrl: baseUrl, fileName: 'source.epub', input: oversized),
      throwsA(isA<FormatException>()),
    );
    await expectLater(
      service.repairEpub(baseUrl: baseUrl, fileName: 'source.epub', input: oversized),
      throwsA(isA<FormatException>()),
    );
    await expectLater(
      service.verifyEpub(baseUrl: baseUrl, fileName: 'source.epub', input: oversized),
      throwsA(isA<FormatException>()),
    );

    expect(postRequests, 0, reason: 'Oversized books must be rejected before network transfer.');
  });

  test('rejects oversized JSON capability responses with and without Content-Length', () async {
    for (final declareLength in [true, false]) {
      final boundedService = NativeApiService();
      oversizedFormatsResponse = true;
      declareOversizedFormatsLength = declareLength;
      try {
        await expectLater(
          boundedService.connect('http://127.0.0.1:${server.port}'),
          throwsA(isA<HttpException>()),
          reason: declareLength
              ? 'Reject an oversized declared JSON Content-Length before buffering.'
              : 'Reject an oversized chunked JSON response while streaming.',
        );
      } finally {
        boundedService.close();
        oversizedFormatsResponse = false;
        declareOversizedFormatsLength = false;
      }
    }
  });

  test('rejects oversized binary responses with and without Content-Length', () async {
    final boundedService = NativeApiService(maxBinaryResponseBytes: 4);
    try {
      await boundedService.connect('http://127.0.0.1:${server.port}');
      for (final declareLength in [true, false]) {
        oversizedConvertResponse = true;
        declareOversizedContentLength = declareLength;
        await expectLater(
          boundedService.convert(
            baseUrl: 'http://127.0.0.1:${server.port}',
            fileName: 'source.txt',
            input: Uint8List.fromList(utf8.encode('Hello')),
            outputFormat: 'pdf',
            backend: 'native',
            options: const {},
          ),
          throwsA(isA<HttpException>()),
          reason: declareLength
              ? 'Reject an oversized declared Content-Length before buffering.'
              : 'Reject an oversized chunked response while streaming.',
        );
      }
    } finally {
      boundedService.close();
    }
  });

  test('fails when a native API response body becomes idle', () async {
    final timeoutService = NativeApiService(
      responseIdleTimeout: const Duration(milliseconds: 50),
    );
    try {
      await timeoutService.connect('http://127.0.0.1:${server.port}');
      stallConvertResponse = true;
      await expectLater(
        timeoutService.convert(
          baseUrl: 'http://127.0.0.1:${server.port}',
          fileName: 'source.txt',
          input: Uint8List.fromList(utf8.encode('Hello')),
          outputFormat: 'pdf',
          backend: 'native',
          options: const {},
        ),
        throwsA(isA<TimeoutException>()),
      );
    } finally {
      timeoutService.close();
    }
  });

  test('requests chapter split preview through the native API', () async {
    final report = await service.previewChapterSplit(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'chapters.html',
      input: Uint8List.fromList(utf8.encode('<h1>Chapter One</h1>')),
      options: const {'split_target_kb': 30, 'suggest_chapter_splits': true},
    );
    expect(report['chapter_count'], 2);
    expect((report['proposed_splits'] as List).length, 2);
  });

  test('converts through multipart API and respects server output metadata', () async {
    final result = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'pdf',
      backend: 'native',
      options: const {'pdf_page_size': 'A4', 'atkinson_dither': true},
    );
    expect(result.fileName, 'converted.pdf');
    expect(result.mimeType, 'application/pdf');
    expect(result.bytes, [0x25, 0x50, 0x44, 0x46]);
    expect(lastBackend, 'native');
    expect(lastOptions, contains('"atkinson_dither":true'));
  });

  test('rejects unsafe server filenames and derives MIME from the requested format', () async {
    responseContentDisposition = "attachment; filename*=UTF-8''..%2F..%2Fpayload.pdf";
    responseContentType = 'application/vnd.android.package-archive';
    final traversing = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: '../../source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'pdf',
      backend: 'native',
      options: const {},
    );
    expect(traversing.fileName, 'source.pdf');
    expect(traversing.mimeType, 'application/pdf');

    responseContentDisposition = "attachment; filename*=UTF-8''payload.exe";
    final mismatched = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'pdf',
      backend: 'native',
      options: const {},
    );
    expect(mismatched.fileName, 'source.pdf');

    responseContentDisposition = "attachment; filename*=UTF-8''bad%ZZname.pdf";
    final malformed = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'pdf',
      backend: 'native',
      options: const {},
    );
    expect(malformed.fileName, 'source.pdf');

    responseContentDisposition = "attachment; filename*=UTF-8''CON.device.pdf";
    final reservedDeviceName = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'pdf',
      backend: 'native',
      options: const {},
    );
    expect(reservedDeviceName.fileName, 'source.pdf');

    responseContentDisposition = "attachment; filename*=UTF-8''bad%0Aname.pdf";
    final controlCharacter = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'pdf',
      backend: 'native',
      options: const {},
    );
    expect(controlCharacter.fileName, 'source.pdf');

    responseContentDisposition = "attachment; filename*=UTF-8''bad%E2%80%AEname.pdf";
    final bidiControl = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'pdf',
      backend: 'native',
      options: const {},
    );
    expect(bidiControl.fileName, 'source.pdf');

    responseContentDisposition = "attachment; filename*=UTF-8''${List<String>.filled(181, 'x').join()}.pdf";
    final overlong = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'pdf',
      backend: 'native',
      options: const {},
    );
    expect(overlong.fileName, 'source.pdf');

    responseContentDisposition = "attachment; filename*=UTF-8''Caf%C3%A9%20book.pdf";
    final unicodeName = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'pdf',
      backend: 'native',
      options: const {},
    );
    expect(unicodeName.fileName, 'Café book.pdf');

    responseContentDisposition = "attachment; filename*=UTF-8''chapter.fb2.zip";
    final compoundName = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'fb2zip',
      backend: 'native',
      options: const {},
    );
    expect(compoundName.fileName, 'chapter.fb2.zip');
    expect(compoundName.mimeType, 'application/zip');

    responseContentDisposition = "attachment; filename*=UTF-8''novel.kepub.epub";
    final kepubName = await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'kepub',
      backend: 'native',
      options: const {},
    );
    expect(kepubName.fileName, 'novel.kepub.epub');
    expect(kepubName.mimeType, 'application/epub+zip');
  });

  test('discovers and routes to optional Calibre and Auto backends', () async {
    availableBackends = <String>['native', 'calibre', 'auto'];
    final capabilities = await service.connect('http://127.0.0.1:${server.port}');
    expect(capabilities.availableBackends, {'native', 'calibre', 'auto'});
    await service.convert(
      baseUrl: 'http://127.0.0.1:${server.port}',
      fileName: 'source.txt',
      input: Uint8List.fromList(utf8.encode('Hello')),
      outputFormat: 'pdf',
      backend: 'calibre',
      options: const {},
    );
    expect(lastBackend, 'calibre');
  });

  test('keeps KFX conversion on the native backend', () async {
    await expectLater(
      service.convert(
        baseUrl: 'http://127.0.0.1:${server.port}',
        fileName: 'source.epub',
        input: Uint8List.fromList(utf8.encode('Hello')),
        outputFormat: 'kfx',
        backend: 'calibre',
        options: const {},
      ),
      throwsA(isA<FormatException>()),
    );
  });

  test('rejects public cleartext HTTP before making a request', () async {
    expect(
      () => service.connect('http://example.com'),
      throwsA(isA<FormatException>()),
    );
  });

  test('rejects hostnames that only resemble private IPv6 prefixes', () async {
    expect(() => service.connect('http://fd.example.com'), throwsA(isA<FormatException>()));
    expect(() => service.connect('http://fc.attacker.invalid'), throwsA(isA<FormatException>()));
    expect(() => service.connect('http://fe80.attacker.invalid'), throwsA(isA<FormatException>()));
  });

  test('recognizes only literal private IPv4 and IPv6 addresses for cleartext HTTP', () {
    expect(NativeApiService.isPrivateNetworkHost('127.0.0.1'), isTrue);
    expect(NativeApiService.isPrivateNetworkHost('192.168.1.20'), isTrue);
    expect(NativeApiService.isPrivateNetworkHost('10.0.2.2'), isTrue);
    expect(NativeApiService.isPrivateNetworkHost('::1'), isTrue);
    expect(NativeApiService.isPrivateNetworkHost('fd12:3456:789a::1'), isTrue);
    expect(NativeApiService.isPrivateNetworkHost('fe80::1'), isTrue);
    expect(NativeApiService.isPrivateNetworkHost('fd.example.com'), isFalse);
    expect(NativeApiService.isPrivateNetworkHost('fc.attacker.invalid'), isFalse);
    expect(NativeApiService.isPrivateNetworkHost('fe80.attacker.invalid'), isFalse);
    expect(NativeApiService.isPrivateNetworkHost('8.8.8.8'), isFalse);
  });

  test('rejects URL credentials and query strings', () async {
    expect(() => service.connect('https://user:pass@example.com'), throwsA(isA<FormatException>()));
    expect(() => service.connect('https://example.com/?token=secret'), throwsA(isA<FormatException>()));
  });
}
