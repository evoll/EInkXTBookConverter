/// Runs batches in order and checks for cancellation before starting each batch.
/// An active batch finishes, including its saves, before cancellation takes effect.
Future<void> runBookBatches<T>({
  required List<T> books,
  required int concurrency,
  int startIndex = 0,
  required bool Function() shouldStop,
  required Future<void> Function(List<T> batch) runBatch,
}) async {
  if (concurrency < 1) throw ArgumentError.value(concurrency, 'concurrency');
  final snapshot = List<T>.of(books, growable: false);
  if (startIndex < 0 || startIndex > snapshot.length) {
    throw RangeError.range(startIndex, 0, snapshot.length, 'startIndex');
  }
  for (var offset = startIndex; offset < snapshot.length; offset += concurrency) {
    if (shouldStop()) break;
    final end = offset + concurrency < snapshot.length ? offset + concurrency : snapshot.length;
    await runBatch(snapshot.sublist(offset, end));
  }
}
