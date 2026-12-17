/// Builds a safe per-book conversion status message.
///
/// App-generated format messages remain available for diagnosis. Platform,
/// network and unexpected exceptions are replaced with localized recovery text.
String localizedConversionFailureMessage({
  required String queueLabel,
  required Object? error,
  required bool english,
}) {
  String formatErrorDetail(String message) => message == 'Некорректный XML FB3.'
      ? english
          ? 'The FB3 contains invalid XML.'
          : 'В FB3 некорректный XML.'
      : message;
  final detail = error is FormatException
      ? formatErrorDetail(error.message)
      : english
          ? 'Conversion failed. Check the source file and settings, then try again.'
          : 'Конвертация не удалась. Проверьте исходный файл и параметры и повторите попытку.';
  return '$queueLabel: $detail';
}
