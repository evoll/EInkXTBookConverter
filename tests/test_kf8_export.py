import pytest
from pathlib import Path
import zipfile

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.kf8 import export_kf8, _make_index
from einkxt_book_converter.importers.kf8 import import_kf8, _parse_index
from einkxt_book_converter.engine.native import can_convert_native


def test_kf8_index_splits_unicode_cncx_records():
    rows = [(3, 1, 1, 0), (0, 0, 0, 1)]
    entries = [(str(i), {3: [i]}, "Ж" * 250 + str(i)) for i in range(300)]
    first, entry, labels, offsets = _make_index(rows, entries, label_tag=3)
    assert len(labels) > 1
    assert int.from_bytes(first[52:56], "big") == len(labels)
    parsed, cncx = _parse_index([first, entry, *labels], 0)
    assert len(parsed) == len(entries)
    assert cncx[offsets[299]] == entries[299][2]


def test_kf8_writes_separate_author_records(tmp_path):
    book = BookDocument(metadata=BookMetadata(title="Book", authors=["Первый", "Второй"]),
                        bodies=[ContentNode("body", children=[ContentNode("p", text="Текст")])])
    output = tmp_path / "authors.azw3"
    export_kf8(book, output)
    raw = output.read_bytes()
    header = int.from_bytes(raw[78:82], "big")
    exth = header + 16 + int.from_bytes(raw[header + 20:header + 24], "big")
    count = int.from_bytes(raw[exth + 8:exth + 12], "big")
    pos = exth + 12
    authors = []
    for _ in range(count):
        kind = int.from_bytes(raw[pos:pos + 4], "big")
        size = int.from_bytes(raw[pos + 4:pos + 8], "big")
        if kind == 100:
            authors.append(raw[pos + 8:pos + size].decode("utf-8"))
        pos += size
    assert authors == ["Первый", "Второй"]
    assert import_kf8(output).metadata.authors == authors


def test_native_kf8_export_roundtrip_metadata_toc_cover_and_image(tmp_path):
    image = bytes([0x89]) + b"PNG\r\n\x1a\n" + b"TEST_IMAGE"
    body = ContentNode("body", children=[
        ContentNode("h1", text="Chapter One"),
        ContentNode("p", text="KF8 output text"),
        ContentNode("img", attributes={"src": "images/cover.png"}),
    ])
    book = BookDocument(
        metadata=BookMetadata(title="Writer Test", authors=["Test Author"], language="en",
                              identifiers=["urn:test:kf8"], publisher="Test Publisher"),
        bodies=[body],
        resources={"images/cover.png": ("image/png", image)},
        cover_bytes=image,
        cover_media_type="image/png",
    )
    output = tmp_path / "roundtrip.azw3"
    export_kf8(book, output)
    raw = output.read_bytes()
    record0_offset = int.from_bytes(raw[78:82], "big")
    title_offset = int.from_bytes(raw[record0_offset + 0x54:record0_offset + 0x58], "big")
    title_length = int.from_bytes(raw[record0_offset + 0x58:record0_offset + 0x5C], "big")
    assert raw[record0_offset + title_offset:record0_offset + title_offset + title_length] == b"Writer Test"
    assert int.from_bytes(raw[record0_offset + 0x80:record0_offset + 0x84], "big") & 0x40
    assert int.from_bytes(raw[record0_offset + 0x6C:record0_offset + 0x70], "big") != 0xFFFFFFFF
    imported = import_kf8(output)
    assert imported.metadata.title == "Writer Test"
    assert imported.metadata.authors == ["Test Author"]
    assert imported.metadata.identifiers == ["urn:test:kf8"]
    assert imported.cover_bytes == image
    assert imported.cover_media_type == "image/png"
    assert any(node.tag == "h1" and node.text == "Chapter One" for node in imported.walk())
    assert any(node.tag == "p" and node.text == "KF8 output text" for node in imported.walk())
    image_node = next(node for node in imported.walk() if node.tag == "img")
    assert imported.resources[image_node.attributes["src"]][1] == image
    assert imported.properties["native_toc_entries"][0]["label"] == "Chapter One"


