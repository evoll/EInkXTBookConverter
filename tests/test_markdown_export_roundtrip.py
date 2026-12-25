import pytest
from pathlib import Path

from einkxt_book_converter.book_model import BookDocument, ContentNode, BookMetadata
from einkxt_book_converter.exporters.text import render_text
from einkxt_book_converter.importers.text import import_markdown


def test_gfm_task_state_and_link_title_survive_export(tmp_path):
    task = ContentNode('li', attributes={'data-task': 'checked'}, children=[
        ContentNode('p', children=[ContentNode('span', text='Done')])
    ])
    link = ContentNode('a', text='manual', attributes={
        'href': 'https://example.test/a path', 'title': 'Read "this"'
    })
    book = BookDocument(source_format='md', bodies=[ContentNode('body', children=[
        ContentNode('ul', children=[task]), ContentNode('p', children=[link])
    ])])
    rendered = render_text(book, markdown=True)
    assert '- [x] Done' in rendered
    assert 'title' not in rendered
    assert 'https://example.test/a%20path' in rendered or 'https://example.test/a path' in rendered


def test_markdown_export_preserves_hard_break_and_horizontal_rule():
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('p', children=[ContentNode('span', text='first'), ContentNode('br'), ContentNode('span', text='second')]),
        ContentNode('hr')
    ])])
    rendered = render_text(book, markdown=True)
    assert 'first  \nsecond' in rendered
    assert '\n---\n' in rendered


def test_markdown_roundtrip_nested_emphasis_and_escaped_punctuation(tmp_path):
    source = tmp_path / 'nested.md'
    source.write_text('A \\*literal\\* and **bold *italic***\n\n- outer\n  - inner\n', encoding='utf-8')
    book = import_markdown(source)
    exported = render_text(book, markdown=True)
    second = tmp_path / 'second.md'
    second.write_text(exported, encoding='utf-8')
    reimported = import_markdown(second)
    assert reimported.bodies
    assert 'literal' in render_text(reimported, markdown=True)
    assert 'outer' in exported and 'inner' in exported


def test_gfm_table_alignment_round_trip(tmp_path):
    source = tmp_path / 'aligned.md'
    source.write_text('''| Left | Center | Right |
|:-----|:------:|------:|
| a | b | c |
''', encoding='utf-8')
    book = import_markdown(source)
    rendered = render_text(book, markdown=True)
    assert '| :--- | :---: | ---: |' in rendered
    second = tmp_path / 'aligned-roundtrip.md'
    second.write_text(rendered, encoding='utf-8')
    reparsed = import_markdown(second)
    table = next(n for n in reparsed.bodies[0].children if n.tag == 'table')
    header = table.children[0].children[0]
    styles = [c.attributes.get('style', '') for c in header.children]
    assert 'text-align:left' in styles[0]
    assert 'text-align:center' in styles[1]
    assert 'text-align:right' in styles[2]


def test_fenced_code_language_and_longer_fence_survive_roundtrip(tmp_path):
    source = tmp_path / 'code.md'
    source.write_text('''```python
print("hello")
text = "```"
```
''', encoding='utf-8')
    book = import_markdown(source)
    rendered = render_text(book, markdown=True)
    # The exporter must retain the language hint and use a fence longer than
    # any backtick run contained in the code payload.
    assert rendered.startswith('````python\n')
    assert 'text = "```"' in rendered
    assert rendered.rstrip().endswith('````')
    roundtrip = tmp_path / 'code-roundtrip.md'
    roundtrip.write_text(rendered, encoding='utf-8')
    reparsed = import_markdown(roundtrip)
    pre = next(n for n in reparsed.walk() if n.tag == 'pre')
    code = next(n for n in pre.children if n.tag == 'code')
    assert code.attributes.get('class') == 'language-python'
    assert 'text = "```"' in (code.text or '')


