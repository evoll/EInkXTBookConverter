import pytest

from einkxt_book_converter.importers.fb2 import import_fb2


def test_standard_fictionbook_note_links_promote_referenced_sections(tmp_path):
    source = tmp_path / "notes.fb2"
    source.write_text('''<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"
      xmlns:l="http://www.w3.org/1999/xlink">
      <body><section id="chapter"><p>Text <a type="note" l:href="#n1">[1]</a>
      <a type="note" l:href="#n2">[2]</a>.</p></section></body>
      <body name="notes"><section id="n1"><title><p>1</p></title><p>Note text.</p></section>
      <section id="unused"><p id="n2">Second note. <a type="back" l:href="#r1">↩</a></p></section></body></FictionBook>''', encoding="utf-8")
    book = import_fb2(source)
    nodes = list(book.walk())
    ref = next(n for n in nodes if n.attributes.get("role") == "doc-noteref")
    note = next(n for n in nodes if n.attributes.get("role") == "doc-footnote")
    assert ref.attributes["href"] == "#n1"
    assert note.tag == "aside" and note.attributes["id"] == "n1"
    second = next(n for n in nodes if n.attributes.get("id") == "n2")
    assert second.tag == "aside" and second.children[0].text.strip() == "Second note."
    assert second.children[0].children[0].attributes["role"] == "doc-backlink"
    assert any(n.attributes.get("id") == "unused" and n.tag.endswith("section") for n in nodes)


def test_standard_fb2_notes_export_as_markdown_without_backlinks(tmp_path):
    from einkxt_book_converter.exporters.text import export_markdown, render_text
    from einkxt_book_converter.importers.text import import_markdown

    source = tmp_path / "source.fb2"
    source.write_text('''<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"
      xmlns:l="http://www.w3.org/1999/xlink">
      <body><section><p>Text <a id="r1" type="note" l:href="#n1">1</a>
      and <a type="note" l:href="#n1">1</a>.</p></section></body>
      <body name="notes"><section id="n1"><p>Note body.
      <a type="back" l:href="#r1">↩</a></p></section></body></FictionBook>''', encoding="utf-8")
    book = import_fb2(source)
    rendered = render_text(book, markdown=True)
    assert rendered.count("[^footnote-1]") == 3
    assert "Note body" in rendered and "↩" not in rendered
    assert not any(n.attributes.get("data-markdown-footnote-label") for n in book.walk())
    output = tmp_path / "out.md"
    export_markdown(book, output)
    parsed = import_markdown(output)
    assert sum(bool(n.attributes.get("data-markdown-footnote-ref")) for n in parsed.walk()) == 2


