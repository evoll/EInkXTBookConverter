from pathlib import Path
import xml.etree.ElementTree as ET
from einkxt_book_converter.importers.fb2 import import_fb2
from einkxt_book_converter.exporters.fb2 import export_fb2
from einkxt_book_converter.engine.native import convert_native

FB2 = '{http://www.gribuser.ru/xml/fictionbook/2.0}'
def count(root, name):
    return sum(1 for el in root.iter() if el.tag.rsplit('}', 1)[-1] == name)

def test_fb2_roundtrip_keeps_semantic_structure(tmp_path):
    source = tmp_path / 'in.fb2'
    source.write_text(f'''<?xml version="1.0" encoding="utf-8"?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">
 <description><title-info><book-title>Test</book-title><lang>ru</lang></title-info></description>
 <body><section><title><p>Part One</p></title><section><title><p>Chapter 1</p></title><p>A <emphasis>styled</emphasis> paragraph.</p></section></section><section><title><p>Epilogue</p></title><p>End.</p></section></body>
 <binary id="cover" content-type="image/png">iVBORw0KGgo=</binary>
</FictionBook>''', encoding='utf-8')
    output = tmp_path / 'out.fb2'
    convert_native(source, output, clean=True)
    a, b = ET.parse(source).getroot(), ET.parse(output).getroot()
    for tag in ('section', 'title', 'p', 'emphasis', 'binary'):
        assert count(a, tag) == count(b, tag)

def test_native_fb2_roundtrip_original_user_book(tmp_path):
    # Optional integration test activated by EINKXT_FB2_FIXTURE environment variable.
    import os
    fixture = os.environ.get('EINKXT_FB2_FIXTURE')
    if not fixture: return
    source = Path(fixture)
    output = tmp_path / 'roundtrip.fb2'
    convert_native(source, output, clean=True)
    a, b = ET.parse(source).getroot(), ET.parse(output).getroot()
    for tag in ('body', 'section', 'title', 'subtitle', 'p', 'image', 'binary'):
        assert count(a, tag) == count(b, tag), f"Count changed for {tag}"



def test_native_convert_accepts_fbz_sources(tmp_path):
    from zipfile import ZipFile

    from einkxt_book_converter.conversion.dispatcher import convert_file

    source = tmp_path / "input.fbz"
    with ZipFile(source, "w") as archive:
        archive.writestr(
            "book.fb2",
            '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
            '<description><title-info><book-title>Archive title</book-title>'
            '<lang>en</lang></title-info></description>'
            '<body><section><p>Archived chapter.</p></section></body></FictionBook>',
        )
    destination = tmp_path / "output.fb2"
    convert_file(source, destination)
    restored = import_fb2(destination)
    assert restored.metadata.title == "Archive title"
    assert any(node.text == "Archived chapter." for node in restored.walk())


def test_native_epub2_cover_uses_the_manifest_id_and_can_be_removed(tmp_path):
    from zipfile import ZipFile

    from einkxt_book_converter.conversion.dispatcher import convert_file
    from einkxt_book_converter.conversion_options import ConversionOptions
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.epub import import_epub
    from einkxt_book_converter.importers.text import import_txt

    text = tmp_path / "source.txt"
    text.write_text("Cover metadata", encoding="utf-8")
    book = import_txt(text)
    book.cover_media_type = "image/png"
    book.cover_bytes = b"standalone cover data"
    book.resources["images/cover.png"] = ("image/png", b"unrelated interior image")
    source = tmp_path / "source.epub"
    export_epub(book, source, version="2.0")
    restored = import_epub(source)
    assert restored.cover_bytes == book.cover_bytes
    assert restored.resources["images/cover.png"][1] == b"unrelated interior image"
    with ZipFile(source) as archive:
        opf = ET.fromstring(archive.read("OEBPS/content.opf"))
        cover_meta = opf.find(".//{*}meta[@name='cover']")
        assert cover_meta is not None
        cover = opf.find(f".//{{*}}item[@id='{cover_meta.get('content')}']")
        assert cover is not None and cover.get("href") != "images/cover.png"

    without_cover = tmp_path / "without-cover.epub"
    options = ConversionOptions(preserve_cover=False, output_version="epub2")
    convert_file(source, without_cover, options=options)
    result = import_epub(without_cover)
    assert result.cover_bytes is None
    assert result.properties["epub_version"] == "2.0"


def test_native_fb2_epub_fb2_roundtrip(tmp_path):
    source = tmp_path / "input.fb2"
    source.write_text(f"""<?xml version='1.0' encoding='utf-8'?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:xlink="http://www.w3.org/1999/xlink">
<description><title-info><book-title>Test book</book-title><lang>ru</lang></title-info></description>
<body><section><title><p>Chapter 1</p></title><p>First <emphasis>styled <strong>nested</strong> inline tail</emphasis> paragraph, then <a xlink:href="https://example.org/a?x=1&amp;y=2">linked text</a> end.</p><image href="#cover" /></section><section><title><p>Chapter 2</p></title><p>Second.</p></section></body>
<binary id="cover" content-type="image/png">iVBORw0KGgo=</binary>
</FictionBook>""", encoding="utf-8")
    epub = tmp_path / "roundtrip.epub"
    result = tmp_path / "roundtrip.fb2"
    convert_native(source, epub, clean=False)
    assert epub.is_file()
    convert_native(epub, result, clean=False)
    original_root, result_root = ET.parse(source).getroot(), ET.parse(result).getroot()
    for tag in ("body", "section", "title", "p", "emphasis"):
        assert count(original_root, tag) == count(result_root, tag)
    assert "First styled nested inline tail paragraph, then linked text end." in "".join(result_root.itertext())
    original_mixed = next(node for node in original_root.iter() if node.tag.endswith("p") and "First " in "".join(node.itertext()))
    restored_mixed = next(node for node in result_root.iter() if node.tag.endswith("p") and "First " in "".join(node.itertext()))
    def ordered_text(node):
        value = node.text or ""
        for child in node:
            value += ordered_text(child)
            value += child.tail or ""
        return value
    assert ordered_text(original_mixed) == "First styled nested inline tail paragraph, then linked text end."
    assert ordered_text(restored_mixed) == ordered_text(original_mixed)
    assert count(original_root, "image") == count(result_root, "image") == 1
    assert count(original_root, "binary") == count(result_root, "binary") == 1