def test_nested_lists_preserve_depth_and_ordered_start_roundtrip(tmp_path):
    source = tmp_path / 'nested-list.md'
    source.write_text('''- outer
  - inner
    1. deeper
- sibling

3. first ordered
4. second ordered
''', encoding='utf-8')
    book = import_markdown(source)
    rendered = render_text(book, markdown=True)
    assert '- outer' in rendered
    assert '  - inner' in rendered
    assert '    1. deeper' in rendered
    assert '- sibling' in rendered
    assert '3. first ordered' in rendered
    roundtrip = tmp_path / 'nested-list-roundtrip.md'
    roundtrip.write_text(rendered, encoding='utf-8')
    reparsed = import_markdown(roundtrip)
    again = render_text(reparsed, markdown=True)
    assert '  - inner' in again
    assert '    1. deeper' in again
    assert '3. first ordered' in again


def test_nested_list_inside_blockquote_keeps_quote_prefix(tmp_path):
    source = tmp_path / 'quoted-list.md'
    source.write_text('''> Quoted intro
>
> - item
>   - nested
''', encoding='utf-8')
    book = import_markdown(source)
    rendered = render_text(book, markdown=True)
    assert '> Quoted intro' in rendered
    assert '> - item' in rendered
    assert '>   - nested' in rendered
    roundtrip = tmp_path / 'quoted-list-roundtrip.md'
    roundtrip.write_text(rendered, encoding='utf-8')
    assert 'nested' in render_text(import_markdown(roundtrip), markdown=True)


def test_raw_html_custom_inline_tag_and_attributes_survive_markdown_export(tmp_path):
    source = tmp_path / 'custom-inline.md'
    source.write_text('Text <mark data-label="A &amp; B">highlight</mark> and <kbd>Ctrl</kbd>.', encoding='utf-8')
    book = import_markdown(source)
    rendered = render_text(book, markdown=True)
    assert '<mark data-label="A &amp; B">highlight</mark>' in rendered
    assert '<kbd>Ctrl</kbd>' in rendered
    target = tmp_path / 'custom-inline-roundtrip.md'
    target.write_text(rendered, encoding='utf-8')
    second = render_text(import_markdown(target), markdown=True)
    assert '<mark data-label="A &amp; B">highlight</mark>' in second


def test_inline_span_attributes_survive_markdown_roundtrip(tmp_path):
    source = tmp_path / "span-attributes.md"
    source.write_text(
        'Text <span class="term" data-kind="technical">special <em>nested</em></span>.',
        encoding="utf-8",
    )
    book = import_markdown(source)
    span = next(node for node in book.walk()
                if node.tag == "span" and node.attributes.get("class") == "term")
    assert span.attributes.get("data-kind") == "technical"

    rendered = render_text(book, markdown=True)
    expected = '<span class="term" data-kind="technical">special <em>nested</em></span>'
    assert expected in rendered

    target = tmp_path / "span-attributes-roundtrip.md"
    target.write_text(rendered, encoding="utf-8")
    second = import_markdown(target)
    restored = next(node for node in second.walk()
                    if node.tag == "span" and node.attributes.get("class") == "term")
    assert restored.attributes.get("data-kind") == "technical"
    assert restored.children[0].tag == "em"
    assert restored.children[0].text == "nested"


def test_attributes_on_markdown_semantic_inline_nodes_are_serialized_as_html():
    strong = ContentNode("strong", text="bold", attributes={"class": "emphasis", "data-key": "b"})
    italic = ContentNode("em", text="italic", attributes={"class": "tone"})
    strike = ContentNode("del", text="removed", attributes={"data-reason": "edit"})
    code = ContentNode("code", text="sample", attributes={"class": "language-python", "data-code": "1"})
    link = ContentNode("a", text="link", attributes={
        "href": "https://example.test/", "class": "reference", "data-id": "r1"
    })
    image = ContentNode("img", attributes={
        "src": "image.png", "alt": "cover", "class": "cover", "data-kind": "book"
    })
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("p", children=[strong, italic, strike, code, link, image])
    ])])

    rendered = render_text(book, markdown=True)
    for expected in (
        '<strong class="emphasis" data-key="b">bold</strong>',
        '<em class="tone">italic</em>',
        '<del data-reason="edit">removed</del>',
        '<code class="language-python" data-code="1">sample</code>',
        '<a href="https://example.test/" class="reference" data-id="r1">link</a>',
        '<img src="image.png" alt="cover" class="cover" data-kind="book" />',
    ):
        assert expected in rendered


