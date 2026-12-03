from einkxt_book_converter.book_model import BookDocument, ContentNode
from einkxt_book_converter.engine.navigation_audit import audit_navigation, apply_fragment_repairs


def _book():
    return BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("p", attributes={"id": "chapter"}),
        ContentNode("p", attributes={"id": "note", "epub:type": "footnote"}),
        ContentNode("a", attributes={"href": "#missing", "rel": "noteref"}),
        ContentNode("a", attributes={"href": "chapter.xhtml#missing"}),
        ContentNode("a", attributes={"href": "https://example.org/#missing"}),
    ])])


def test_navigation_audit_is_read_only_and_reports_missing_noteref():
    book = _book()
    before = repr(book.bodies)
    report = audit_navigation(book)
    assert report.ids == {"chapter", "note"}
    assert report.missing_fragments == {"missing"}
    assert any(issue.kind == "noteref-target" for issue in report.issues)
    assert repr(book.bodies) == before


def test_repair_only_accepts_currently_missing_fragment_sources():
    book = _book()
    try:
        apply_fragment_repairs(book, {"chapter": "note"})
    except ValueError as exc:
        assert "currently missing" in str(exc)
    else:
        raise AssertionError("repair source must be audited as missing")


def test_approved_fragment_repair_is_encoded_and_does_not_touch_other_links():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("p", attributes={"id": "Глава 1"}),
        ContentNode("a", attributes={"href": "#old%20fragment"}),
        ContentNode("a", attributes={"href": "chapter.xhtml#old%20fragment"}),
        ContentNode("a", attributes={"href": "https://example.org/#old%20fragment"}),
    ])])
    assert apply_fragment_repairs(book, {"old fragment": "Глава 1"}) == 1
    links = [node.attributes["href"] for node in book.walk() if node.tag == "a"]
    assert links == ["#%D0%93%D0%BB%D0%B0%D0%B2%D0%B0%201",
                     "chapter.xhtml#old%20fragment",
                     "https://example.org/#old%20fragment"]
    assert audit_navigation(book).missing_fragments == set()


def test_repair_rejects_nonexistent_target():
    book = _book()
    try:
        apply_fragment_repairs(book, {"missing": "does-not-exist"})
    except ValueError as exc:
        assert "existing id" in str(exc)
    else:
        raise AssertionError("repair target must exist")


def test_duplicate_ids_make_fragment_targets_ambiguous_and_unrepairable():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("p", attributes={"id": "duplicated"}),
        ContentNode("p", attributes={"id": "duplicated"}),
        ContentNode("p", attributes={"id": "valid-target"}),
        ContentNode("a", attributes={"href": "#missing"}),
        ContentNode("a", attributes={"href": "#duplicated"}),
    ])])
    report = audit_navigation(book)
    assert "duplicated" in report.duplicate_ids
    assert any(issue.kind == "ambiguous-fragment" and issue.target == "duplicated"
               for issue in report.issues)
    assert all("duplicated" not in suggestion.candidates
               for suggestion in report.repair_suggestions)
    try:
        apply_fragment_repairs(book, {"missing": "duplicated"})
    except ValueError as exc:
        assert "unique id" in str(exc)
    else:
        raise AssertionError("ambiguous duplicate ID must not be a repair target")


def test_navigation_repair_accepts_unique_target_when_duplicates_exist_elsewhere():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("p", attributes={"id": "duplicate"}),
        ContentNode("p", attributes={"id": "duplicate"}),
        ContentNode("p", attributes={"id": "unique"}),
        ContentNode("a", attributes={"href": "#old"}),
    ])])
    assert apply_fragment_repairs(book, {"old": "unique"}) == 1



def test_note_relationship_audit_reports_orphan_notes_and_missing_backlinks():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("a", attributes={"id": "ref-1", "href": "#fn-1", "epub:type": "noteref"}),
        ContentNode("aside", attributes={"id": "fn-1", "epub:type": "footnote"}),
        ContentNode("aside", attributes={"id": "orphan", "epub:type": "footnote"}),
    ])])
    report = audit_navigation(book)
    assert report.orphan_footnotes == {"orphan"}
    assert report.missing_backlinks == {"fn-1"}
    assert any(issue.kind == "orphan-footnote" and issue.target == "orphan"
               for issue in report.issues)
    assert any(issue.kind == "missing-backlink" and issue.target == "fn-1"
               for issue in report.issues)


def test_note_relationship_audit_accepts_complete_multiple_noteref_backlinks():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("a", attributes={"id": "ref-1", "href": "#fn-1", "epub:type": "noteref"}),
        ContentNode("a", attributes={"id": "ref-2", "href": "#fn-1", "rel": "noteref"}),
        ContentNode("aside", attributes={"id": "fn-1", "epub:type": "footnote"}, children=[
            ContentNode("a", attributes={"href": "#ref-1", "epub:type": "backlink"}),
            ContentNode("a", attributes={"href": "#ref-2", "rel": "backlink"}),
        ]),
    ])])
    report = audit_navigation(book)
    assert report.orphan_footnotes == set()
    assert report.missing_backlinks == set()
    assert report.broken_backlinks == set()
    assert report.note_backlinks == 2


def test_note_relationship_audit_rejects_backlinks_to_wrong_noteref_ids():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("a", attributes={"id": "ref-1", "href": "#fn-1", "epub:type": "noteref"}),
        ContentNode("aside", attributes={"id": "fn-1", "epub:type": "footnote"}, children=[
            ContentNode("a", attributes={"href": "#other-ref", "epub:type": "backlink"}),
        ]),
    ])])
    report = audit_navigation(book)
    assert report.missing_backlinks == {"fn-1"}
    assert ("fn-1", "other-ref") in report.broken_backlinks
