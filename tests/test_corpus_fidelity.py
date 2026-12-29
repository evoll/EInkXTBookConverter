from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from tools.corpus_smoke import fingerprint, passed


def test_fingerprint_detects_text_metadata_and_image_loss():
    book = BookDocument(metadata=BookMetadata(title="Title", authors=["Author"]),
                        bodies=[ContentNode("body", text="Hello world")],
                        resources={"cover": ("image/png", b"image")})
    first = fingerprint(book)
    book.bodies[0].text = "Hello   world"
    assert fingerprint(book) == first
    book.bodies[0].text = "Hello world!"
    assert fingerprint(book)["text"] != first["text"]
    book.metadata.title = "Other"
    book.resources.clear()
    changed = fingerprint(book)
    assert changed["title"] != first["title"]
    assert not changed["images"]


def test_fidelity_check_requires_all_fields():
    check = dict(text_equal=True, title_equal=True, authors_equal=True,
                 images_expected=2, images_retained=2)
    assert passed(check)
    for field in ("text_equal", "title_equal", "authors_equal"):
        assert not passed({**check, field: False})
    assert not passed({**check, "images_retained": 1})


def test_corpus_reports_inferred_titles_without_claiming_equality(tmp_path):
    from tools.corpus_smoke import compare
    source = BookDocument(metadata=BookMetadata(title="source"),
                          bodies=[ContentNode("body", text="Hello")],
                          properties={"title_inferred_from_filename": True})
    target = tmp_path / "different.md"
    target.write_text("Hello\n", encoding="utf-8")
    check = compare(fingerprint(source), target)
    assert not check["title_checked"]
    assert not check["title_equal"]
    assert passed(check)


def test_corpus_requires_explicit_title_equality():
    check = dict(text_equal=True, title_checked=True, title_equal=False,
                 authors_equal=True, images_expected=0, images_retained=0)
    assert not passed(check)


def test_optional_metadata_comparison_reports_exact_missing_fields(tmp_path):
    from tools.corpus_smoke import compare
    source = BookDocument(metadata=BookMetadata(title="Book", language="ru",
                          subjects=["Prose"], description="Description"),
                          bodies=[ContentNode("body", text="Hello")])
    target = tmp_path / "book.md"
    target.write_text("---\ntitle: Book\nlanguage: ru\n---\nHello\n", encoding="utf-8")
    check = compare(fingerprint(source), target, check_metadata=True)
    assert check["metadata_checked"] == ["language", "subjects", "description"]
    assert check["metadata_mismatches"] == ["subjects", "description"]
    assert not passed(check)


def test_rights_check_is_opt_in_and_detects_loss(tmp_path):
    from tools.corpus_smoke import compare, passed

    source = BookDocument(metadata=BookMetadata(title="Book", rights="© Author"),
                          bodies=[ContentNode("body", text="Hello")])
    target = tmp_path / "book.md"
    target.write_text("---\ntitle: Book\n---\nHello\n", encoding="utf-8")
    expected = fingerprint(source)
    assert "rights_equal" not in compare(expected, target)
    check = compare(expected, target, check_rights=True)
    assert check["rights_equal"] is False
    assert not passed(check)
