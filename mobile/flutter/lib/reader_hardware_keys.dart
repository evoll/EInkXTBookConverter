import 'dart:io';

import 'package:flutter/services.dart';

/// The native host handles physical volume keys only while a reader opts in.
/// The rest of the application keeps Android's normal volume behavior.
class ReaderHardwareKeys {
  ReaderHardwareKeys(this.onTurn);
  final void Function(bool forward) onTurn;
  static const _channel = MethodChannel('einkxt/reader_keys');

  Future<void> enable(bool enabled) async {
    if (!Platform.isAndroid) return;
    _channel.setMethodCallHandler(
      enabled
          ? (call) async {
              if (call.method == 'pageTurn') onTurn(call.arguments == 'next');
            }
          : null,
    );
    try {
      await _channel.invokeMethod<void>('setEnabled', enabled);
    } catch (_) {
      // Non-Android builds and older test hosts may lack the native channel.
    }
  }

  void dispose() {
    enable(false);
  }
}
