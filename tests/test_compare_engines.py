from pathlib import Path
import subprocess

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from tools import compare_engines as compare


def test_snapshot_detects_structure_and_text_loss():
    source = BookDocument(metadata=BookMetadata(title="A", authors=["B"]), bodies=[
        ContentNode("body", children=[ContentNode("p", text="Hello world"),
            ContentNode("a", text="note", attributes={"href": "#n", "type": "note"}),
            ContentNode("table")])])
    output = BookDocument(metadata=BookMetadata(title="A", authors=["B"]), bodies=[
        ContentNode("body", children=[ContentNode("p", text="Hello")])])
    result = compare.compare(compare.snapshot(source), compare.snapshot(output))
    assert not result["text_equal_ignoring_whitespace"]
    assert result["tokens_retained"] < result["tokens_source"]
    assert result["structure_counts"]["table"] == [1, 0]
    assert result["structure_counts"]["note:reference"] == [1, 0]
    assert result["metadata_equal"]


def test_native_comparison_and_missing_optional_engine(tmp_path, monkeypatch):
    source = tmp_path / "book.txt"
    source.write_text("A small book.\n\nAnother paragraph.", encoding="utf-8")
    monkeypatch.setattr(compare.shutil, "which", lambda _: None)
    report = compare.run_comparison(source, ["epub"], ["native", "calibre"], 10)
    assert report["routes"][0]["status"] == "measured"
    assert report["routes"][0]["comparison"]["tokens_retained"] > 0
    assert report["routes"][1]["status"] == "unavailable"
    assert source.read_text(encoding="utf-8").startswith("A small book.")


def test_external_failure_does_not_hide_other_routes(tmp_path, monkeypatch):
    source = tmp_path / "book.txt"
    source.write_text("Hello world", encoding="utf-8")
    monkeypatch.setattr(compare.shutil, "which", lambda _: "/fake/ebook-convert")

    def fail(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], 1)

    monkeypatch.setattr(compare.subprocess, "run", fail)
    report = compare.run_comparison(source, ["epub"], ["calibre", "native"], 1)
    assert report["routes"][0]["status"] == "error"
    assert report["routes"][1]["status"] == "measured"


def test_external_commands_use_argument_lists_and_explicit_epub_version():
    assert compare.external_command("pandoc", "/bin/pandoc", Path("a b.txt"), Path("c.epub")) == [
        "/bin/pandoc", "a b.txt", "-t", "epub3", "-o", "c.epub"]


def test_html_head_is_metadata_and_table_words_survive_docx(tmp_path):
    from einkxt_book_converter.engine.native import convert_native, import_native_book, _semantic_text_signature

    source = tmp_path / "source.html"
    source.write_text('<html><head><title>Book title</title><style>body{color:red}</style></head>'
                      '<body><h1>Chapter</h1><p>Text <em>inside</em> paragraph.</p>'
                      '<table><tr><th>One</th><th>Two</th></tr>'
                      '<tr><td>A</td><td>B</td></tr></table></body></html>', encoding="utf-8")
    book = import_native_book(source)
    assert book.metadata.title == "Book title"
    assert "Book title" not in _semantic_text_signature(book)
    assert "One Two A B" in _semantic_text_signature(book)
    target = tmp_path / "output.docx"
    convert_native(source, target, clean=False)
    assert target.is_file()
    assert "One Two A B" in _semantic_text_signature(import_native_book(target))


def test_html_head_may_omit_closing_tag(tmp_path):
    from einkxt_book_converter.engine.native import import_native_book, _semantic_text_signature

    source = tmp_path / "source.html"
    source.write_text("<html><head><title>Title</title><body><p>Content</p></body></html>", encoding="utf-8")
    book = import_native_book(source)
    assert book.metadata.title == "Title"
    assert _semantic_text_signature(book) == "Content"


def test_comparison_detects_changed_link_targets_with_same_link_count():
    def book(target):
        return BookDocument(metadata=BookMetadata(title="A"), bodies=[
            ContentNode("body", children=[
                ContentNode("p", text="Target", attributes={"id": "present"}),
                ContentNode("a", text="link", attributes={"href": target}),
            ])])
    result = compare.compare(compare.snapshot(book("#present")), compare.snapshot(book("#missing")))
    assert result["links"]["source"] == result["links"]["output"] == 1
    assert result["links"]["lost_examples"] == {"#present": 1}
    assert result["links"]["added_examples"] == {"#missing": 1}
    assert result["links"]["unresolved_local_fragments"] == [0, 1]


def test_link_diagnostics_decode_fragment_and_namespaced_note_type():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("p", text="Target", attributes={"id": "сноска"}),
        ContentNode("a", text="1", attributes={"href": "#%D1%81%D0%BD%D0%BE%D1%81%D0%BA%D0%B0",
                                              "epub:type": "noteref"}),
    ])])
    result = compare.snapshot(book)
    assert result["unresolved_local_fragments"] == 0
    assert result["counts"]["note:reference"] == 1


def test_comparison_reports_rich_metadata_differences():
    source = BookDocument(metadata=BookMetadata(title="Book", rights="© Author", publisher="Press"))
    output = BookDocument(metadata=BookMetadata(title="Book", publisher="Other"))
    result = compare.compare(compare.snapshot(source), compare.snapshot(output))
    assert not result["metadata_equal"]
    assert result["metadata_mismatches"] == ["publisher", "rights"]


def test_comparison_distinguishes_replaced_images_from_missing_images():
    source = BookDocument(resources={"a": ("image/png", b"original")})
    output = BookDocument(resources={"b": ("image/png", b"reencoded")})
    result = compare.compare(compare.snapshot(source), compare.snapshot(output))
    assert result["images_source"] == result["images_output"] == 1
    assert result["images_identical"] == 0
    assert result["images_missing_sha256"] == [compare.sha256(b"original")]
    assert result["images_added_sha256"] == [compare.sha256(b"reencoded")]
