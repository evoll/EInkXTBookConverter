import 'dart:async';

import 'package:einkxt_book_converter/book_batch_runner.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('stops before the next batch after the active batch finishes', () async {
    final active = Completer<void>();
    final started = <List<int>>[];
    var stop = false;
    final run = runBookBatches<int>(
      books: [1, 2, 3, 4, 5],
      concurrency: 2,
      shouldStop: () => stop,
      runBatch: (batch) async {
        started.add(batch);
        await active.future;
      },
    );
    expect(started, [
      [1, 2],
    ]);
    stop = true;
    active.complete();
    await run;
    expect(started.length, 1);
  });

  test('processes the final partial batch when not stopped', () async {
    final batches = <List<int>>[];
    await runBookBatches<int>(
      books: [1, 2, 3], concurrency: 2, shouldStop: () => false,
      runBatch: (batch) async { batches.add(batch); },
    );
    expect(batches, [[1, 2], [3]]);
  });

  test('resumes at the first unprocessed book without repeating earlier batches', () async {
    final batches = <List<int>>[];
    await runBookBatches<int>(books: [1, 2, 3, 4, 5], concurrency: 2, startIndex: 2,
      shouldStop: () => false, runBatch: (batch) async { batches.add(batch); });
    expect(batches, [[3, 4], [5]]);
    await expectLater(runBookBatches<int>(books: [1], concurrency: 1, startIndex: 2,
      shouldStop: () => false, runBatch: (_) async {}), throwsRangeError);
  });

  test('does not start when stopped and rejects invalid concurrency', () async {
    var started = false;
    await runBookBatches<int>(books: [1], concurrency: 1, shouldStop: () => true,
      runBatch: (_) async { started = true; });
    expect(started, isFalse);
    await expectLater(runBookBatches<int>(books: [1], concurrency: 0,
      shouldStop: () => false, runBatch: (_) async {}), throwsArgumentError);
  });

  test('large batches resume without duplicates after cancellation', () async {
    final books = List<int>.generate(1000, (index) => index);
    final saved = <int>[];
    await runBookBatches<int>(
      books: books, concurrency: 4, shouldStop: () => saved.length >= 996,
      runBatch: (batch) async { saved.addAll(batch); },
    );
    expect(saved.length, 996);
    await runBookBatches<int>(
      books: books, concurrency: 3, startIndex: saved.length, shouldStop: () => false,
      runBatch: (batch) async { saved.addAll(batch); },
    );
    expect(saved, books);
  });
}
