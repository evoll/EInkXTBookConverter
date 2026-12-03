from pathlib import Path
from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.text import export_txt, export_markdown, render_text
from einkxt_book_converter.engine.native import can_convert_native
from einkxt_book_converter.conversion.dispatcher import convert_file


def sample_book():
    return BookDocument(
        metadata=BookMetadata(title='Demo', authors=['Author']),
        bodies=[ContentNode('body', children=[
            ContentNode('h2', children=[ContentNode('span', text='Chapter')]),
            ContentNode('p', children=[ContentNode('span', text='Hello '), ContentNode('strong', text='world')]),
            ContentNode('ul', children=[ContentNode('li', children=[ContentNode('p', text='Item')])]),
        ])],
    )


def test_markdown_export_preserves_basic_semantics(tmp_path):
    output = tmp_path / 'book.md'
    export_markdown(sample_book(), output)
    content = output.read_text(encoding='utf-8')
    assert '# Demo' in content
    assert '## Chapter' in content
    assert 'Hello **world**' in content
    assert '- Item' in content


def test_txt_export_strips_inline_markup(tmp_path):
    output = tmp_path / 'book.txt'
    export_txt(sample_book(), output)
    content = output.read_text(encoding='utf-8')
    assert 'Hello world' in content
    assert '**world**' not in content


def test_native_text_destinations_and_conversion(tmp_path):
    source = tmp_path / 'source.md'
    source.write_text('# Heading\n\nSome **text**.\n', encoding='utf-8')
    destination = tmp_path / 'out.txt'
    assert can_convert_native(source, destination)
    convert_file(source, destination)
    assert 'Heading' in destination.read_text(encoding='utf-8')


def test_markdown_export_preserves_gfm_task_state(tmp_path):
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('ul', children=[
            ContentNode('li', attributes={'data-task': 'checked'}, children=[ContentNode('p', text='Done')]),
            ContentNode('li', attributes={'data-task': 'unchecked'}, children=[ContentNode('p', text='Todo')]),
        ])
    ])])
    output = tmp_path / 'tasks.md'
    export_markdown(book, output)
    content = output.read_text(encoding='utf-8')
    assert '- [x] Done' in content
    assert '- [ ] Todo' in content


def test_markdown_export_escapes_plain_text_and_table_pipes(tmp_path):
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('p', children=[ContentNode('span', text='Literal *stars* and [brackets] and # heading')]),
        ContentNode('table', children=[ContentNode('tbody', children=[ContentNode('tr', children=[
            ContentNode('td', text='a|b'), ContentNode('td', text='c')
        ])])])
    ])])
    output = tmp_path / 'escaped.md'
    export_markdown(book, output)
    content = output.read_text(encoding='utf-8')
    assert r'\*stars\*' in content
    assert r'\[brackets\]' in content
    assert '<table>' in content
    assert '<td>a|b</td>' in content
    assert r'a\|b' not in content


def test_markdown_export_uses_safe_code_fence_and_link_destination(tmp_path):
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('p', children=[ContentNode('code', text='value ` inside'),
                                  ContentNode('a', text='link', attributes={'href': 'https://example.org/a b'})]),
        ContentNode('pre', children=[ContentNode('code', text='```inside')])
    ])])
    output = tmp_path / 'safe.md'
    export_markdown(book, output)
    content = output.read_text(encoding='utf-8')
    assert '``value ` inside``' in content
    assert '[link](<https://example.org/a%20b>)' in content
    assert '````' in content


def test_markdown_export_round_trip_semantics(tmp_path):
    source = tmp_path / 'roundtrip.md'
    source.write_text('''# Heading

A **bold** and *italic* word, ~~deleted~~, and [link](https://example.org).

- [x] Done
- [ ] Todo

| A | B |
| --- | --- |
| one | two |
''', encoding='utf-8')
    from einkxt_book_converter.importers.text import import_markdown
    original = import_markdown(source)
    first = tmp_path / 'first.md'
    export_markdown(original, first)
    second_book = import_markdown(first)
    second = tmp_path / 'second.md'
    export_markdown(second_book, second)
    text = second.read_text(encoding='utf-8')
    assert '**bold**' in text and '*italic*' in text and '~~deleted~~' in text
    assert 'https://example.org' in text
    assert '- [x] Done' in text and '- [ ] Todo' in text
    assert '| one | two |' in text


