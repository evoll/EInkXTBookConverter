"""Focused semantic regression fixtures for CommonMark 0.31.2 and GFM.

These tests exercise the converter's semantic model, not HTML byte-for-byte
renderer conformance. The full upstream spec suite remains a separate audit.
"""
from __future__ import annotations

import pytest

from einkxt_book_converter.importers.text import import_markdown


def _import(tmp_path, text):
    path = tmp_path / "fixture.md"
    path.write_text(text, encoding="utf-8")
    return import_markdown(path)


def _tags(book):
    return [node.tag.lower() for node in book.walk()]


@pytest.mark.parametrize(
    ("markdown", "expected"),
    [
        ("Title\n=====\n", "h1"),                         # Setext heading
        ("Title\n-----\n", "h2"),                         # Setext heading
        ("    indented code\n", "pre"),                    # Indented code
        ("~~~js\nconst x = 1;\n~~~\n", "pre"),            # Tilde fence
        ("> quote\n>\n> second\n", "blockquote"),         # Quote with blank line
        ("- one\n\n- two\n", "ul"),                      # Loose list
        ("3) first\n4) second\n", "ol"),                   # Ordered delimiter
        ("***\n", "hr"),                                  # Thematic break
        ("![alt](image.png)\n", "img"),                    # Image
        ("[text](<https://example.org/a b>)\n", "a"),       # Angle destination
        ("`code *literal*`\n", "code"),                     # Code span literal
        ("**bold _nested_**\n", "strong"),                 # Nested emphasis
        ("A &amp; B\n", "span"),                            # Character reference
        ("line 1  \nline 2\n", "br"),                      # Hard line break
        ("<div data-x=\"1\">\nraw\n</div>\n", "div"),  # Raw HTML block
        ("- [X] done\n- [ ] todo\n", "input"),              # GFM task list
        ("| A | B |\n|---|---:|\n| x | y |\n", "table"), # GFM table
        ("~~deleted~~\n", "del"),                             # GFM strikethrough
        ("https://example.org\n", "a"),                    # GFM autolink literal
        ("<script>alert(1)</script>\n", "body"),            # GFM tagfilter escaped
    ],
)
def test_commonmark_gfm_semantic_feature_fixtures(tmp_path, markdown, expected):
    book = _import(tmp_path, markdown)
    assert expected in _tags(book), markdown


def test_commonmark_block_precedence_and_escaped_markers(tmp_path):
    book = _import(tmp_path, """- `one
- two`

\\*literal asterisk\\* and \\_underscore\\_.
""")
    tags = _tags(book)
    assert tags.count("li") == 2
    text = "".join(node.text or "" for node in book.walk())
    assert "literal asterisk" in text
    assert "underscore" in text


def test_gfm_task_state_and_table_alignment_are_semantic(tmp_path):
    book = _import(tmp_path, """- [x] checked
- [ ] unchecked

| L | C | R |
|:--|:--:|--:|
| a | b | c |
""")
    items = [node for node in book.walk() if node.tag == "li"]
    assert [item.attributes.get("data-task") for item in items] == ["checked", "unchecked"]
    cells = [node for node in book.walk() if node.tag in {"th", "td"}]
    assert cells[0].attributes.get("style") == "text-align:left"
    assert cells[1].attributes.get("style") == "text-align:center"
    assert cells[2].attributes.get("style") == "text-align:right"


def test_gfm_tagfilter_escapes_all_disallowed_tag_families(tmp_path):
    book = _import(tmp_path, """<script>x</script>
<style>x</style>
<iframe src=\"x\"></iframe>
<plaintext>x
""")
    tags = _tags(book)
    assert not {"script", "style", "iframe", "plaintext"}.intersection(tags)
    rendered_text = "".join(node.text or "" for node in book.walk())
    # Stage 4.36 removes active raw-HTML elements and their contents after
    # markdown-it's GFM tagfilter has prevented them becoming model elements.
    assert "<script" not in rendered_text
    assert "<style" not in rendered_text
    assert "<iframe" not in rendered_text
    assert "<plaintext" in rendered_text


def test_commonmark_reference_link_title_and_normalized_label(tmp_path):
    book = _import(tmp_path, """A [reference][My Ref].

[my ref]: https://example.org/ \"reference title\"
""")
    link = next(node for node in book.walk() if node.tag == "a")
    assert link.attributes.get("href") == "https://example.org/"
    assert link.attributes.get("title") == "reference title"
