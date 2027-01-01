import 'dart:convert';
import 'dart:io';
import 'dart:math';
import 'dart:typed_data';

import 'reader_document.dart';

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
    this.textOffset = 0,
    this.coverPath,
    this.favorite = false,
    this.pdfPosition = 0,
  });
  final String id, name, title, author;
  final int size, addedAt, position, textOffset;
  final String? coverPath;
  final bool favorite;
  final int pdfPosition;
  int get readingPosition => name.toLowerCase().endsWith('.pdf')
      ? pdfPosition
      : (position > 0 ? position : textOffset);

  Map<String, Object> toJson() => {
    'schema': 1,
    'id': id,
    'name': name,
    'title': title,
    'author': author,
    'size': size,
    'added_at': addedAt,
    'position': position,
    'text_offset': textOffset,
  };

  factory LibraryBook.fromJson(
    Map<String, dynamic> data, {
    String? coverPath,
    bool favorite = false,
    int pdfPosition = 0,
  }) {
    final book = LibraryBook(
      id: data['id'] as String,
      name: data['name'] as String,
      title: data['title'] as String,
      author: data['author'] as String,
      size: data['size'] as int,
      addedAt: data['added_at'] as int,
      position: data['position'] as int,
      textOffset: data['text_offset'] is int ? data['text_offset'] as int : 0,
      coverPath: coverPath,
      favorite: favorite,
      pdfPosition: pdfPosition,
    );
    if (data['schema'] != 1 ||
        !BookLibrary.validId(book.id) ||
        book.name.isEmpty ||
        book.size <= 0 ||
        book.size > BookLibrary.maxBookBytes ||
        book.position < 0 ||
        book.textOffset < 0) {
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
        final cover = File(_path(id, 'cover.jpg'));
        final hasCover =
            await cover.exists() && await cover.length() <= 256 * 1024;
        final book = LibraryBook.fromJson(
          jsonDecode(await record.readAsString()) as Map<String, dynamic>,
          coverPath: hasCover ? cover.path : null,
          favorite: await File(_path(id, 'favorite')).exists(),
          pdfPosition: await _readPdfPosition(id),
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
    Uint8List? cover,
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
        if (equal && offset == bytes.length) {
          if (cover != null &&
              cover.length <= 256 * 1024 &&
              book.coverPath == null) {
            final temp = File(_path(book.id, 'cover.tmp'));
            await temp.writeAsBytes(cover, flush: true);
            await temp.rename(_path(book.id, 'cover.jpg'));
          }
          return book;
        }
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
      if (cover != null && cover.length <= 256 * 1024) {
        await File('${staging.path}/cover.jpg')
            .writeAsBytes(cover, flush: true);
      }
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

  Future<void> savePosition(
    LibraryBook book,
    int position, {
    int textOffset = 0,
  }) async {
    if (position < 0 || textOffset < 0) {
      throw const FormatException('Invalid reading position');
    }
    final data = book.toJson()
      ..['position'] = position
      ..['text_offset'] = textOffset;
    final temporary = File(_path(book.id, 'record.tmp'));
    await temporary.writeAsString(jsonEncode(data), flush: true);
    await temporary.rename(_path(book.id, 'record.json'));
  }

  /// Keep bookmarks separate from the record so updating the reading position
  /// cannot accidentally overwrite bookmark changes made by the reader.
  Future<List<int>> readBookmarks(LibraryBook book) async {
    final file = File(_path(book.id, 'bookmarks.json'));
    try {
      if (!await file.exists() || await file.length() > 8 * 1024 * 1024) {
        return [];
      }
      final data = jsonDecode(await file.readAsString());
      if (data is! List) return [];
      final positions =
          data.whereType<int>().where((value) => value >= 0).toSet().toList()
            ..sort();
      return positions;
    } catch (_) {
      // An unreadable sidecar must not prevent reading the book itself.
      return [];
    }
  }

  Future<void> saveBookmarks(LibraryBook book, List<int> positions) async {
    if (positions.any((value) => value < 0)) {
      throw const FormatException('Invalid bookmark');
    }
    final sorted = positions.toSet().toList()..sort();
    final data = jsonEncode(sorted);
    if (data.length > 8 * 1024 * 1024) {
      throw const FormatException('Bookmark sidecar exceeds safety limit');
    }
    final temporary = File(_path(book.id, 'bookmarks.tmp'));
    try {
      await temporary.writeAsString(data, flush: true);
      await temporary.rename(_path(book.id, 'bookmarks.json'));
    } finally {
      if (await temporary.exists()) await temporary.delete();
    }
  }

  /// PDF page indices are independent from older text-section progress.
  Future<int> readPdfPosition(LibraryBook book) => _readPdfPosition(book.id);

  Future<int> _readPdfPosition(String id) async {
    try {
      final file = File(_path(id, 'pdf-position'));
      if (await file.length() > 32) return 0;
      final value = int.tryParse(await file.readAsString());
      return value != null && value >= 0 ? value : 0;
    } catch (_) {
      return 0;
    }
  }

  Future<void> savePdfPosition(LibraryBook book, int page) async {
    if (page < 0) throw const FormatException('Invalid PDF page');
    final temporary = File(_path(book.id, 'pdf-position.tmp'));
    try {
      await temporary.writeAsString(page.toString(), flush: true);
      await temporary.rename(_path(book.id, 'pdf-position'));
    } finally {
      if (await temporary.exists()) await temporary.delete();
    }
  }

  Future<ReaderAppearance> readReaderAppearance() async {
    try {
      final file = File('${root.path}/reader-appearance.json');
      if (await file.length() > 4096) return const ReaderAppearance();
      return ReaderAppearance.fromJson(jsonDecode(await file.readAsString()));
    } catch (_) {
      return const ReaderAppearance();
    }
  }

  Future<void> saveReaderAppearance(ReaderAppearance appearance) async {
    await root.create(recursive: true);
    final temporary = File('${root.path}/reader-appearance.tmp');
    try {
      await temporary.writeAsString(
        jsonEncode(appearance.toJson()),
        flush: true,
      );
      await temporary.rename('${root.path}/reader-appearance.json');
    } finally {
      if (await temporary.exists()) await temporary.delete();
    }
  }

  Future<void> setFavorite(LibraryBook book, bool favorite) async {
    final marker = File(_path(book.id, 'favorite'));
    if (favorite) {
      await marker.create();
    } else if (await marker.exists()) {
      await marker.delete();
    }
  }

  Future<void> remove(LibraryBook book) async {
    final directory = Directory('${root.path}/${book.id}');
    if (!validId(book.id)) throw const FormatException('Invalid library ID');
    await directory.delete(recursive: true);
  }
}