def test_epub_semantic_notes_export_to_markdown(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.exporters.text import export_markdown
    from einkxt_book_converter.importers.epub import import_epub
    from einkxt_book_converter.importers.text import import_markdown

    ref = ContentNode("a", text="1", attributes={"id": "r", "href": "#n", "role": "doc-noteref"})
    back = ContentNode("a", text="↩", attributes={"href": "#r", "role": "doc-backlink"})
    note = ContentNode("aside", attributes={"id": "n", "role": "doc-footnote"},
                       children=[ContentNode("p", text="Note text ", children=[back])])
    book = BookDocument(metadata=BookMetadata(title="Notes", language="en"),
                        bodies=[ContentNode("body", children=[ContentNode("p", children=[ref]), note])])
    epub = tmp_path / "source.epub"
    export_epub(book, epub)
    markdown = tmp_path / "result.md"
    export_markdown(import_epub(epub), markdown)
    content = markdown.read_text(encoding="utf-8")
    assert "[^footnote-1]" in content and "Note text" in content
    assert "↩" not in content
    parsed = import_markdown(markdown)
    assert sum(bool(n.attributes.get("data-markdown-footnote-ref")) for n in parsed.walk()) == 1
    from einkxt_book_converter.exporters.fb2 import export_fb2
    from einkxt_book_converter.importers.fb2 import import_fb2
    from einkxt_book_converter.exporters.text import render_text
    fb2 = tmp_path / 'role-notes.fb2'
    export_fb2(import_epub(epub), fb2)
    restored = render_text(import_fb2(fb2), markdown=True)
    assert '[^footnote-1]' in restored and 'Note text' in restored


def test_markdown_note_backlinks_preserve_surrounding_text():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.text import render_text

    back = ContentNode('a', text='↩', tail=' after',
                       attributes={'role': 'doc-backlink', 'href': '#r'})
    note = ContentNode('aside', attributes={'data-markdown-footnote-label': 'n'},
                       children=[ContentNode('p', text='Before ', children=[back])])
    book = BookDocument(bodies=[ContentNode('body', children=[note])])
    result = render_text(book, markdown=True)
    assert '[^n]: Before  after' in result
    assert '↩' not in result
    assert back.tail == ' after'


@pytest.mark.parametrize('kind', ['footnote', 'endnote'])
def test_epub_linked_notes_outside_spine_export_to_markdown(tmp_path, kind):
    import zipfile
    from einkxt_book_converter.importers.epub import import_epub
    from einkxt_book_converter.exporters.text import render_text, export_markdown

    source = tmp_path / 'notes.epub'
    with zipfile.ZipFile(source, 'w') as archive:
        archive.writestr('mimetype', 'application/epub+zip')
        archive.writestr('META-INF/container.xml', '''<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
          <rootfiles><rootfile full-path="OEBPS/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>''')
        archive.writestr('OEBPS/book.opf', '''<package xmlns="http://www.idpf.org/2007/opf" version="3.0">
          <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Notes</dc:title></metadata>
          <manifest><item id="a" href="text/a.xhtml" media-type="application/xhtml+xml"/>
          <item id="b" href="text/b.xhtml" media-type="application/xhtml+xml"/>
          <item id="n" href="notes.xhtml" media-type="application/xhtml+xml"/>
          <item id="image" href="images/pixel.png" media-type="image/png"/></manifest>
          <spine><itemref idref="a"/><itemref idref="b"/></spine></package>''')
        for chapter in ('a', 'b'):
            archive.writestr(f'OEBPS/text/{chapter}.xhtml', '''<html xmlns="http://www.w3.org/1999/xhtml"
              xmlns:epub="http://www.idpf.org/2007/ops"><body><p>Text
              <a epub:type="noteref" href="../notes.xhtml#n%C3%B4te">1</a>.</p></body></html>''')
        archive.writestr('OEBPS/notes.xhtml', f'''<html xmlns="http://www.w3.org/1999/xhtml"
          xmlns:epub="http://www.idpf.org/2007/ops"><body><aside id="nôte" epub:type="{kind}">
          <p>Outside note.<img src="images/pixel.png" alt="pixel"/></p><a epub:type="backlink" href="text/a.xhtml">↩</a></aside></body></html>''')
        import base64
        archive.writestr('OEBPS/images/pixel.png', base64.b64decode(
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l3sAAAAASUVORK5CYII='))
    book = import_epub(source)
    result = render_text(book, markdown=True)
    assert result.count(f'[^{kind}-1]') == 3
    assert f'[^{kind}-1]: Outside note\\.' in result
    assert '↩' not in result
    assert any(n.attributes.get('href') == 'notes.xhtml#n%C3%B4te' for n in book.walk())
    destination = tmp_path / 'out.md'
    export_markdown(book, destination)
    exported = destination.read_text(encoding='utf-8')
    assert exported.count(f'[^{kind}-1]') == 3
    assert 'Outside note' in exported and '↩' not in exported
    from einkxt_book_converter.exporters.fb2 import export_fb2
    from einkxt_book_converter.importers.fb2 import import_fb2
    fb2 = tmp_path / 'out.fb2'
    export_fb2(book, fb2)
    restored_book = import_fb2(fb2)
    from einkxt_book_converter.engine.scoped_links import audit_scoped_links
    links = audit_scoped_links(restored_book)
    assert links.internal == links.resolved == 4
    roundtrip = render_text(restored_book, markdown=True)
    assert roundtrip.count('[^footnote-1]') == 3
    assert 'Outside note' in roundtrip and '↩' not in roundtrip
    from einkxt_book_converter.exporters.docx import export_docx
    from einkxt_book_converter.importers.office import import_docx
    docx = tmp_path / 'out.docx'
    export_docx(book, docx)
    word_roundtrip = render_text(import_docx(docx), markdown=True)
    with zipfile.ZipFile(docx) as archive:
        part = 'footnotes' if kind == 'footnote' else 'endnotes'
        assert b'drawing' in archive.read(f'word/{part}.xml')
        assert b'/image' in archive.read(f'word/_rels/{part}.xml.rels')
    assert list((tmp_path / 'out_resources').glob('*.png'))
    assert word_roundtrip.count(f'[^{kind}-1]') == 3
    assert 'Outside note' in word_roundtrip
    from einkxt_book_converter.exporters.odt import export_odt
    from einkxt_book_converter.importers.office import import_odt
    odt = tmp_path / 'out.odt'
    export_odt(book, odt)
    odt_roundtrip = render_text(import_odt(odt), markdown=True)
    assert odt_roundtrip.count(f'[^{kind}-1]') == 3
    assert 'Outside note' in odt_roundtrip
    from einkxt_book_converter.engine.native import convert_native
    from einkxt_book_converter.conversion_options import ConversionOptions
    from pypdf import PdfReader
    pdf = tmp_path / 'out.pdf'
    convert_native(source, pdf, clean=False)
    reader = PdfReader(pdf)
    assert len(reader.pages) == 2
    assert sum((page.extract_text() or '').count('Outside note') for page in reader.pages) == 1
    page_destinations = []
    for page in reader.pages:
        page_destinations.append(sorted(reader.get_page_number(
            annotation.get_object()['/Dest'][0].get_object()) for annotation in page.get('/Annots', [])
            if '/Dest' in annotation.get_object()))
    assert page_destinations == [[0, 0, 1], [0]]
    no_notes = tmp_path / 'without-notes.pdf'
    convert_native(source, no_notes, clean=False, options=ConversionOptions(preserve_footnotes=False))
    without_notes = PdfReader(no_notes)
    assert all('Outside note' not in (page.extract_text() or '') for page in without_notes.pages)
    assert not any('/Dest' in annotation.get_object() for page in without_notes.pages
                   for annotation in page.get('/Annots', []))


def test_native_fb3_roundtrip_preserves_standard_note_semantics(tmp_path):
    from einkxt_book_converter.exporters.fb3 import export_fb3
    from einkxt_book_converter.exporters.text import render_text
    from einkxt_book_converter.importers.fb3 import import_fb3

    source = tmp_path / "source.fb2"
    source.write_text('''<FictionBook xmlns:l="http://www.w3.org/1999/xlink">
      <body><section><p>Text <a type="note" l:href="#n1">1</a>.</p></section></body>
      <body name="notes"><section id="n1"><p>Unique note.</p></section></body>
      </FictionBook>''', encoding="utf-8")
    target = tmp_path / "output.fb3"
    export_fb3(import_fb2(source), target)
    rendered = render_text(import_fb3(target), markdown=True)
    assert '[^footnote-1]' in rendered
    assert '[^footnote-1]: Unique note' in rendered