def test_native_epub2_package_and_navigation(tmp_path):
    import zipfile
    source = tmp_path / "book.fb2"
    source.write_text("""<?xml version='1.0' encoding='utf-8'?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"><description><title-info><book-title>EPUB2 test</book-title><lang>en</lang></title-info></description><body><section><title><p>First chapter</p></title><p>Text.</p></section></body></FictionBook>""", encoding="utf-8")
    output = tmp_path / "book.epub2"
    convert_native(source, output, clean=False)
    with zipfile.ZipFile(output) as zf:
        assert zf.namelist()[0] == "mimetype"
        assert zf.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
        opf = zf.read("OEBPS/content.opf").decode("utf-8")
        ncx = zf.read("OEBPS/toc.ncx").decode("utf-8")
        assert 'version="2.0"' in opf
        assert "First chapter" in ncx
        assert "text/chapter-0001.xhtml#" in ncx
        assert "OEBPS/text/chapter-0001.xhtml" in zf.namelist()


def test_cleanup_report_counts_and_resource_warning():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.engine.cleanup import clean_book
    book = BookDocument(source_format='fb2', bodies=[ContentNode(tag='body', children=[
        ContentNode(tag='section', children=[
            ContentNode(tag='p', children=[ContentNode(tag='style')]),
            ContentNode(tag='image', attributes={'{http://www.w3.org/1999/xlink}href': '#missing'}),
        ])
    ])])
    report = clean_book(book)
    assert report.changes == ['Removed empty inline element: style']
    assert report.node_counts_before['style'] == 1
    assert 'style' not in report.node_counts_after
    assert report.broken_resource_refs == ['#missing']


def test_epub3_navigation_preserves_nested_fb2_sections(tmp_path):
    import zipfile
    from xml.etree import ElementTree as ET
    source = tmp_path / 'nested.fb2'
    source.write_text('''<?xml version="1.0" encoding="utf-8"?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">
<description><title-info><book-title>Nested</book-title><lang>ru</lang></title-info></description>
<body><section><title><p>Part</p></title><section><title><p>Chapter</p></title><section><title><p>Scene</p></title><p>Text</p></section></section></section><section><title><p>Afterword</p></title></section></body>
</FictionBook>''', encoding='utf-8')
    output = tmp_path / 'nested.epub'
    convert_native(source, output, clean=False)
    with zipfile.ZipFile(output) as zf:
        nav = ET.fromstring(zf.read('OEBPS/nav.xhtml'))
        ns = {'x': 'http://www.w3.org/1999/xhtml'}
        ol = nav.find('.//x:nav[x:ol]/x:ol', ns)
        assert ol is not None
        # Part contains Chapter, which contains Scene; Afterword is a sibling.
        first_li = ol.find('x:li', ns)
        assert first_li is not None
        assert first_li.find('x:ol/x:li/x:ol/x:li', ns) is not None
        assert len(ol.findall('x:li', ns)) == 2


