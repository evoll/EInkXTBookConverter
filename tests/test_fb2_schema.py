from pathlib import Path

from lxml import etree

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.fb2 import export_fb2

SCHEMA = Path(__file__).parent / "fixtures" / "fb2_schema" / "FictionBook.xsd"


def validate_fb2(path: Path) -> None:
    schema = etree.XMLSchema(etree.parse(str(SCHEMA)))
    document = etree.parse(str(path))
    assert schema.validate(document), str(schema.error_log)


def test_generated_fb2_with_common_metadata_validates_against_official_xsd(tmp_path):
    book = BookDocument(
        metadata=BookMetadata(
            title="Schema validation",
            authors=["Author Example"],
            language="ru",
            identifiers=["urn:example:book", "ISBN 978-1-23456-789-0"],
            subjects=["fantasy", "adventure"],
            description="Annotation text.",
            publisher="Example Publisher",
            date="2024-06-15",
            series="Example Series",
            series_index="2",
        ),
        bodies=[ContentNode("body", children=[ContentNode("section", children=[
            ContentNode("title", children=[ContentNode("p", text="Chapter")]),
            ContentNode("p", text="Body paragraph."),
        ])])],
    )
    output = tmp_path / "schema-valid.fb2"
    export_fb2(book, output)
    validate_fb2(output)


def test_generated_minimal_fb2_validates_against_official_xsd(tmp_path):
    book = BookDocument(
        metadata=BookMetadata(title="Minimal schema validation"),
        bodies=[ContentNode("body", children=[ContentNode("section", children=[
            ContentNode("p", text="Body paragraph."),
        ])])],
    )
    output = tmp_path / "minimal-schema-valid.fb2"
    export_fb2(book, output)
    validate_fb2(output)
