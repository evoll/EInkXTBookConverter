from pathlib import Path
import zipfile

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.conversion_options import ConversionOptions
from einkxt_book_converter.engine.preservation import apply_preservation_options
from einkxt_book_converter.exporters.epub import export_epub


def test_metadata_policy_keeps_required_title_and_language():
    book = BookDocument(metadata=BookMetadata(
        title="A book", authors=["Author"], language="ru",
        identifiers=["urn:test"], subjects=["fiction"],
        description="Description", publisher="Publisher", date="2020",
        series="Series", series_index="2",
    ), properties={"epub_uid": "source-id", "epub_metadata_xml": ContentNode("metadata")})
    apply_preservation_options(book, ConversionOptions(preserve_metadata=False))
    assert book.metadata.title == "A book"
    assert book.metadata.language == "ru"
    assert not book.metadata.authors and not book.metadata.identifiers
    assert not book.metadata.subjects and not book.metadata.description
    assert not book.metadata.publisher and not book.metadata.date
    assert not book.metadata.series and not book.metadata.series_index
    assert "epub_uid" not in book.properties
    assert "epub_metadata_xml" not in book.properties


def test_styles_fonts_and_cover_are_removed_only_when_disabled():
    book = BookDocument(
        bodies=[ContentNode("p", attributes={"style": "color:red"})],
        cover_bytes=b"cover", cover_media_type="image/jpeg",
        resources={
            "styles/book.css": ("text/css", b"body{color:black}@font-face{font-family:x;src:url(fonts/a.woff2)}"),
            "fonts/a.woff2": ("font/woff2", b"font"),
            "images/picture.png": ("image/png", b"image"),
        },
        properties={"epub_manifest": [
            {"href": "images/picture.png", "properties": "cover-image"},
        ]},
    )
    apply_preservation_options(book, ConversionOptions(
        preserve_styles=False, embed_fonts=False, preserve_cover=False,
    ))
    assert "styles/book.css" not in book.resources
    assert "fonts/a.woff2" not in book.resources
    assert "images/picture.png" in book.resources
    assert book.cover_bytes is None and book.cover_media_type is None
    assert book.bodies[0].attributes == {}
    assert book.properties["epub_manifest"][0]["properties"] == ""


def test_font_resources_and_font_face_are_removed_when_not_embedded():
    book = BookDocument(resources={
        "styles/book.css": ("text/css", b"p{color:black}@font-face{font-family:x;src:url(fonts/a.woff2)}"),
        "fonts/a.woff2": ("font/woff2", b"font"),
    })
    apply_preservation_options(book, ConversionOptions(embed_fonts=False))
    assert "fonts/a.woff2" not in book.resources
    assert b"@font-face" not in book.resources["styles/book.css"][1]


def test_internal_links_can_be_removed_without_touching_external_or_footnote_links():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("a", text="chapter", attributes={"href": "chapter2.xhtml#part"}),
        ContentNode("a", text="fragment", attributes={"href": "#part"}),
        ContentNode("a", text="web", attributes={"href": "https://example.com"}),
        ContentNode("a", text="attachment", attributes={"href": "downloads/appendix.pdf"}),
        ContentNode("a", text="note", attributes={"href": "#note", "epub:type": "noteref"}),
    ])])
    apply_preservation_options(book, ConversionOptions(preserve_internal_links=False))
    links = book.bodies[0].children
    assert "href" not in links[0].attributes
    assert "href" not in links[1].attributes
    assert links[2].attributes["href"] == "https://example.com"
    assert links[3].attributes["href"] == "downloads/appendix.pdf"
    assert links[4].attributes["href"] == "#note"


def test_footnotes_are_removed_without_dangling_noteref_links():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("p", children=[
            ContentNode("a", text="1", attributes={"id": "ref1", "href": "#note1", "epub:type": "noteref"}),
            ContentNode("a", text="2", attributes={"href": "#note1"})
        ]),
        ContentNode("aside", text="Note text", attributes={"id": "note1", "epub:type": "footnote"}),
    ])])
    apply_preservation_options(book, ConversionOptions(preserve_footnotes=False))
    assert len(book.bodies[0].children) == 1
    ref = book.bodies[0].children[0].children[0]
    assert ref.tag == "span"
    assert ref.text == "1"
    assert "href" not in ref.attributes
    assert "id" not in ref.attributes
    untyped_ref = book.bodies[0].children[0].children[1]
    assert untyped_ref.tag == "span" and untyped_ref.text == "2"
    assert "href" not in untyped_ref.attributes


def test_epub_compression_option_keeps_mimetype_stored(tmp_path: Path):
    target = tmp_path / "compressed.epub"
    book = BookDocument(metadata=BookMetadata(title="Compression test"), bodies=[
        ContentNode("body", children=[ContentNode("h1", text="Chapter"), ContentNode("p", text="Text " * 100)])
    ])
    export_epub(book, target, compression="maximum")
    with zipfile.ZipFile(target) as archive:
        assert archive.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
        assert archive.getinfo("OEBPS/content.opf").compress_type == zipfile.ZIP_DEFLATED


def test_epub_cover_designation_obeys_preservation_option(tmp_path: Path):
    cover = b"cover-image-bytes"
    def make_book():
        return BookDocument(
            metadata=BookMetadata(title="Cover test"),
            cover_bytes=cover,
            cover_media_type="image/png",
            resources={"images/cover.png": ("image/png", cover)},
            bodies=[ContentNode("body", children=[ContentNode("p", text="Body")])],
        )

    preserved = tmp_path / "cover-preserved.epub"
    export_epub(make_book(), preserved)
    with zipfile.ZipFile(preserved) as archive:
        assert b"cover-image" in archive.read("OEBPS/content.opf")

    removed_book = make_book()
    apply_preservation_options(removed_book, ConversionOptions(preserve_cover=False))
    removed = tmp_path / "cover-removed.epub"
    export_epub(removed_book, removed)
    with zipfile.ZipFile(removed) as archive:
        assert b"cover-image" not in archive.read("OEBPS/content.opf")
