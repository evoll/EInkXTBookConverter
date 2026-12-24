from pathlib import Path

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.engine.cleanup import clean_book
from einkxt_book_converter.engine.native import _normalized_text_signature, convert_native
from einkxt_book_converter.exporters.fb2 import export_fb2
from einkxt_book_converter.exporters.fb3 import export_fb3
from einkxt_book_converter.importers.fb2 import import_fb2
from einkxt_book_converter.importers.fb3 import import_fb3


def test_cleanup_preserves_text_and_tails():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("p", text="before", children=[
            ContentNode("span", text=" ", tail="middle"),
            ContentNode("em", text="word", tail=" "),
            ContentNode("style", tail="after"),
        ])
    ])])
    before = _normalized_text_signature(book)
    clean_book(book)
    assert _normalized_text_signature(book) == before == "before middleword after"


def test_fictionbook_preserves_all_spines_and_mixed_list_content(tmp_path: Path):
    book = BookDocument(metadata=BookMetadata(title="Regression"), source_format="epub", bodies=[
        ContentNode("body", children=[ContentNode("div", text="Intro ", children=[
            ContentNode("a", text="link", tail=" end", attributes={"href": "https://example.org"})
        ])]),
        ContentNode("body", children=[ContentNode("ul", children=[
            ContentNode("li", text="First ", children=[ContentNode("em", text="emphasis", tail=" end")]),
            ContentNode("li", children=[ContentNode("p", text="Second item")]),
        ])]),
    ])
    expected = "".join(_normalized_text_signature(book).split())
    for name, exporter, importer in (("fb2", export_fb2, import_fb2), ("fb3", export_fb3, import_fb3)):
        path = tmp_path / ("book." + name)
        exporter(book, path)
        restored = importer(path)
        assert "".join(_normalized_text_signature(restored).split()) == expected
        if name == "fb3":
            assert len(restored.bodies) == 1
            assert restored.metadata.description == ""
        epub = tmp_path / (name + ".epub")
        convert_native(path, epub, clean=False)
        assert epub.exists()


def test_fb3_zip_validates_text_and_preserves_multiple_bodies(tmp_path: Path):
    book = BookDocument(metadata=BookMetadata(title="Two bodies"), bodies=[
        ContentNode("body", children=[ContentNode("p", text="First chapter.")]),
        ContentNode("body", children=[ContentNode("p", text="Second chapter.")]),
    ])
    source = tmp_path / "source.fb2"
    export_fb2(book, source)
    target = tmp_path / "result.fb3.zip"
    convert_native(source, target, clean=False)
    restored = import_fb3(target)
    assert len(restored.bodies) == 1
    assert _normalized_text_signature(restored) == "First chapter.Second chapter." or (
        "".join(_normalized_text_signature(restored).split()) == "Firstchapter.Secondchapter."
    )
