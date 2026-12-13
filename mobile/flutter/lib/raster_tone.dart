import 'dart:typed_data';

import 'package:image/image.dart' as img;

enum ImageDither {
  none('none'),
  atkinson('atkinson'),
  floydSteinberg('floyd-steinberg');

  const ImageDither(this.id);
  final String id;
}

enum ImageProcessingPreset {
  custom(false, RasterTone()),
  original(false, RasterTone()),
  photo(true, RasterTone()),
  gray4(true, RasterTone(grayLevels: 4, dither: ImageDither.atkinson)),
  gray16(true, RasterTone(grayLevels: 16, dither: ImageDither.atkinson)),
  engraving(
    true,
    RasterTone(
      contrast: 1.15,
      grayLevels: 2,
      dither: ImageDither.floydSteinberg,
    ),
  ),
  document(true, RasterTone(contrast: 1.2, whitening: 65, grayLevels: 2));

  const ImageProcessingPreset(this.optimize, this.tone);
  final bool optimize;
  final RasterTone tone;
}

class RasterTone {
  const RasterTone({
    this.brightness = 1.0,
    this.contrast = 1.0,
    this.whitening = 0,
    this.grayLevels,
    this.dither,
  });

  final double brightness;
  final double contrast;
  final int whitening;
  final int? grayLevels;
  final ImageDither? dither;

  bool get adjustsColor => brightness != 1 || contrast != 1 || whitening != 0;

  void validate() {
    if (!brightness.isFinite ||
        brightness < 0 ||
        brightness > 4 ||
        !contrast.isFinite ||
        contrast < 0 ||
        contrast > 4) {
      throw const FormatException(
        'Image brightness and contrast must be between 0 and 4.',
      );
    }
    if (whitening < 0 || whitening > 100) {
      throw const FormatException(
        'Image background whitening must be between 0 and 100.',
      );
    }
    if (grayLevels != null && !const {2, 4, 16, 256}.contains(grayLevels)) {
      throw const FormatException('Unsupported image gray level count.');
    }
  }

  img.Image apply(
    img.Image source, {
    required bool grayscale,
    required bool legacyAtkinson,
  }) {
    if (!adjustsColor && !grayscale) return source;
    final image = source.convert(
      format: img.Format.uint8,
      numChannels: source.hasAlpha ? 4 : 3,
    );
    if (brightness != 1) {
      for (final pixel in image) {
        pixel
          ..r = _channel(pixel.r * brightness)
          ..g = _channel(pixel.g * brightness)
          ..b = _channel(pixel.b * brightness);
      }
    }
    if (contrast != 1) {
      var total = 0;
      for (final pixel in image) {
        total += _luminance(pixel);
      }
      final mean = (total / (image.width * image.height)).round();
      for (final pixel in image) {
        pixel
          ..r = _channel(mean + (pixel.r - mean) * contrast)
          ..g = _channel(mean + (pixel.g - mean) * contrast)
          ..b = _channel(mean + (pixel.b - mean) * contrast);
      }
    }
    if (whitening != 0) {
      final threshold = 255 - (127 * whitening / 100).round();
      for (final pixel in image) {
        if (pixel.r >= threshold) pixel.r = 255;
        if (pixel.g >= threshold) pixel.g = 255;
        if (pixel.b >= threshold) pixel.b = 255;
      }
    }
    if (grayscale) {
      final algorithm =
          dither ?? (legacyAtkinson ? ImageDither.atkinson : ImageDither.none);
      final levels = grayLevels ?? (algorithm == ImageDither.none ? 256 : 16);
      _quantize(image, levels, algorithm);
    }
    return image;
  }
}

int _channel(num value) => value.clamp(0, 255).toInt();
int _luminance(img.Pixel pixel) =>
    (pixel.r * 0.299 + pixel.g * 0.587 + pixel.b * 0.114).round();

void _quantize(img.Image image, int levels, ImageDither algorithm) {
  final step = 255 ~/ (levels - 1);
  final kernel = levels == 256
      ? const <(int, int, double)>[]
      : switch (algorithm) {
          ImageDither.none => const <(int, int, double)>[],
          ImageDither.atkinson => const [
            (1, 0, 1 / 8),
            (2, 0, 1 / 8),
            (-1, 1, 1 / 8),
            (0, 1, 1 / 8),
            (1, 1, 1 / 8),
            (0, 2, 1 / 8),
          ],
          ImageDither.floydSteinberg => const [
            (1, 0, 7 / 16),
            (-1, 1, 3 / 16),
            (0, 1, 5 / 16),
            (1, 1, 1 / 16),
          ],
        };
  if (kernel.isEmpty) {
    for (final pixel in image) {
      final value = (_luminance(pixel) / step).round() * step;
      pixel
        ..r = value
        ..g = value
        ..b = value;
    }
    return;
  }

  // Retain only the current scanline and the next two rows of diffusion errors.
  final errors = List.generate(3, (_) => Float64List(image.width));
  for (var y = 0; y < image.height; y++) {
    final current = errors[0];
    for (var x = 0; x < image.width; x++) {
      final pixel = image.getPixel(x, y);
      final old = (_luminance(pixel) + current[x]).clamp(0.0, 255.0).toDouble();
      final value = (old / step).round() * step;
      pixel
        ..r = value
        ..g = value
        ..b = value;
      final error = old - value;
      if (error == 0) continue;
      for (final (dx, dy, weight) in kernel) {
        final next = x + dx;
        if (next >= 0 && next < image.width) errors[dy][next] += error * weight;
      }
    }
    current.fillRange(0, image.width, 0);
    errors.add(errors.removeAt(0));
  }
}
