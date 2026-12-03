from einkxt_book_converter.importers.text import build_markdown_parser


def test_commonmark_parser_factory_does_not_enable_gfm_tables():
    html = build_markdown_parser(gfm=False).render("| a | b |\n| - | - |\n| x | y |\n")
    assert "<table>" not in html


def test_gfm_parser_factory_enables_table_and_strikethrough():
    html = build_markdown_parser(gfm=True).render("| a | b |\n| - | - |\n| x | y |\n\n~~gone~~\n")
    assert "<table>" in html
    assert "<del>gone</del>" in html


def test_commonmark_parser_factory_keeps_raw_html_mode():
    html = build_markdown_parser(gfm=False).render("<div>raw</div>\n")
    assert "<div>raw</div>" in html


def test_shared_parser_can_render_empty_and_unicode_documents():
    parser = build_markdown_parser(gfm=False)
    assert parser.render("") == ""
    assert "Привет" in parser.render("Привет\n")
