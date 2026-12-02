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
    proposal = report.split_proposals[0]
    assert proposal.boundary_indices == ()
    assert "ручн" in proposal.reason
    assert repr(book.bodies) == before

def test_split_proposals_use_existing_heading_boundaries_and_estimate_segments():
    section = ContentNode("section", children=[
        ContentNode("h2", text="Part one"),
        ContentNode("p", text="alpha " * 2000),
        ContentNode("h2", text="Part two"),
        ContentNode("p", text="beta " * 2000),
        ContentNode("h2", text="Part three"),
        ContentNode("p", text="gamma " * 2000),
    ])
    body = ContentNode("body", children=[section])
    report = analyze_book_structure(BookDocument(bodies=[body]),
                                   long_section_words=1000, split_target_words=2000)
    proposal = report.split_proposals[0]
    assert proposal.boundary_indices == (2, 4)
    assert proposal.boundary_titles == ("Part two", "Part three")
    assert len(proposal.segment_word_counts) == 3
    assert all(1500 <= count <= 2500 for count in proposal.segment_word_counts)
    assert sum(proposal.segment_word_counts) == proposal.estimated_words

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


def test_segment_word_estimates_exclude_boundary_heading_from_previous_segment():
    section = ContentNode("section", children=[
        ContentNode("p", text="intro " * 1200),
        ContentNode("h2", text="A very long heading with several words"),
        ContentNode("p", text="middle " * 1200),
        ContentNode("h2", text="Another long heading with multiple words"),
        ContentNode("p", text="ending " * 1200),
    ])
    report = analyze_book_structure(
        BookDocument(bodies=[ContentNode("body", children=[section])]),
        long_section_words=1000, split_target_words=2000)
    proposal = report.split_proposals[0]
    assert proposal.boundary_indices == (1, 3)
    assert proposal.segment_word_counts == (1200, 1207, 1207)
    assert sum(proposal.segment_word_counts) == proposal.estimated_words
