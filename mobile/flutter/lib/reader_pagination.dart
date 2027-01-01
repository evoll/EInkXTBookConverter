// ignore: deprecated_member_use
import 'package:flutter/material.dart';

/// UTF-16 offsets at scalar boundaries, independently of screen/font size.
/// Only a single bounded text section is laid out at a time.
List<int> readerPageStarts(
  String text, {
  required double width,
  required double height,
  required TextStyle style,
  required TextScaler scaler,
  required TextDirection direction,
  TextSpan Function(int, int)? styledRange,
}) {
  // A transient tiny viewport (keyboard, split screen) cannot fit even
  // one line. Keep the whole section scrollable rather than creating one
  // page per character and blocking the UI.
  if (height < scaler.scale(style.fontSize ?? 19) * (style.height ?? 1.2) ||
      width < 24) {
    return [0];
  }
  final boundaries = <int>[0];
  for (final rune in text.runes) {
    boundaries.add(boundaries.last + (rune > 0xffff ? 2 : 1));
  }
  final starts = <int>[0];
  final painter = TextPainter(textDirection: direction, textScaler: scaler);
  try {
    var start = 0;
    while (start < boundaries.length - 1) {
      var low = start + 1;
      var high = boundaries.length - 1;
      var best = low;
      while (low <= high) {
        final mid = (low + high) ~/ 2;
        painter.text =
            styledRange?.call(boundaries[start], boundaries[mid]) ??
            TextSpan(
              text: text.substring(boundaries[start], boundaries[mid]),
              style: style,
            );
        painter.layout(maxWidth: width.clamp(1.0, double.infinity).toDouble());
        if (painter.height <= height) {
          best = mid;
          low = mid + 1;
        } else {
          high = mid - 1;
        }
      }
      // Avoid cutting an ordinary word when a nearby natural break fits.
      if (best < boundaries.length - 1) {
        final limit = (best - 32).clamp(start + 1, best);
        for (var i = best; i >= limit; i--) {
          final preceding = text.substring(boundaries[i - 1], boundaries[i]);
          if (preceding.trim().isEmpty) {
            best = i;
            break;
          }
        }
      }
      start = best;
      if (start < boundaries.length - 1) starts.add(boundaries[start]);
    }
    return starts;
  } finally {
    painter.dispose();
  }
}
