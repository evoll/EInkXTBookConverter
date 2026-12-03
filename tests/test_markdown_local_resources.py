from pathlib import Path
import zipfile

from einkxt_book_converter.importers.text import import_markdown
from einkxt_book_converter.exporters.epub import export_epub
from einkxt_book_converter.exporters.text import export_markdown
from einkxt_book_converter.importers.epub import import_epub


# Construct a valid 1x1 RGB PNG without relying on external imaging packages.
import struct
import zlib

def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

PNG_1X1 = (
    b"\x89PNG\r\n\x1a\n"
    + _png_chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    + _png_chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00"))
    + _png_chunk(b"IEND", b"")
)


def _image_node(book):
    return next(node for node in book.walk() if node.tag.split('}')[-1] == 'img')


def test_relative_markdown_image_is_embedded_and_epub_roundtrips(tmp_path: Path):
    assets = tmp_path / 'assets'
    assets.mkdir()
    image = assets / 'cover image.png'
    image.write_bytes(PNG_1X1)
    source = tmp_path / 'book.md'
    source.write_text('![Cover](<assets/cover image.png> "Book cover")\n', encoding='utf-8')

    book = import_markdown(source)
    node = _image_node(book)
    assert node.attributes['src'] == 'assets/cover image.png'
    assert book.resources['assets/cover image.png'][1] == PNG_1X1
    assert node.attributes['title'] == 'Book cover'

    output = tmp_path / 'book.epub'
    export_epub(book, output)
    reopened = import_epub(output)
    reopened_node = _image_node(reopened)
    resource_key = reopened_node.attributes['src']
    assert resource_key in reopened.resources
    assert reopened.resources[resource_key][1] == PNG_1X1


def test_remote_markdown_image_is_not_downloaded_or_rewritten(tmp_path: Path):
    source = tmp_path / 'remote.md'
    source.write_text('![Remote](https://example.test/image.png)\n', encoding='utf-8')
    book = import_markdown(source)
    assert _image_node(book).attributes['src'] == 'https://example.test/image.png'
    assert not book.resources


def test_missing_local_markdown_image_is_reported_without_failing(tmp_path: Path):
    source = tmp_path / 'missing.md'
    source.write_text('![Missing](images/not-here.png)\n', encoding='utf-8')
    book = import_markdown(source)
    assert _image_node(book).attributes['src'] == 'images/not-here.png'
    assert any('Markdown image resource not found' in item for item in book.diagnostics)


def test_local_markdown_image_fragment_is_preserved(tmp_path: Path):
    assets = tmp_path / 'assets'
    assets.mkdir()
    (assets / 'icons.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg"/>', encoding='utf-8')
    source = tmp_path / 'icons.md'
    source.write_text('![Icon](assets/icons.svg#symbol)\n', encoding='utf-8')
    book = import_markdown(source)
    assert _image_node(book).attributes['src'] == 'assets/icons.svg#symbol'
    assert 'assets/icons.svg' in book.resources


def test_markdown_image_path_traversal_is_not_embedded(tmp_path: Path):
    outside = tmp_path / 'private.png'
    outside.write_bytes(PNG_1X1)
    source_dir = tmp_path / 'book'
    source_dir.mkdir()
    source = source_dir / 'book.md'
    source.write_text('![Private](../private.png)\n', encoding='utf-8')

    book = import_markdown(source)
    assert not book.resources
    assert _image_node(book).attributes['src'] == '../private.png'
    assert any('outside the source directory' in item for item in book.diagnostics)


def test_markdown_symlink_cannot_escape_resource_directory(tmp_path: Path):
    outside = tmp_path / 'outside.png'
    outside.write_bytes(PNG_1X1)
    source_dir = tmp_path / 'book'
    source_dir.mkdir()
    link = source_dir / 'linked.png'
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        import pytest
        pytest.skip('Symlink creation is not supported on this platform')
    source = source_dir / 'book.md'
    source.write_text('![Private](linked.png)\n', encoding='utf-8')

    book = import_markdown(source)
    assert not book.resources
    assert any('outside the source directory' in item for item in book.diagnostics)