def test_raw_html_block_details_and_attributes_survive_markdown_export(tmp_path):
    source = tmp_path / 'details.md'
    source.write_text('''<details class="note" data-state="open">
<summary>More info</summary>
<p>Line &amp; content.</p>
</details>
''', encoding='utf-8')
    rendered = render_text(import_markdown(source), markdown=True)
    assert '<details class="note" data-state="open">' in rendered
    assert '<summary>More info</summary>' in rendered
    assert '<p>Line &amp; content.</p>' in rendered
    target = tmp_path / 'details-roundtrip.md'
    target.write_text(rendered, encoding='utf-8')
    second = render_text(import_markdown(target), markdown=True)
    assert '<details class="note" data-state="open">' in second
    assert '</details>' in second


def test_gfm_task_list_state_survives_import_export_roundtrip(tmp_path):
    source = tmp_path / 'tasks.md'
    source.write_text("""- [x] Finished
- [ ] Pending
- ordinary item
""", encoding='utf-8')
    book = import_markdown(source)
    items = [node for node in book.walk() if node.tag == 'li']
    assert [item.attributes.get('data-task') for item in items] == [
        'checked', 'unchecked', None
    ]
    rendered = render_text(book, markdown=True)
    assert '- [x] Finished' in rendered
    assert '- [ ] Pending' in rendered
    target = tmp_path / 'tasks-roundtrip.md'
    target.write_text(rendered, encoding='utf-8')
    second = import_markdown(target)
    second_items = [node for node in second.walk() if node.tag == 'li']
    assert [item.attributes.get('data-task') for item in second_items] == [
        'checked', 'unchecked', None
    ]


def test_link_destination_and_title_escape_roundtrip(tmp_path):
    source = tmp_path / 'link-escape.md'
    source.write_text(r'''[manual](<https://example.test/a%20path/%3Ctag%3E?x=1&y=two> "a \"quoted\" title")

[second](<https://example.test/with%20space> "line one line two")
''', encoding='utf-8')
    book = import_markdown(source)
    rendered = render_text(book, markdown=True)
    assert '%3Ctag%3E' in rendered
    assert r'\"quoted\"' in rendered
    assert 'line one line two' in rendered
    target = tmp_path / 'link-escape-roundtrip.md'
    target.write_text(rendered, encoding='utf-8')
    reparsed = import_markdown(target)
    links = [node for node in reparsed.walk() if node.tag == 'a']
    assert len(links) == 2
    assert links[0].attributes.get('href') == 'https://example.test/a%20path/%3Ctag%3E?x=1&y=two'
    assert links[0].attributes.get('title') == 'a "quoted" title'
    assert links[1].attributes.get('title') == 'line one line two'


def test_reference_links_resolve_and_keep_semantics_across_roundtrip(tmp_path):
    source = tmp_path / 'reference-links.md'
    source.write_text('''Read [the guide][Guide], [the guide again][guide], [collapsed][Collapsed], and [shortcut].

[guide]: https://example.test/guide "Guide title"
[Collapsed]: <https://example.test/collapsed path> 'Collapsed title'
[shortcut]: https://example.test/shortcut
''', encoding='utf-8')

    imported = import_markdown(source)
    links = [node for node in imported.walk() if node.tag == 'a']
    assert [node.attributes.get('href') for node in links] == [
        'https://example.test/guide',
        'https://example.test/guide',
        'https://example.test/collapsed%20path',
        'https://example.test/shortcut',
    ]
    assert [node.attributes.get('title') for node in links] == [
        'Guide title', 'Guide title', 'Collapsed title', None
    ]

    rendered = render_text(imported, markdown=True)
    # The internal model resolves reference syntax to links. Export is allowed
    # to normalize reference links to inline links, but must keep target/title.
    assert '[the guide](<https://example.test/guide> "Guide title")' in rendered
    assert '[collapsed](<https://example.test/collapsed%20path> "Collapsed title")' in rendered
    target = tmp_path / 'reference-links-roundtrip.md'
    target.write_text(rendered, encoding='utf-8')
    reparsed = import_markdown(target)
    again = [node for node in reparsed.walk() if node.tag == 'a']
    assert [(node.text, node.attributes.get('href'), node.attributes.get('title'))
            for node in again] == [
        (node.text, node.attributes.get('href'), node.attributes.get('title'))
        for node in links
    ]


