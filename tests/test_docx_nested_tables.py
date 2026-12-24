import zipfile

from einkxt_book_converter.importers.office import import_docx
from einkxt_book_converter.exporters.epub import export_epub
from einkxt_book_converter.importers.epub import import_epub
from einkxt_book_converter.exporters.docx import export_docx

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def test_nested_tables_and_merged_cells_survive_epub(tmp_path):
    source = tmp_path / "table.docx"
    document = f"""<w:document xmlns:w="{W}"><w:body><w:tbl>
    <w:tr><w:tc><w:tcPr><w:gridSpan w:val="2"/><w:vMerge w:val="restart"/></w:tcPr>
    <w:p><w:r><w:t>Outer</w:t></w:r></w:p>
    <w:tbl><w:tr><w:tc><w:p><w:r><w:t>Nested</w:t></w:r></w:p></w:tc></w:tr></w:tbl>
    <w:p/></w:tc><w:tc><w:p><w:r><w:t>A</w:t></w:r></w:p></w:tc></w:tr>
    <w:tr><w:tc><w:tcPr><w:gridSpan w:val="2"/><w:vMerge/></w:tcPr><w:p/></w:tc>
    <w:tc><w:p><w:r><w:t>B</w:t></w:r></w:p></w:tc></w:tr>
    </w:tbl></w:body></w:document>"""
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("word/document.xml", document)
    book = import_docx(source)
    tables = [n for n in book.walk() if n.tag == "table"]
    assert len(tables) == 2
    cell = tables[0].children[0].children[0]
    assert cell.attributes == {"colspan": "2", "rowspan": "2"}
    assert len(tables[0].children[1].children) == 1
    assert any(n.text == "Nested" for n in book.walk())
    output = tmp_path / "table.epub"
    export_epub(book, output)
    restored = import_epub(output)
    assert any(n.attributes.get("rowspan") == "2" for n in restored.walk())
    assert any(n.text == "Nested" for n in restored.walk())
    roundtrip = tmp_path / "roundtrip.docx"
    export_docx(book, roundtrip)
    restored_docx = import_docx(roundtrip)
    outer = next(n for n in restored_docx.walk() if n.tag == "table")
    assert outer.children[0].children[0].attributes == {"colspan": "2", "rowspan": "2"}
    assert any(n.text == "Nested" for n in restored_docx.walk())
