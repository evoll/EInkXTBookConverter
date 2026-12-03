from einkxt_book_converter.importers.text import import_txt, import_markdown


def test_txt_paragraphs_and_cp1251(tmp_path):
    p = tmp_path / 'novel.txt'
    p.write_bytes('Глава 1\n\nТекст\nпродолжение'.encode('cp1251'))
    book = import_txt(p)
    assert book.metadata.title == 'novel'
    assert [n.text for n in book.bodies[0].children] == ['Глава 1', 'Текст продолжение']


def test_markdown_headings_lists_and_quotes(tmp_path):
    p = tmp_path / 'book.md'
    p.write_text('# Глава\n\nАбзац\nещё строка\n\n- один\n- два\n\n> цитата', encoding='utf-8')
    book = import_markdown(p)
    nodes = book.bodies[0].children
    assert nodes[0].tag == 'h1'
    assert nodes[1].children[0].text == 'Абзац ещё строка'
    assert nodes[2].tag == 'ul' and len(nodes[2].children) == 2
    assert nodes[3].tag == 'blockquote'


def test_markdown_inline_code_links_and_table(tmp_path):
    p = tmp_path / 'features.md'
    p.write_text('Text **bold** *italic* `code` [site](https://example.com)\n\n| A | B |\n|---|---|\n| x | y |', encoding='utf-8')
    book = import_markdown(p)
    nodes = book.bodies[0].children
    assert [n.tag for n in nodes[0].children] == ['span', 'strong', 'span', 'em', 'span', 'code', 'span', 'a']
    assert nodes[1].tag == 'table'
    assert nodes[1].children[0].children[0].children[0].tag == 'th'


def test_markdown_fenced_code(tmp_path):
    p = tmp_path / 'code.md'
    p.write_text('```python\nprint(1)\n```', encoding='utf-8')
    node = import_markdown(p).bodies[0].children[0]
    assert node.tag == 'pre' and node.children[0].text == 'print(1)'


def test_markdown_commonmark_reference_links_and_nested_inline(tmp_path):
    p = tmp_path / 'reference.md'
    p.write_text('''## Title

A [reference link][ref] with **bold and *nested italic***, escaped \\* and ~~removed~~.

[ref]: https://example.org "Example"
''', encoding='utf-8')
    book = import_markdown(p)
    nodes = book.bodies[0].children
    assert nodes[0].tag == 'h2'
    para = nodes[1]
    assert any(n.tag == 'a' and n.attributes.get('href') == 'https://example.org' for n in para.children)
    assert any(n.tag == 'strong' for n in para.children)
    assert any(n.tag in {'s', 'del'} for n in para.children)


def test_markdown_nested_lists_fenced_code_and_gfm_table(tmp_path):
    p = tmp_path / 'nested.md'
    p.write_text('''- parent
  - child
    1. nested ordered

---

```text
literal *markup*
```

| Left | Right |
|:-----|------:|
| a | b |
''', encoding='utf-8')
    book = import_markdown(p)
    tags = [n.tag for n in book.bodies[0].children]
    assert 'ul' in tags and 'hr' in tags and 'pre' in tags and 'table' in tags
    outer = book.bodies[0].children[0]
    assert any(n.tag == 'ul' for n in outer.children[0].children)


def test_gfm_task_list_items_are_semantic_and_checked_state_preserved(tmp_path):
    p = tmp_path / 'tasks.md'
    p.write_text('- [x] finished\n- [ ] pending\n', encoding='utf-8')
    book = import_markdown(p)
    items = book.bodies[0].children[0].children
    assert items[0].attributes.get('data-task') == 'checked'
    assert items[1].attributes.get('data-task') == 'unchecked'
    assert any(n.tag == 'input' and 'checked' in n.attributes for n in items[0].children)
    assert any(n.tag == 'input' and 'checked' not in n.attributes for n in items[1].children)


