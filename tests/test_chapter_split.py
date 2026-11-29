from einkxt_book_converter.book_model import BookDocument, ContentNode
from einkxt_book_converter.engine.chapter_split import preview_chapter_splits, apply_chapter_splits


def section(title, text):
    return ContentNode(tag="section", children=[ContentNode(tag="title", children=[ContentNode(tag="p", text=title)]), ContentNode(tag="p", text=text)])


def test_preview_is_read_only_and_respects_existing_heading_boundaries():
    book = BookDocument(bodies=[ContentNode(tag="body", children=[
        ContentNode(tag="p", text="Preface"), section("Chapter 1", "a " * 800),
        section("Chapter 2", "b " * 800), section("Chapter 3", "c " * 800)
    ])])
    original_count = len(book.bodies[0].children)
    plan = preview_chapter_splits(book, target_kb=1)
    assert plan
    assert len(book.bodies) == 1
    assert len(book.bodies[0].children) == original_count
    assert plan[0].first_node_index == 0
    assert len(plan) == 3  # preface is attached to Chapter 1, not made a chapter
    assert plan[0].title == "Chapter 1"


def test_apply_splits_body_and_preserves_nodes_and_properties():
    first, second = section("Chapter One", "First"), section("Chapter Two", "Second")
    book = BookDocument(bodies=[ContentNode(tag="body", attributes={"id": "main"}, children=[first, second])],
                        properties={"custom": "keep"})
    split = apply_chapter_splits(book, target_kb=1)
    assert len(split.bodies) == 2
    assert split.bodies[0].attributes["id"] == "main"
    assert split.bodies[0].children[0] is first
    assert split.bodies[1].children[0] is second
    assert split.properties["custom"] == "keep"
    assert split.properties["chapter_split_applied"] is True
    assert len(book.bodies) == 1


def test_no_heading_boundaries_does_not_invent_splits():
    book = BookDocument(bodies=[ContentNode(tag="body", children=[ContentNode(tag="p", text="A"), ContentNode(tag="p", text="B")])])
    assert len(preview_chapter_splits(book, target_kb=1)) == 1
    assert len(apply_chapter_splits(book, target_kb=1).bodies) == 1


def test_conversion_option_splits_epub_at_heading_boundaries(tmp_path):
    import zipfile
    from einkxt_book_converter.conversion_options import ConversionOptions
    from einkxt_book_converter.engine.native import convert_native
    source = tmp_path / "chapters.fb2"
    source.write_text('''<?xml version="1.0" encoding="utf-8"?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">
<description><title-info><book-title>Split</book-title><lang>en</lang></title-info></description>
<body><section><title><p>Chapter A</p></title><p>A text.</p></section><section><title><p>Chapter B</p></title><p>B text.</p></section></body>
</FictionBook>''', encoding="utf-8")
    output = tmp_path / "split.epub"
    opts = ConversionOptions(split_chapters=True, split_target_kb=30)
    convert_native(source, output, clean=False, options=opts)
    with zipfile.ZipFile(output) as archive:
        opf = archive.read("OEBPS/content.opf").decode("utf-8")
        assert opf.count('media-type="application/xhtml+xml"') >= 3  # chapters plus nav
        assert "OEBPS/text/chapter-0002.xhtml" in archive.namelist()
    from einkxt_book_converter.importers.epub import import_epub
    assert len(import_epub(output).bodies) == 2


def test_epub_split_rewrites_cross_chapter_fragment_links(tmp_path):
    import zipfile
    from xml.etree import ElementTree as ET
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.book_model import BookMetadata

    book = BookDocument(metadata=BookMetadata(title="Cross chapter links", language="en"), bodies=[
        ContentNode(tag="body", children=[ContentNode(tag="p", children=[
            ContentNode(tag="a", text="See next chapter", attributes={"href": "#target-section"})
        ])]),
        ContentNode(tag="body", children=[ContentNode(tag="section", attributes={"id": "target-section"}, children=[
            ContentNode(tag="title", children=[ContentNode(tag="p", text="Target")]),
            ContentNode(tag="p", text="Destination")
        ])])
    ])
    output = tmp_path / "cross-links.epub"
    export_epub(book, output)
    with zipfile.ZipFile(output) as archive:
        chapter = ET.fromstring(archive.read("OEBPS/text/chapter-0001.xhtml"))
        ns = {"x": "http://www.w3.org/1999/xhtml"}
        link = chapter.find(".//x:a", ns)
        assert link is not None
        assert link.attrib["href"] == "chapter-0002.xhtml#target-section"
        target = ET.fromstring(archive.read("OEBPS/text/chapter-0002.xhtml"))
        assert target.find(".//*[@id='target-section']") is not None


def test_fb2_to_split_epub_keeps_cross_chapter_link_target(tmp_path):
    import zipfile
    from einkxt_book_converter.conversion_options import ConversionOptions
    from einkxt_book_converter.engine.native import convert_native

    source = tmp_path / "cross-chapter.fb2"
    source.write_text('''<?xml version="1.0" encoding="utf-8"?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">
<description><title-info><book-title>Cross links</book-title><lang>en</lang></title-info></description>
<body>
<section><title><p>Chapter One</p></title><p><a l:href="#chapter-two">Jump to chapter two</a></p></section>
<section id="chapter-two"><title><p>Chapter Two</p></title><p>Target content.</p></section>
</body></FictionBook>''', encoding="utf-8")
    output = tmp_path / "cross-chapter.epub"
    options = ConversionOptions(split_chapters=True, split_target_kb=20)
    convert_native(source, output, clean=False, options=options)
    with zipfile.ZipFile(output) as archive:
        chapter = archive.read("OEBPS/text/chapter-0001.xhtml").decode("utf-8")
        assert 'href="chapter-0002.xhtml#chapter-two"' in chapter
