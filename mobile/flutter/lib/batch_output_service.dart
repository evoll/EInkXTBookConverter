import 'dart:io';
import 'dart:math' as math;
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
    String relativeDirectory = '',
  }) async {
    File? temporary;
    // The method channel may be used by overlapping saves. A timestamp alone
    // is not a unique identifier, so reserve each handoff path atomically.
    for (var attempt = 0; attempt < 8; attempt++) {
      final nonce = math.Random.secure().nextInt(1 << 32).toRadixString(16);
      final candidate = File(
        '${Directory.systemTemp.path}/einkxt-output-${DateTime.now().microsecondsSinceEpoch}-$nonce.bin',
      );
      try {
        temporary = await candidate.create(exclusive: true);
        break;
      } on FileSystemException {
        if (!await candidate.exists()) rethrow;
      }
    }
    if (temporary == null) {
      throw const FileSystemException('Could not reserve a unique temporary output file.');
    }
    try {
      await temporary.writeAsBytes(bytes, flush: true);
      return await channel.invokeMethod<String>(
        'saveOutputFile',
        {
          'fileName': fileName,
          'tempPath': temporary.path,
          'mimeType': mimeType,
          'overwrite': overwrite,
          'relativeDirectory': relativeDirectory,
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
