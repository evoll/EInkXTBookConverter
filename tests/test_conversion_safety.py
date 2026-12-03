from pathlib import Path

from einkxt_book_converter.conversion.calibre import convert_file


def test_same_format_is_byte_preserving_and_does_not_need_calibre(tmp_path, monkeypatch):
    source = tmp_path / "source.fb2"
    destination = tmp_path / "result.fb2"
    payload = b'<?xml version="1.0"?><FictionBook><body><section><title><p>Chapter</p></title></section></body></FictionBook>'
    source.write_bytes(payload)

    monkeypatch.setattr(
        "einkxt_book_converter.conversion.calibre.find_ebook_convert",
        lambda: (_ for _ in ()).throw(AssertionError("Calibre must not run")),
    )

    convert_file(source, destination, clean=True)
    assert destination.read_bytes() == payload


def test_epub_css_resource_audit_detects_missing_and_ignores_external():
    from einkxt_book_converter.book_model import BookDocument
    from einkxt_book_converter.engine.resource_audit import audit_epub_resources
    book = BookDocument(source_format='epub', resources={
        'styles/main.css': ('text/css', b"@import '../styles/other.css'; .x{background:url('../images/pic.png')} .y{src:url(https://example.com/a.png)}"),
        'styles/other.css': ('text/css', b".ok{color:red}"),
    })
    result = audit_epub_resources(book)
    assert result.checked == 3
    assert result.missing == ["styles/main.css -> ../images/pic.png (resolved: images/pic.png)"]


def test_epub_css_audit_in_cleanup_is_non_destructive():
    from einkxt_book_converter.book_model import BookDocument
    from einkxt_book_converter.engine.cleanup import clean_book
    book = BookDocument(source_format='epub', resources={
        'style.css': ('text/css', b".x{background:url('missing.png')}")
    })
    report = clean_book(book)
    assert book.resources['style.css'][1] == b".x{background:url('missing.png')}"
    assert book.properties['resource_audit']['missing_css_references']
    assert any('Missing CSS resource references' in warning for warning in report.warnings)


def test_css_resource_repair_suggests_unique_basename_and_requires_approval():
    from einkxt_book_converter.book_model import BookDocument
    from einkxt_book_converter.engine.resource_audit import (
        suggest_resource_repairs, apply_css_resource_repairs,
    )
    book = BookDocument(resources={
        'css/book.css': ('text/css', b".cover{background:url('../img/cover.jpg')}") ,
        'images/cover.jpg': ('image/jpeg', b'fake-image'),
    })
    suggestions = suggest_resource_repairs(book)
    assert len(suggestions) == 1
    assert suggestions[0].replacement == 'images/cover.jpg'
    # Suggestions are non-destructive until explicitly approved.
    assert b"../img/cover.jpg" in book.resources['css/book.css'][1]
    changed = apply_css_resource_repairs(book, {
        ('css/book.css', '../img/cover.jpg'): 'images/cover.jpg'
    })
    assert changed == 1
    assert b"url('../images/cover.jpg')" in book.resources['css/book.css'][1]


def test_css_resource_repair_reports_ambiguous_basename():
    from einkxt_book_converter.book_model import BookDocument
    from einkxt_book_converter.engine.resource_audit import suggest_resource_repairs
    book = BookDocument(resources={
        'css/book.css': ('text/css', b".x{background:url('cover.jpg')}") ,
        'one/cover.jpg': ('image/jpeg', b'a'),
        'two/cover.jpg': ('image/jpeg', b'b'),
    })
    suggestion = suggest_resource_repairs(book)[0]
    assert suggestion.replacement is None
    assert len(suggestion.candidates) == 2


def test_navigation_audit_and_explicit_fragment_repair():
    from einkxt_book_converter.engine.navigation_audit import audit_navigation, apply_fragment_repairs
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    link = ContentNode('a', text='note', attributes={'href':'#bad', 'rel':'noteref'})
    note = ContentNode('aside', attributes={'id':'note-1', 'epub:type':'footnote'})
    book = BookDocument(bodies=[ContentNode('body', children=[link, note])])
    report = audit_navigation(book)
    assert any(i.kind == 'missing-fragment' and i.target == 'bad' for i in report.issues)
    assert any(i.kind == 'noteref-target' for i in report.issues)
    assert apply_fragment_repairs(book, {'bad':'note-1'}) == 1
    assert link.attributes['href'] == '#note-1'
    assert audit_navigation(book).backlinks == 1


