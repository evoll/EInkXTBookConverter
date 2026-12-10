import 'dart:io';
import 'package:flutter/services.dart';

/// Bridges batch output folder selection and safe temporary-file transfer
/// to the Android Storage Access Framework.
class BatchOutputService {
  const BatchOutputService({
    this.channel = const MethodChannel('einkxt/directory'),
  });

  final MethodChannel channel;

  Future<String?> pickOutputDirectory() =>
      channel.invokeMethod<String>('pickOutputDirectory');

  Future<String?> saveFile({
    required String fileName,
    required Uint8List bytes,
    required String mimeType,
    bool overwrite = false,
  }) async {
    final temporary = File(
      '${Directory.systemTemp.path}/einkxt-output-${DateTime.now().microsecondsSinceEpoch}.bin',
    );
    try {
      await temporary.writeAsBytes(bytes, flush: true);
      return await channel.invokeMethod<String>(
        'saveOutputFile',
        {
          'fileName': fileName,
          'tempPath': temporary.path,
          'mimeType': mimeType,
          'overwrite': overwrite,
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
