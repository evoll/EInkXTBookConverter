from __future__ import annotations

import pytest

from einkxt_book_converter.importers.text import import_markdown
from einkxt_book_converter.importers.markdown_security import sanitize_markdown_tree


def _import(tmp_path, source: str):
    path = tmp_path / "security.md"
    path.write_text(source, encoding="utf-8")
    return import_markdown(path)


def _node(book, tag, predicate=lambda node: True):
    return next(node for node in book.walk() if node.tag.rsplit("}", 1)[-1].lower() == tag and predicate(node))


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "JaVaScRiPt:alert(1)",
        "vbscript:msgbox(1)",
        "file:///etc/passwd",
        "filesystem:https://example.test/temporary/x",
        "blob:https://example.test/123",
    ],
)
def test_markdown_link_dangerous_schemes_are_removed(tmp_path, url):
    book = _import(tmp_path, f"[unsafe](<{url}>)\n")
    assert not any(node.tag == "a" and node.attributes.get("href") for node in book.walk())
    # markdown-it rejects dangerous Markdown destinations before HTML rendering;
    # source text remains visible and the import reports the rejection.
    assert "unsafe" in "".join(node.text or "" for node in book.walk())
    assert any("unsafe URL schemes" in message for message in book.diagnostics)


def test_raw_html_event_handlers_and_srcdoc_are_removed(tmp_path):
    book = _import(tmp_path, '<img src="safe.png" onerror="alert(1)" srcdoc="<script>x</script>">\n')
    image = _node(book, "img")
    assert image.attributes.get("src") == "safe.png"
    assert "onerror" not in image.attributes
    assert "srcdoc" not in image.attributes
    assert any("event-handler attribute" in message for message in book.diagnostics)
    assert any("active or multi-URL HTML attribute" in message for message in book.diagnostics)


def test_html_entities_and_control_whitespace_cannot_obfuscate_scheme(tmp_path):
    book = _import(tmp_path, '<a href="java&#x09;script:alert(1)" onclick="x">open</a>\n')
    link = _node(book, "a")
    assert "href" not in link.attributes
    assert "onclick" not in link.attributes


def test_unsafe_inline_css_is_removed_but_safe_styles_remain(tmp_path):
    book = _import(tmp_path, '<span style="color: red; background: url(javascript:alert(1))">x</span>\n<span style="text-align: center">y</span>\n')
    spans = [node for node in book.walk() if node.tag == "span"]
    assert "style" not in spans[0].attributes
    assert spans[1].attributes.get("style") == "text-align: center"
    assert any("unsafe inline CSS" in message for message in book.diagnostics)


def test_svg_data_uri_is_blocked_but_raster_data_image_is_allowed(tmp_path):
    book = _import(tmp_path, '<img alt="svg" src="data:image/svg+xml,<svg onload=alert(1)>" />\n<img alt="png" src="data:image/png;base64,AAAA" />\n')
    images = [node for node in book.walk() if node.tag == "img"]
    assert "src" not in images[0].attributes
    assert images[1].attributes.get("src", "").startswith("data:image/png")


def test_base_url_and_meta_refresh_are_removed(tmp_path):
    book = _import(tmp_path, '<base href="https://evil.example/">\n<meta http-equiv="refresh" content="0;url=https://evil.example">\n')
    base = _node(book, "base")
    meta = _node(book, "meta")
    assert "href" not in base.attributes
    assert "http-equiv" not in meta.attributes


def test_safe_links_and_idempotent_sanitization_are_preserved(tmp_path):
    book = _import(tmp_path, '[web](https://example.test/a) [email](mailto:a@example.test) [relative](../chapter.xhtml#part)\n')
    links = [node for node in book.walk() if node.tag == "a"]
    assert [node.attributes["href"] for node in links] == [
        "https://example.test/a", "mailto:a@example.test", "../chapter.xhtml#part"
    ]
    before = list(book.diagnostics)
    assert sanitize_markdown_tree(book) == 0
    assert book.diagnostics == before


def test_rejected_nested_scheme_is_not_reautolinked(tmp_path):
    for scheme in ("filesystem:https://example.test/a", "blob:https://example.test/b"):
        book = _import(tmp_path, f"[unsafe](<{scheme}>)\n")
        assert not any(node.tag == "a" for node in book.walk())
        assert any("unsafe URL schemes" in message for message in book.diagnostics)


def test_filtered_markdown_html_stays_filtered_in_epub_export(tmp_path):
    import zipfile
    from einkxt_book_converter.exporters.epub import export_epub

    book = _import(tmp_path, '''<img src="image.png" onload="alert(1)" />
<a href="javascript:alert(1)">unsafe</a>
<span style="background:url(data:text/html,evil)">styled</span>
''')
    output = tmp_path / "filtered.epub"
    export_epub(book, output)
    with zipfile.ZipFile(output) as archive:
        xhtml = "\n".join(
            archive.read(name).decode("utf-8", errors="replace")
            for name in archive.namelist()
            if name.lower().endswith((".xhtml", ".html", ".htm"))
        ).lower()
    assert "onload=" not in xhtml
    assert "href=\"javascript:" not in xhtml
    assert "data:text/html" not in xhtml


