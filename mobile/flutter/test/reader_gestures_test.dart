import 'package:einkxt_book_converter/book_library.dart';
import 'package:einkxt_book_converter/library_page.dart';
import 'package:einkxt_book_converter/reader_page_gestures.dart';
import 'package:einkxt_book_converter/reader_pagination.dart';
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('edge taps, swipe, center tap; ignore vertical drag and pinch', (
    tester,
  ) async {
    final actions = <String>[];
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: ReaderPageGestures(
            onPrevious: () => actions.add('previous'),
            onNext: () => actions.add('next'),
            onCenter: () => actions.add('center'),
            child: const SizedBox.expand(),
          ),
        ),
      ),
    );
    final rect = tester.getRect(find.byType(ReaderPageGestures));
    final left = rect.centerLeft + const Offset(50, 0);
    final right = rect.centerRight - const Offset(50, 0);
    await tester.tapAt(right);
    await tester.tapAt(left);
    await tester.dragFrom(rect.center, const Offset(-160, 0));
    await tester.dragFrom(rect.center, const Offset(160, 0));
    await tester.tapAt(rect.center);
    await tester.dragFrom(rect.center, const Offset(0, -160));
    await tester.longPressAt(right);
    final first = await tester.startGesture(left, pointer: 1);
    final second = await tester.startGesture(right, pointer: 2);
    await second.moveBy(const Offset(-100, 0));
    await second.up();
    await first.up();
    expect(actions, ['next', 'previous', 'next', 'previous', 'center']);
  });

  testWidgets('pagination preserves text and Unicode boundaries', (
    tester,
  ) async {
    final text = List.filled(90, 'Привет 😀 мир.\n').join();
    final starts = readerPageStarts(
      text,
      width: 240,
      height: 150,
      style: const TextStyle(fontSize: 18, height: 1.5),
      scaler: TextScaler.noScaling,
      direction: TextDirection.ltr,
    );
    expect(starts.length, greaterThan(1));
    expect(starts.first, 0);
    final pages = [
      for (var i = 0; i < starts.length; i++)
        text.substring(
          starts[i],
          i + 1 == starts.length ? text.length : starts[i + 1],
        ),
    ];
    expect(pages.join(), text);
    expect(pages.expand((p) => p.runes), text.runes);
  });

  testWidgets('reading taps move one viewport and save a text anchor', (
    tester,
  ) async {
    tester.view.physicalSize = const Size(360, 780);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    final saved = <(int, int)>[];
    final text = List.filled(150, 'A sample sentence for reading. ').join();
    await tester.pumpWidget(
      MaterialApp(
        home: LibraryReader(
          book: const LibraryBook(
            id: 'test',
            name: 'book.txt',
            title: 'Book',
            author: '',
            size: 4500,
            addedAt: 0,
          ),
          text: text,
          english: true,
          onPosition: (_) async {},
          onReadingPosition: (part, offset) async {
            saved.add((part, offset));
          },
        ),
      ),
    );
    await tester.pumpAndSettle();
    final target = find.byKey(const ValueKey('text-page-gestures'));
    final first = tester
        .widget<SelectableText>(find.byType(SelectableText))
        .data!;
    await tester.tapAt(
      tester.getRect(target).centerRight - const Offset(10, 0),
    );
    await tester.pumpAndSettle();
    expect(saved.single.$1, 0);
    expect(saved.single.$2, first.length);
    final second = tester
        .widget<SelectableText>(find.byType(SelectableText))
        .data!;
    expect(text, startsWith(first + second));
    await tester.dragFrom(tester.getCenter(target), const Offset(140, 0));
    await tester.pumpAndSettle();
    expect(saved.last, (0, 0));
    await tester.tapAt(tester.getCenter(target));
    await tester.pumpAndSettle();
    expect(find.byType(AppBar), findsNothing);
    await tester.tapAt(tester.getCenter(target));
    await tester.pumpAndSettle();
    expect(find.byType(AppBar), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
