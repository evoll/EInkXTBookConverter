import xml.etree.ElementTree as ET
import zipfile

from einkxt_book_converter.exporters.odt import export_odt
from einkxt_book_converter.exporters.text import render_text
from einkxt_book_converter.importers.office import import_odt
from einkxt_book_converter.importers.text import import_markdown

T = '{urn:oasis:names:tc:opendocument:xmlns:text:1.0}'


def test_odt_preserves_repeated_notes_and_formatted_bodies(tmp_path):
    source = tmp_path / 'source.md'
    source.write_text('Text[^alpha] and again[^alpha].\n\n[^alpha]: A **rich** note.\n', encoding='utf-8')
    output = tmp_path / 'notes.odt'
    export_odt(import_markdown(source), output)
    with zipfile.ZipFile(output) as archive:
        root = ET.fromstring(archive.read('content.xml'))
        notes = root.findall('.//' + T + 'note')
        refs = root.findall('.//' + T + 'note-ref')
        assert len(notes) == len(refs) == 1
        assert notes[0].get(T + 'note-class') == 'footnote'
        assert refs[0].get(T + 'ref-name') == notes[0].get(T + 'id')
        assert refs[0].get(T + 'note-class') == 'footnote'
    result = render_text(import_odt(output), markdown=True)
    assert result.count('[^footnote-1]') == 3
    assert '**rich**' in result and '↩' not in result


def test_odt_unreferenced_note_stays_as_valid_blocks(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('aside', attributes={'id': 'unused', 'role': 'doc-footnote'},
                    children=[ContentNode('p', text='Unreferenced text')])])])
    output = tmp_path / 'unused.odt'
    export_odt(book, output)
    with zipfile.ZipFile(output) as archive:
        root = ET.fromstring(archive.read('content.xml'))
        assert not root.findall('.//' + T + 'p/' + T + 'p')
        assert 'Unreferenced text' in ''.join(root.itertext())


def test_odt_wraps_inline_note_content_in_blocks(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('p', text='Text', children=[
            ContentNode('a', text='1', attributes={'href': '#n', 'role': 'doc-noteref'})]),
        ContentNode('aside', text='Before ', attributes={'id': 'n', 'role': 'doc-footnote'}, children=[
            ContentNode('strong', text='bold', tail=' after'),
            ContentNode('p', text='Second paragraph')])])])
    output = tmp_path / 'inline.odt'
    export_odt(book, output)
    with zipfile.ZipFile(output) as archive:
        root = ET.fromstring(archive.read('content.xml'))
        body = root.find('.//' + T + 'note-body')
        assert body is not None
        assert [child.tag for child in body] == [T + 'p', T + 'p']
        assert ''.join(body[0].itertext()) == 'Before bold after'
        assert ''.join(body[1].itertext()) == 'Second paragraph'


def test_odt_roundtrip_preserves_custom_note_citation(tmp_path):
    source = tmp_path / 'source.md'
    source.write_text('Text[^a] again[^a].\n\n[^a]: Note.\n', encoding='utf-8')
    original = tmp_path / 'original.odt'
    export_odt(import_markdown(source), original)
    custom = tmp_path / 'custom.odt'
    with zipfile.ZipFile(original) as src, zipfile.ZipFile(custom, 'w') as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == 'content.xml':
                root = ET.fromstring(data)
                root.find('.//' + T + 'note-citation').text = '* & †'
                root.find('.//' + T + 'note-citation').set(T + 'label', '* & †')
                root.find('.//' + T + 'note-ref').text = '* & †'
                data = ET.tostring(root, encoding='utf-8', xml_declaration=True)
            dst.writestr(info, data)
    output = tmp_path / 'roundtrip.odt'
    export_odt(import_odt(custom), output)
    with zipfile.ZipFile(output) as archive:
        root = ET.fromstring(archive.read('content.xml'))
        assert root.find('.//' + T + 'note-citation').text == '* & †'
        assert root.find('.//' + T + 'note-citation').get(T + 'label') == '* & †'
        assert root.find('.//' + T + 'note-ref').text == '* & †'