def test_native_conversion_can_write_azw3_and_azw8(tmp_path):
    source = tmp_path / "book.epub"
    destination3 = tmp_path / "book.azw3"
    destination8 = tmp_path / "book.azw8"
    source.write_bytes(b"placeholder")
    assert can_convert_native(source, destination3)
    assert can_convert_native(source, destination8)

def test_native_kf8_export_preserves_multiple_bodies_and_splits_text_records(tmp_path):
    long_text = "A" * 5200
    book = BookDocument(
        metadata=BookMetadata(title="Multi-body"),
        bodies=[
            ContentNode("body", children=[
                ContentNode("h1", text="First chapter"),
                ContentNode("p", text=long_text),
            ]),
            ContentNode("body", children=[
                ContentNode("h1", text="Second chapter"),
                ContentNode("p", text="Second body content"),
            ]),
        ],
    )
    output = tmp_path / "multi.azw3"
    export_kf8(book, output)
    imported = import_kf8(output)
    assert len(imported.bodies) == 2
    assert any(node.text == long_text for node in imported.walk())
    assert any(node.text == "Second body content" for node in imported.walk())
    toc = imported.properties["native_toc_entries"]
    assert [entry["body_index"] for entry in toc] == [0, 1]


def test_native_kf8_export_rejects_referenced_non_image_resource(tmp_path):
    book = BookDocument(
        metadata=BookMetadata(title="Unsupported resource"),
        bodies=[ContentNode("body", children=[
            ContentNode("a", text="Local CSS", attributes={"href": "styles/book.css"}),
        ])],
        resources={"styles/book.css": ("text/css", b"body { color: black; }")},
    )
    with pytest.raises(ValueError, match="non-image resource"):
        export_kf8(book, tmp_path / "unsupported.azw3")

def test_native_conversion_pipeline_writes_and_reimports_azw3(tmp_path):
    from einkxt_book_converter.engine.native import convert_native
    source = tmp_path / "source.txt"
    destination = tmp_path / "converted.azw3"
    source.write_text("Chapter One\\n\\nNative KF8 pipeline text", encoding="utf-8")
    convert_native(source, destination, clean=False)
    assert destination.is_file()
    imported = import_kf8(destination)
    assert any(node.text and "Native KF8 pipeline text" in node.text for node in imported.walk())


def test_kf8_preserves_epub_semantic_attributes(tmp_path):
    book = BookDocument(metadata=BookMetadata(title="Notes"), bodies=[
        ContentNode("body", children=[
            ContentNode("p", children=[ContentNode("a", text="1", attributes={
                "id": "ref", "href": "#note", "epub:type": "noteref"})]),
            ContentNode("aside", attributes={"id": "note", "epub:type": "footnote"}, children=[
                ContentNode("p", text="Note ", children=[ContentNode("a", text="back", attributes={
                    "href": "#ref", "epub:type": "backlink"})])])])])
    output = tmp_path / "notes.azw3"
    export_kf8(book, output)
    restored = import_kf8(output)
    assert {n.attributes.get("epub:type") for n in restored.walk()} >= {"noteref", "footnote", "backlink"}