def test_fragment_repair_rejects_nonexistent_target():
    from einkxt_book_converter.engine.navigation_audit import apply_fragment_repairs
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    book = BookDocument(bodies=[ContentNode('body', children=[ContentNode('a', attributes={'href':'#x'})])])
    try:
        apply_fragment_repairs(book, {'x':'missing'})
    except ValueError:
        pass
    else:
        assert False, 'expected invalid target rejection'


def test_footnote_backlink_inspection_and_explicit_repair():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.engine.footnote_semantics import inspect_footnotes, apply_backlink_repairs
    ref = ContentNode('a', text='1', attributes={'id':'ref-1', 'href':'#fn-1', 'rel':'noteref'})
    note = ContentNode('aside', attributes={'id':'fn-1', 'epub:type':'footnote'}, children=[ContentNode('p', text='Note text')])
    book = BookDocument(bodies=[ContentNode('body', children=[ref, note])])
    before = inspect_footnotes(book)
    assert before.note_ids == {'fn-1'}
    assert before.noteref_ids == {'ref-1'}
    assert before.notes_without_backlinks == {'fn-1'}
    assert apply_backlink_repairs(book, {'fn-1':['ref-1']}) == 1
    after = inspect_footnotes(book)
    assert after.notes_without_backlinks == set()
    assert after.backlinks_by_note['fn-1'] == {'ref-1'}
    assert apply_backlink_repairs(book, {'fn-1':['ref-1']}) == 0


def test_backlink_repair_rejects_unrecognized_note_or_missing_ref():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.engine.footnote_semantics import apply_backlink_repairs
    book = BookDocument(bodies=[ContentNode('body', children=[ContentNode('p', attributes={'id':'p1'})])])
    for mapping in ({'not-note':['p1']}, {'not-note':['missing']}):
        try:
            apply_backlink_repairs(book, mapping)
        except ValueError:
            pass
        else:
            assert False, 'expected explicit validation error'


def test_navigation_audit_reports_duplicate_id_locations_and_suggests_only():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.engine.navigation_audit import audit_navigation
    link = ContentNode('a', text='go', attributes={'href': '#chaptr-2'})
    first = ContentNode('section', attributes={'id': 'chapter-2'})
    duplicate = ContentNode('section', attributes={'id': 'chapter-2'})
    book = BookDocument(bodies=[ContentNode('body', children=[link, first, duplicate])])
    report = audit_navigation(book)
    assert 'chapter-2' in report.duplicate_ids
    assert len(report.duplicate_id_locations['chapter-2']) == 2
    assert report.missing_fragments == {'chaptr-2'}
    assert not any(s.missing_fragment == 'chaptr-2' for s in report.repair_suggestions)
    # Duplicate IDs are not safe repair candidates, even when their spelling
    # is otherwise a close match to the missing fragment.
    assert link.attributes['href'] == '#chaptr-2'  # audit is read-only


def test_fragment_repair_does_not_rewrite_external_or_cross_document_links():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.engine.navigation_audit import apply_fragment_repairs
    external = ContentNode('a', attributes={'href': 'https://example.com/page#old'})
    cross_doc = ContentNode('a', attributes={'href': 'chapter.xhtml#old'})
    local = ContentNode('a', attributes={'href': '#old'})
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('section', attributes={'id': 'new'}), external, cross_doc, local
    ])])
    assert apply_fragment_repairs(book, {'old': 'new'}) == 1
    assert external.attributes['href'] == 'https://example.com/page#old'
    assert cross_doc.attributes['href'] == 'chapter.xhtml#old'
    assert local.attributes['href'] == '#new'


def test_navigation_audit_detects_empty_fragment():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.engine.navigation_audit import audit_navigation
    book = BookDocument(bodies=[ContentNode('body', children=[ContentNode('a', attributes={'href': '#'})])])
    report = audit_navigation(book)
    assert any(issue.kind == 'empty-fragment' for issue in report.issues)


