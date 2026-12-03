from pathlib import Path

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.epub import export_epub
from einkxt_book_converter.exporters.fb2 import export_fb2
from einkxt_book_converter.importers.epub import import_epub
from einkxt_book_converter.importers.fb2 import import_fb2 as load_fb2
from einkxt_book_converter.engine.footnote_semantics import inspect_footnotes


def _sample_book():
    reference = ContentNode('a', text='[1]', attributes={
        'id': 'ref-1', 'href': '#note-1', 'epub:type': 'noteref',
        'role': 'doc-noteref',
    })
    note_back = ContentNode('a', text='↩', attributes={
        'href': '#ref-1', 'rel': 'backlink', 'epub:type': 'backlink',
    })
    note = ContentNode('aside', attributes={
        'id': 'note-1', 'epub:type': 'footnote', 'role': 'doc-footnote',
    }, children=[ContentNode('p', text='Footnote text ', children=[note_back])])
    return BookDocument(metadata=BookMetadata(title='Footnote roundtrip', language='en'),
        bodies=[ContentNode('body', children=[ContentNode('p', children=[reference]), note])])


def _assert_footnote_semantics(book):
    nodes = list(book.walk())
    by_id = {n.attributes.get('id'): n for n in nodes if n.attributes.get('id')}
    assert 'ref-1' in by_id and 'note-1' in by_id
    ref = by_id['ref-1']
    assert ref.attributes.get('href') == '#note-1'
    assert ref.attributes.get('{http://www.idpf.org/2007/ops}type') == 'noteref'
    note = by_id['note-1']
    assert note.attributes.get('{http://www.idpf.org/2007/ops}type') == 'footnote'
    backlinks = [n for n in nodes if n.attributes.get('rel') == 'backlink']
    assert len(backlinks) == 1
    assert backlinks[0].attributes.get('href') == '#ref-1'
    report = inspect_footnotes(book)
    assert not report.noterefs_without_targets
    assert not report.notes_without_backlinks


def test_epub3_preserves_footnote_and_backlink_semantics(tmp_path):
    output = tmp_path / 'notes.epub'
    export_epub(_sample_book(), output, version='3.0')
    imported = import_epub(output)
    _assert_footnote_semantics(imported)


def test_epub2_preserves_footnote_and_backlink_semantics(tmp_path):
    output = tmp_path / 'notes.epub2'
    export_epub(_sample_book(), output, version='2.0')
    imported = import_epub(output)
    _assert_footnote_semantics(imported)


def test_fb2_preserves_link_ids_and_note_attributes(tmp_path):
    output = tmp_path / 'notes.fb2'
    export_fb2(_sample_book(), output)
    imported = load_fb2(output)
    _assert_footnote_semantics(imported)


def test_epub_import_keeps_spine_documents_separate_and_in_reading_order(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET

    source = tmp_path / 'multi-spine.epub'
    container = '''<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="OPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'''
    opf = '''<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">id</dc:identifier><dc:title>Multi</dc:title><dc:language>en</dc:language></metadata><manifest><item id="a" href="text/a.xhtml" media-type="application/xhtml+xml"/><item id="b" href="text/b.xhtml" media-type="application/xhtml+xml"/><item id="c" href="text/c.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="b"/><itemref idref="a" linear="no"/><itemref idref="c"/></spine></package>'''
    def xhtml(label):
        return f'''<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>{label}</title></head><body><section><p>{label}</p></section></body></html>'''
    with zipfile.ZipFile(source, 'w') as zf:
        zf.writestr('META-INF/container.xml', container)
        zf.writestr('OPS/package.opf', opf)
        for name in 'abc':
            zf.writestr(f'OPS/text/{name}.xhtml', xhtml(name.upper()))
    imported = import_epub(source)
    assert len(imported.bodies) == 3
    def node_text(node):
        return (node.text or '') + ''.join(node_text(child) + (child.tail or '') for child in node.children)
    assert [node_text(body) for body in imported.bodies] == ['B', 'A', 'C']
    spine = imported.properties['epub_spine_items']
    assert [item['href'] for item in spine] == ['text/b.xhtml', 'text/a.xhtml', 'text/c.xhtml']
    assert spine[1]['itemref_attributes']['linear'] == 'no'
    assert [item['index'] for item in spine] == [0, 1, 2]
