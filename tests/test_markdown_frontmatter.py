from einkxt_book_converter.importers.text import import_markdown
from einkxt_book_converter.importers.markdown_frontmatter import extract_frontmatter
from einkxt_book_converter.exporters.text import render_text


def test_frontmatter_preserves_metadata_without_becoming_book_text(tmp_path):
    path = tmp_path / "fallback.md"
    path.write_text('---\ntitle: "Белые ночи"\nauthors:\n  - Ф. Достоевский\nlang: ru\nidentifier: 00123\ntags: [fiction, prose]\ndate: 1848-01-01\n---\n# Начало\n\nТекст.\n', encoding="utf-8")
    book = import_markdown(path)
    assert book.metadata.title == "Белые ночи"
    assert book.metadata.authors == ["Ф. Достоевский"]
    assert book.metadata.language == "ru"
    assert book.metadata.identifiers == ["00123"]
    assert book.metadata.subjects == ["fiction", "prose"]
    assert book.metadata.date == "1848-01-01"
    assert not book.properties["title_inferred_from_filename"]
    assert "identifier:" not in render_text(book)


def test_frontmatter_does_not_consume_thematic_breaks_or_unknown_yaml():
    for text in ("---\nOrdinary text\n---\nBody", "---\nlayout: post\n---\nBody", "---\ntitle: no closing"):
        assert extract_frontmatter(text) == (text, {}, [])


def test_frontmatter_rejects_yaml_aliases_and_tags():
    for source in ("title: &name Book\nauthor: *name", "title: !!python/object:danger {}"):
        text = f"---\n{source}\n---\nBody"
        body, values, warnings = extract_frontmatter(text)
        assert body == text and not values and warnings


def test_frontmatter_invalid_yaml_is_retained():
    text = "---\ntitle: [broken\n---\nBody"
    body, values, warnings = extract_frontmatter(text)
    assert body == text and not values and warnings


def test_frontmatter_round_trip_preserves_metadata_and_body(tmp_path):
    from einkxt_book_converter.exporters.text import export_markdown
    source = tmp_path / "source.md"
    source.write_text('---\ntitle: "Книга: том 1"\nauthor: [Автор, Другой]\nlanguage: ru\ndescription: |\n  Первая строка\n  Вторая строка\n---\n# Глава\n\nТекст.\n', encoding="utf-8")
    original = import_markdown(source)
    target = tmp_path / "out.md"
    export_markdown(original, target)
    restored = import_markdown(target)
    assert restored.metadata == original.metadata
    assert render_text(restored, markdown=True) == render_text(original, markdown=True)


def test_frontmatter_does_not_change_plain_markdown_exports(tmp_path):
    from einkxt_book_converter.exporters.text import export_markdown
    source = tmp_path / "source.md"
    source.write_text("# Heading\n\nText.\n", encoding="utf-8")
    target = tmp_path / "out.md"
    export_markdown(import_markdown(source), target)
    assert not target.read_text(encoding="utf-8").startswith("---")


def test_frontmatter_rejects_duplicate_and_complex_keys():
    for source in ("title: first\ntitle: second", "title: Book\n? [a, b]\n: value",
                   "title: Book\nauthor: {name: first, name: second}"):
        text = f"---\n{source}\n---\nBody"
        body, values, warnings = extract_frontmatter(text)
        assert body == text
        assert values == {}
        assert warnings


