import 'dart:convert';
import 'dart:typed_data';

import 'package:einkxt_book_converter/kf8_writer.dart';
import 'package:einkxt_book_converter/mobi_reader.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:xml/xml.dart';

void main() {
  test('writes valid XHTML with UTF-8 titles and byte-based offsets', () {
    final bytes = writeKf8(
      html: '<html><body><main><p>Текст</p></main></body></html>',
      title: 'Книга & <текст>',
      author: '',
      language: 'ru',
      publisher: '',
      description: '',
      identifier: '',
      subjects: const [],
      date: '',
    );
    final pdb = ByteData.sublistView(bytes);
    final start = pdb.getUint32(86);
    final end = pdb.getUint32(94);
    final text = utf8.decode(bytes.sublist(start, end));
    final closing = text.indexOf('</html>') + '</html>'.length;
    expect(closing, greaterThan('</html>'.length));
    // The flow stores the skeleton followed by its fragment.
    final skeleton = text.substring(0, closing);
    final fragment = text.substring(closing);
    final insertion = skeleton.indexOf('</body>');
    final document = XmlDocument.parse(
      skeleton.replaceRange(insertion, insertion, fragment),
    );
    expect(document.rootElement.namespaceUri, 'http://www.w3.org/1999/xhtml');
    expect(document.findAllElements('title').single.innerText, 'Книга & <текст>');
    expect(document.findAllElements('p').single.innerText, 'Текст');
    expect(readKf8(bytes).html, contains('Текст'));
  });

  test('writes distinct navigation entries for headings in one fragment', () {
    final bytes = writeKf8(
      html: '<html><body><h1 id="first">Первый</h1><p>Текст</p><h2>Второй</h2></body></html>',
      title: 'Книга', author: '', language: 'ru', publisher: '', description: '',
      identifier: '', subjects: const [], date: '',
    );
    final pdb = ByteData.sublistView(bytes);
    final header = pdb.getUint32(78);
    final navIndex = pdb.getUint32(header + 244);
    final entryOffset = pdb.getUint32(78 + (navIndex + 1) * 8);
    expect(pdb.getUint32(entryOffset + 24), 2);
    final flowEnd = pdb.getUint32(94);
    final text = utf8.decode(bytes.sublist(pdb.getUint32(86), flowEnd));
    expect(text, contains('<h1 id="first">Первый</h1>'));
    expect(text, contains('<h2 id="einkxt-kf8-heading-2">Второй</h2>'));
  });

  test('writes separate KF8 sections and navigation with Unicode labels', () {
    const prefix = '<html><body><header>Книга</header><main>';
    const first = '<section><h1>Первая</h1><p>Один</p></section>';
    const second = '<section><h2>Вторая</h2><p>Два</p></section>';
    const html = '$prefix$first$second</main></body></html>';
    final bytes = writeKf8(
      html: html,
      title: 'Книга',
      author: 'Автор',
      language: 'ru',
      publisher: '',
      description: '',
      identifier: '',
      subjects: const [],
      date: '',
      sectionOffsets: [prefix.length, prefix.length + first.length],
      sections: [(label: 'Первая', level: 1), (label: 'Вторая', level: 2)],
    );
    final source = readKf8(bytes);
    expect(source.html, contains('Один'));
    expect(source.html, contains('Два'));
    final pdb = ByteData.sublistView(bytes);
    final header = pdb.getUint32(78);
    final navIndex = pdb.getUint32(header + 244);
    final navOffset = pdb.getUint32(78 + navIndex * 8);
    expect(
      String.fromCharCodes(bytes.sublist(navOffset, navOffset + 4)),
      'INDX',
    );
    final entryOffset = pdb.getUint32(78 + (navIndex + 1) * 8);
    expect(pdb.getUint32(entryOffset + 24), 2);
  });

  test(
    'restores missing headings from NCX and tolerates missing navigation',
    () {
      const prefix = '<html><body><main>';
      const first = '<section><p>Первый текст</p></section>';
      const second = '<section><p>Второй текст</p></section>';
      const html = '$prefix$first$second</main></body></html>';
      final bytes = writeKf8(
        html: html,
        title: 'Книга',
        author: '',
        language: 'ru',
        publisher: '',
        description: '',
        identifier: '',
        subjects: const [],
        date: '',
        sectionOffsets: [prefix.length, prefix.length + first.length],
        sections: [
          (label: 'Первая & начало', level: 1),
          (label: 'Вторая', level: 2),
        ],
      );
      final source = readKf8(bytes);
      expect(source.html, contains('<h1>Первая &amp; начало</h1>'));
      expect(source.html, contains('<h2>Вторая</h2>'));
      final damaged = Uint8List.fromList(bytes);
      final pdb = ByteData.sublistView(damaged);
      pdb.setUint32(pdb.getUint32(78) + 244, 0xffffffff);
      final withoutNavigation = readKf8(damaged);
      expect(withoutNavigation.html, contains('Первый текст'));
      expect(withoutNavigation.html, isNot(contains('Первая &amp; начало')));
    },
  );

  test('rejects invalid section offsets', () {
    expect(
      () => writeKf8(
        html: '<html><body>Text</body></html>',
        title: 'Book',
        author: '',
        language: '',
        publisher: '',
        description: '',
        identifier: '',
        subjects: const [],
        date: '',
        sectionOffsets: [0],
        sections: [(label: 'Chapter', level: 1)],
      ),
      throwsFormatException,
    );
  });

  test('splits large Unicode navigation label pools into CNCX records', () {
    final html = StringBuffer('<html><body><main>');
    final offsets = <int>[];
    final sections = <({String label, int level})>[];
    for (var i = 0; i < 300; i++) {
      offsets.add(html.length);
      html.write('<section><p>Текст $i</p></section>');
      sections.add((label: 'Ж' * 256, level: 1));
    }
    html.write('</main></body></html>');
    final bytes = writeKf8(
      html: html.toString(),
      title: 'Книга',
      author: '',
      language: 'ru',
      publisher: '',
      description: '',
      identifier: '',
      subjects: const [],
      date: '',
      sectionOffsets: offsets,
      sections: sections,
    );
    final pdb = ByteData.sublistView(bytes);
    final header = pdb.getUint32(78);
    final navIndex = pdb.getUint32(header + 244);
    final navOffset = pdb.getUint32(78 + navIndex * 8);
    expect(pdb.getUint32(navOffset + 52), greaterThan(1));
    final restored = readKf8(bytes).html;
    expect(restored, contains('Текст 299'));
    expect(RegExp('<h1>Ж+').allMatches(restored).length, 300);
  });
}
