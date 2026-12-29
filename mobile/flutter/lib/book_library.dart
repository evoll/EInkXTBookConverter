import 'dart:convert';
import 'dart:io';
import 'dart:math';
import 'dart:typed_data';

/// A library entry owns a private copy of the source. Its display name is
/// metadata only and is never used to construct a filesystem path.
class LibraryBook {
  const LibraryBook({
    required this.id,
    required this.name,
    required this.title,
    required this.author,
    required this.size,
    required this.addedAt,
    this.position = 0,
  });
  final String id, name, title, author;
  final int size, addedAt, position;

  Map<String, Object> toJson() => {
    'schema': 1,
    'id': id,
    'name': name,
    'title': title,
    'author': author,
    'size': size,
    'added_at': addedAt,
    'position': position,
  };

  factory LibraryBook.fromJson(Map<String, dynamic> data) {
    final book = LibraryBook(
      id: data['id'] as String,
      name: data['name'] as String,
      title: data['title'] as String,
      author: data['author'] as String,
      size: data['size'] as int,
      addedAt: data['added_at'] as int,
      position: data['position'] as int,
    );
    if (data['schema'] != 1 ||
        !BookLibrary.validId(book.id) ||
        book.name.isEmpty ||
        book.size <= 0 ||
        book.size > BookLibrary.maxBookBytes ||
        book.position < 0) {
      throw const FormatException('Invalid library record');
    }
    return book;
  }
}

class BookLibrary {
  BookLibrary(this.root);
  final Directory root;
  static const maxBookBytes = 128 * 1024 * 1024;
  static bool validId(String id) =>
      id.length == 32 && RegExp(r'^[0-9a-f]{32}$').hasMatch(id);
  String _path(String id, String name) {
    if (!validId(id)) throw const FormatException('Invalid library ID');
    return '${root.path}/$id/$name';
  }

  Future<List<LibraryBook>> list() async {
    await root.create(recursive: true);
    final books = <LibraryBook>[];
    await for (final entity in root.list(followLinks: false)) {
      if (entity is! Directory ||
          !validId(entity.uri.pathSegments.where((p) => p.isNotEmpty).last)) {
        continue;
      }
      try {
        final id = entity.uri.pathSegments.where((p) => p.isNotEmpty).last;
        final record = File(_path(id, 'record.json'));
        if (await record.length() > 64 * 1024) continue;
        final book = LibraryBook.fromJson(
          jsonDecode(await record.readAsString()) as Map<String, dynamic>,
        );
        if (book.id == id &&
            await File(_path(id, 'book.bin')).length() == book.size) {
          books.add(book);
        }
      } catch (_) {
        // A corrupt record must never stop discovery of other books.
      }
    }
    books.sort((a, b) => b.addedAt.compareTo(a.addedAt));
    return books;
  }

  Future<LibraryBook> add(
    String name,
    Uint8List bytes, {
    String? title,
    String author = '',
  }) async {
    if (bytes.isEmpty || bytes.length > maxBookBytes) {
      throw const FormatException('Invalid book size');
    }
    if (name.isEmpty ||
        name.length > 1024 ||
        name.contains(RegExp(r'[\x00-\x1f]'))) {
      throw const FormatException('Invalid book name');
    }
    // Compare complete contents, not a short fingerprint. Keep the first
    // display name when the same file is imported again.
    for (final book in await list()) {
      if (book.name != name || book.size != bytes.length) continue;
      final reader = await File(_path(book.id, 'book.bin')).open();
      try {
        var offset = 0;
        var equal = true;
        while (offset < bytes.length) {
          final chunk = await reader.read(min(65536, bytes.length - offset));
          if (chunk.isEmpty) {
            equal = false;
            break;
          }
          for (var i = 0; i < chunk.length; i++) {
            if (chunk[i] != bytes[offset + i]) {
              equal = false;
              break;
            }
          }
          if (!equal) break;
          offset += chunk.length;
        }
        if (equal && offset == bytes.length) return book;
      } finally {
        await reader.close();
      }
    }
    final random = Random.secure();
    final id = List.generate(
      16,
      (_) => random.nextInt(256).toRadixString(16).padLeft(2, '0'),
    ).join();
    final book = LibraryBook(
      id: id,
      name: name,
      title: title?.trim().isNotEmpty == true
          ? String.fromCharCodes(title!.runes.take(2048))
          : name,
      author: String.fromCharCodes(author.runes.take(4096)),
      size: bytes.length,
      addedAt: DateTime.now().millisecondsSinceEpoch,
    );
    final staging = await root.createTemp('.import-');
    try {
      await File('${staging.path}/book.bin').writeAsBytes(bytes, flush: true);
      await File('${staging.path}/record.json')
          .writeAsString(jsonEncode(book.toJson()), flush: true);
      await staging.rename('${root.path}/$id');
      return book;
    } finally {
      if (await staging.exists()) await staging.delete(recursive: true);
    }
  }

  Future<Uint8List> read(LibraryBook book) async {
    final file = File(_path(book.id, 'book.bin'));
    if (await file.length() != book.size || book.size > maxBookBytes) {
      throw const FormatException('Book size changed');
    }
    final bytes = await file.readAsBytes();
    if (bytes.length != book.size) {
      throw const FormatException('Book size changed');
    }
    return bytes;
  }

  Future<void> savePosition(LibraryBook book, int position) async {
    if (position < 0) throw const FormatException('Invalid reading position');
    final data = book.toJson()..['position'] = position;
    final temporary = File(_path(book.id, 'record.tmp'));
    await temporary.writeAsString(jsonEncode(data), flush: true);
    await temporary.rename(_path(book.id, 'record.json'));
  }

  Future<void> remove(LibraryBook book) async {
    final directory = Directory('${root.path}/${book.id}');
    if (!validId(book.id)) throw const FormatException('Invalid library ID');
    await directory.delete(recursive: true);
  }
}