def test_explicit_ebook_title_is_still_exported_to_txt(tmp_path):
    book = BookDocument(metadata=BookMetadata(title='Explicit title'), bodies=[
        ContentNode('body', children=[ContentNode('p', text='Body text')])
    ])
    output = tmp_path / 'explicit-title.txt'
    export_txt(book, output)
    assert output.read_text(encoding='utf-8') == 'Explicit title\n\nBody text\n'


def test_native_txt_to_txt_does_not_insert_filename_as_first_paragraph(tmp_path):
    source = tmp_path / 'Imported title.txt'
    source.write_text("Opening\n\nBody", encoding='utf-8')
    destination = tmp_path / 'converted.txt'
    convert_file(source, destination, clean=False)
    assert destination.read_text(encoding='utf-8') == "Opening\n\nBody\n"


def test_markdown_export_converts_fb2_chapter_title_to_heading(tmp_path):
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('title', children=[ContentNode('p', children=[
            ContentNode('span', text='Chapter '), ContentNode('strong', text='One')
        ])]),
        ContentNode('p', text='Chapter body.')
    ])])
    output = tmp_path / 'chapter.md'
    export_markdown(book, output)
    rendered = output.read_text(encoding='utf-8')
    assert '## Chapter **One**' in rendered
    assert '<title>' not in rendered and '</title>' not in rendered
    assert r'Chapter body\.' in rendered


def test_markdown_fb2_markdown_roundtrip_keeps_chapter_title_semantic(tmp_path):
    from einkxt_book_converter.importers.fb2 import import_fb2
    from einkxt_book_converter.engine.native import convert_native

    source = tmp_path / 'chapter.md'
    fb2 = tmp_path / 'chapter.fb2'
    result = tmp_path / 'roundtrip.md'
    source.write_text('# Chapter One\n\nChapter body with **bold**.\n', encoding='utf-8')
    convert_native(source, fb2, clean=False)
    imported = import_fb2(fb2)
    export_markdown(imported, result)
    rendered = result.read_text(encoding='utf-8')
    assert '## Chapter One' in rendered
    assert r'Chapter body with **bold**\.' in rendered
    assert '<title>' not in rendered


def test_markdown_export_copies_embedded_image_and_rewrites_src(tmp_path):
    book = BookDocument(
        bodies=[ContentNode('body', children=[ContentNode('p', children=[
            ContentNode('img', attributes={'src': 'images/cover.png', 'alt': 'Cover'})
        ])])],
        resources={'images/cover.png': ('image/png', b'PNG-DATA')},
    )
    output = tmp_path / 'export.md'
    export_markdown(book, output)
    rendered = output.read_text(encoding='utf-8')
    copied = tmp_path / 'export_resources' / 'cover.png'
    assert copied.read_bytes() == b'PNG-DATA'
    assert '![Cover](<export_resources/cover.png>)' in rendered


def test_markdown_export_keeps_remote_image_and_does_not_overwrite_asset(tmp_path):
    resources = tmp_path / 'export_resources'
    resources.mkdir()
    (resources / 'cover.png').write_bytes(b'USER FILE')
    book = BookDocument(
        bodies=[ContentNode('body', children=[ContentNode('p', children=[
            ContentNode('img', attributes={'src': 'cover.png', 'alt': 'Local'}),
            ContentNode('img', attributes={'src': 'https://example.org/a.png', 'alt': 'Remote'}),
        ])])],
        resources={'cover.png': ('image/png', b'BOOK IMAGE')},
    )
    output = tmp_path / 'export.md'
    export_markdown(book, output)
    assert (resources / 'cover.png').read_bytes() == b'USER FILE'
    assert (resources / 'cover_*.png').exists() is False
    assert 'https://example.org/a.png' in output.read_text(encoding='utf-8')
    copied = list(resources.glob('cover_*_1.png'))
    assert copied and copied[0].read_bytes() == b'BOOK IMAGE'


