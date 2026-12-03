from pathlib import Path

from lxml import etree

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.fb2 import export_fb2

SCHEMA = Path(__file__).parent / "fixtures" / "fb2_schema" / "FictionBook.xsd"


def validate_fb2(path: Path) -> None:
    schema = etree.XMLSchema(etree.parse(str(SCHEMA)))
    document = etree.parse(str(path))
    assert schema.validate(document), str(schema.error_log)


def test_generated_fb2_with_common_metadata_validates_against_official_xsd(tmp_path):
    book = BookDocument(
        metadata=BookMetadata(
            title="Schema validation",
            authors=["Author Example"],
            language="ru",
            identifiers=["urn:example:book", "ISBN 978-1-23456-789-0"],
            subjects=["fantasy", "adventure"],
            description="Annotation text.",
            publisher="Example Publisher",
            date="2024-06-15",
            series="Example Series",
            series_index="2",
        ),
        bodies=[ContentNode("body", children=[ContentNode("section", children=[
            ContentNode("title", children=[ContentNode("p", text="Chapter")]),
            ContentNode("p", text="Body paragraph."),
        ])])],
    )
    output = tmp_path / "schema-valid.fb2"
    export_fb2(book, output)
    validate_fb2(output)


def test_generated_minimal_fb2_validates_against_official_xsd(tmp_path):
    book = BookDocument(
        metadata=BookMetadata(title="Minimal schema validation"),
        bodies=[ContentNode("body", children=[ContentNode("section", children=[
            ContentNode("p", text="Body paragraph."),
        ])])],
    )
    output = tmp_path / "minimal-schema-valid.fb2"
    export_fb2(book, output)
    validate_fb2(output)


def test_txt_and_epub_native_routes_emit_schema_valid_fb2(tmp_path):
    from einkxt_book_converter.engine.native import convert_native
    from einkxt_book_converter.exporters.epub import export_epub

    txt = tmp_path / "plain-source.txt"
    txt.write_text("A paragraph from plain text.", encoding="utf-8")
    txt_output = tmp_path / "plain-source.fb2"
    convert_native(txt, txt_output, clean=False)
    validate_fb2(txt_output)

    epub_book = BookDocument(
        metadata=BookMetadata(title="EPUB source", authors=["EPUB Author"], language="en"),
        bodies=[ContentNode("body", children=[ContentNode("section", children=[
            ContentNode("p", text="EPUB paragraph."),
        ])])],
    )
    epub = tmp_path / "source.epub"
    export_epub(epub_book, epub)
    epub_output = tmp_path / "from-epub.fb2"
    convert_native(epub, epub_output, clean=False)
    validate_fb2(epub_output)


def test_fb2_stylesheet_auxiliary_is_emitted_before_description(tmp_path):
    book = BookDocument(
        metadata=BookMetadata(title="Stylesheet ordering", authors=["Author"], language="en"),
        bodies=[ContentNode("body", children=[ContentNode("section", children=[
            ContentNode("p", text="Body."),
        ])])],
        properties={"auxiliary_nodes": [
            ContentNode("stylesheet", text="p { color: black; }", attributes={"type": "text/css"})
        ]},
    )
    output = tmp_path / "stylesheet-order.fb2"
    export_fb2(book, output)
    root = etree.parse(str(output)).getroot()
    child_names = [node.tag.rsplit("}", 1)[-1] for node in root]
    assert child_names[:3] == ["stylesheet", "description", "body"]
    validate_fb2(output)


def test_nested_markdown_blocks_export_to_schema_valid_fb2(tmp_path):
    from einkxt_book_converter.importers.text import import_markdown

    source = tmp_path / "nested-markdown.md"
    source.write_text("""> quoted intro
>
> - parent
>   - child
>     1. deeper
""", encoding="utf-8")
    book = import_markdown(source)
    output = tmp_path / "nested-markdown.fb2"
    export_fb2(book, output)
    validate_fb2(output)


def test_fb2_ordered_list_start_and_task_state_roundtrip(tmp_path):
    from einkxt_book_converter.importers.text import import_markdown
    from einkxt_book_converter.exporters.fb2 import export_fb2
    from einkxt_book_converter.importers.fb2 import import_fb2
    from einkxt_book_converter.exporters.text import render_text

    source = tmp_path / "list-state.md"
    source.write_text("""4. First item
5. Second item

- [x] Finished
- [ ] Pending
""", encoding="utf-8")
    book = import_markdown(source)
    output = tmp_path / "list-state.fb2"
    export_fb2(book, output)
    validate_fb2(output)
    restored = import_fb2(output)
    ordered = next(node for node in restored.walk() if node.tag == "ol")
    tasks = [node for node in restored.walk() if node.tag == "li" and node.attributes.get("data-task")]
    assert ordered.attributes.get("start") == "4"
    assert [node.attributes["data-task"] for node in tasks] == ["checked", "unchecked"]
    rendered = render_text(restored, markdown=True)
    assert "4. First item" in rendered
    assert "- [x] Finished" in rendered
    assert "- [ ] Pending" in rendered


def test_markdown_table_and_horizontal_rule_export_to_schema_valid_fb2(tmp_path):
    from einkxt_book_converter.importers.text import import_markdown

    source = tmp_path / "table-and-rule.md"
    source.write_text("""| Name | Value |
|:-----|------:|
| alpha | 1 |
| beta | 2 |

---
""", encoding="utf-8")
    book = import_markdown(source)
    output = tmp_path / "table-and-rule.fb2"
    export_fb2(book, output)
    validate_fb2(output)
    from einkxt_book_converter.importers.fb2 import import_fb2
    from einkxt_book_converter.exporters.text import render_text

    restored = import_fb2(output)
    assert any(node.tag == "hr" for node in restored.walk())
    markdown = render_text(restored, markdown=True)
    assert "| Name | Value |" in markdown
    assert "---" in markdown


def test_markdown_footnotes_export_to_schema_valid_fb2(tmp_path):
    from einkxt_book_converter.importers.text import import_markdown

    source = tmp_path / "footnotes.md"
    source.write_text("""Text[^n] and again[^n].

[^n]: Note body with *emphasis*.
""", encoding="utf-8")
    book = import_markdown(source)
    output = tmp_path / "footnotes.fb2"
    export_fb2(book, output)
    validate_fb2(output)


def test_epub_div_pre_br_structures_export_to_schema_valid_fb2(tmp_path):
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.epub import import_epub
    from einkxt_book_converter.importers.fb2 import import_fb2
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode

    book = BookDocument(
        metadata=BookMetadata(title="Block XHTML", authors=["Author"], language="en"),
        bodies=[ContentNode("body", children=[
            ContentNode("div", children=[ContentNode("p", text="Inside div.")]),
            ContentNode("pre", children=[ContentNode("code", text="x = 1")]),
            ContentNode("p", children=[ContentNode("span", text="before"),
                                      ContentNode("br"), ContentNode("span", text="after")]),
        ])],
    )
    epub = tmp_path / "blocks.epub"
    export_epub(book, epub)
    imported = import_epub(epub)
    fb2 = tmp_path / "blocks.fb2"
    export_fb2(imported, fb2)
    validate_fb2(fb2)
    restored = import_fb2(fb2)
    assert any(node.tag == "div" for node in restored.walk())
    assert any(node.tag == "pre" for node in restored.walk())
    assert any(node.tag == "br" for node in restored.walk())
