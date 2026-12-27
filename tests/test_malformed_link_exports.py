import zipfile

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.docx import export_docx
from einkxt_book_converter.exporters.epub import export_epub
from einkxt_book_converter.exporters.kf8 import export_kf8
from einkxt_book_converter.exporters.odt import export_odt
from einkxt_book_converter.exporters.text import export_markdown
from einkxt_book_converter.importers.text import import_html


def test_malformed_links_do_not_abort_office_and_ebook_exports(tmp_path):
    book = BookDocument(metadata=BookMetadata(title="Links"), bodies=[
        ContentNode("body", children=[ContentNode("p", children=[
            ContentNode("a", text="Broken", attributes={"href": "http://[invalid"}),
            ContentNode("a", text="Valid", attributes={"href": "https://example.org/"}),
            ContentNode("img", attributes={"src": "http://[invalid", "alt": "Missing"}),
        ])])])
    for extension, writer in (("docx", export_docx), ("odt", export_odt),
                              ("epub", export_epub), ("azw3", export_kf8),
                              ("md", export_markdown)):
        target = tmp_path / ("book." + extension)
        writer(book, target)
        assert target.stat().st_size
    with zipfile.ZipFile(tmp_path / "book.docx") as archive:
        rels = archive.read("word/_rels/document.xml.rels")
        assert b"https://example.org/" in rels
        assert b"invalid" not in rels


def test_html_malformed_image_is_reported_without_reading_it(tmp_path):
    source = tmp_path / "book.html"
    source.write_text('<p>Text<img src="http://[invalid" alt="image"></p>', encoding="utf-8")
    book = import_html(source)
    assert any("malformed image URL" in message for message in book.diagnostics)


def test_html_keeps_passive_list_metadata_and_anchor_without_active_style(tmp_path):
    source = tmp_path / "book.html"
    source.write_text('<ol reversed type="i" onclick="bad()"><li id="point" '
                      'style="background:url(https://example.org/a)">Text</li>'
                      '<li style="list-style-type: none">No marker</li></ol>'
                      '<a name="legacy">Legacy</a>', encoding="utf-8")
    book = import_html(source)
    nodes = list(book.walk())
    ordered = next(node for node in nodes if node.tag == "ol")
    items = [node for node in nodes if node.tag == "li"]
    assert ordered.attributes == {"reversed": "", "type": "i"}
    assert items[0].attributes == {"id": "point"}
    assert items[1].attributes == {"style": "list-style-type: none"}
    assert next(node for node in nodes if node.tag == "a").attributes == {"name": "legacy"}
