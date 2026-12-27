import pytest

from einkxt_book_converter.book_model import BookDocument, ContentNode
from einkxt_book_converter.engine.external_notes import materialize_external_epub_notes

XHTML = 'application/xhtml+xml'


def make_book(note_markup, resources=None):
    ref = ContentNode('a', '1', attributes={'href': 'notes.xhtml#n', 'role': 'doc-noteref'})
    body = ContentNode('body', children=[ContentNode('p', 'Chapter', attributes={'id': 'inside'},
                                                       children=[ref])])
    other = ContentNode('body', children=[ContentNode('p', 'Other', attributes={'id': 'chapter'})])
    markup = '<html xmlns="http://www.w3.org/1999/xhtml"><body>' + note_markup + '</body></html>'
    return BookDocument(source_format='epub', bodies=[body, other],
                        resources={'notes.xhtml': (XHTML, markup.encode()), **(resources or {})},
                        properties={'epub_spine_files': ['text/a.xhtml', 'text/b.xhtml']})


def test_external_note_descendant_links_are_scoped():
    book = make_book('<aside id="n" role="doc-footnote"><p id="inside">Note '
                     '<a href="#inside">Local</a><a href="#missing">Missing</a>'
                     '<a href="text/b.xhtml#chapter">Cross</a></p></aside>')
    materialize_external_epub_notes(book)
    content = {n.text: n for n in book.walk() if n.text}
    note_id = content['Note '].attributes['id']
    assert note_id.startswith('einkxt-external-anchor-')
    assert content['Local'].attributes['href'] == '#' + note_id
    assert 'href' not in content['Missing'].attributes
    assert content['Cross'].attributes['href'] == 'b.xhtml#chapter'
    assert content['Chapter'].attributes['id'] == 'inside'
    assert content['↩'].attributes['href'] == '#' + content['1'].attributes['id']


@pytest.mark.parametrize('markup,diagnostic', [
    ('<aside id="n" role="doc-footnote">Note</aside><p id="n">Duplicate</p>', 'ambiguous'),
    ('<div>' * 270 + '<aside id="n" role="doc-footnote">Note</aside>' + '</div>' * 270, 'malformed'),
    ('<aside id="n" role="doc-footnote">Note', 'malformed'),
])
def test_external_notes_reject_invalid_targets(markup, diagnostic):
    book = make_book(markup)
    materialize_external_epub_notes(book)
    assert len(book.bodies[0].children) == 1
    assert any(diagnostic in message for message in book.diagnostics)


def test_external_notes_reject_normalized_resource_collision():
    book = make_book('<aside id="n" role="doc-footnote">Note</aside>',
                     {'./notes.xhtml': (XHTML, b'<html/>')})
    materialize_external_epub_notes(book)
    assert len(book.bodies[0].children) == 1
