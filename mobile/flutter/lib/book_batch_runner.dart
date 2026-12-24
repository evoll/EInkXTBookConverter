/// Runs batches in order and checks for cancellation before starting each batch.
/// An active batch finishes, including its saves, before cancellation takes effect.
Future<void> runBookBatches<T>({
  required List<T> books,
  required int concurrency,
  required bool Function() shouldStop,
  required Future<void> Function(List<T> batch) runBatch,
}) async {
  if (concurrency < 1) throw ArgumentError.value(concurrency, 'concurrency');
  final snapshot = List<T>.of(books, growable: false);
  for (var offset = 0; offset < snapshot.length; offset += concurrency) {
    if (shouldStop()) break;
    await runBatch(snapshot.skip(offset).take(concurrency).toList(growable: false));
  }
}
