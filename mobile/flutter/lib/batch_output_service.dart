import 'dart:io';
import 'dart:typed_data';

import 'package:flutter/services.dart';

/// Bridges batch output folder selection and safe temporary-file transfer
/// to the Android Storage Access Framework.
class BatchOutputService {
  const BatchOutputService({
    MethodChannel channel = const MethodChannel('einkxt/directory'),
  }) : _channel = channel;

  final MethodChannel _channel;

  Future<String?> pickOutputDirectory() =>
      _channel.invokeMethod<String>('pickOutputDirectory');

  Future<String?> saveFile({
    required String fileName,
    required Uint8List bytes,
    required String mimeType,
  }) async {
    final temporary = File(
      '${Directory.systemTemp.path}/einkxt-output-${DateTime.now().microsecondsSinceEpoch}.bin',
    );
    try {
      await temporary.writeAsBytes(bytes, flush: true);
      return await _channel.invokeMethod<String>(
        'saveOutputFile',
        {
          'fileName': fileName,
          'tempPath': temporary.path,
          'mimeType': mimeType,
        },
      );
    } finally {
      try {
        if (await temporary.exists()) await temporary.delete();
      } catch (_) {
        // Temporary output cleanup is best-effort.
      }
    }
  }
}
