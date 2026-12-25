from copy import deepcopy
from pathlib import Path

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.engine.scoped_links import audit_scoped_links, prepare_single_document_links
from einkxt_book_converter.engine.footnote_semantics import inspect_footnotes
from einkxt_book_converter.exporters.fb2 import export_fb2
from einkxt_book_converter.exporters.fb3 import export_fb3
from einkxt_book_converter.importers.fb2 import import_fb2
from einkxt_book_converter.importers.fb3 import import_fb3


def sample():
    return BookDocument(metadata=BookMetadata(title="Links"), source_format="epub",
        properties={"epub_spine_files": ["Text/one.xhtml", "Text/two.xhtml"]},
        bodies=[
            ContentNode("body", children=[
                ContentNode("p", attributes={"id": "same"}, text="First"),
                ContentNode("a", text="note", attributes={"id": "ref", "href": "two.xhtml#note-1",
                    "{http://www.idpf.org/2007/ops}type": "noteref"}),
                ContentNode("a", text="chapter", attributes={"href": "two.xhtml"}),
                ContentNode("a", text="outside", attributes={"href": "https://example.org/"})]),
            ContentNode("body", children=[
                ContentNode("p", attributes={"id": "same"}, text="Second"),
                ContentNode("a", text="local", attributes={"href": "#same"}),
                ContentNode("ol", children=[
                    ContentNode("li", attributes={"id": "note-1",
                        "{http://www.idpf.org/2007/ops}type": "endnote footnote"},
                        children=[ContentNode("p", text="Note ", children=[
                            ContentNode("a", text="back", attributes={"href": "one.xhtml#ref",
                                "{http://www.idpf.org/2007/ops}type": "backlink"})])])])])])


def test_scoped_links_and_fictionbook_notes_roundtrip(tmp_path: Path):
    original = sample()
    snapshot = deepcopy(original)
    assert audit_scoped_links(original).resolved == 4
    normalized = prepare_single_document_links(original)
    assert original == snapshot
    assert any(n.attributes.get("href") == "#note-1" for n in normalized.walk())
    for extension, writer, reader in (("fb2", export_fb2, import_fb2), ("fb3", export_fb3, import_fb3)):
        output = tmp_path / ("notes." + extension)
        writer(original, output)
        book = reader(output)
        links = audit_scoped_links(book)
        notes = inspect_footnotes(book)
        assert links.internal == links.resolved == 4
        assert notes.note_ids == {"note-1"}
        assert notes.noteref_ids == {"ref"}
        assert notes.backlinks_by_note == {"note-1": {"ref"}}
        assert not notes.noterefs_without_targets
        assert not notes.notes_without_backlinks
        assert any(n.text == "Second" and n.attributes.get("id") != "same" for n in book.walk())


def test_scoped_fragments_do_not_resolve_in_another_epub_document():
    book = sample()
    book.bodies[0].children.append(ContentNode("a", attributes={"href": "#note-1"}))
    assert audit_scoped_links(book).missing == ["#note-1"]


def test_note_containers_are_not_individual_notes():
    book = sample()
    book.bodies[1].children.append(ContentNode("section", attributes={
        "id": "endnotes", "{http://www.idpf.org/2007/ops}type": "endnotes footnotes"}))
    assert inspect_footnotes(book).note_ids == {"note-1"}


def test_malformed_links_do_not_abort_navigation_or_rewrite():
    from einkxt_book_converter.engine.navigation_audit import audit_navigation, apply_fragment_repairs
    book = sample()
    book.bodies[0].children.append(ContentNode("a", attributes={
        "href": "http://[invalid", "{http://www.idpf.org/2007/ops}type": "noteref"}))
    assert "http://[invalid" in audit_scoped_links(book).missing
    assert any(issue.kind == "malformed-url" for issue in audit_navigation(book).issues)
    assert inspect_footnotes(book).noterefs_without_targets
    assert any(n.attributes.get("href") == "http://[invalid" for n in prepare_single_document_links(book).walk())
    book.bodies[0].children.append(ContentNode("a", attributes={"href": "#missing"}))
    assert apply_fragment_repairs(book, {"missing": "ref"}) == 1


def test_fb3_preserves_unreferenced_images_and_cover(tmp_path: Path):
    cover = b"cover bytes"
    alternate = b"alternate image bytes"
    book = BookDocument(metadata=BookMetadata(title="Artwork"),
        bodies=[ContentNode("body", children=[ContentNode("p", text="Text")])],
        resources={"cover.jpg": ("image/jpeg", cover), "alternate.png": ("image/png", alternate)},
        cover_bytes=cover, cover_media_type="image/jpeg")
    output = tmp_path / "art.fb3"
    export_fb3(book, output)
    restored = import_fb3(output)
    assert restored.cover_bytes == cover
    assert {data for _, data in restored.resources.values()} == {cover, alternate}