def test_image_alt_destination_and_title_escape_roundtrip(tmp_path):
    from einkxt_book_converter.book_model import BookDocument, ContentNode

    image = ContentNode('img', attributes={
        'src': 'images/a picture <one>.png?x=1&y=two',
        'alt': 'A ] [caption] \\ literal',
        'title': 'A "quoted" title\\with\nline break',
    })
    book = BookDocument(source_format='epub', bodies=[ContentNode('body', children=[
        ContentNode('p', children=[image])
    ])])
    rendered = render_text(book, markdown=True)
    assert '![A \\] \\[caption\\] \\\\ literal]' in rendered
    assert '%20' in rendered and '%3C' in rendered and '%3E' in rendered
    assert r'\"quoted\"' in rendered
    assert 'line break' in rendered and 'title\\\\with line break' in rendered

    target = tmp_path / 'image-roundtrip.md'
    target.write_text(rendered, encoding='utf-8')
    reparsed = import_markdown(target)
    node = next(n for n in reparsed.walk() if n.tag == 'img')
    assert node.attributes['src'] == 'images/a%20picture%20%3Cone%3E.png?x=1&y=two'
    assert node.attributes['alt'] == 'A ] [caption] \\ literal'
    assert node.attributes['title'] == 'A "quoted" title\\with line break'


def test_markdown_image_alt_survives_native_epub_and_fb2_conversion(tmp_path):
    from einkxt_book_converter.conversion_options import ConversionOptions
    from einkxt_book_converter.engine.native import convert_native
    from einkxt_book_converter.importers.epub import import_epub
    from einkxt_book_converter.importers.fb2 import import_fb2

    source = tmp_path / 'image.md'
    source.write_text(r'''![A \] [caption] \\ literal](<images/a%20picture.png> "A \"quoted\" title")''', encoding='utf-8')
    expected_alt = r'A ] [caption] \ literal'
    expected_title = 'A "quoted" title'

    for suffix, importer in (('.epub', import_epub), ('.fb2', import_fb2)):
        output = tmp_path / ('converted' + suffix)
        convert_native(source, output, clean=False, options=ConversionOptions())
        imported = importer(output)
        image = next(node for node in imported.walk()
                     if node.tag.split('}')[-1] in {'img', 'image'})
        assert image.attributes.get('alt') == expected_alt
        assert image.attributes.get('title') == expected_title


def test_gfm_alert_semantics_survive_epub_and_fb2_export(tmp_path):
    import zipfile
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.exporters.fb2 import export_fb2
    from einkxt_book_converter.importers.fb2 import import_fb2

    source = tmp_path / 'warning.md'
    source.write_text('> [!IMPORTANT]\n> Keep this detail.\n', encoding='utf-8')
    book = import_markdown(source)
    epub_path = tmp_path / 'warning.epub'
    export_epub(book, epub_path)
    with zipfile.ZipFile(epub_path) as archive:
        xhtml = '\n'.join(archive.read(name).decode('utf-8') for name in archive.namelist() if name.endswith('.xhtml') and '/text/' in name)
        css = archive.read('OEBPS/styles/book.css').decode('utf-8')
    assert 'markdown-alert markdown-alert-important' in xhtml
    assert 'blockquote.markdown-alert' in css

    fb2_path = tmp_path / 'warning.fb2'
    export_fb2(book, fb2_path)
    fb2_roundtrip = import_fb2(fb2_path)
    markdown = render_text(fb2_roundtrip, markdown=True)
    assert '[!IMPORTANT]' in markdown
    assert 'Keep this detail\\.' in markdown