def test_markdown_export_preserves_rich_metadata_from_other_formats(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.text import export_markdown

    metadata = BookMetadata(title="Книга", authors=["Автор"], language="ru",
                            identifiers=["urn:book:123"], subjects=["Проза"],
                            description="Первая\nВторая", publisher="Издатель")
    book = BookDocument(metadata=metadata, source_format="epub", bodies=[
        ContentNode("body", children=[ContentNode("h1", text="Глава"), ContentNode("p", text="Текст.")])
    ])
    target = tmp_path / "book.md"
    export_markdown(book, target)
    restored = import_markdown(target)
    assert restored.metadata == metadata
    body = render_text(restored, markdown=True)
    assert "Глава" in body and "Текст" in body
    assert "Автор" in body
    assert "# Книга" in body
    assert not book.properties


def test_markdown_export_does_not_promote_inferred_filename_title(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata
    from einkxt_book_converter.exporters.text import export_markdown

    book = BookDocument(metadata=BookMetadata(title="fallback", subjects=["Prose"]),
                        source_format="pdf", properties={"title_inferred_from_filename": True})
    target = tmp_path / "different.md"
    export_markdown(book, target)
    assert "title:" not in target.read_text(encoding="utf-8").split("---")[1]
    assert book.metadata.title == "fallback"


def test_epub_rights_survive_markdown_round_trip(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.exporters.text import export_markdown
    from einkxt_book_converter.importers.epub import import_epub

    source = BookDocument(metadata=BookMetadata(title="Book", language="ru", rights="© Автор, 2026"),
                          bodies=[ContentNode("body", children=[ContentNode("p", text="Текст.")])],
                          source_format="epub")
    epub = tmp_path / "source.epub"
    export_epub(source, epub)
    markdown = tmp_path / "book.md"
    export_markdown(import_epub(epub), markdown)
    restored = import_markdown(markdown)
    assert restored.metadata.rights == "© Автор, 2026"
    output = tmp_path / "output.epub"
    export_epub(restored, output)
    assert import_epub(output).metadata.rights == "© Автор, 2026"


def test_rights_alone_triggers_markdown_frontmatter(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata
    from einkxt_book_converter.exporters.text import export_markdown

    target = tmp_path / "book.md"
    export_markdown(BookDocument(metadata=BookMetadata(title="Book", rights="All rights reserved"),
                                 source_format="epub"), target)
    assert import_markdown(target).metadata.rights == "All rights reserved"


def test_rights_survive_fictionbook_round_trips(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.fb2 import export_fb2
    from einkxt_book_converter.exporters.fb3 import export_fb3
    from einkxt_book_converter.importers.fb2 import import_fb2
    from einkxt_book_converter.importers.fb3 import import_fb3

    book = BookDocument(metadata=BookMetadata(title="Book", rights="© Автор"),
                        bodies=[ContentNode("body", children=[ContentNode("p", text="Текст.")])])
    fb2 = tmp_path / "book.fb2"
    export_fb2(book, fb2)
    assert import_fb2(fb2).metadata.rights == "© Автор"
    fb3 = tmp_path / "book.fb3.zip"
    export_fb3(import_fb2(fb2), fb3, wrapped_zip=True)
    assert import_fb3(fb3).metadata.rights == "© Автор"


def test_rights_survive_office_round_trips(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.docx import export_docx
    from einkxt_book_converter.exporters.odt import export_odt
    from einkxt_book_converter.importers.office import import_docx, import_odt

    book = BookDocument(metadata=BookMetadata(title="Book", rights="© Автор"),
                        bodies=[ContentNode("body", children=[ContentNode("p", text="Текст.")])])
    for ext, export, read in (("docx", export_docx, import_docx), ("odt", export_odt, import_odt)):
        target = tmp_path / ("book." + ext)
        export(book, target)
        assert read(target).metadata.rights == "© Автор"


def test_odt_reads_legacy_dc_rights(tmp_path):
    import zipfile
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.odt import export_odt
    from einkxt_book_converter.importers.office import import_odt

    source = tmp_path / "source.odt"
    export_odt(BookDocument(metadata=BookMetadata(title="Book"),
                            bodies=[ContentNode("body", children=[ContentNode("p", text="Body.")])]), source)
    target = tmp_path / "legacy.odt"
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(target, "w") as updated:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == "meta.xml":
                # Use the namespace URI independent of the serializer's prefix.
                import xml.etree.ElementTree as ET
                root = ET.fromstring(data)
                meta = next(n for n in root.iter() if n.tag.endswith("}meta"))
                ET.SubElement(meta, "{http://purl.org/dc/elements/1.1/}rights").text = "© Автор"
                data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
            updated.writestr(entry, data)
    assert import_odt(target).metadata.rights == "© Автор"
