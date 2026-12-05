from pathlib import Path

from einkxt_book_converter.exporters.text import render_text
from einkxt_book_converter.exporters.epub import export_epub
from einkxt_book_converter.exporters.fb2 import export_fb2
from einkxt_book_converter.importers.text import import_markdown
from einkxt_book_converter.importers.epub import import_epub
from einkxt_book_converter.importers.fb2 import import_fb2
from einkxt_book_converter.engine.footnote_semantics import inspect_footnotes


def _write(tmp_path: Path, source: str) -> Path:
    path = tmp_path / "footnotes.md"
    path.write_text(source, encoding="utf-8")
    return path


def _footnote_nodes(book):
    notes = [n for n in book.walk() if n.attributes.get("data-markdown-footnote-label")]
    refs = [n for n in book.walk() if n.attributes.get("data-markdown-footnote-ref")]
    return notes, refs


def test_gfm_footnotes_import_and_markdown_roundtrip(tmp_path):
    source = _write(tmp_path, """Reference[^Note] and second[^note].

[^NOTE]: Footnote **bold** text.
    Continued line.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1
    assert len(refs) == 2
    assert notes[0].attributes["data-markdown-footnote-label"] == "NOTE"
    assert notes[0].attributes["epub:type"] == "footnote"
    assert all(ref.attributes["epub:type"] == "noteref" for ref in refs)
    assert not any("footnotes" in message.lower() for message in book.diagnostics)

    markdown = render_text(book, markdown=True)
    assert "Reference[^NOTE]" in markdown and "second[^NOTE]" in markdown
    assert "[^NOTE]: Footnote **bold** text\\." in markdown
    reparsed = import_markdown(_write(tmp_path, markdown))
    notes2, refs2 = _footnote_nodes(reparsed)
    assert len(notes2) == 1 and len(refs2) == 2


def test_footnotes_are_not_extracted_from_code_and_undefined_refs_warn(tmp_path):
    source = _write(tmp_path, """```md
[^inside]: code example
[^inside]
```

Missing[^unknown].
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert notes == [] and refs == []
    assert any("Undefined Markdown footnote reference: unknown" in item
               for item in book.diagnostics)
    assert "[^inside]: code example" in render_text(book, markdown=True)


def test_footnote_semantics_survive_epub_and_fb2_roundtrip(tmp_path):
    source = _write(tmp_path, """Text[^n] and again[^n].

[^n]: Note body with *emphasis*.
""")
    original = import_markdown(source)
    for suffix, exporter, importer in (
        ("epub", export_epub, import_epub),
        ("fb2", export_fb2, import_fb2),
    ):
        output = tmp_path / f"footnotes.{suffix}"
        exporter(original, output)
        converted = importer(output)
        notes, refs = _footnote_nodes(converted)
        assert len(notes) == 1
        assert len(refs) == 2
        report = inspect_footnotes(converted)
        assert not report.noterefs_without_targets
        assert not report.notes_without_backlinks
        markdown = render_text(converted, markdown=True)
        assert "Text[^n]" in markdown and "again[^n]" in markdown
        assert "[^n]: Note body with *emphasis*\\." in markdown


def test_inline_code_footnote_reference_is_literal_and_unused_definition_omitted(tmp_path):
    source = _write(tmp_path, """Literal `[^note]` and a real[^note].

[^note]: Used note.
[^unused]: This should not appear.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1 and len(refs) == 1
    exported = render_text(book, markdown=True)
    assert "Literal `[^note]`" in exported
    assert "[^unused]" not in exported


def test_footnote_labels_with_spaces_and_duplicate_definition_diagnostic(tmp_path):
    source = _write(tmp_path, """Text[^long label].

[^long label]: First definition.
[^LONG   LABEL]: Duplicate definition.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1 and len(refs) == 1
    assert any("Duplicate Markdown footnote definition" in item
               for item in book.diagnostics)
    assert "[^long label]" in render_text(book, markdown=True)


def test_nested_footnote_reference_is_resolved_and_roundtrips(tmp_path):
    source = _write(tmp_path, """Main reference[^main].

[^main]: Main note points to a nested note[^child].
[^child]: Nested note text.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 2
    assert len(refs) == 2
    assert {n.attributes['data-markdown-footnote-label'] for n in notes} == {'main', 'child'}
    markdown = render_text(book, markdown=True)
    assert "Main note points to a nested note[^child]" in markdown
    assert "[^child]: Nested note text" in markdown
    reparsed = import_markdown(_write(tmp_path, markdown))
    notes2, refs2 = _footnote_nodes(reparsed)
    assert len(notes2) == 2 and len(refs2) == 2


def test_cyclic_footnote_dependencies_are_finite_and_warn_free(tmp_path):
    source = _write(tmp_path, """Main[^a].

[^a]: A references B[^b].
[^b]: B references A[^a].
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 2
    assert len(refs) == 3
    assert not any('Undefined Markdown footnote' in warning
                   for warning in book.diagnostics)
    report = inspect_footnotes(book)
    assert not report.noterefs_without_targets
    assert not report.notes_without_backlinks


def test_footnote_definition_inside_blockquote_is_extracted_and_roundtrips(tmp_path):
    source = _write(tmp_path, "> Quoted reference[^q].\n>\n> [^q]: Note in quote.\n>     Continued quoted note.\n")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1 and len(refs) == 1
    assert "Note in quote\\." in render_text(book, markdown=True)
    assert "Continued quoted note\\." in render_text(book, markdown=True)
    assert not any("Undefined Markdown footnote" in item for item in book.diagnostics)


def test_footnote_definition_inside_list_item_is_extracted(tmp_path):
    source = _write(tmp_path, "- List reference[^item].\n- [^item]: List footnote text.\n")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1 and len(refs) == 1
    assert "List footnote text\\." in render_text(book, markdown=True)
    assert not any("Undefined Markdown footnote" in item for item in book.diagnostics)


def test_footnote_definition_in_blockquote_code_is_not_extracted(tmp_path):
    source = _write(tmp_path, "> ```md\n> [^fake]: literal example\n> ```\n")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert notes == [] and refs == []
    assert "[^fake]: literal example" in render_text(book, markdown=True)

def test_footnote_paragraph_after_blank_indented_code_stays_in_note(tmp_path):
    source = _write(tmp_path, """Text[^note].

[^note]:
    > Quoted note text.

        A code block.

    Trailing paragraph belongs to the note.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1 and len(refs) == 1

    def text_content(node):
        return (node.text or "") + "".join(
            (child.text or "") + "".join(text_content(grandchild) for grandchild in child.children)
            for child in node.children
        )

    assert "Trailing paragraph belongs to the note." in text_content(notes[0])



def test_footnote_reference_inside_blockquote_fence_is_literal(tmp_path):
    source = _write(tmp_path, """Quoted code:
> ```md
> Literal[^note] inside quoted fence.
> ```

Real reference[^note].

[^note]: Actual note.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1
    assert len(refs) == 1
    markdown = render_text(book, markdown=True)
    assert "Literal[^note] inside quoted fence." in markdown
    assert "Real reference[^note]" in markdown



def test_footnote_reference_inside_list_fence_is_literal(tmp_path):
    source = _write(tmp_path, """- Example code:
  ```md
  Literal[^note] inside list fence.
  ```

Real reference[^note].

[^note]: Actual note.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1
    assert len(refs) == 1
    markdown = render_text(book, markdown=True)
    assert "Literal[^note] inside list fence." in markdown
    assert "Real reference[^note]" in markdown


def test_unclosed_blockquote_fence_does_not_hide_following_top_level_footnote(tmp_path):
    source = _write(tmp_path, """\
> ```md
> Literal[^fake] inside quoted code.
>
Outside[^real].

[^real]: Real note outside the quote.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1
    assert len(refs) == 1
    assert notes[0].attributes["data-markdown-footnote-label"] == "real"
    rendered = render_text(book, markdown=True)
    assert "Literal[^fake] inside quoted code." in rendered
    assert "Outside[^real]" in rendered


def test_unclosed_list_fence_does_not_hide_following_top_level_footnote(tmp_path):
    source = _write(tmp_path, """\
- Example code:
  ```md
  Literal[^fake] inside list code.
  
Outside[^real].

[^real]: Real note outside the list.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1
    assert len(refs) == 1
    assert notes[0].attributes["data-markdown-footnote-label"] == "real"
    rendered = render_text(book, markdown=True)
    assert "Literal[^fake] inside list code." in rendered
    assert "Outside[^real]" in rendered



def test_unclosed_fence_in_list_inside_blockquote_does_not_hide_top_level_footnote(tmp_path):
    source = _write(tmp_path, """\\
> - Example code:
>   ```md
>   Literal[^fake] inside nested container code.

Outside[^real].

[^real]: Real note after the blockquote and list.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1
    assert len(refs) == 1
    assert notes[0].attributes["data-markdown-footnote-label"] == "real"
    rendered = render_text(book, markdown=True)
    assert "Literal[^fake] inside nested container code." in rendered
    assert "Outside[^real]" in rendered



def test_footnote_definition_inside_list_nested_in_blockquote(tmp_path):
    source = _write(tmp_path, """\\
> - Quoted list reference[^nested].
>   - [^nested]: Nested container note.
>     Continuation of nested note.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1
    assert len(refs) == 1
    assert notes[0].attributes["data-markdown-footnote-label"] == "nested"
    rendered = render_text(book, markdown=True)
    assert "Quoted list reference[^nested]" in rendered
    assert "Nested container note\\." in rendered
    assert "Continuation of nested note\\." in rendered


def test_deep_mixed_container_footnotes_keep_sibling_boundaries(tmp_path):
    source = _write(tmp_path, """\\
> - Outer item.
>   - Deep reference[^deep].
>   - [^deep]: Deep note body.
>     Continued deep note.
>   - Sibling reference[^sibling].
>   - [^sibling]: Sibling note body.
>     Continued sibling note.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 2
    assert len(refs) == 2
    by_label = {n.attributes["data-markdown-footnote-label"]: n for n in notes}

    def text_content(node):
        return (node.text or "") + "".join(
            text_content(child) for child in node.children
        )

    assert "Deep note body." in text_content(by_label["deep"])
    assert "Continued deep note." in text_content(by_label["deep"])
    assert "Sibling reference" not in text_content(by_label["deep"])
    assert "Sibling note body." in text_content(by_label["sibling"])
    assert "Continued sibling note." in text_content(by_label["sibling"])

    rendered = render_text(book, markdown=True)
    assert "Deep reference[^deep]" in rendered
    assert "Sibling reference[^sibling]" in rendered
    assert "[^deep]: Deep note body\\." in rendered
    assert "[^sibling]: Sibling note body\\." in rendered
    report = inspect_footnotes(book)
    assert not report.noterefs_without_targets
    assert not report.notes_without_backlinks


def test_nested_blockquote_list_footnote_continuation_does_not_consume_next_item(tmp_path):
    source = _write(tmp_path, """\\
> - First item with reference[^first].
>   - [^first]: First note.
>     First continuation.
>   - Second item remains ordinary content.
""")
    book = import_markdown(source)
    notes, refs = _footnote_nodes(book)
    assert len(notes) == 1
    assert len(refs) == 1

    def text_content(node):
        return (node.text or "") + "".join(
            text_content(child) for child in node.children
        )

    note_text = text_content(notes[0])
    assert "First note." in note_text
    assert "First continuation." in note_text
    assert "Second item remains ordinary content." not in note_text
    rendered = render_text(book, markdown=True)
    assert "Second item remains ordinary content\\." in rendered