def test_markdown_link_destination_and_title_survive_epub_fb2_roundtrip(tmp_path):
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.exporters.fb2 import export_fb2
    from einkxt_book_converter.importers.epub import import_epub
    from einkxt_book_converter.importers.fb2 import import_fb2

    source = tmp_path / "link-attributes.md"
    source.write_text(
        r'''[Read the guide](<https://example.test/a%20b?x=1&y=two> "A \"quoted\" title")''',
        encoding="utf-8",
    )
    expected_href = "https://example.test/a%20b?x=1&y=two"
    expected_title = 'A "quoted" title'
    original = import_markdown(source)

    for extension, exporter, importer in (
        ("epub", export_epub, import_epub),
        ("fb2", export_fb2, import_fb2),
    ):
        output = tmp_path / f"link-attributes.{extension}"
        exporter(original, output)
        converted = importer(output)
        link = next(node for node in converted.walk()
                    if node.tag.split("}")[-1] == "a"
                    and "Read the guide" in (node.text or ""))
        assert link.attributes.get("href") == expected_href
        assert link.attributes.get("title") == expected_title

        markdown = render_text(converted, markdown=True)
        assert "https://example.test/a%20b?x=1&y=two" in markdown
        assert r'A \\"quoted\\" title' in markdown or r'A \"quoted\" title' in markdown


@pytest.mark.parametrize("extension", ["epub", "fb2"])
def test_nested_markdown_blocks_survive_native_ebook_roundtrip(tmp_path, extension):
    if extension == "epub":
        from einkxt_book_converter.exporters.epub import export_epub as exporter
        from einkxt_book_converter.importers.epub import import_epub as importer
    else:
        from einkxt_book_converter.exporters.fb2 import export_fb2 as exporter
        from einkxt_book_converter.importers.fb2 import import_fb2 as importer

    source = tmp_path / "nested-blocks.md"
    source.write_text("""> quoted intro
>
> - parent
>   - child
>     1. deeper
""", encoding="utf-8")
    original = import_markdown(source)
    output = tmp_path / f"nested-blocks.{extension}"
    exporter(original, output)
    converted = importer(output)

    def children_with_tag(node, tag):
        return [child for child in node.children
                if child.tag.rsplit("}", 1)[-1] == tag]

    def text_content(node):
        return (node.text or "") + "".join(
            text_content(child) + (child.tail or "") for child in node.children
        )

    quote = next(node for node in converted.walk()
                 if node.tag.rsplit("}", 1)[-1] == "blockquote")
    outer_list = children_with_tag(quote, "ul")[0]
    parent_item = children_with_tag(outer_list, "li")[0]
    child_list = children_with_tag(parent_item, "ul")[0]
    child_item = children_with_tag(child_list, "li")[0]
    deeper_list = children_with_tag(child_item, "ol")[0]
    deeper_item = children_with_tag(deeper_list, "li")[0]
    assert "parent" in text_content(parent_item)
    assert "child" in text_content(child_item)
    assert "deeper" in text_content(deeper_item)


def test_markdown_preserves_superscript_and_subscript_raw_html_roundtrip(tmp_path):
    source = tmp_path / 'script-semantics.md'
    source.write_text('H<sup class="chem">2</sup>O and CO<sub>2</sub>.', encoding='utf-8')

    imported = import_markdown(source)
    rendered = render_text(imported, markdown=True)
    assert '<sup class="chem">2</sup>' in rendered
    assert '<sub>2</sub>' in rendered

    target = tmp_path / 'script-semantics-roundtrip.md'
    target.write_text(rendered, encoding='utf-8')
    second = render_text(import_markdown(target), markdown=True)
    assert '<sup class="chem">2</sup>' in second
    assert '<sub>2</sub>' in second