def test_gfm_autolink_literals_url_www_and_email(tmp_path):
    p = tmp_path / 'autolinks.md'
    p.write_text('Visit https://example.com/path, www.example.org and user@example.net.', encoding='utf-8')
    para = import_markdown(p).bodies[0].children[0]
    links = [n for n in para.children if n.tag == 'a']
    assert [n.attributes['href'] for n in links] == [
        'https://example.com/path', 'http://www.example.org', 'mailto:user@example.net'
    ]
    assert links[0].text == 'https://example.com/path'


def test_gfm_tagfilter_escapes_disallowed_raw_html(tmp_path):
    p = tmp_path / 'unsafe.md'
    p.write_text('<script>alert(1)</script>\n\nNormal <em>HTML</em>.', encoding='utf-8')
    book = import_markdown(p)
    body = book.bodies[0]
    all_nodes = list(book.walk())
    assert not any(n.tag == 'script' for n in all_nodes)
    assert '<script>alert(1)</script>' not in ''.join(n.text or '' for n in all_nodes)
    assert any('active HTML element' in message for message in book.diagnostics)
    assert any(n.tag == 'em' for n in body.children[0].children)


def test_txt_bom_detection_utf16_and_utf32(tmp_path):
    for encoding in ('utf-16', 'utf-32'):
        path = tmp_path / f'{encoding}.txt'
        path.write_bytes('Заголовок\n\nТекст'.encode(encoding))
        book = import_txt(path)
        assert [node.text for node in book.bodies[0].children] == ['Заголовок', 'Текст']
        assert book.properties['text_encoding'] == encoding


def test_txt_explicit_encoding_and_line_mode(tmp_path):
    path = tmp_path / 'lines.txt'
    path.write_bytes('Первая строка\nВторая строка'.encode('cp1251'))
    book = import_txt(path, encoding='cp1251', line_mode='lines')
    assert [node.text for node in book.bodies[0].children] == ['Первая строка', 'Вторая строка']
    assert book.properties['text_encoding'] == 'cp1251'
    assert book.properties['txt_line_mode'] == 'lines'


def test_txt_invalid_line_mode_rejected(tmp_path):
    path = tmp_path / 'empty.txt'
    path.write_text('text', encoding='utf-8')
    import pytest
    with pytest.raises(ValueError, match='line_mode'):
        import_txt(path, line_mode='guess')


def test_markdown_bom_and_explicit_encoding(tmp_path):
    path = tmp_path / 'bom.md'
    path.write_bytes('# Heading\n\nText'.encode('utf-8-sig'))
    book = import_markdown(path)
    assert book.bodies[0].children[0].tag == 'h1'
    assert book.properties['text_encoding'] == 'utf-8-sig'


def test_gfm_autolink_literals_case_insensitive_and_punctuation_boundaries(tmp_path):
    path = tmp_path / 'autolink-boundaries.md'
    path.write_text(
        'HTTPS://Example.COM/a_(b). WWW.Example.org/path, '
        'User@Example.NET; and `https://code.example` plus '
        '[already linked](https://linked.example).',
        encoding='utf-8',
    )
    book = import_markdown(path)
    links = [node for node in book.walk() if node.tag == 'a']
    assert [(node.text, node.attributes.get('href')) for node in links] == [
        ('HTTPS://Example.COM/a_(b)', 'HTTPS://Example.COM/a_(b)'),
        ('WWW.Example.org/path', 'http://WWW.Example.org/path'),
        ('User@Example.NET', 'mailto:User@Example.NET'),
        ('already linked', 'https://linked.example'),
    ]
    # The code span remains code and is not converted into a link.
    code = next(node for node in book.walk() if node.tag == 'code')
    assert code.text == 'https://code.example'


