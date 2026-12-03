from pathlib import Path

from einkxt_book_converter.conversion_options import ConversionOptions
from einkxt_book_converter.engine.native import convert_native
from einkxt_book_converter.importers.epub import import_epub
from einkxt_book_converter.importers.fb2 import import_fb2


def _paragraphs(book):
    # FB2's schema requires body content to be grouped in sections; traverse
    # the normalized document tree rather than only direct body children.
    return [node.text for node in book.walk() if node.tag.split('}')[-1] == 'p']


def test_txt_to_epub_preserves_paragraph_boundaries_and_unicode(tmp_path: Path):
    source = tmp_path / 'source.txt'
    epub = tmp_path / 'result.epub'
    source.write_text('第一段 wrapped\nline\n\nКириллица и café\n\n最後', encoding='utf-8-sig')
    convert_native(source, epub, clean=False, options=ConversionOptions())
    imported = import_epub(epub)
    assert _paragraphs(imported) == ['第一段 wrapped line', 'Кириллица и café', '最後']


def test_cp1251_txt_through_fb2_and_epub_keeps_text(tmp_path: Path):
    source = tmp_path / 'source.txt'
    fb2 = tmp_path / 'middle.fb2'
    epub = tmp_path / 'final.epub'
    source.write_bytes('Заголовок\n\nТекст второго абзаца'.encode('cp1251'))
    opts = ConversionOptions(txt_encoding='cp1251', txt_line_mode='paragraphs')
    convert_native(source, fb2, clean=False, options=opts)
    convert_native(fb2, epub, clean=False, options=ConversionOptions())
    assert _paragraphs(import_epub(epub)) == ['Заголовок', 'Текст второго абзаца']


def test_txt_line_mode_lines_preserves_each_nonempty_line_in_epub(tmp_path: Path):
    source = tmp_path / 'lines.txt'
    epub = tmp_path / 'lines.epub'
    source.write_text('one\ntwo\n\nthree\n', encoding='utf-8')
    convert_native(source, epub, clean=False,
                   options=ConversionOptions(txt_line_mode='lines'))
    assert _paragraphs(import_epub(epub)) == ['one', 'two', 'three']


def test_empty_txt_converts_to_valid_empty_epub(tmp_path: Path):
    source = tmp_path / 'empty.txt'
    epub = tmp_path / 'empty.epub'
    source.write_bytes(b'')
    convert_native(source, epub, clean=False, options=ConversionOptions())
    assert _paragraphs(import_epub(epub)) == []


def test_bom_txt_encodings_survive_fb2_to_epub_roundtrip(tmp_path: Path):
    text = 'Title\n\nUnicode: кириллица, café, 日本語'
    samples = [
        ('utf-8-sig', text.encode('utf-8-sig')),
        ('utf-16', text.encode('utf-16')),
        ('utf-32', text.encode('utf-32')),
        ('utf-16-le-bom', b'\xff\xfe' + text.encode('utf-16-le')),
        ('utf-16-be-bom', b'\xfe\xff' + text.encode('utf-16-be')),
        ('utf-32-le-bom', b'\xff\xfe\x00\x00' + text.encode('utf-32-le')),
        ('utf-32-be-bom', b'\x00\x00\xfe\xff' + text.encode('utf-32-be')),
    ]
    expected = ['Title', 'Unicode: кириллица, café, 日本語']
    for index, (label, data) in enumerate(samples):
        source = tmp_path / f'{label}-{index}.txt'
        fb2 = tmp_path / f'{label}-{index}.fb2'
        epub = tmp_path / f'{label}-{index}.epub'
        source.write_bytes(data)
        convert_native(source, fb2, clean=False, options=ConversionOptions())
        convert_native(fb2, epub, clean=False, options=ConversionOptions())
        assert _paragraphs(import_fb2(fb2)) == expected
        assert _paragraphs(import_epub(epub)) == expected


def test_txt_line_mode_sequence_survives_fb2_epub_and_txt_roundtrip(tmp_path: Path):
    source = tmp_path / "line-sequence.txt"
    fb2 = tmp_path / "line-sequence.fb2"
    epub = tmp_path / "line-sequence.epub"
    exported_txt = tmp_path / "line-sequence-export.txt"
    source.write_bytes(
        b"Chapter 1\r\n  first line  \r\n \t\r\nsecond line\rthird line\r\n\r\n"
    )
    line_options = ConversionOptions(txt_line_mode="lines")
    expected = ["Chapter 1", "first line", "second line", "third line"]

    convert_native(source, fb2, clean=False, options=line_options)
    assert _paragraphs(import_fb2(fb2)) == expected

    convert_native(fb2, epub, clean=False, options=ConversionOptions())
    assert _paragraphs(import_epub(epub)) == expected

    convert_native(epub, exported_txt, clean=False, options=ConversionOptions())
    from einkxt_book_converter.importers.text import import_txt
    restored = import_txt(exported_txt, line_mode="lines")
    # Text export includes the real ebook metadata title; the body line
    # sequence remains intact after that conventional title line.
    assert _paragraphs(restored) == ["line-sequence", *expected]


def test_txt_paragraph_mode_semantics_survive_fb2_epub_roundtrip(tmp_path: Path):
    source = tmp_path / "paragraphs-mixed-newlines.txt"
    fb2 = tmp_path / "paragraphs.fb2"
    epub = tmp_path / "paragraphs.epub"
    source.write_bytes(
        b"Opening  paragraph\r\n  wrapped line\r\n \t\r\nMiddle\rline\r\n\r\nEnd"
    )
    expected = ["Opening  paragraph wrapped line", "Middle line", "End"]

    convert_native(source, fb2, clean=False,
                   options=ConversionOptions(txt_line_mode="paragraphs"))
    assert _paragraphs(import_fb2(fb2)) == expected

    convert_native(fb2, epub, clean=False, options=ConversionOptions())
    assert _paragraphs(import_epub(epub)) == expected
