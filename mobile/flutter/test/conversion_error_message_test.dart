import 'package:einkxt_book_converter/conversion_error_message.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('unexpected Android conversion failures are localized and hide internals', () {
    final error = StateError('/private/cache/book.epub: connection to https://secret.invalid failed');

    final russian = localizedConversionFailureMessage(
      queueLabel: 'book.fb2',
      error: error,
      english: false,
    );
    final english = localizedConversionFailureMessage(
      queueLabel: 'book.fb2',
      error: error,
      english: true,
    );

    expect(russian, contains('Конвертация не удалась.'));
    expect(english, contains('Conversion failed.'));
    expect(russian, isNot(contains('/private/cache')));
    expect(russian, isNot(contains('secret.invalid')));
    expect(english, isNot(contains('/private/cache')));
    expect(english, isNot(contains('secret.invalid')));
  });

  test('application format errors retain their actionable message', () {
    expect(
      localizedConversionFailureMessage(
        queueLabel: 'book.fb2',
        error: const FormatException('Unsupported input encoding.'),
        english: true,
      ),
      'book.fb2: Unsupported input encoding.',
    );
  });
}