def test_epub_resource_audit_checks_body_image_stylesheet_font_and_spine_links():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.engine.resource_audit import audit_epub_resources

    body = ContentNode('body', children=[
        ContentNode('img', attributes={'src': '../images/cover.jpg'}),
        ContentNode('link', attributes={'href': '../css/book.css', 'rel': 'stylesheet'}),
        ContentNode('link', attributes={'href': '../fonts/book.woff2', 'rel': 'stylesheet'}),
        ContentNode('a', attributes={'href': 'chapter2.xhtml#chapter-two'}),
        ContentNode('img', attributes={'src': 'missing.png'}),
        ContentNode('img', attributes={'src': 'https://example.org/image.png'}),
        ContentNode('img', attributes={'src': 'data:image/png;base64,abc'}),
    ])
    book = BookDocument(source_format='epub', bodies=[body], resources={
        'images/cover.jpg': ('image/jpeg', b'cover'),
        'css/book.css': ('text/css', b'.x{background:url(../images/cover.jpg)}'),
        'fonts/book.woff2': ('font/woff2', b'font'),
    }, properties={'epub_spine_files': ['text/chapter1.xhtml', 'text/chapter2.xhtml']})

    report = audit_epub_resources(book)
    assert report.checked == 6  # CSS URL + five local content references
    assert len(report.missing_content_references) == 1
    assert 'missing.png' in report.missing_content_references[0]
    assert not report.missing_css_references


def test_content_resource_repair_suggests_unique_candidate_and_requires_approval():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.engine.resource_audit import (
        suggest_resource_repairs, apply_content_resource_repairs,
    )
    image = ContentNode('img', attributes={'src': 'old/path/cover.jpg'})
    book = BookDocument(bodies=[ContentNode('body', children=[image])], resources={
        'images/cover.jpg': ('image/jpeg', b'image'),
    }, properties={'epub_spine_files': ['text/chapter.xhtml']})

    proposals = suggest_resource_repairs(book)
    proposal = next(p for p in proposals if p.target == 'old/path/cover.jpg')
    assert proposal.replacement == 'images/cover.jpg'
    assert image.attributes['src'] == 'old/path/cover.jpg'
    changed = apply_content_resource_repairs(book, {
        (0, 'src', 'old/path/cover.jpg'): 'images/cover.jpg',
    })
    assert changed == 1
    assert image.attributes['src'] == '../images/cover.jpg'


def test_content_resource_repair_rejects_missing_package_target():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.engine.resource_audit import apply_content_resource_repairs
    book = BookDocument(bodies=[ContentNode('body', children=[
        ContentNode('img', attributes={'src': 'bad.png'})
    ])])
    try:
        apply_content_resource_repairs(book, {(0, 'src', 'bad.png'): 'not-in-package.png'})
    except ValueError:
        pass
    else:
        assert False, 'expected explicit validation error'


def test_epub_resource_audit_reports_missing_manifest_items_from_importer_diagnostics():
    from einkxt_book_converter.book_model import BookDocument
    from einkxt_book_converter.engine.resource_audit import audit_epub_resources
    book = BookDocument(source_format='epub', diagnostics=[
        'Missing manifest resource: images/missing.jpg'
    ])
    report = audit_epub_resources(book)
    assert report.missing_manifest_resources == ['images/missing.jpg']


def test_shared_epub_resource_audit_entrypoint_returns_report_and_proposals(tmp_path):
    import zipfile
    from einkxt_book_converter.engine.resource_audit import audit_epub_file

    path = tmp_path / 'audit-fixture.epub'
    container = '''<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf"/></rootfiles></container>'''
    opf = '''<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:test</dc:identifier><dc:title>Audit test</dc:title><dc:language>en</dc:language></metadata><manifest><item id="ch" href="text/chapter.xhtml" media-type="application/xhtml+xml"/><item id="pic" href="images/cover.png" media-type="image/png"/></manifest><spine><itemref idref="ch"/></spine></package>'''
    xhtml = '''<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><head><title>Test</title></head><body><img src="wrong/path/cover.png"/></body></html>'''
    with zipfile.ZipFile(path, 'w') as archive:
        archive.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        archive.writestr('META-INF/container.xml', container)
        archive.writestr('OEBPS/content.opf', opf)
        archive.writestr('OEBPS/text/chapter.xhtml', xhtml)
        archive.writestr('OEBPS/images/cover.png', b'fake-png')

    book, report, proposals = audit_epub_file(path)
    assert book.metadata.title == 'Audit test'
    assert len(report.missing_content_references) == 1
    proposal = next(item for item in proposals if item.target == 'wrong/path/cover.png')
    assert proposal.replacement == 'images/cover.png'
    assert book.bodies[0].children[0].attributes['src'] == 'wrong/path/cover.png'


