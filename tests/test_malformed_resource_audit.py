from einkxt_book_converter.book_model import BookDocument, ContentNode
from einkxt_book_converter.engine.resource_audit import (
    audit_epub_resources, analyze_resource_usage, suggest_resource_repairs,
)


def test_malformed_resource_urls_are_reported_without_repair_candidates():
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("img", attributes={"src": "http://[invalid"}),
        ContentNode("img", attributes={"src": "images/ok.png"}),
    ])], resources={
        "styles/book.css": ("text/css", b"p{background:url(http://[invalid)}"),
        "images/ok.png": ("image/png", b"image"),
    }, properties={"epub_spine_files": ["text/chapter.xhtml"]})
    audit = audit_epub_resources(book)
    assert any("malformed URL" in item for item in audit.missing_content_references)
    assert any("malformed URL" in item for item in audit.missing_css_references)
    analyze_resource_usage(book)
    assert all("http://[invalid" not in suggestion.target for suggestion in suggest_resource_repairs(book))