def test_markdown_raster_data_image_is_retained_but_data_link_is_not(tmp_path):
    book = _import(tmp_path, '![pixel](<data:image/png;base64,AAAA>) [data link](<data:image/png;base64,AAAA>)\n')
    image = _node(book, "img")
    assert image.attributes.get("src", "").startswith("data:image/png")
    assert not any(node.tag == "a" and node.attributes.get("href", "").startswith("data:") for node in book.walk())

@pytest.mark.parametrize("element", [
    '<script>alert(1)</script>',
    '<iframe src="https://evil.example"></iframe>',
    '<object data="payload"></object>',
    '<embed src="payload">',
    '<style>body{background:url(javascript:alert(1))}</style>',
    '<svg><foreignObject><iframe src="x"></iframe></foreignObject></svg>',
])
def test_active_html_elements_and_subtrees_are_removed(tmp_path, element):
    book = _import(tmp_path, f"before {element} after\n")
    forbidden = {"script", "iframe", "object", "embed", "style", "foreignobject"}
    assert not any(node.tag.rsplit("}", 1)[-1].lower() in forbidden for node in book.walk())
    text = "".join(node.text or "" for node in book.walk())
    assert "alert(1)" not in text
    assert any("active HTML element" in message for message in book.diagnostics)
    assert "before" in text and "after" in text


def test_active_content_remains_filtered_after_epub_then_fb2_export(tmp_path):
    """Audit the sanitized model at both native serialization boundaries."""
    import zipfile
    from xml.etree import ElementTree as ET
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.exporters.fb2 import export_fb2

    source = tmp_path / "audit.md"
    source.write_text(
        'safe-before\n<script>SECRET_SCRIPT()</script>safe-after\n'
        '<iframe><img src="x" onerror="SECRET_HANDLER()"></iframe>\n'
        '<svg><foreignObject><script>SECRET_SVG()</script></foreignObject></svg>\n'
        '<a href="javascript:SECRET_URL()">unsafe link</a>\n',
        encoding="utf-8",
    )
    book = import_markdown(source)

    epub_path = tmp_path / "audit.epub"
    export_epub(book, epub_path)
    with zipfile.ZipFile(epub_path) as archive:
        epub_markup = "\n".join(
            archive.read(name).decode("utf-8", errors="replace")
            for name in archive.namelist()
            if name.lower().endswith((".xhtml", ".html", ".htm"))
        ).lower()

    fb2_path = tmp_path / "audit.fb2"
    export_fb2(book, fb2_path)
    fb2_root = ET.parse(fb2_path).getroot()
    fb2_markup = ET.tostring(fb2_root, encoding="unicode").lower()

    for serialized in (epub_markup, fb2_markup):
        for forbidden in (
            "secret_script", "secret_handler", "secret_svg", "secret_url",
            "<script", "<iframe", "<foreignobject", "javascript:", "onerror=",
        ):
            assert forbidden not in serialized
    assert "safe-before" in epub_markup and "safe-after" in epub_markup
    assert any("active HTML element" in message for message in book.diagnostics)


@pytest.mark.parametrize("extension", ["epub", "fb2"])
def test_safe_raw_html_inline_attributes_survive_ebook_roundtrip(
    tmp_path, extension
):
    from einkxt_book_converter.exporters.text import render_text
    if extension == "epub":
        from einkxt_book_converter.exporters.epub import export_epub as exporter
        from einkxt_book_converter.importers.epub import import_epub as importer
    else:
        from einkxt_book_converter.exporters.fb2 import export_fb2 as exporter
        from einkxt_book_converter.importers.fb2 import import_fb2 as importer

    source = tmp_path / "safe-markup.md"
    source.write_text(
        'Before <mark data-label="A &amp; B">highlight</mark> after.',
        encoding="utf-8",
    )
    original = import_markdown(source)
    output = tmp_path / f"safe-markup.{extension}"
    exporter(original, output)

    converted = importer(output)
    mark = next(node for node in converted.walk()
                if node.tag.rsplit("}", 1)[-1] == "mark")
    assert mark.attributes.get("data-label") == "A & B"
    assert mark.text == "highlight"
    markdown = render_text(converted, markdown=True)
    assert '<mark data-label="A &amp; B">highlight</mark>' in markdown


@pytest.mark.parametrize("extension", ["html", "md"])
def test_deep_html_markup_is_rejected_before_recursive_model_walk(tmp_path, extension):
    from einkxt_book_converter.importers.text import import_html, import_markdown

    source = tmp_path / ("deep." + extension)
    source.write_text("<div>" * 300 + "text" + "</div>" * 300, encoding="utf-8")
    importer = import_html if extension == "html" else import_markdown
    with pytest.raises(ValueError, match="nesting exceeds"):
        importer(source)
