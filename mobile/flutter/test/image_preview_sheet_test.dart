import 'package:einkxt_book_converter/conversion_service.dart';
import 'package:einkxt_book_converter/image_preview_sheet.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('image preview failures are localized and hide raw exceptions', (tester) async {
    tester.view.physicalSize = const Size(900, 1200);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);

    for (final (english, expected) in [
      (true, 'Could not display the images. Check the book and try again.'),
      (false, 'Не удалось показать изображения. Проверьте книгу и повторите попытку.'),
    ]) {
      await tester.pumpWidget(MaterialApp(
        home: Scaffold(
          body: ImagePreviewSheet(
            load: () => Future<List<BookAsset>>.error(
              StateError('/private/cache/book.epub: source unavailable'),
            ),
            render: (_, _) async => const BookImagePreview(),
            english: english,
            optimizationEnabled: false,
          ),
        ),
      ));
      await tester.pump();
      await tester.pump();

      expect(find.text(expected), findsOneWidget);
      expect(find.textContaining('/private/cache'), findsNothing);
    }
  });
}