def test_kf8_navigation_targets_headings_within_one_body(tmp_path):
    book = BookDocument(metadata=BookMetadata(title="Книга"), bodies=[
        ContentNode("body", children=[
            ContentNode("h1", text="Первый", attributes={"id": "existing"}),
            ContentNode("p", text="Текст с Unicode"),
            ContentNode("h2"),
            ContentNode("h2", text="Второй"),
        ])
    ])
    output = tmp_path / "headings.azw3"
    export_kf8(book, output)
    raw = output.read_bytes()
    record_count = int.from_bytes(raw[76:78], "big")
    starts = [int.from_bytes(raw[78 + i * 8:82 + i * 8], "big")
              for i in range(record_count)] + [len(raw)]
    records = [raw[a:b] for a, b in zip(starts, starts[1:])]
    ncx_index = int.from_bytes(records[0][244:248], "big")
    entries, _ = _parse_index(records, ncx_index)
    targets = [entry["tags"][6] for entry in entries]
    assert len(targets) == 2
    assert targets[0][0] == targets[1][0] == 0
    assert 0 < targets[0][1] < targets[1][1]
    mobi = pytest.importorskip("mobi")
    import xml.etree.ElementTree as ET
    _, unpacked = mobi.extract(str(output))
    with zipfile.ZipFile(unpacked) as archive:
        ncx = ET.fromstring(archive.read("OEBPS/toc.ncx"))
        links = [e.attrib["src"] for e in ncx.iter() if e.tag.endswith("}content")]
        assert len(links) == 2 and links[0] != links[1]
        assert links[0].endswith("#existing")
        assert "#einkxt-kf8-heading-" in links[1]


def test_kf8_import_places_navigation_anchors_at_each_heading(tmp_path):
    book = BookDocument(metadata=BookMetadata(title="Книга"), bodies=[
        ContentNode("body", children=[
            ContentNode("h1", text="Первый"),
            ContentNode("p", text="Текст между заголовками"),
            ContentNode("h2", text="Второй"),
        ])
    ])
    output = tmp_path / "headings.azw3"
    export_kf8(book, output)
    restored = import_kf8(output)
    entries = restored.properties["native_toc_entries"]
    headings = [n for n in restored.walk() if n.tag in ("h1", "h2")]
    assert len(entries) == len(headings) == 2
    for heading, entry in zip(headings, entries):
        assert heading.attributes.get("id") == entry["anchor"]
    assert not restored.bodies[0].children[0].attributes.get("id", "").startswith("kf8-toc-")


def test_kf8_to_epub_navigation_keeps_heading_destinations(tmp_path):
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.exporters.epub import export_epub

    source = BookDocument(metadata=BookMetadata(title="Book"), bodies=[
        ContentNode("body", children=[
            ContentNode("h1", text="First", attributes={"id": "first"}),
            ContentNode("p", text="Text"),
            ContentNode("h2", text="Second", attributes={"id": "second"}),
        ])
    ])
    kindle = tmp_path / "source.azw3"
    export_kf8(source, kindle)
    restored = import_kf8(kindle)
    epub = tmp_path / "restored.epub"
    export_epub(restored, epub)
    with zipfile.ZipFile(epub) as archive:
        nav_name = next(n for n in archive.namelist() if n.endswith("/nav.xhtml"))
        nav = ET.fromstring(archive.read(nav_name))
        links = [e.attrib.get("href", "") for e in nav.iter() if e.tag.endswith("}a")]
        assert any(link.endswith("#first") for link in links)
        assert any(link.endswith("#second") for link in links)
        assert any(b'id="first"' in archive.read(n) and b'id="second"' in archive.read(n)
                   for n in archive.namelist() if n.endswith(".xhtml") and n != nav_name)