def test_native_dispatcher_keeps_previous_output_on_failed_conversion(tmp_path, monkeypatch):
    from einkxt_book_converter.conversion import dispatcher

    source = tmp_path / "source.fb2"
    source.write_text("source", encoding="utf-8")
    destination = tmp_path / "result.fb2"
    destination.write_bytes(b"previous valid output")

    def fail_after_partial_write(source, staged, *, clean, options):
        staged.write_bytes(b"partial output")
        raise RuntimeError("simulated export validation failure")

    monkeypatch.setattr(dispatcher, "convert_native", fail_after_partial_write)
    try:
        dispatcher.convert_file(source, destination, backend="native")
    except RuntimeError as exc:
        assert "simulated" in str(exc)
    else:
        assert False, "expected conversion failure"

    assert destination.read_bytes() == b"previous valid output"
    assert list(tmp_path.glob(".*-result.fb2")) == []


def test_native_dispatcher_atomically_publishes_verified_output(tmp_path, monkeypatch):
    from einkxt_book_converter.conversion import dispatcher

    source = tmp_path / "source.fb2"
    source.write_text("source", encoding="utf-8")
    destination = tmp_path / "result.fb2"

    def write_verified(source, staged, *, clean, options):
        assert staged.name.endswith(destination.name)
        staged.write_bytes(b"verified output")

    monkeypatch.setattr(dispatcher, "convert_native", write_verified)
    dispatcher.convert_file(source, destination, backend="native")

    assert destination.read_bytes() == b"verified output"
    assert list(tmp_path.glob(".*-result.fb2")) == []


def test_calibre_dispatcher_preserves_existing_output_on_failure(tmp_path, monkeypatch):
    from einkxt_book_converter.conversion import dispatcher

    source = tmp_path / "source.fb2"
    source.write_text("source", encoding="utf-8")
    destination = tmp_path / "result.azw3"
    destination.write_bytes(b"previous output")

    def fail(source, staged, *, clean):
        staged.write_bytes(b"partial calibre output")
        raise RuntimeError("calibre failed")

    monkeypatch.setattr(dispatcher, "convert_with_calibre", fail)
    try:
        dispatcher.convert_file(source, destination, backend="calibre")
    except RuntimeError as exc:
        assert "calibre failed" in str(exc)
    else:
        assert False, "expected Calibre failure"

    assert destination.read_bytes() == b"previous output"
    assert list(tmp_path.glob(".*-result.azw3")) == []


def test_opt_in_unique_resource_repair_applies_only_unique_matches():
    from einkxt_book_converter.book_model import BookDocument, ContentNode
    from einkxt_book_converter.engine.native import _apply_unique_resource_repairs

    unique = ContentNode("img", attributes={"src": "../missing/cover.jpg"})
    ambiguous = ContentNode("img", attributes={"src": "../missing/ambiguous.jpg"})
    book = BookDocument(
        source_format="epub",
        bodies=[ContentNode("body", children=[unique, ambiguous])],
        resources={
            "images/cover.jpg": ("image/jpeg", b"cover"),
            "images/one/ambiguous.jpg": ("image/jpeg", b"one"),
            "images/two/ambiguous.jpg": ("image/jpeg", b"two"),
        },
    )
    repaired = _apply_unique_resource_repairs(book)
    assert repaired == 1
    assert unique.attributes["src"] == "images/cover.jpg"
    assert ambiguous.attributes["src"] == "../missing/ambiguous.jpg"
    assert any("ambiguous or unresolved" in item for item in book.diagnostics)
