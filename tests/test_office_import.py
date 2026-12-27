from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from einkxt_book_converter.conversion.dispatcher import convert_file
from einkxt_book_converter.importers.fb2 import import_fb2
from einkxt_book_converter.importers.office import import_docx, import_odt, import_rtf


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DC = "http://purl.org/dc/elements/1.1/"
OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"


def _docx_fixture(path: Path) -> None:
    document = f'''<?xml version="1.0" encoding="UTF-8"?>
<w:document xmlns:w="{W}"><w:body>
<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>DOCX heading</w:t></w:r></w:p>
<w:p><w:r><w:rPr><w:b/></w:rPr><w:t>DOCX body content</w:t></w:r></w:p>
</w:body></w:document>'''
    core = f'''<?xml version="1.0" encoding="UTF-8"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
 xmlns:dc="{DC}"><dc:title>DOCX fixture title</dc:title><dc:creator>Test Author</dc:creator></cp:coreProperties>'''
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", document)
        archive.writestr("docProps/core.xml", core)


def _odt_fixture(path: Path) -> None:
    content = f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="{OFFICE}" xmlns:text="{TEXT}" office:version="1.2">
 <office:body><office:text><text:h text:outline-level="1">ODT heading</text:h>
 <text:p>ODT body content</text:p></office:text></office:body></office:document-content>'''
    metadata = f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document-meta xmlns:office="{OFFICE}" xmlns:dc="{DC}" office:version="1.2">
 <office:meta><dc:title>ODT fixture title</dc:title><dc:creator>Test Author</dc:creator></office:meta>
</office:document-meta>'''
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("mimetype", "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
        archive.writestr("content.xml", content)
        archive.writestr("meta.xml", metadata)


def _book_text(book) -> str:
    return " ".join(node.text or "" for node in book.walk())


@pytest.mark.parametrize(
    ("extension", "create_fixture", "importer", "expected_title", "expected_heading", "expected_body"),
    [
        (".docx", _docx_fixture, import_docx, "DOCX fixture title", "DOCX heading", "DOCX body content"),
        (".odt", _odt_fixture, import_odt, "ODT fixture title", "ODT heading", "ODT body content"),
    ],
)
def test_office_import_preserves_title_author_headings_and_body(
    tmp_path: Path, extension, create_fixture, importer, expected_title, expected_heading, expected_body
):
    source = tmp_path / ("office-source" + extension)
    create_fixture(source)

    book = importer(source)

    assert book.metadata.title == expected_title
    assert book.metadata.authors == ["Test Author"]
    assert expected_heading in _book_text(book)
    assert expected_body in _book_text(book)
    assert any(node.tag == "h1" for node in book.walk())


def test_rtf_import_preserves_paragraphs_and_unicode_control_words(tmp_path: Path):
    source = tmp_path / "source.rtf"
    source.write_text(r"{\rtf1\ansi\deff0 First paragraph.\line continued on same paragraph.\par Second \u1055?aragraph.}", encoding="latin-1")

    book = import_rtf(source)
    text = _book_text(book)

    assert "First paragraph." in text
    assert "continued on same paragraph." in text
    assert "Second" in text
    assert "П" in text
    assert len([node for node in book.walk() if node.tag == "p"]) == 2


def test_docx_import_preserves_tab_and_line_break_controls(tmp_path: Path):
    source = tmp_path / "spacing.docx"
    document = f'''<?xml version="1.0" encoding="UTF-8"?>
<w:document xmlns:w="{W}"><w:body><w:p><w:r>
 <w:t>Before</w:t><w:tab/><w:t>After</w:t><w:br/><w:t>Next line</w:t><w:cr/><w:t>Last line</w:t>
</w:r></w:p></w:body></w:document>'''
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", document)

    book = import_docx(source)
    paragraph = next(node for node in book.walk() if node.tag == "p")
    assert [child.tag for child in paragraph.children] == [
        "span", "span", "span", "br", "span", "br", "span",
    ]
    assert [child.text for child in paragraph.children] == [
        "Before", "\t", "After", None, "Next line", None, "Last line",
    ]


@pytest.mark.parametrize(("extension", "create_fixture"), [
    (".docx", _docx_fixture),
    (".odt", _odt_fixture),
])

def test_office_documents_convert_natively_to_fb2(tmp_path: Path, extension, create_fixture):
    source = tmp_path / ("source" + extension)
    destination = tmp_path / "converted.fb2"
    create_fixture(source)

    convert_file(source, destination, clean=False, backend="native")
    converted = import_fb2(destination)

    assert destination.is_file()
    assert "body content" in _book_text(converted)
    assert "heading" in _book_text(converted)


def test_rtf_import_preserves_intentional_empty_paragraphs(tmp_path: Path):
    source = tmp_path / "spaced.rtf"
    source.write_text(
        r"{\rtf1\ansi First paragraph.\par\par Third paragraph.\par}",
        encoding="latin-1",
    )

    book = import_rtf(source)
    paragraphs = [node for node in book.walk() if node.tag == "p"]

    assert [node.text for node in paragraphs] == [
        "First paragraph.",
        "",
        "Third paragraph.",
    ]


def test_rtf_converts_natively_to_fb2_without_calibre(tmp_path: Path):
    source = tmp_path / "source.rtf"
    destination = tmp_path / "converted.fb2"
    source.write_text(r"{\rtf1\ansi First paragraph.\par Second paragraph.}", encoding="latin-1")

    convert_file(source, destination, clean=False, backend="native")
    converted = import_fb2(destination)

    assert "First paragraph." in _book_text(converted)
    assert "Second paragraph." in _book_text(converted)


def test_docx_import_preserves_bookmarks_and_internal_hyperlinks(tmp_path: Path):
    source = tmp_path / "linked.docx"
    document = f'''<?xml version="1.0" encoding="UTF-8"?>
<w:document xmlns:w="{W}"><w:body>
 <w:p><w:hyperlink w:anchor="target-bookmark"><w:r><w:t>Jump to target</w:t></w:r></w:hyperlink></w:p>
 <w:p><w:bookmarkStart w:id="0" w:name="target-bookmark"/>
  <w:r><w:t>Bookmarked target content</w:t></w:r><w:bookmarkEnd w:id="0"/></w:p>
</w:body></w:document>'''
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", document)

    book = import_docx(source)
    links = [node for node in book.walk() if node.tag == "a"]
    bookmarks = [node for node in book.walk() if node.attributes.get("id") == "target-bookmark"]

    assert any(node.attributes.get("href") == "#target-bookmark" for node in links)
    assert bookmarks


def test_odt_import_preserves_bookmark_start_and_internal_link(tmp_path: Path):
    source = tmp_path / "linked.odt"
    content = f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="{OFFICE}" xmlns:text="{TEXT}"
 xmlns:xlink="http://www.w3.org/1999/xlink" office:version="1.2">
 <office:body><office:text>
  <text:p><text:a xlink:href="#odt-target">Jump to ODT target</text:a></text:p>
  <text:p><text:bookmark-start text:name="odt-target"/>ODT bookmarked content
   <text:bookmark-end text:name="odt-target"/></text:p>
 </office:text></office:body></office:document-content>'''
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("mimetype", "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
        archive.writestr("content.xml", content)

    book = import_odt(source)
    links = [node for node in book.walk() if node.tag == "a"]
    bookmarks = [node for node in book.walk() if node.attributes.get("id") == "odt-target"]

    assert any(node.attributes.get("href") == "#odt-target" for node in links)
    assert bookmarks




def test_odt_import_maps_named_inline_styles_to_semantic_nodes(tmp_path: Path):
    source = tmp_path / "styled.odt"
    style_ns = "urn:oasis:names:tc:opendocument:xmlns:style:1.0"
    fo_ns = "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
    content = f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="{OFFICE}" xmlns:text="{TEXT}"
 xmlns:style="{style_ns}" xmlns:fo="{fo_ns}" office:version="1.2">
 <office:automatic-styles>
  <style:style style:name="BaseStrong" style:family="text">
   <style:text-properties fo:font-weight="bold"/>
  </style:style>
  <style:style style:name="StrongItalic" style:family="text" style:parent-style-name="BaseStrong">
   <style:text-properties fo:font-style="italic"/>
  </style:style>
 </office:automatic-styles>
 <office:body><office:text><text:p>Before <text:span text:style-name="StrongItalic">styled text</text:span> after.</text:p></office:text></office:body>
</office:document-content>'''
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("mimetype", "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
        archive.writestr("content.xml", content)

    book = import_odt(source)
    styled = next(node for node in book.walk() if node.text == "styled text")
    assert styled.tag == "span"
    assert any(node.tag == "strong" for node in book.walk())
    assert any(node.tag == "em" for node in book.walk())
    assert "styled text" in _book_text(book)


def test_odt_import_preserves_tab_and_line_break_controls(tmp_path: Path):
    source = tmp_path / "spacing.odt"
    content = f'''<?xml version="1.0" encoding="UTF-8"?>
<office:document-content xmlns:office="{OFFICE}" xmlns:text="{TEXT}" office:version="1.2">
 <office:body><office:text>
  <text:p>Before<text:tab/>After<text:line-break/>Next line</text:p>
 </office:text></office:body></office:document-content>'''
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("mimetype", "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
        archive.writestr("content.xml", content)

    book = import_odt(source)
    paragraph = next(node for node in book.walk() if node.tag == "p")
    assert paragraph.text == "Before"
    assert [child.tag for child in paragraph.children] == ["span", "br"]
    assert paragraph.children[0].text == "\t"
    assert paragraph.children[0].tail == "After"
    assert paragraph.children[1].tail == "Next line"


@pytest.mark.parametrize("extension,importer,member,markup", [
    ("docx", import_docx, "word/document.xml",
     f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>Body content</w:t></w:r></w:p></w:body></w:document>'),
    ("odt", import_odt, "content.xml",
     f'<office:document-content xmlns:office="{OFFICE}" xmlns:text="{TEXT}"><office:body><office:text><text:p>Body content</text:p></office:text></office:body></office:document-content>'),
])
def test_office_filename_title_is_metadata_only(tmp_path, extension, importer, member, markup):
    from einkxt_book_converter.exporters.pdf import export_pdf
    from einkxt_book_converter.exporters.text import render_text
    from pypdf import PdfReader

    source = tmp_path / f"private-filename.{extension}"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr(member, markup)
    book = importer(source)
    assert book.metadata.title == "private-filename"
    assert book.properties["title_inferred_from_filename"] is True
    assert "private-filename" not in render_text(book, markdown=True)
    target = tmp_path / "out.pdf"
    export_pdf(book, target)
    reader = PdfReader(target)
    assert reader.metadata.title == "private-filename"
    assert "private-filename" not in reader.pages[0].extract_text()
    assert "Body content" in reader.pages[0].extract_text()


def test_rtf_filename_title_is_marked_inferred(tmp_path):
    source = tmp_path / "private.rtf"
    source.write_text(r"{\rtf1\ansi Body content}", encoding="ascii")
    book = import_rtf(source)
    assert book.metadata.title == "private"
    assert book.properties["title_inferred_from_filename"] is True