def test_kf8_preserves_source_toc_labels_and_nonheading_targets(tmp_path):
    book = BookDocument(metadata=BookMetadata(title="Book"), bodies=[
        ContentNode("body", children=[
            ContentNode("h1", text="Original heading", attributes={"id": "chapter"}),
            ContentNode("p", text="Text", attributes={"id": "passage"}),
        ])
    ], properties={
        "rebuild_toc": False,
        "epub_dir": "OEBPS",
        "epub_spine_files": ["text/chapter.xhtml"],
        "epub_toc_entries": [
            {"href": "text/chapter.xhtml#chapter", "label": "Editorial title", "level": 1},
            {"href": "text/chapter.xhtml#passage", "label": "Passage", "level": 2},
        ],
    })
    output = tmp_path / "source-toc.azw3"
    export_kf8(book, output)
    restored = import_kf8(output)
    toc = restored.properties["native_toc_entries"]
    assert [(e["label"], e["level"], e["anchor"]) for e in toc] == [
        ("Editorial title", 1, "chapter"), ("Passage", 2, "passage")]
    assert any(n.attributes.get("id") == "passage" for n in restored.walk())
    import importlib.util
    if importlib.util.find_spec("mobi"):
        import mobi
        import xml.etree.ElementTree as ET
        import shutil
        root, unpacked = mobi.extract(str(output))
        try:
            with zipfile.ZipFile(unpacked) as archive:
                ncx = ET.fromstring(archive.read("OEBPS/toc.ncx"))
                links = [e.attrib["src"] for e in ncx.iter() if e.tag.endswith("}content")]
                assert links[0].endswith("#chapter") and links[1].endswith("#passage")
        finally:
            shutil.rmtree(root)


    book.properties["rebuild_toc"] = True
    export_kf8(book, output)
    assert [e["label"] for e in import_kf8(output).properties["native_toc_entries"]] == ["Original heading"]


def test_kf8_cross_document_links_keep_document_scoped_targets(tmp_path):
    import xml.etree.ElementTree as ET
    from einkxt_book_converter.exporters.epub import export_epub

    book = BookDocument(metadata=BookMetadata(title="Links"), bodies=[
        ContentNode("body", children=[
            ContentNode("h1", text="First", attributes={"id": "same"}),
            ContentNode("a", text="Note", attributes={"href": "notes.xhtml#same", "id": "ref"}),
            ContentNode("a", text="Local", attributes={"href": "#same"}),
            ContentNode("a", text="External", attributes={"href": "https://example.org/"}),
        ]),
        ContentNode("body", children=[
            ContentNode("h2", text="Second", attributes={"id": "same"}),
            ContentNode("a", text="Back", attributes={"href": "chapter.xhtml#ref"}),
        ]),
    ], properties={"epub_spine_files": ["text/chapter.xhtml", "text/notes.xhtml"]})
    output = tmp_path / "links.azw3"
    export_kf8(book, output)
    restored = import_kf8(output)
    links = {node.text: node.attributes["href"] for node in restored.walk()
             if node.tag == "a"}
    assert links == {
        "Note": "kf8-section-0002.xhtml#same",
        "Local": "kf8-section-0001.xhtml#same",
        "Back": "kf8-section-0001.xhtml#ref",
        "External": "https://example.org/",
    }
    epub = tmp_path / "links.epub"
    export_epub(restored, epub)
    with zipfile.ZipFile(epub) as archive:
        actual = {}
        for name in archive.namelist():
            if "/text/" in name and name.endswith(".xhtml"):
                for node in ET.fromstring(archive.read(name)).iter():
                    if node.tag.endswith("}a"):
                        actual[node.text] = node.attrib["href"]
        assert actual["Note"].endswith("chapter-0002.xhtml#same")
        assert actual["Local"].endswith("chapter-0001.xhtml#same")
        assert actual["Back"].endswith("chapter-0001.xhtml#ref")
    mobi = pytest.importorskip("mobi")
    import shutil
    root, unpacked = mobi.extract(str(output))
    try:
        with zipfile.ZipFile(unpacked) as archive:
            links = {}
            for name in archive.namelist():
                if name.startswith("OEBPS/Text/") and name.endswith(".xhtml"):
                    for node in ET.fromstring(archive.read(name)).iter():
                        if node.tag.endswith("}a"):
                            links[node.text] = node.attrib["href"]
            assert links["Note"] == "part0001.xhtml#same"
            assert links["Local"] == "part0000.xhtml#same"
            assert links["Back"] == "part0000.xhtml#ref"
    finally:
        shutil.rmtree(root)
