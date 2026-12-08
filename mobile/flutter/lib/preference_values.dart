/// Strict, bounded readers for values restored from persisted Android settings.

bool restoreBoolValue(Object? value, bool fallback) =>
    value is bool ? value : fallback;

String restoreChoiceValue(Object? value, String fallback, Set<String> allowed) =>
    value is String && allowed.contains(value) ? value : fallback;

/// Restores a finite numeric value, clamped before rounding to avoid overflow.
int restoreIntValue(
  Object? value,
  int fallback, {
  required int min,
  required int max,
}) {
  final safeFallback = fallback.clamp(min, max).toInt();
  if (value is! num || !value.isFinite) return safeFallback;
  return value.clamp(min, max).round();
}
