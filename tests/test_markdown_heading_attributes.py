from pathlib import Path

import pytest

from einkxt_book_converter.exporters.text import render_text
from einkxt_book_converter.exporters.epub import export_epub
from einkxt_book_converter.exporters.fb2 import export_fb2
from einkxt_book_converter.importers.text import import_markdown
from einkxt_book_converter.importers.epub import import_epub
from einkxt_book_converter.importers.fb2 import import_fb2


def _source(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "headings.md"
    path.write_text(text, encoding="utf-8")
    return path


def _heading(book, text):
    return next(node for node in book.walk()
                if node.tag in {"h1", "h2", "h3", "h4", "h5", "h6"}
                and text in render_text_for_node(node))


def render_text_for_node(node):
    return "".join((child.text or "") + (child.tail or "") for child in node.children) + (node.text or "")


def test_atx_heading_attributes_are_semantic_and_not_visible(tmp_path):
    book = import_markdown(_source(tmp_path, """# First heading {#intro .lead .wide data-kind="overview"}

## Plain heading

### Third {#third}
"""))
    headings = [node for node in book.walk() if node.tag in {"h1", "h2", "h3", "h4", "h5", "h6"}]
    assert headings[0].attributes["id"] == "intro"
    assert headings[0].attributes["class"] == "lead wide"
    assert headings[0].attributes["data-kind"] == "overview"
    assert "{#intro" not in render_text(book, markdown=False)
    assert headings[1].attributes == {}
    assert headings[2].attributes["id"] == "third"


def test_heading_attributes_roundtrip_markdown_and_anchor_link(tmp_path):
    source = _source(tmp_path, """[Go to section](#section-a)

## Section A {#section-a .chapter data-order="2"}
""")
    book = import_markdown(source)
    rendered = render_text(book, markdown=True)
    assert "## Section A {#section-a .chapter data-order=\"2\"}" in rendered
    assert "[Go to section](<#section-a>)" in rendered or "(#section-a)" in rendered
    reparsed = import_markdown(_source(tmp_path, rendered))
    heading = next(node for node in reparsed.walk() if node.tag == "h2")
    assert heading.attributes["id"] == "section-a"
    assert heading.attributes["class"] == "chapter"
    assert heading.attributes["data-order"] == "2"


@pytest.mark.parametrize(("extension", "exporter", "importer"), [
    ("epub", export_epub, import_epub),
    ("fb2", export_fb2, import_fb2),
])
def test_heading_attributes_survive_epub_and_fb2_roundtrip(tmp_path, extension, exporter, importer):
    original = import_markdown(_source(tmp_path, "## A heading {#anchor .chapter data-role=section}\n"))
    output = tmp_path / f"heading.{extension}"
    exporter(original, output)
    converted = importer(output)
    heading_tags = {"h1", "h2", "h3", "h4", "h5", "h6"} if extension == "epub" else {"title"}
    heading = next(node for node in converted.walk()
                  if node.tag.split("}")[-1] in heading_tags)
    assert heading.attributes.get("id") == "anchor"
    assert "chapter" in heading.attributes.get("class", "").split()
    assert heading.attributes.get("data-role") == "section"
    markdown = render_text(converted, markdown=True)
    assert "{#anchor .chapter data-role=\"section\"}" in markdown


def test_heading_attribute_like_text_in_code_is_not_extracted(tmp_path):
    book = import_markdown(_source(tmp_path, """```md
# Example {#not-an-id .sample}
```

    # Indented {#also-not}

# Real {#real}
"""))
    heading = next(node for node in book.walk() if node.tag == "h1")
    assert heading.attributes.get("id") == "real"
    code = next(node for node in book.walk() if node.tag == "code")
    assert "{#not-an-id" in (code.text or "")


def test_invalid_or_duplicate_heading_attribute_syntax_is_left_literal(tmp_path):
    book = import_markdown(_source(tmp_path, "## Invalid {#one #two}\n"))
    heading = next(node for node in book.walk() if node.tag == "h2")
    assert "{#one #two}" in render_text(book, markdown=False)
    assert "id" not in heading.attributes


def test_heading_attribute_quoted_value_with_spaces_and_quotes_roundtrips(tmp_path):
    source = _source(tmp_path, r'''## Heading {#quoted title="A \"quoted\" value" .custom}
''')
    imported = import_markdown(source)
    heading = next(node for node in imported.walk() if node.tag == "h2")
    assert heading.attributes["title"] == 'A "quoted" value'
    exported = render_text(imported, markdown=True)
    reparsed = import_markdown(_source(tmp_path, exported))
    second = next(node for node in reparsed.walk() if node.tag == "h2")
    assert second.attributes["title"] == 'A "quoted" value'
    assert second.attributes["id"] == "quoted"
    assert second.attributes["class"] == "custom"


def test_heading_attributes_reject_event_handlers(tmp_path):
    book = import_markdown(_source(tmp_path, '## Unsafe {#unsafe onclick="alert(1)"}\n'))
    heading = next(node for node in book.walk() if node.tag == "h2")
    assert "onclick" not in heading.attributes
    assert "{#unsafe onclick" in render_text(book, markdown=False)


def test_heading_attributes_are_bound_to_source_heading_not_render_position(tmp_path):
    # The unannotated heading is nested in a blockquote and appears before the
    # annotated top-level heading. Attribute restoration must not zip headings
    # by position, which used to attach attributes to the wrong node.
    book = import_markdown(_source(tmp_path, "> ## Quoted heading\n\n## Target heading {#target .chapter}\n"))
    headings = [node for node in book.walk() if node.tag in {"h1", "h2", "h3", "h4", "h5", "h6"}]
    quoted = next(node for node in headings if "Quoted heading" in render_text_for_node(node))
    target = next(node for node in headings if "Target heading" in render_text_for_node(node))
    assert "id" not in quoted.attributes
    assert target.attributes["id"] == "target"
    assert target.attributes["class"] == "chapter"
    assert "EINKXTATTRMARKER" not in render_text(book, markdown=False)


def test_heading_attributes_work_in_nested_blockquotes_and_list_continuations(tmp_path):
    book = import_markdown(_source(tmp_path, """- list item

  ## Nested list heading {#list-heading .nested}

> ## Quoted heading {#quote-heading .quoted}
> ```md
> ## Code sample {#not-real}
> ```
"""))
    headings = [node for node in book.walk() if node.tag in {"h1", "h2", "h3", "h4", "h5", "h6"}]
    list_heading = next(node for node in headings if "Nested list heading" in render_text_for_node(node))
    quote_heading = next(node for node in headings if "Quoted heading" in render_text_for_node(node))
    assert list_heading.attributes["id"] == "list-heading"
    assert quote_heading.attributes["id"] == "quote-heading"
    assert all(node.attributes.get("id") != "not-real" for node in headings)
    code = next(node for node in book.walk() if node.tag == "code")
    assert "{#not-real}" in (code.text or "")


def test_repeated_heading_text_keeps_distinct_attribute_sets(tmp_path):
    book = import_markdown(_source(tmp_path, """## Same {#first .one}

## Same {#second .two}
"""))
    headings = [node for node in book.walk() if node.tag == "h2"]
    assert headings[0].attributes["id"] == "first"
    assert headings[0].attributes["class"] == "one"
    assert headings[1].attributes["id"] == "second"
    assert headings[1].attributes["class"] == "two"


@pytest.mark.parametrize(("extension", "exporter", "importer"), [
    ("epub", export_epub, import_epub),
    ("fb2", export_fb2, import_fb2),
])
def test_markdown_anchor_link_targets_heading_after_ebook_roundtrip(
    tmp_path, extension, exporter, importer
):
    source = _source(tmp_path, """[Jump to chapter](#chapter-2)

## Chapter Two {#chapter-2 .chapter data-order="2"}
""")
    original = import_markdown(source)
    output = tmp_path / f"anchor-link.{extension}"
    exporter(original, output)

    converted = importer(output)
    heading_tag = "h2" if extension == "epub" else "title"
    heading = next(
        node for node in converted.walk()
        if node.tag.split("}")[-1] == heading_tag
        and node.attributes.get("id") == "chapter-2"
    )
    link = next(node for node in converted.walk()
                if node.tag.split("}")[-1] == "a"
                and "Jump to chapter" in (node.text or ""))
    assert heading.attributes.get("class") == "chapter"
    assert heading.attributes.get("data-order") == "2"
    assert link.attributes.get("href") == "#chapter-2"

    markdown = render_text(converted, markdown=True)
    assert "[Jump to chapter](<#chapter-2>)" in markdown or (
        "[Jump to chapter](#chapter-2)" in markdown
    )
    assert "{#chapter-2 .chapter data-order=\"2\"}" in markdown