def test_markdown_export_copies_linked_embedded_download_resource(tmp_path: Path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode

    payload = b"sample linked document"
    book = BookDocument(
        source_format="epub",
        bodies=[ContentNode("body", children=[ContentNode(
            "p", children=[ContentNode("a", text="Download", attributes={
                "href": "Documents/guide.pdf?download=1#page=2", "title": "Guide"
            })]
        )])],
        resources={"Documents/guide.pdf": ("application/pdf", payload)},
    )
    original_href = next(n for n in book.walk() if n.tag == "a").attributes["href"]
    output = tmp_path / "export.md"

    export_markdown(book, output)

    exported_href = next(n for n in book.walk() if n.tag == "a").attributes["href"]
    assert exported_href == original_href
    markdown = output.read_text(encoding="utf-8")
    assert "export_resources/guide.pdf?download=1#page=2" in markdown
    assert (tmp_path / "export_resources" / "guide.pdf").read_bytes() == payload


def test_markdown_export_does_not_copy_internal_xhtml_links(tmp_path: Path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode

    book = BookDocument(
        source_format="epub",
        bodies=[ContentNode("body", children=[ContentNode(
            "p", children=[ContentNode("a", text="Chapter", attributes={
                "href": "Text/chapter2.xhtml#section"
            })]
        )])],
        resources={"Text/chapter2.xhtml": ("application/xhtml+xml", b"<html/>")},
    )
    output = tmp_path / "export.md"
    export_markdown(book, output)

    assert "Text/chapter2.xhtml#section" in output.read_text(encoding="utf-8")
    assert not (tmp_path / "export_resources" / "chapter2.xhtml").exists()


def test_epub_markdown_export_maps_cross_chapter_links_and_fragment_ids(tmp_path: Path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode

    chapter_one = ContentNode("body", children=[
        ContentNode("h1", text="First chapter", attributes={"id": "intro"}),
        ContentNode("p", children=[ContentNode("a", text="Jump to section", attributes={
            "href": "../Text/chapter2.xhtml#details", "title": "Internal"
        })]),
        ContentNode("p", children=[ContentNode("a", text="Next chapter", attributes={
            "href": "../Text/chapter2.xhtml"
        })]),
    ])
    chapter_two = ContentNode("body", children=[
        ContentNode("h2", text="Details", attributes={"id": "details"}),
        ContentNode("p", children=[ContentNode("a", text="Back to intro", attributes={
            "href": "chapter1.xhtml#intro"
        })]),
        ContentNode("p", children=[ContentNode("a", text="Local fragment", attributes={
            "href": "#details"
        })]),
    ])
    book = BookDocument(
        source_format="epub",
        bodies=[chapter_one, chapter_two],
        properties={"epub_spine_files": ["Text/chapter1.xhtml", "Text/chapter2.xhtml"]},
    )
    output = tmp_path / "joined.md"

    export_markdown(book, output)

    markdown = output.read_text(encoding="utf-8")
    assert '<a id="epub-chapter-1"></a>' in markdown
    assert '<a id="epub-chapter-1--intro"></a>' in markdown
    assert '<a id="epub-chapter-2"></a>' in markdown
    assert '<a id="epub-chapter-2--details"></a>' in markdown
    assert "](<#epub-chapter-2--details> \"Internal\")" in markdown
    assert "](<#epub-chapter-2>)" in markdown
    assert "](<#epub-chapter-1--intro>)" in markdown
    assert "](<#epub-chapter-2--details>)" in markdown
    # Export operates on a copy: original IDs and EPUB-relative hrefs survive.
    assert next(n for n in book.walk() if n.tag == "h1").attributes["id"] == "intro"
    assert next(n for n in book.walk() if n.tag == "a").attributes["href"] == "../Text/chapter2.xhtml#details"


def test_epub_markdown_export_keeps_unmatched_and_external_links(tmp_path: Path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode

    body = ContentNode("body", children=[ContentNode("p", children=[
        ContentNode("a", text="External", attributes={"href": "https://example.test/a#b"}),
        ContentNode("a", text="Other file", attributes={"href": "appendix.xhtml#x"}),
        ContentNode("a", text="Pure anchor", attributes={"href": "#not-found"}),
    ])])
    book = BookDocument(
        source_format="epub", bodies=[body],
        properties={"epub_spine_files": ["Text/main.xhtml"]},
    )
    output = tmp_path / "links.md"
    export_markdown(book, output)
    markdown = output.read_text(encoding="utf-8")
    assert "https://example.test/a#b" in markdown
    assert "appendix.xhtml#x" in markdown
    assert "#not-found" in markdown


def test_real_epub_import_then_markdown_export_preserves_spine_navigation(tmp_path: Path):
    from einkxt_book_converter.exporters.text import export_markdown
    from einkxt_book_converter.importers.epub import import_epub

    source = tmp_path / "navigation.epub"
    container_xml = '''<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'''
    opf = '''<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:test:navigation</dc:identifier><dc:title>Navigation</dc:title><dc:language>en</dc:language></metadata><manifest><item id="one" href="Text/one.xhtml" media-type="application/xhtml+xml"/><item id="two" href="Text/two.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="one"/><itemref idref="two"/></spine></package>'''
    one = '''<html xmlns="http://www.w3.org/1999/xhtml"><body><h1 id="start">Start</h1><p><a href="two.xhtml#target">Go to target</a></p></body></html>'''
    two = '''<html xmlns="http://www.w3.org/1999/xhtml"><body><h2 id="target">Target</h2><p><a href="one.xhtml#start">Return</a></p></body></html>'''
    with zipfile.ZipFile(source, "w") as archive:
        info = zipfile.ZipInfo("mimetype")
        info.compress_type = zipfile.ZIP_STORED
        archive.writestr(info, "application/epub+zip")
        archive.writestr("META-INF/container.xml", container_xml)
        archive.writestr("OEBPS/content.opf", opf)
        archive.writestr("OEBPS/Text/one.xhtml", one)
        archive.writestr("OEBPS/Text/two.xhtml", two)

    imported = import_epub(source)
    assert imported.properties["epub_spine_files"] == ["Text/one.xhtml", "Text/two.xhtml"]
    output = tmp_path / "navigation.md"
    export_markdown(imported, output)
    markdown = output.read_text(encoding="utf-8")
    assert "Go to target" in markdown and "Return" in markdown
    assert "#epub-chapter-2--target" in markdown
    assert "#epub-chapter-1--start" in markdown


def test_local_markdown_download_link_is_embedded_and_epub_markdown_roundtrips(tmp_path: Path):
    documents = tmp_path / 'documents'
    documents.mkdir()
    payload = b'%PDF-1.4\nEInkXT linked resource test\n'
    (documents / 'manual.pdf').write_bytes(payload)
    source = tmp_path / 'book.md'
    source.write_text('[Download manual](<documents/manual.pdf?download=1#page=3> "PDF manual")\n', encoding='utf-8')

    imported = import_markdown(source)
    link = next(node for node in imported.walk() if node.tag == 'a')
    assert link.attributes['href'] == 'documents/manual.pdf?download=1#page=3'
    assert imported.resources['documents/manual.pdf'][1] == payload

    epub_path = tmp_path / 'book.epub'
    export_epub(imported, epub_path)
    reopened = import_epub(epub_path)
    link = next(node for node in reopened.walk() if node.tag.split('}')[-1] == 'a')
    resource_key = link.attributes['href'].split('?', 1)[0].split('#', 1)[0]
    assert resource_key in reopened.resources
    assert reopened.resources[resource_key][1] == payload
    assert link.attributes['href'].endswith('?download=1#page=3')

    markdown_path = tmp_path / 'reopened.md'
    export_markdown(reopened, markdown_path)
    markdown = markdown_path.read_text(encoding='utf-8')
    assert 'reopened_resources/manual.pdf?download=1#page=3' in markdown
    assert (tmp_path / 'reopened_resources' / 'manual.pdf').read_bytes() == payload


def test_markdown_link_resource_path_traversal_is_not_embedded(tmp_path: Path):
    outside = tmp_path / 'private.pdf'
    outside.write_bytes(b'private')
    source_dir = tmp_path / 'book'
    source_dir.mkdir()
    source = source_dir / 'book.md'
    source.write_text('[Private](../private.pdf)\n', encoding='utf-8')

    book = import_markdown(source)
    assert not book.resources
    assert any('linked resource is outside the source directory' in item for item in book.diagnostics)


def test_fb2_embedded_image_exports_to_markdown_resource_folder(tmp_path: Path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode

    payload = PNG_1X1
    book = BookDocument(
        source_format='fb2',
        bodies=[ContentNode('body', children=[ContentNode('p', children=[ContentNode(
            'image', attributes={'href': '#cover-image', 'alt': 'Cover'}
        )])])],
        resources={'cover-image': ('image/png', payload)},
    )
    output = tmp_path / 'fb2-export.md'
    export_markdown(book, output)

    markdown = output.read_text(encoding='utf-8')
    assert '![Cover](<fb2-export_resources/cover-image.png>)' in markdown
    assert (tmp_path / 'fb2-export_resources' / 'cover-image.png').read_bytes() == payload
    # The export is performed on a copy and does not mutate FB2 source nodes.
    source_image = next(node for node in book.walk() if node.tag == 'image')
    assert source_image.attributes['href'] == '#cover-image'


def test_local_markdown_link_symlink_cannot_escape_source_directory(tmp_path: Path):
    outside = tmp_path / 'outside.pdf'
    outside.write_bytes(b'outside')
    source_dir = tmp_path / 'source'
    source_dir.mkdir()
    link = source_dir / 'linked.pdf'
    try:
        link.symlink_to(outside)
    except (OSError, NotImplementedError):
        import pytest
        pytest.skip('Symlink creation is not supported on this platform')
    source = source_dir / 'book.md'
    source.write_text('[Private file](linked.pdf)\n', encoding='utf-8')

    book = import_markdown(source)
    assert not book.resources
    assert any('linked resource is outside the source directory' in item for item in book.diagnostics)


def test_external_markdown_download_link_is_not_fetched(tmp_path: Path):
    source = tmp_path / 'external-link.md'
    source.write_text('[Remote PDF](https://example.test/manual.pdf?download=1#page=2)\n', encoding='utf-8')
    book = import_markdown(source)
    link = next(node for node in book.walk() if node.tag == 'a')
    assert link.attributes['href'] == 'https://example.test/manual.pdf?download=1#page=2'
    assert not book.resources


def test_fb2_image_markdown_fb2_roundtrip_keeps_embedded_bytes(tmp_path: Path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.exporters.fb2 import export_fb2
    from einkxt_book_converter.importers.fb2 import import_fb2

    book = BookDocument(
        source_format='fb2',
        bodies=[ContentNode('body', children=[ContentNode('p', children=[ContentNode(
            'image', attributes={'href': '#cover-image', 'alt': 'Cover'}
        )])])],
        resources={'cover-image': ('image/png', PNG_1X1)},
    )
    first_md = tmp_path / 'first.md'
    export_markdown(book, first_md)
    first_md_book = import_markdown(first_md)
    first_fb2 = tmp_path / 'first.fb2'
    export_fb2(first_md_book, first_fb2)
    reopened = import_fb2(first_fb2)
    second_md = tmp_path / 'second.md'
    export_markdown(reopened, second_md)

    image_node = next(node for node in reopened.walk() if node.tag.endswith('image'))
    resource_id = image_node.attributes['href'].lstrip('#')
    assert reopened.resources[resource_id][1] == PNG_1X1
    assert '![Cover](<second_resources/' in second_md.read_text(encoding='utf-8')
    assert (tmp_path / 'second_resources' / 'einkxt-resource-1.png').read_bytes() == PNG_1X1
