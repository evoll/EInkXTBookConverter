"""Regression tests for cmark-gfm-compatible HTML serialization."""
from einkxt_book_converter.importers.text import build_markdown_parser


def test_gfm_strikethrough_serializes_as_del():
    assert build_markdown_parser(gfm=True).render("~~deleted~~").strip() == "<p><del>deleted</del></p>"


def test_gfm_table_alignment_uses_align_attribute():
    rendered = build_markdown_parser(gfm=True).render("| L | C | R |\n|:--|:--:|--:|\n| a | b | c |")
    assert 'align="left"' in rendered and 'align="center"' in rendered and 'align="right"' in rendered
    assert "style=" not in rendered


def test_gfm_task_list_html_has_only_standard_checkbox_markup():
    rendered = build_markdown_parser(gfm=True).render("- [ ] todo\n- [x] done")
    assert '<input type="checkbox" disabled="">' in rendered
    assert '<input type="checkbox" disabled="" checked="">' in rendered
    assert "task-list-item" not in rendered and "data-task=" not in rendered


def test_gfm_www_autolink_uses_http_and_unicode_path_is_normalized():
    rendered = build_markdown_parser(gfm=True).render("www.commonmark.org\nhttp://google.com/å")
    assert 'href="http://www.commonmark.org"' in rendered
    assert 'href="http://google.com/%C3%A5"' in rendered


def test_invalid_angle_autolink_does_not_linkify_partial_url():
    rendered = build_markdown_parser(gfm=True).render("<http://foo.bar/baz bim>\n< http://foo.bar >")
    assert "<a " not in rendered


def test_gfm_autolinks_support_ftp_mailto_xmpp_and_short_tld_email():
    rendered = build_markdown_parser(gfm=True).render(
        "ftp://foo.bar.baz\nmailto:scyther@pokemon.com\n"
        "xmpp:scyther@pokemon.com\na.b-c_d@a.b")
    assert 'href="ftp://foo.bar.baz"' in rendered
    assert 'href="mailto:scyther@pokemon.com"' in rendered
    assert 'href="xmpp:scyther@pokemon.com"' in rendered
    assert 'href="mailto:a.b-c_d@a.b"' in rendered


def test_gfm_core_commonmark_autolinks_can_be_disabled_for_fixture_section():
    parser = build_markdown_parser(gfm=True, autolink_literals=False)
    assert parser.render("http://example.com").strip() == "<p>http://example.com</p>"


def test_gfm_invalid_underscore_host_labels_are_not_autolinked():
    rendered = build_markdown_parser(gfm=True).render("www.xxx.yyy._zzz\nwww.xxx._yyy.zzz\nwww._xxx.yyy.zzz")
    assert rendered.count("<a ") == 1



def test_gfm_autolink_regex_does_not_consume_adjacent_text():
    parser = build_markdown_parser(gfm=True)
    rendered = parser.render("https://example.com/path, www.example.org and user@example.net.")
    assert 'href="https://example.com/path"' in rendered
    assert 'href="http://www.example.org"' in rendered
    assert 'href="mailto:user@example.net"' in rendered
    assert "%20www.example.org" not in rendered



def test_gfm_single_tilde_strikethrough_matches_gfm_delimiter_rules():
    parser = build_markdown_parser(gfm=True)
    assert parser.render("A proper ~strikethrough~.").strip() == "<p>A proper <del>strikethrough</del>.</p>"
    rendered = parser.render("This is not ~~~~~one~~~~~ huge. ~one~ ~~two~~ ~~~three~~~")
    assert "~~~~~one~~~~~" in rendered
    assert "<del>one</del>" in rendered and "<del>two</del>" in rendered
    assert "~~~three~~~" in rendered


def test_gfm_autolink_entity_boundary_and_email_hyphen_boundary():
    parser = build_markdown_parser(gfm=True)
    rendered = parser.render("www.google.com/search?q=commonmark&hl;\na.b-c_d@a.b-")
    assert 'href="http://www.google.com/search?q=commonmark"' in rendered
    assert '&amp;hl;' in rendered
    assert 'href="mailto:a.b-c_d@a.b"' not in rendered


def test_gfm_www_first_host_label_may_contain_underscore():
    parser = build_markdown_parser(gfm=True)
    rendered = parser.render("www._xxx.yyy.zzz www.xxx._yyy.zzz")
    assert 'href="http://www._xxx.yyy.zzz"' in rendered
    assert 'href="http://www.xxx._yyy.zzz"' not in rendered



def test_gfm_autolink_trims_period_before_unmatched_closing_paren_and_percent_encodes_unicode_host():
    parser = build_markdown_parser(gfm=True)
    rendered = parser.render("(Visit http://google.com/ok.) http://🍄.ga/")
    assert 'href="http://google.com/ok"' in rendered
    assert 'href="http://%F0%9F%8D%84.ga/"' in rendered
    assert 'xn--' not in rendered

def test_gfm_tagfilter_escapes_disallowed_tags_inside_html_blocks():
    parser = build_markdown_parser(gfm=True)
    rendered = parser.render('<blockquote>\n<xmp>not allowed</xmp>\n</blockquote>')
    assert '&lt;xmp>' in rendered and '&lt;/xmp>' in rendered
    assert '<xmp>' not in rendered


def test_gfm_tagfilter_escapes_disallowed_inline_html():
    parser = build_markdown_parser(gfm=True)
    rendered = parser.render('Text <script>alert("x")</script> end')
    assert '&lt;script>' in rendered and '&lt;/script>' in rendered

def test_gfm_repeated_strong_delimiters_do_not_create_redundant_nesting():
    parser = build_markdown_parser(gfm=True)
    cases = {
        "****foo****": "<p><strong>foo</strong></p>",
        "____foo____": "<p><strong>foo</strong></p>",
        "******foo******": "<p><strong>foo</strong></p>",
        "__foo, __bar__, baz__": "<p><strong>foo, bar, baz</strong></p>",
        "__foo __bar__ baz__": "<p><strong>foo bar baz</strong></p>",
        "____foo__ bar__": "<p><strong>foo bar</strong></p>",
        "**foo **bar****": "<p><strong>foo bar</strong></p>",
        "foo******bar*********baz": "<p>foo<strong>bar</strong>***baz</p>",
        "**foo *bar **baz**\\nbim* bop**": "<p><strong>foo <em>bar <strong>baz</strong>\\nbim</em> bop</strong></p>",
    }
    for source, expected in cases.items():
        assert parser.render(source).strip() == expected, source