def test_markdown_export_uses_raw_html_for_tables_without_gfm_header(tmp_path):
    table = ContentNode('table', attributes={'class': 'layout'}, children=[
        ContentNode('tbody', children=[
            ContentNode('tr', children=[
                ContentNode('td', attributes={'rowspan': '2'}, text='Merged'),
                ContentNode('td', text='First row'),
            ]),
            ContentNode('tr', children=[ContentNode('td', text='Second row')]),
        ])
    ])
    book = BookDocument(bodies=[ContentNode('body', children=[table])])

    rendered = render_text(book, markdown=True)
    assert '<table class="layout">' in rendered
    assert '<td rowspan="2">Merged</td>' in rendered
    assert '<td>Second row</td>' in rendered
    assert '| Merged |' not in rendered


@pytest.mark.parametrize(
    ("name", "source", "expected_paths"),
    [
        (
            "nested-blockquotes-and-lists",
            """> outer
>
> > inner
> >
> > - quoted item
> >   1. deeper item
""",
            {
                "deeper item": ["blockquote", "blockquote", "ul", "li", "ol", "li"],
            },
        ),
        (
            "blockquotes-and-lists-inside-list-items",
            """- parent

    > quote intro
    >
    > - quoted child

    - nested sibling
""",
            {
                "quoted child": ["ul", "li", "blockquote", "ul", "li"],
                "nested sibling": ["ul", "li", "ul", "li"],
            },
        ),
    ],
)
def test_mixed_nested_markdown_containers_keep_semantic_parentage_roundtrip(
    tmp_path, name, source, expected_paths
):
    def container_path(root, phrase, parents=()):
        for node in root.children:
            path = parents + (node.tag.rsplit("}", 1)[-1].lower(),)
            if node.tag.rsplit("}", 1)[-1].lower() == "span" and phrase in (node.text or ""):
                return path
            found = container_path(node, phrase, path)
            if found:
                return found
            if node.tail and phrase in node.tail:
                return path
        return ()

    first_path = tmp_path / f"{name}.md"
    first_path.write_text(source, encoding="utf-8")
    original = import_markdown(first_path)
    rendered = render_text(original, markdown=True)

    for phrase, expected in expected_paths.items():
        actual = container_path(original.bodies[0], phrase)
        actual_containers = tuple(
            tag for tag in actual
            if tag in {"blockquote", "ul", "ol", "li"}
        )
        assert actual_containers == tuple(expected), (phrase, actual, rendered)

    second_path = tmp_path / f"{name}-roundtrip.md"
    second_path.write_text(rendered, encoding="utf-8")
    restored = import_markdown(second_path)
    from einkxt_book_converter.importers.text import build_markdown_parser
    rendered_html = build_markdown_parser(gfm=True).render(rendered)
    for phrase, expected in expected_paths.items():
        actual = container_path(restored.bodies[0], phrase)
        actual_containers = tuple(
            tag for tag in actual
            if tag in {"blockquote", "ul", "ol", "li"}
        )
        assert actual_containers == tuple(expected), (phrase, actual, rendered, rendered_html)


@pytest.mark.parametrize("code", [
    "first\n\n\n\nlast",
    "  indented\n\n\n  last\n",
    "before\n```\n````\nafter",
])
def test_markdown_preserves_literal_blank_lines_in_fenced_code(tmp_path, code):
    source = tmp_path / "source.md"
    source.write_text("before\n\n``````python\n" + code + "\n``````\n\nafter\n", encoding="utf-8")
    original = import_markdown(source)
    rendered = render_text(original, markdown=True)
    target = tmp_path / "roundtrip.md"
    target.write_text(rendered, encoding="utf-8")
    restored = import_markdown(target)
    def code_text(book):
        return next(node.text for node in book.walk() if node.tag == "code")
    assert code_text(restored) == code_text(original)