def test_markdown_export_refuses_symlink_resource_directory(tmp_path):
    outside = tmp_path / 'outside'
    outside.mkdir()
    resource_dir = tmp_path / 'out_resources'
    try:
        resource_dir.symlink_to(outside, target_is_directory=True)
    except (OSError, NotImplementedError):
        import pytest
        pytest.skip('directory symlinks are unavailable on this platform')
    book = BookDocument(
        bodies=[ContentNode('body', children=[ContentNode('img', attributes={'src': 'image.png'})])],
        resources={'image.png': ('image/png', b'bytes')},
    )
    import pytest
    with pytest.raises(ValueError, match='must not be a symlink'):
        export_markdown(book, tmp_path / 'out.md')
    assert list(outside.iterdir()) == []


def test_markdown_export_is_repeatable_and_does_not_mutate_book(tmp_path):
    image = ContentNode('img', attributes={
        'src': 'images/cover.png?size=large#preview',
        'alt': 'Cover',
    })
    book = BookDocument(
        bodies=[ContentNode('body', children=[ContentNode('p', children=[image])])],
        resources={'images/cover.png': ('image/png', b'IMAGE BYTES')},
    )

    first = tmp_path / 'first.md'
    second = tmp_path / 'nested' / 'second.md'
    export_markdown(book, first)
    export_markdown(book, second)

    # The in-memory document keeps the original resource identifier.
    assert image.attributes['src'] == 'images/cover.png?size=large#preview'
    first_text = first.read_text(encoding='utf-8')
    second_text = second.read_text(encoding='utf-8')
    assert 'first_resources/cover.png?size=large#preview' in first_text
    assert 'second_resources/cover.png?size=large#preview' in second_text
    assert (tmp_path / 'first_resources' / 'cover.png').read_bytes() == b'IMAGE BYTES'
    assert (tmp_path / 'nested' / 'second_resources' / 'cover.png').read_bytes() == b'IMAGE BYTES'


def test_markdown_export_falls_back_when_thead_contains_data_cells():
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('table', children=[
            ContentNode('thead', children=[ContentNode('tr', children=[
                ContentNode('td', text='Not a semantic header')
            ])]),
            ContentNode('tbody', children=[ContentNode('tr', children=[
                ContentNode('td', text='Data')
            ])]),
        ])
    ])])

    rendered = render_text(book, markdown=True)
    assert '<thead>' in rendered
    assert '<td>Not a semantic header</td>' in rendered
    assert '| Not a semantic header |' not in rendered


def test_markdown_export_preserves_block_and_multiline_table_cells():
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('table', children=[
            ContentNode('thead', children=[ContentNode('tr', children=[
                ContentNode('th', children=[ContentNode('p', text='Heading')])
            ])]),
            ContentNode('tbody', children=[ContentNode('tr', children=[
                ContentNode('td', text='First line\nSecond line')
            ])]),
        ])
    ])])

    rendered = render_text(book, markdown=True)
    assert '<p>Heading</p>' in rendered
    assert 'First line\nSecond line' in rendered
    assert '| Heading |' not in rendered


def test_native_txt_export_rejects_text_loss(tmp_path, monkeypatch):
    from einkxt_book_converter.engine.native import convert_native

    source = tmp_path / "source.txt"
    destination = tmp_path / "broken.txt"
    source.write_text("Keep every source sentence.\n\nSecond paragraph.", encoding="utf-8")

    def truncated(_book, path):
        path.write_text("Keep every source sentence.\n", encoding="utf-8")

    monkeypatch.setattr("einkxt_book_converter.engine.native.export_txt", truncated)
    import pytest
    with pytest.raises(RuntimeError, match="text validation"):
        convert_native(source, destination, clean=False)
    assert not destination.exists()


def test_native_markdown_export_rejects_text_loss(tmp_path, monkeypatch):
    from einkxt_book_converter.engine.native import convert_native

    source = tmp_path / "source.txt"
    destination = tmp_path / "broken.md"
    source.write_text("First source paragraph.\n\nSecond source paragraph.", encoding="utf-8")

    def truncated(_book, path):
        path.write_text("First source paragraph.\n", encoding="utf-8")

    monkeypatch.setattr("einkxt_book_converter.engine.native.export_markdown", truncated)
    import pytest
    with pytest.raises(RuntimeError, match="text validation"):
        convert_native(source, destination, clean=False)
    assert not destination.exists()