def test_text_encoding_inspection_reports_bom_and_utf8(tmp_path):
    from einkxt_book_converter.importers.text import inspect_text_encoding
    bom = tmp_path / 'bom.txt'
    bom.write_bytes('Текст'.encode('utf-8-sig'))
    info = inspect_text_encoding(bom)
    assert info['encoding'] == 'utf-8-sig'
    assert info['method'] == 'BOM'
    assert info['confidence'] == 'high'
    assert info['bom_bytes'] == 3

    utf8 = tmp_path / 'utf8.txt'
    utf8.write_text('Простой текст', encoding='utf-8')
    info = inspect_text_encoding(utf8)
    assert info['encoding'] == 'utf-8'
    assert info['method'] == 'strict UTF-8 validation'
    assert info['confidence'] == 'high'


def test_text_encoding_inspection_warns_for_legacy_fallback(tmp_path):
    from einkxt_book_converter.importers.text import inspect_text_encoding
    path = tmp_path / 'legacy.txt'
    path.write_bytes('Привет'.encode('cp1251'))
    info = inspect_text_encoding(path)
    assert info['encoding'] == 'cp1251'
    assert info['confidence'] == 'low'
    assert any('heuristic' in warning for warning in info['warnings'])


def test_encoding_inspection_and_import_share_decoder_selection(tmp_path):
    from einkxt_book_converter.importers.text import inspect_text_encoding

    payload = 'Заголовок\n\nТекст'
    samples = [
        (payload.encode('utf-8-sig'), 'utf-8-sig'),
        (payload.encode('utf-16'), 'utf-16'),
        (payload.encode('utf-32'), 'utf-32'),
        (b'\xff\xfe' + payload.encode('utf-16-le'), 'utf-16'),
        (b'\xfe\xff' + payload.encode('utf-16-be'), 'utf-16'),
        (b'\xff\xfe\x00\x00' + payload.encode('utf-32-le'), 'utf-32'),
        (b'\x00\x00\xfe\xff' + payload.encode('utf-32-be'), 'utf-32'),
    ]
    for index, (data, expected_codec) in enumerate(samples):
        path = tmp_path / f'bom-{index}.txt'
        path.write_bytes(data)
        diagnostics = inspect_text_encoding(path)
        book = import_txt(path)
        assert diagnostics['encoding'] == expected_codec
        assert book.properties['text_encoding'] == diagnostics['encoding']
        assert [node.text for node in book.bodies[0].children] == ['Заголовок', 'Текст']


def test_empty_txt_has_consistent_utf8_diagnostics(tmp_path):
    from einkxt_book_converter.importers.text import inspect_text_encoding

    path = tmp_path / 'empty.txt'
    path.write_bytes(b'')
    diagnostics = inspect_text_encoding(path)
    book = import_txt(path)
    assert diagnostics['encoding'] == 'utf-8'
    assert diagnostics['method'] == 'strict UTF-8 validation'
    assert book.properties['text_encoding'] == diagnostics['encoding']
    assert book.bodies == []


def test_legacy_fallback_diagnostics_match_import_metadata(tmp_path):
    from einkxt_book_converter.importers.text import inspect_text_encoding

    path = tmp_path / 'legacy-1251.txt'
    path.write_bytes('Русский текст'.encode('cp1251'))
    diagnostics = inspect_text_encoding(path)
    book = import_txt(path)
    assert diagnostics['encoding'] == 'cp1251'
    assert diagnostics['confidence'] == 'low'
    assert book.properties['text_encoding'] == diagnostics['encoding']
    assert book.bodies[0].children[0].text == 'Русский текст'


def test_txt_filename_title_is_metadata_not_source_text(tmp_path):
    """The input filename becomes ebook metadata, not an injected TXT/MD heading."""
    from einkxt_book_converter.exporters.text import export_txt, export_markdown

    source = tmp_path / 'My Novel.txt'
    source.write_text('First paragraph\n\nSecond paragraph', encoding='utf-8')
    book = import_txt(source)
    assert book.metadata.title == 'My Novel'
    assert book.properties['title_inferred_from_filename'] is True

    txt = tmp_path / 'roundtrip.txt'
    export_txt(book, txt)
    assert txt.read_text(encoding='utf-8') == 'First paragraph\n\nSecond paragraph\n'

    md = tmp_path / 'roundtrip.md'
    export_markdown(book, md)
    content = md.read_text(encoding='utf-8')
    assert not content.startswith('# My Novel')
    assert 'First paragraph' in content and 'Second paragraph' in content


