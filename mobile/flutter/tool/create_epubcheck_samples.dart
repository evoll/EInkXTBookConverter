import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';
import 'package:archive/archive.dart';
import 'package:einkxt_book_converter/conversion_service.dart';

Future<void> main(List<String> args) async {
  if (args.length != 1) {
    stderr.writeln('Usage: dart run tool/create_epubcheck_samples.dart <output-directory>');
    exitCode = 2;
    return;
  }
  final outputDirectory = Directory(args.single);
  await outputDirectory.create(recursive: true);
  final sourceArchive = Archive();
  final mime = 'application/epub+zip'.codeUnits;
  sourceArchive.add(ArchiveFile.noCompress('mimetype', mime.length, mime));
  sourceArchive.add(ArchiveFile.string('META-INF/container.xml',
    '<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'));
  sourceArchive.add(ArchiveFile.string('OEBPS/package.opf',
    '<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/" version="3.0" unique-identifier="book-id"><metadata><dc:identifier id="book-id">urn:einkxt:android-epubcheck</dc:identifier><dc:title>Android EPUBCheck sample</dc:title><dc:creator>EInkXT Book Converter</dc:creator><dc:language>en</dc:language></metadata><manifest><item id="chapter" href="text/chapter.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="chapter"/></spine></package>'));
  sourceArchive.add(ArchiveFile.string('OEBPS/text/chapter.xhtml',
    '<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>Sample</title></head><body><h1>Chapter</h1><p>Text with <em>emphasis</em>.</p><p>2024 plans continue.</p><ol><li>First point</li><li>Second point</li></ol></body></html>'));
  final input = Uint8List.fromList(ZipEncoder().encodeBytes(sourceArchive));
  const service = ConversionService();
  const formats = <String, String>{'epub2':'android-epub2.epub','epub':'android-epub3.epub','kepub':'android-kepub.epub'};
  for (final entry in formats.entries) {
    final result = await service.convert(fileName:'source.epub',input:input,outputFormat:entry.key,splitChapters:true);
    if (result.bytes.isEmpty || result.mimeType != 'application/epub+zip') throw StateError('Invalid Android EPUB export.');
    final exported = ZipDecoder().decodeBytes(result.bytes);
    final chapter = exported.files.firstWhere((file) => file.name.startsWith('EPUB/text/') && file.name.endsWith('.xhtml'));
    final chapterXhtml = utf8.decode(chapter.content);
    final visibleText = chapterXhtml.replaceAll(RegExp(r'<[^>]+>'), ' ')
        .replaceAll(RegExp(r'\\s+'), ' ').trim();
    if (!visibleText.contains('Text with emphasis.') ||
        !visibleText.contains('2024 plans continue.') ||
        !visibleText.contains('First point') ||
        !visibleText.contains('Second point')) {
      throw StateError('Android EPUB export changed prose or ordered-list content.');
    }
    stdout.writeln('Generated XHTML: ${chapterXhtml}');
    final output = File(outputDirectory.path + Platform.pathSeparator + entry.value);
    await output.writeAsBytes(result.bytes,flush:true);
    stdout.writeln(output.path);
  }
}