def test_epub_export_preserves_multiple_spine_documents_and_linear_flag(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.epub import import_epub

    book = BookDocument(metadata=BookMetadata(title="Spine chapters", language="en"), bodies=[
        ContentNode(tag="body", children=[ContentNode(tag="section", children=[
            ContentNode(tag="h1", text="Chapter One", attributes={"id": "ch-one"}),
            ContentNode(tag="p", text="First body")])]),
        ContentNode(tag="body", children=[ContentNode(tag="section", children=[
            ContentNode(tag="h1", text="Chapter Two", attributes={"id": "ch-two"}),
            ContentNode(tag="p", text="Second body")])])
    ], properties={"epub_spine_attributes": {"page-progression-direction": "rtl"}, "epub_spine_items": [
        {"itemref_attributes": {"idref": "old1"}, "manifest_properties": "mathml"},
        {"itemref_attributes": {"idref": "old2", "linear": "no"}, "manifest_properties": "scripted"}
    ]})
    output = tmp_path / "multi.epub"
    export_epub(book, output, version="3.0")
    with zipfile.ZipFile(output) as zf:
        names = set(zf.namelist())
        assert "OEBPS/text/chapter-0001.xhtml" in names
        assert "OEBPS/text/chapter-0002.xhtml" in names
        opf = ET.fromstring(zf.read("OEBPS/content.opf"))
        ns = {"opf": "http://www.idpf.org/2007/opf"}
        items = opf.findall("opf:manifest/opf:item", ns)
        content_items = [i for i in items if i.attrib.get("media-type") == "application/xhtml+xml" and i.attrib.get("id", "").startswith("content-")]
        assert len(content_items) == 2
        assert content_items[0].attrib["properties"] == "mathml"
        assert content_items[1].attrib["properties"] == "scripted"
        spine = opf.find("opf:spine", ns)
        assert spine.attrib["page-progression-direction"] == "rtl"
        refs = opf.findall("opf:spine/opf:itemref", ns)
        assert len(refs) == 2 and refs[1].attrib.get("linear") == "no"
        nav = zf.read("OEBPS/nav.xhtml").decode("utf-8")
        assert "chapter-0001.xhtml#ch-one" in nav
        assert "chapter-0002.xhtml#ch-two" in nav
    imported = import_epub(output)
    assert len(imported.bodies) == 2
    assert any(node.text == "Chapter One" for node in imported.walk())
    assert imported.properties["epub_spine_items"][1]["itemref_attributes"].get("linear") == "no"


def test_fb2_poetry_and_empty_line_semantics_survive_epub_roundtrip(tmp_path):
    source = tmp_path / "poetry.fb2"
    epub = tmp_path / "poetry.epub"
    restored = tmp_path / "poetry-restored.fb2"
    source.write_text("""<?xml version="1.0" encoding="utf-8"?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">
  <description><title-info><book-title>Poetry fidelity</book-title><lang>en</lang></title-info></description>
  <body><section>
    <title><p>Chapter</p></title>
    <subtitle><p>Subtitle</p></subtitle>
    <poem><stanza><v>First verse</v><v>Second verse</v></stanza>
      <text-author>Poet</text-author><date>2024</date>
    </poem>
    <empty-line/>
    <p>After the blank line.</p>
  </section></body>
</FictionBook>""", encoding="utf-8")

    convert_native(source, epub, clean=False)
    convert_native(epub, restored, clean=False)
    original_root = ET.parse(source).getroot()
    restored_root = ET.parse(restored).getroot()

    original_body = next(node for node in original_root if node.tag.endswith("body"))
    restored_body = next(node for node in restored_root if node.tag.endswith("body"))
    for tag in ("title", "subtitle", "poem", "stanza", "v",
                 "text-author", "date", "empty-line"):
        # The exporter now emits a required document-info/date in addition
        # to any book-body date; compare FB2 content semantics only.
        assert count(original_body, tag) == count(restored_body, tag), tag

    text = "".join(restored_root.itertext())
    assert "First verse" in text
    assert "Second verse" in text
    assert text.index("First verse") < text.index("Second verse") < text.index("After the blank line.")



def test_fb2_empty_line_preserves_following_mixed_content_tail(tmp_path):
    source = tmp_path / "empty-line-tail.fb2"
    output = tmp_path / "empty-line-tail-roundtrip.fb2"
    source.write_text("""<?xml version="1.0" encoding="utf-8"?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">
  <description><title-info><book-title>Empty line tail</book-title><lang>en</lang></title-info></description>
  <body><section><p>Before</p><empty-line/>Tail text <emphasis>styled</emphasis> after the empty line.</section></body>
</FictionBook>""", encoding="utf-8")

    convert_native(source, output, clean=False)
    original_root = ET.parse(source).getroot()
    restored_root = ET.parse(output).getroot()
    original_empty = next(node for node in original_root.iter() if node.tag.endswith("empty-line"))
    restored_empty = next(node for node in restored_root.iter() if node.tag.endswith("empty-line"))
    assert original_empty.tail == restored_empty.tail == "Tail text "
    original_section = next(node for node in original_root.iter() if node.tag.endswith("section"))
    restored_section = next(node for node in restored_root.iter() if node.tag.endswith("section"))

    def ordered_text(node):
        value = node.text or ""
        for child in node:
            value += ordered_text(child)
            value += child.tail or ""
        return value

    assert ordered_text(original_section) == "BeforeTail text styled after the empty line."
    assert ordered_text(restored_section) == ordered_text(original_section)



def test_fb2_epub_roundtrip_restores_xlink_href_namespace(tmp_path):
    source = tmp_path / "xlink-source.fb2"
    epub = tmp_path / "xlink.epub"
    restored = tmp_path / "xlink-restored.fb2"
    source.write_text("""<?xml version="1.0" encoding="utf-8"?>
<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"
            xmlns:xlink="http://www.w3.org/1999/xlink">
  <description><title-info><book-title>XLink semantics</book-title><lang>en</lang></title-info></description>
  <body><section><p><a xlink:href="https://example.org/book?part=1&amp;ref=cover">External link</a></p>
    <image xlink:href="#pic"/></section></body>
  <binary id="pic" content-type="image/png">iVBORw0KGgo=</binary>
</FictionBook>""", encoding="utf-8")

    convert_native(source, epub, clean=False)
    convert_native(epub, restored, clean=False)
    restored_root = ET.parse(restored).getroot()
    xlink_href = "{http://www.w3.org/1999/xlink}href"
    anchor = next(node for node in restored_root.iter() if node.tag.endswith("a"))
    image = next(node for node in restored_root.iter() if node.tag.endswith("image"))
    assert anchor.attrib[xlink_href] == "https://example.org/book?part=1&ref=cover"
    assert image.attrib[xlink_href] == "#pic"
    assert "href" not in anchor.attrib and "href" not in image.attrib


def test_epub_export_preserves_direct_body_text_before_children(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.epub import import_epub

    book = BookDocument(
        metadata=BookMetadata(title="Mixed body content", language="en"),
        bodies=[ContentNode("body", text="Opening text ", children=[
            ContentNode("p", text="Following paragraph")
        ])],
    )
    output = tmp_path / "mixed-body.epub"
    export_epub(book, output)
    imported = import_epub(output)

    def text_in_order(node):
        result = node.text or ""
        for child in node.children:
            result += text_in_order(child)
            result += child.tail or ""
        return result

    body_text = text_in_order(imported.bodies[0])
    # Direct XHTML body text is promoted to a paragraph, but its character
    # content and order must remain identical across export/import.
    assert body_text == "Opening text Following paragraph"
    assert body_text.index("Opening text") < body_text.index("Following paragraph")



def test_epub_export_preserves_expanded_epub_type_attribute(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub

    ops_type = "{http://www.idpf.org/2007/ops}type"
    book = BookDocument(
        metadata=BookMetadata(title="EPUB semantics", language="en"),
        bodies=[ContentNode("body", children=[ContentNode(
            "section", children=[ContentNode("p", text="Text", attributes={ops_type: "chapter"})]
        )])],
    )
    output = tmp_path / "ops-type.epub"
    export_epub(book, output)
    with zipfile.ZipFile(output) as zf:
        chapter = ET.fromstring(zf.read("OEBPS/text/chapter-0001.xhtml"))
    paragraph = next(node for node in chapter.iter() if node.tag.endswith("p"))
    assert paragraph.attrib[ops_type] == "chapter"
    assert "type" not in paragraph.attrib



def test_epub_export_retains_package_extensions_and_metadata(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub

    opf_ns = "http://www.idpf.org/2007/opf"
    book = BookDocument(
        metadata=BookMetadata(title="Metadata retention", language="en", identifiers=["urn:alternate", "urn:source:book"]),
        bodies=[ContentNode("body", children=[ContentNode("p", text="Text")])],
        properties={
            "epub_package_attributes": {"prefix": "rendition: http://www.idpf.org/vocab/rendition/#"},
            "epub_metadata_attributes": {"id": "metadata-main"},
            "epub_uid": "pub-id",
            "epub_metadata_xml": ContentNode(
                tag=f"{{{opf_ns}}}metadata",
                attributes={"id": "metadata-main"},
                children=[
                ContentNode(tag=f"{{{opf_ns}}}identifier", text="urn:alternate", attributes={"id": "alt-id"}),
                ContentNode(tag=f"{{{opf_ns}}}identifier", text="urn:source:book", attributes={"id": "pub-id"}),
                ContentNode(tag=f"{{{opf_ns}}}creator", text="Additional Creator", attributes={"id": "creator-extra"}),
                ContentNode(
                    tag=f"{{{opf_ns}}}meta",
                    text="pre-paginated",
                    attributes={"property": "rendition:layout"},
                ),
                ContentNode(
                    tag=f"{{{opf_ns}}}meta",
                    text="aut",
                    attributes={"property": "role", "refines": "#pub-id", "scheme": "marc:relators"},
                ),
                ContentNode(
                    tag=f"{{{opf_ns}}}meta",
                    text="2000-01-01T00:00:00Z",
                    attributes={"property": "dcterms:modified"},
                ),
            ],
            ),
        },
    )
    output = tmp_path / "metadata-extensions.epub"
    export_epub(book, output)
    with zipfile.ZipFile(output) as zf:
        opf = ET.fromstring(zf.read("OEBPS/content.opf"))
    package = opf
    metadata = next(node for node in opf if node.tag.endswith("metadata"))
    retained = next(node for node in metadata if node.tag.endswith("meta") and node.attrib.get("property") == "rendition:layout")
    assert package.attrib["prefix"].startswith("rendition:")
    assert package.attrib["unique-identifier"] == "pub-id"
    assert metadata.attrib["id"] == "metadata-main"
    assert retained.text == "pre-paginated"
    from einkxt_book_converter.importers.epub import import_epub
    imported = import_epub(output)
    assert imported.properties["epub_package_attributes"]["prefix"].startswith("rendition:")
    assert imported.properties["epub_metadata_attributes"]["id"] == "metadata-main"
    imported_metadata = imported.properties["epub_metadata_xml"]
    assert imported_metadata.attributes["id"] == "metadata-main"
    assert imported.properties["epub_uid"] == "pub-id"
    roundtrip = tmp_path / "metadata-roundtrip.epub"
    export_epub(imported, roundtrip)
    with zipfile.ZipFile(roundtrip) as zf:
        roundtrip_opf = ET.fromstring(zf.read("OEBPS/content.opf"))
    assert roundtrip_opf.attrib["unique-identifier"] == "pub-id"
    roundtrip_metadata = next(node for node in roundtrip_opf if node.tag.endswith("metadata"))
    assert any(node.tag.endswith("identifier") and node.attrib.get("id") == "alt-id" and node.text == "urn:alternate"
               for node in roundtrip_metadata)
    source_identifier = next(node for node in metadata if node.tag.endswith("identifier"))
    role = next(node for node in metadata if node.attrib.get("property") == "role")
    assert source_identifier.attrib["id"] == "pub-id"
    alternate_identifier = next(node for node in metadata if node.tag.endswith("identifier") and node.attrib.get("id") == "alt-id")
    assert alternate_identifier.text == "urn:alternate"
    extra_creator = next(node for node in metadata if node.tag.endswith("creator"))
    assert extra_creator.text == "Additional Creator"
    assert extra_creator.attrib["id"] == "creator-extra"
    assert role.attrib["refines"] == "#pub-id"
    modified = [node for node in metadata if node.attrib.get("property") == "dcterms:modified"]
    assert len(modified) == 1
    epub2_output = tmp_path / "metadata-extensions.epub2"
    export_epub(book, epub2_output, version="2.0")
    with zipfile.ZipFile(epub2_output) as zf:
        opf2 = ET.fromstring(zf.read("OEBPS/content.opf"))
    metadata2 = next(node for node in opf2 if node.tag.endswith("metadata"))
    assert "prefix" not in opf2.attrib
    assert all("property" not in node.attrib and "refines" not in node.attrib
               for node in metadata2 if node.tag.endswith("meta"))



def test_epub_toc_labels_and_hierarchy_survive_import_export(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.epub import import_epub

    book = BookDocument(
        metadata=BookMetadata(title="TOC fidelity", language="en"),
        bodies=[
            ContentNode("body", children=[ContentNode("section", children=[
                ContentNode("p", text="Part body", attributes={"id": "part-anchor"})])]),
            ContentNode("body", children=[ContentNode("section", children=[
                ContentNode("p", text="Chapter body", attributes={"id": "chapter-anchor"})])]),
        ],
        properties={
            "epub_dir": "OEBPS",
            "epub_spine_files": ["text/source-part.xhtml", "text/source-chapter.xhtml"],
            "epub_spine_items": [{"itemref_attributes": {}}, {"itemref_attributes": {}}],
            "epub_toc_entries": [
                {"href": "text/source-part.xhtml#%70art-anchor", "label": "Editorial Part Label", "level": 1},
                {"href": "text/source-chapter.xhtml#chapter-anchor", "label": "Custom Chapter Label", "level": 2},
            ],
        },
    )
    first = tmp_path / "toc-first.epub"
    second = tmp_path / "toc-second.epub"
    export_epub(book, first)
    imported = import_epub(first)
    assert [entry["label"] for entry in imported.properties["epub_toc_entries"]] == [
        "Editorial Part Label", "Custom Chapter Label"
    ]
    assert [entry["level"] for entry in imported.properties["epub_toc_entries"]] == [1, 2]
    export_epub(imported, second)
    with zipfile.ZipFile(second) as zf:
        nav = ET.fromstring(zf.read("OEBPS/nav.xhtml"))
    toc_nav = next(node for node in nav.iter() if node.tag.endswith("nav") and node.attrib.get("{http://www.idpf.org/2007/ops}type") == "toc")
    links = [node for node in toc_nav.iter() if node.tag.endswith("a")]
    labels = ["".join(link.itertext()) for link in links]
    hrefs = [link.attrib["href"] for link in links]
    assert labels == ["Editorial Part Label", "Custom Chapter Label"]
    assert hrefs == ["text/chapter-0001.xhtml#part-anchor", "text/chapter-0002.xhtml#chapter-anchor"]
    ncx_output = tmp_path / "toc-ncx.epub2"
    export_epub(imported, ncx_output, version="2.0")
    ncx_imported = import_epub(ncx_output)
    assert [entry["label"] for entry in ncx_imported.properties["epub_toc_entries"]] == [
        "Editorial Part Label", "Custom Chapter Label"
    ]
    assert [entry["level"] for entry in ncx_imported.properties["epub_toc_entries"]] == [1, 2]



def test_epub3_landmarks_and_page_list_survive_roundtrip(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.epub import import_epub

    book = BookDocument(
        metadata=BookMetadata(title="Auxiliary navigation", language="en"),
        bodies=[
            ContentNode("body", children=[ContentNode("p", text="First page", attributes={"id": "page-one"})]),
            ContentNode("body", children=[ContentNode("p", text="Main text", attributes={"id": "main-start"})]),
        ],
        resources={
            "pages/front.xhtml": (
                "application/xhtml+xml",
                b"<html xmlns='http://www.w3.org/1999/xhtml'><body><p id='front-page'>Front</p></body></html>",
            ),
        },
        properties={
            "epub_dir": "OEBPS",
            "epub_spine_files": ["text/source-page.xhtml", "text/source-main.xhtml"],
            "epub_spine_items": [{"itemref_attributes": {}}, {"itemref_attributes": {}}],
            "epub_nav_aux_entries": {
                "landmarks": [
                    {"href": "text/source-main.xhtml#main-start", "label": "Start Reading", "type": "bodymatter"},
                ],
                "page-list": [
                    {"href": "text/source-page.xhtml#page-one", "label": "1", "type": "pagebreak"},
                    {"href": "text/source-main.xhtml#main-start", "label": "2", "type": "pagebreak"},
                    {"href": "pages/front.xhtml#front-page", "label": "3", "type": "pagebreak"},
                ],
            },
        },
    )
    first = tmp_path / "aux-nav-first.epub"
    second = tmp_path / "aux-nav-second.epub"
    export_epub(book, first)
    imported = import_epub(first)
    imported_aux = imported.properties["epub_nav_aux_entries"]
    assert [entry["label"] for entry in imported_aux["landmarks"]] == ["Start Reading"]
    assert [entry["type"] for entry in imported_aux["landmarks"]] == ["bodymatter"]
    assert [entry["label"] for entry in imported_aux["page-list"]] == ["1", "2", "3"]
    assert [entry["type"] for entry in imported_aux["page-list"]] == ["pagebreak", "pagebreak", "pagebreak"]
    # The exporter intentionally regenerates spine filenames; auxiliary nav
    # targets must follow the generated chapter documents and retain fragments.
    assert [entry["href"] for entry in imported_aux["page-list"]] == [
        "text/chapter-0001.xhtml#page-one", "text/chapter-0002.xhtml#main-start", "pages/front.xhtml#front-page"
    ]
    export_epub(imported, second)
    with zipfile.ZipFile(second) as zf:
        nav = ET.fromstring(zf.read("OEBPS/nav.xhtml"))
    ns = "{http://www.idpf.org/2007/ops}"
    landmarks = next(node for node in nav.iter() if node.tag.endswith("nav") and "landmarks" in node.attrib.get(ns + "type", "").split())
    pages = next(node for node in nav.iter() if node.tag.endswith("nav") and "page-list" in node.attrib.get(ns + "type", "").split())
    landmark = next(node for node in landmarks.iter() if node.tag.endswith("a"))
    page_links = [node for node in pages.iter() if node.tag.endswith("a")]
    assert landmark.text == "Start Reading"
    assert landmark.attrib[ns + "type"] == "bodymatter"
    assert landmark.attrib["href"] == "text/chapter-0002.xhtml#main-start"
    assert [link.text for link in page_links] == ["1", "2", "3"]
    assert [link.attrib[ns + "type"] for link in page_links] == ["pagebreak", "pagebreak", "pagebreak"]
    assert [link.attrib["href"] for link in page_links] == [
        "text/chapter-0001.xhtml#page-one", "text/chapter-0002.xhtml#main-start", "pages/front.xhtml#front-page"
    ]
    # EPUB 3 page-list entries are represented by NCX pageTarget nodes in EPUB 2.
    epub2_output = tmp_path / "aux-nav-ncx.epub2"
    export_epub(imported, epub2_output, version="2.0")
    with zipfile.ZipFile(epub2_output) as zf:
        ncx = ET.fromstring(zf.read("OEBPS/toc.ncx"))
    page_targets = [node for node in ncx.iter() if node.tag.endswith("pageTarget")]
    assert [node.attrib["value"] for node in page_targets] == ["1", "2", "3"]
    assert [node.attrib["type"] for node in page_targets] == ["pagebreak", "pagebreak", "pagebreak"]
    page_contents = [next(child for child in node if child.tag.endswith("content")) for node in page_targets]
    assert [node.attrib["src"] for node in page_contents] == [
        "text/chapter-0001.xhtml#page-one", "text/chapter-0002.xhtml#main-start", "pages/front.xhtml#front-page"
    ]


def test_epub2_ncx_page_list_survives_roundtrip(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.epub import import_epub

    book = BookDocument(
        metadata=BookMetadata(title="NCX page list", language="en"),
        bodies=[ContentNode("body", children=[ContentNode("p", text="Page content", attributes={"id": "p1"})])],
        properties={
            "epub_dir": "OEBPS",
            "epub_spine_files": ["text/source.xhtml"],
            "epub_spine_items": [{"itemref_attributes": {}}],
            "epub_nav_aux_entries": {
                "landmarks": [],
                "page-list": [{"href": "text/source.xhtml#p1", "label": "1", "type": "normal"}],
            },
        },
    )
    output = tmp_path / "ncx-page-list.epub2"
    export_epub(book, output, version="2.0")
    with zipfile.ZipFile(output) as zf:
        ncx = ET.fromstring(zf.read("OEBPS/toc.ncx"))
    page_target = next(node for node in ncx.iter() if node.tag.endswith("pageTarget"))
    assert page_target.attrib["type"] == "normal"
    assert page_target.attrib["value"] == "1"
    imported = import_epub(output)
    page_entries = imported.properties["epub_nav_aux_entries"]["page-list"]
    assert [entry["label"] for entry in page_entries] == ["1"]
    assert [entry["type"] for entry in page_entries] == ["normal"]
    epub3_output = tmp_path / "ncx-page-list.epub3"
    export_epub(imported, epub3_output, version="3.0")
    with zipfile.ZipFile(epub3_output) as zf:
        nav = ET.fromstring(zf.read("OEBPS/nav.xhtml"))
    ns = "{http://www.idpf.org/2007/ops}"
    page_nav = next(node for node in nav.iter() if node.tag.endswith("nav") and "page-list" in node.attrib.get(ns + "type", "").split())
    page_link = next(node for node in page_nav.iter() if node.tag.endswith("a"))
    assert page_link.text == "1"
    assert page_link.attrib[ns + "type"] == "normal"
    assert page_link.attrib["href"] == "text/chapter-0001.xhtml#p1"


def test_epub2_guide_and_epub3_landmarks_roundtrip(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.epub import import_epub

    book = BookDocument(
        metadata=BookMetadata(title="Guide landmarks", language="en"),
        bodies=[ContentNode("body", children=[ContentNode("p", text="Main text", attributes={"id": "body-start"})])],
        properties={
            "epub_dir": "OEBPS",
            "epub_spine_files": ["text/source.xhtml"],
            "epub_spine_items": [{"itemref_attributes": {}}],
            "epub_nav_aux_entries": {
                "landmarks": [{"href": "text/source.xhtml#body-start", "label": "Read", "type": "bodymatter"}],
                "page-list": [],
            },
        },
    )
    epub2 = tmp_path / "guide.epub2"
    epub3 = tmp_path / "guide-roundtrip.epub"
    export_epub(book, epub2, version="2.0")
    with zipfile.ZipFile(epub2) as zf:
        opf = ET.fromstring(zf.read("OEBPS/content.opf"))
    guide = next(node for node in opf.iter() if node.tag.endswith("guide"))
    reference = next(node for node in guide if node.tag.endswith("reference"))
    assert reference.attrib["type"] == "bodymatter"
    assert reference.attrib["title"] == "Read"
    imported = import_epub(epub2)
    assert imported.properties["epub_nav_aux_entries"]["landmarks"] == [
        {"href": "text/chapter-0001.xhtml#body-start", "label": "Read", "type": "bodymatter"}
    ]
    export_epub(imported, epub3)
    with zipfile.ZipFile(epub3) as zf:
        nav = ET.fromstring(zf.read("OEBPS/nav.xhtml"))
    ns = "{http://www.idpf.org/2007/ops}"
    landmark_nav = next(node for node in nav.iter() if node.tag.endswith("nav") and "landmarks" in node.attrib.get(ns + "type", "").split())
    landmark = next(node for node in landmark_nav.iter() if node.tag.endswith("a"))
    assert landmark.text == "Read"
    assert landmark.attrib[ns + "type"] == "bodymatter"
    assert landmark.attrib["href"] == "text/chapter-0001.xhtml#body-start"


def test_epub_resource_manifest_properties_and_fallback_survive_export(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub

    book = BookDocument(
        metadata=BookMetadata(title="Manifest resources", language="en"),
        bodies=[ContentNode("body", children=[ContentNode("p", text="Resources")])],
        resources={
            "images/cover.svg": ("image/svg+xml", b"<svg xmlns='http://www.w3.org/2000/svg'/>"),
            "images/cover.png": ("image/png", b"\\x89PNG\\r\\n"),
        },
        properties={"epub_manifest": [
            {"id": "svg-source", "href": "images/cover.svg", "media_type": "image/svg+xml", "properties": "svg", "fallback": "png-source"},
            {"id": "png-source", "href": "images/cover.png", "media_type": "image/png", "properties": "", "fallback": ""},
        ]},
    )
    output = tmp_path / "manifest-resources.epub"
    export_epub(book, output)
    with zipfile.ZipFile(output) as zf:
        opf = ET.fromstring(zf.read("OEBPS/content.opf"))
    ns = {"opf": "http://www.idpf.org/2007/opf"}
    items = opf.findall("opf:manifest/opf:item", ns)
    svg = next(item for item in items if item.attrib.get("media-type") == "image/svg+xml")
    png = next(item for item in items if item.attrib.get("media-type") == "image/png")
    assert svg.attrib["properties"] == "svg"
    assert svg.attrib["fallback"] == png.attrib["id"]
    from einkxt_book_converter.importers.epub import import_epub
    imported = import_epub(output)
    imported_manifest = imported.properties["epub_manifest"]
    source_svg = next(item for item in imported_manifest if item["media_type"] == "image/svg+xml")
    source_png = next(item for item in imported_manifest if item["media_type"] == "image/png")
    assert source_svg["properties"] == "svg"
    # Export assigns stable generated manifest IDs; verify the fallback
    # relationship, not the source package's original ID string.
    assert source_svg["fallback"] == source_png["id"]



def test_epub_import_rejects_duplicate_zip_member_names(tmp_path):
    import warnings
    import zipfile
    import pytest
    from einkxt_book_converter.importers.epub import EPUBImportError, import_epub

    source = tmp_path / "duplicate-members.epub"
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        with zipfile.ZipFile(source, "w") as zf:
            zf.writestr("META-INF/container.xml", b"first")
            zf.writestr("META-INF/container.xml", b"second")
    with pytest.raises(EPUBImportError, match="duplicate ZIP member names"):
        import_epub(source)



def test_epub_import_rejects_duplicate_manifest_ids(tmp_path):
    import zipfile
    import pytest
    from einkxt_book_converter.importers.epub import EPUBImportError, import_epub

    source = tmp_path / "duplicate-manifest-ids.epub"
    container = b"""<?xml version='1.0'?>
<container xmlns='urn:oasis:names:tc:opendocument:xmlns:container' version='1.0'>
  <rootfiles><rootfile full-path='OEBPS/content.opf' media-type='application/oebps-package+xml'/></rootfiles>
</container>"""
    opf = b"""<?xml version='1.0'?>
<package xmlns='http://www.idpf.org/2007/opf' version='3.0' unique-identifier='uid'>
  <metadata xmlns:dc='http://purl.org/dc/elements/1.1/'><dc:identifier id='uid'>urn:test</dc:identifier></metadata>
  <manifest>
    <item id='duplicate' href='one.xhtml' media-type='application/xhtml+xml'/>
    <item id='duplicate' href='two.xhtml' media-type='application/xhtml+xml'/>
  </manifest>
  <spine/>
</package>"""
    with zipfile.ZipFile(source, "w") as zf:
        zf.writestr("META-INF/container.xml", container)
        zf.writestr("OEBPS/content.opf", opf)
    with pytest.raises(EPUBImportError, match="duplicate item IDs"):
        import_epub(source)


def test_generated_fb2_roundtrip_preserves_common_metadata(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode

    book = BookDocument(
        metadata=BookMetadata(
            title="Metadata roundtrip",
            authors=["Author Name"],
            language="ru",
            identifiers=["urn:book:123", "ISBN 978-1-23456-789-0"],
            subjects=["fantasy", "adventure"],
            description="A book description.",
            publisher="Example Publisher",
            date="2024-06-15",
            series="Example Series",
            series_index="2",
        ),
        bodies=[ContentNode("body", children=[ContentNode("p", text="Body text.")])],
    )
    output = tmp_path / "generated-metadata.fb2"
    export_fb2(book, output)
    restored = import_fb2(output)

    assert restored.metadata.title == book.metadata.title
    assert restored.metadata.authors == book.metadata.authors
    assert restored.metadata.language == book.metadata.language
    assert restored.metadata.subjects == book.metadata.subjects
    assert restored.metadata.description == book.metadata.description
    assert restored.metadata.publisher == book.metadata.publisher
    assert restored.metadata.date == book.metadata.date
    assert restored.metadata.series == book.metadata.series
    assert restored.metadata.series_index == book.metadata.series_index
    assert restored.metadata.identifiers == book.metadata.identifiers


def test_generated_fb2_metadata_obeys_required_structure_without_inventing_book_metadata(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode

    book = BookDocument(
        metadata=BookMetadata(title="Minimal metadata"),
        bodies=[ContentNode("body", children=[ContentNode("p", text="Text")])],
    )
    output = tmp_path / "minimal-generated.fb2"
    export_fb2(book, output)
    root = ET.parse(output).getroot()
    description = next(node for node in root if node.tag.endswith("description"))
    description_names = [node.tag.rsplit("}", 1)[-1] for node in description]
    assert description_names[:3] == ["title-info", "document-info", "publish-info"]

    title_info = next(node for node in description if node.tag.endswith("title-info"))
    title_names = [node.tag.rsplit("}", 1)[-1] for node in title_info]
    assert title_names[0:3] == ["genre", "author", "book-title"]
    assert title_names[-1] == "lang"
    assert title_info[0].attrib["match"] == "0"
    assert title_info[0].text == "unrecognised"

    document_info = next(node for node in description if node.tag.endswith("document-info"))
    document_names = [node.tag.rsplit("}", 1)[-1] for node in document_info]
    assert document_names == ["author", "program-used", "date", "id", "version"]
    assert document_info.find(FB2 + "id").text

    restored = import_fb2(output)
    assert restored.metadata.authors == []
    assert restored.metadata.language == ""
    assert restored.metadata.subjects == []
    assert restored.metadata.identifiers == []

def test_fb2_rejects_oversized_input_before_xml_parse(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb2 import FB2ImportError
    source = tmp_path / "oversized.fb2"
    with source.open("wb") as stream:
        stream.truncate(256 * 1024 * 1024 + 1)
    with pytest.raises(FB2ImportError, match="input safety limit"):
        import_fb2(source)


def test_fb2_rejects_invalid_base64_binary_resource(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb2 import FB2ImportError
    source = tmp_path / "invalid-binary.fb2"
    source.write_text("""<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"><binary id="x" content-type="image/png">%%%invalid%%%</binary></FictionBook>""", encoding="utf-8")
    with pytest.raises(FB2ImportError, match="Could not decode"):
        import_fb2(source)


def test_epub_rebuild_toc_uses_current_headings_when_enabled(tmp_path):
    import zipfile
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub

    book = BookDocument(
        metadata=BookMetadata(title="Rebuilt TOC", language="en"),
        bodies=[ContentNode("body", children=[
            ContentNode("h1", text="Current heading"),
            ContentNode("p", text="Chapter text"),
        ])],
        properties={
            "epub_dir": "OEBPS",
            "epub_spine_files": ["text/source.xhtml"],
            "epub_toc_entries": [
                {"href": "text/source.xhtml", "label": "Old editorial label", "level": 1}
            ],
            "rebuild_toc": True,
        },
    )
    output = tmp_path / "rebuilt-toc.epub"
    export_epub(book, output)
    with zipfile.ZipFile(output) as archive:
        nav = ET.fromstring(archive.read("OEBPS/nav.xhtml"))
    toc_nav = next(node for node in nav.iter() if node.tag.endswith("nav") and node.attrib.get("{http://www.idpf.org/2007/ops}type") == "toc")
    labels = ["".join(link.itertext()) for link in toc_nav.iter() if link.tag.endswith("a")]
    assert labels == ["Current heading"]


def test_fb2_zip_native_input_and_output_roundtrip(tmp_path):
    import zipfile
    source = tmp_path / "source.fb2"
    source.write_text('<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"><description><title-info><book-title>Zip book</book-title><lang>ru</lang></title-info></description><body><section><p>Compressed FictionBook content.</p></section></body></FictionBook>', encoding="utf-8")
    compressed = tmp_path / "source.fb2.zip"
    with zipfile.ZipFile(compressed, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(source, "nested/source.fb2")
    output = tmp_path / "converted.epub"
    convert_native(compressed, output, clean=False)
    assert output.is_file()
    exported = tmp_path / "output.fb2.zip"
    convert_native(compressed, exported, clean=False)
    with zipfile.ZipFile(exported) as archive:
        assert archive.namelist() == ["book.fb2"]
        assert b"Compressed FictionBook content." in archive.read("book.fb2")


def test_fb2_zip_rejects_path_traversal_without_extracting(tmp_path):
    from zipfile import ZipFile

    import pytest

    from einkxt_book_converter.importers.fb2_archive import FB2ArchiveError, import_fb2_zip

    source = tmp_path / "unsafe.fb2.zip"
    escaped = tmp_path.parent / "escape.fb2"
    assert not escaped.exists()
    with ZipFile(source, "w") as archive:
        archive.writestr(
            "../escape.fb2",
            '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
            '<description/><body><section/></body></FictionBook>',
        )

    with pytest.raises(FB2ArchiveError, match="unsafe member path"):
        import_fb2_zip(source)
    assert not escaped.exists()