def test_gfm_alert_blocks_are_semantic_and_not_reported_unsupported(tmp_path):
    from einkxt_book_converter.exporters.text import render_text

    path = tmp_path / 'alerts.md'
    path.write_text('''> [!WARNING]
> Preserve this warning.
> Second line.

> [!TIP] Inline tip text.
''', encoding='utf-8')
    book = import_markdown(path)
    alerts = [node for node in book.walk() if node.tag == 'blockquote' and node.attributes.get('data-gfm-alert')]
    assert [node.attributes['data-gfm-alert'] for node in alerts] == ['warning', 'tip']
    assert not any('GFM alert blocks' in message for message in book.diagnostics)
    rendered = render_text(book, markdown=True)
    assert '> [!WARNING]' in rendered
    assert '> Preserve this warning\\.' in rendered
    assert '> [!TIP]' in rendered

    second = tmp_path / 'alerts-roundtrip.md'
    second.write_text(rendered, encoding='utf-8')
    roundtrip = import_markdown(second)
    assert [node.attributes.get('data-gfm-alert') for node in roundtrip.walk()
            if node.tag == 'blockquote' and node.attributes.get('data-gfm-alert')] == ['warning', 'tip']


def test_ambiguous_cp1252_text_requires_explicit_encoding_override(tmp_path):
    from einkxt_book_converter.importers.text import inspect_text_encoding

    path = tmp_path / "western-legacy.txt"
    path.write_bytes("café".encode("cp1252"))

    automatic = import_txt(path)
    diagnostics = inspect_text_encoding(path)
    assert diagnostics["confidence"] == "low"
    assert diagnostics["method"] == "legacy fallback order"
    assert automatic.bodies[0].children[0].text != "café"

    explicit = import_txt(path, encoding="cp1252")
    assert explicit.bodies[0].children[0].text == "café"
    assert explicit.properties["text_encoding"] == "cp1252"


def test_legacy_encoding_diagnostic_counts_control_characters(tmp_path):
    from einkxt_book_converter.importers.text import inspect_text_encoding

    path = tmp_path / "legacy-controls.txt"
    path.write_bytes("Русский".encode("cp1251") + b"\x01\x02")
    diagnostics = inspect_text_encoding(path)
    assert diagnostics["confidence"] == "low"
    assert diagnostics["control_characters"] == 2
    assert any("2 control character" in warning for warning in diagnostics["warnings"])


def test_txt_paragraph_mode_joins_wrapped_lines_with_single_space(tmp_path):
    path = tmp_path / "wrapped-mixed-newlines.txt"
    path.write_bytes(
        b"First \r\n  wrapped\r\n \t\r\nSecond\rThird\r\n\r\n"
    )
    book = import_txt(path, line_mode="paragraphs")
    assert [node.text for node in book.bodies[0].children] == [
        "First wrapped",
        "Second Third",
    ]



def test_txt_paragraph_detection_modes(tmp_path):
    path = tmp_path / "paragraph-modes.txt"
    path.write_text("First line\nSecond line\n\nThird line", encoding="utf-8")

    single = import_txt(path, paragraph_detection="single-line")
    assert [node.text for node in single.bodies[0].children] == [
        "First line", "Second line", "Third line"
    ]

    whole = import_txt(path, paragraph_detection="none")
    assert [node.text for node in whole.bodies[0].children] == [
        "First line Second line Third line"
    ]

    blank = import_txt(path, paragraph_detection="blank-lines")
    assert [node.text for node in blank.bodies[0].children] == [
        "First line Second line", "Third line"
    ]
