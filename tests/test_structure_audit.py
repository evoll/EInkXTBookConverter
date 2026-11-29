from einkxt_book_converter.book_model import BookDocument, ContentNode
from einkxt_book_converter.engine.structure_audit import analyze_book_structure, preview_structure

def test_structure_analysis_flags_long_and_headingless_without_mutating():
    para = ContentNode("p", text=("word " * 11000))
    body = ContentNode("body", children=[para])
    book = BookDocument(bodies=[body])
    before = repr(book.bodies)
    report = analyze_book_structure(book)
    assert report.heading_count == 0
    assert any(i.kind == "long-section" for i in report.issues)
    assert report.split_proposals and report.split_proposals[0].estimated_words > 10000
    assert repr(book.bodies) == before

def test_preview_has_node_types_and_counts():
    book = BookDocument(bodies=[ContentNode("body", children=[ContentNode("h1", text="Chapter"), ContentNode("p", text="one two")])])
    outline = preview_structure(book)
    assert outline[0]["children"][0]["title"] == "Chapter"
    assert outline[0]["children"][1]["word_count"] == 2

def test_invalid_thresholds_rejected():
    try:
        analyze_book_structure(BookDocument(), long_section_words=0)
    except ValueError:
        pass
    else:
        assert False, "expected ValueError"
