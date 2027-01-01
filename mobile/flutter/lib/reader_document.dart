import 'dart:typed_data';

typedef ReaderNote = ({String label, String body});
typedef ReaderIllustration = ({String caption, Uint8List bytes});

/// A stable text anchor in the same representation as legacy reader progress.
class ReaderChapter {
  const ReaderChapter(this.title, this.offset, this.level);
  final String title;
  final int offset, level;
}

class ReaderDocument {
  const ReaderDocument(
    this.text,
    this.chapters, {
    this.notes = const [],
    this.illustrations = const [],
  });
  final List<ReaderNote> notes;
  final List<ReaderIllustration> illustrations;
  final String text;
  final List<ReaderChapter> chapters;
}

/// Per-device reading settings. Parsing corrupt or older settings is safe.
class ReaderAppearance {
  const ReaderAppearance({
    this.fontSize = 19,
    this.lineHeight = 1.55,
    this.margin = 22,
    this.paper = 'system',
    this.font = 'serif',
    this.justify = false,
    this.volumeKeys = true,
  });

  final double fontSize, lineHeight, margin;
  final String paper, font;
  final bool justify, volumeKeys;

  factory ReaderAppearance.fromJson(Object? value) {
    final map = value is Map ? value : const {};
    double number(String key, double fallback, double min, double max) {
      final v = map[key];
      return v is num && v.isFinite ? v.clamp(min, max).toDouble() : fallback;
    }

    String choice(String key, String fallback, Set<String> choices) {
      final v = map[key];
      return v is String && choices.contains(v) ? v : fallback;
    }

    return ReaderAppearance(
      fontSize: number('size', 19, 14, 32),
      lineHeight: number('spacing', 1.55, 1.15, 1.95),
      margin: number('margin', 22, 12, 36),
      paper: choice('paper', 'system', {'system', 'light', 'sepia', 'night'}),
      font: choice('font', 'serif', {'serif', 'sans-serif'}),
      justify: map['justify'] == true,
      volumeKeys: map['volumeKeys'] != false,
    );
  }

  Map<String, Object> toJson() => {
    'size': fontSize,
    'spacing': lineHeight,
    'margin': margin,
    'paper': paper,
    'font': font,
    'justify': justify,
    'volumeKeys': volumeKeys,
  };
}
