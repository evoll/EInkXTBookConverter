import 'package:flutter_test/flutter_test.dart';
import 'package:einkxt_book_converter/preference_values.dart';

void main() {
  test('server access requires explicit opt-in after migration', () {
    expect(restoreServerOptIn({}), isFalse);
    expect(restoreServerOptIn({'server_enabled': true}), isFalse);
    expect(restoreServerOptIn({'server_enabled': true, 'server_opt_in': 'true'}), isFalse);
    expect(restoreServerOptIn({'server_enabled': false, 'server_opt_in': true}), isFalse);
    expect(restoreServerOptIn({'server_enabled': true, 'server_opt_in': true}), isTrue);
  });

  group('restoreIntValue', () {
    test('accepts finite numeric values and rounds them', () {
      expect(restoreIntValue(42, 10, min: 1, max: 100), 42);
      expect(restoreIntValue(42.6, 10, min: 1, max: 100), 43);
    });

    test('clamps values to the configured range before rounding', () {
      expect(restoreIntValue(-50, 10, min: 1, max: 100), 1);
      expect(restoreIntValue(150, 10, min: 1, max: 100), 100);
      expect(restoreIntValue(0.6, 10, min: 1, max: 100), 1);
    });

    test('rejects non-numeric and non-finite persisted values', () {
      for (final value in <Object?>[
        null,
        '42',
        double.nan,
        double.infinity,
        double.negativeInfinity,
      ]) {
        expect(restoreIntValue(value, 37, min: 1, max: 100), 37);
      }
    });

    test('keeps fallback values inside the configured range', () {
      expect(restoreIntValue(double.nan, 0, min: 1, max: 100), 1);
    });
  });

  group('restoreBoolValue', () {
    test('accepts booleans and rejects other JSON types', () {
      expect(restoreBoolValue(true, false), isTrue);
      expect(restoreBoolValue(false, true), isFalse);
      expect(restoreBoolValue(1, false), isFalse);
      expect(restoreBoolValue('true', false), isFalse);
      expect(restoreBoolValue(null, true), isTrue);
    });
  });

  group('restoreChoiceValue', () {
    const allowed = {'native', 'calibre', 'auto'};

    test('accepts only allowlisted strings', () {
      expect(restoreChoiceValue('calibre', 'native', allowed), 'calibre');
      expect(restoreChoiceValue('unsupported', 'native', allowed), 'native');
      expect(restoreChoiceValue(1, 'native', allowed), 'native');
      expect(restoreChoiceValue(null, 'native', allowed), 'native');
    });
  });

  group('restoreOutputFormat', () {
    const localFormats = {'fb2', 'epub3', 'txt'};
    const serverFormats = {'pdf', 'kfx'};

    test('accepts formats from the local catalog', () {
      expect(
        restoreOutputFormat('epub3', 'fb2', localFormats: localFormats),
        'epub3',
      );
    });

    test('accepts server-only formats only after capabilities are known', () {
      expect(
        restoreOutputFormat('pdf', 'fb2', localFormats: localFormats),
        'fb2',
      );
      expect(
        restoreOutputFormat(
          'pdf',
          'fb2',
          localFormats: localFormats,
          serverFormats: serverFormats,
        ),
        'pdf',
      );
    });

    test('rejects unknown formats and non-string values', () {
      for (final value in <Object?>['unknown', 42, null, true]) {
        expect(
          restoreOutputFormat(value, 'fb2', localFormats: localFormats),
          'fb2',
        );
      }
    });
  });
}
