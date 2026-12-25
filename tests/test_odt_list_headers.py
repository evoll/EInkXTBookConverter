import xml.etree.ElementTree as ET
import zipfile

from einkxt_book_converter.exporters.odt import export_odt
from einkxt_book_converter.exporters.docx import export_docx
from einkxt_book_converter.importers.office import import_odt, import_docx

T = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

from pathlib import Path

CONTENT = (Path(__file__).parent / "fixtures" / "odt-list-header.xml").read_text()



def test_odt_list_header_is_preserved_without_numbering(tmp_path):
    source = tmp_path / "source.odt"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        archive.writestr("content.xml", CONTENT)
    book = import_odt(source)
    first_list = next(n for n in book.walk() if n.tag == "ol")
    assert first_list.children[0].attributes["data-odt-list-header"] == "true"
    output = tmp_path / "output.odt"
    export_odt(book, output)
    with zipfile.ZipFile(output) as archive:
        root = ET.fromstring(archive.read("content.xml"))
    header = root.find(".//" + T + "list-header")
    assert header is not None
    assert ["".join(n.itertext()) for n in header] == ["List heading", "Second heading"]
    assert root.find(".//" + T + "list-item").get(T + "start-value") == "3"
    docx = tmp_path / "output.docx"
    export_docx(book, docx)
    with zipfile.ZipFile(docx) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    paragraphs = list(root.iter(W + "p"))
    assert [p.find("./" + W + "pPr/" + W + "numPr") is not None for p in paragraphs] == [
        False, False, True, True,
    ]


def test_odt_list_item_style_override_survives_export(tmp_path):
    content = CONTENT.replace(
        '</text:list-style></office:automatic-styles>',
        '</text:list-style><text:list-style style:name="Roman">'
        '<text:list-level-style-number text:level="1" style:num-format="i"/>'
        '</text:list-style></office:automatic-styles>',
    ).replace('<text:list-item><text:p>Second item',
              '<text:list-item text:style-override="Roman"><text:p>Second item')
    source = tmp_path / "source.odt"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        archive.writestr("content.xml", content)
    book = import_odt(source)
    items = next(n for n in book.walk() if n.tag == "ol").children
    assert items[-1].attributes["data-odt-list-format"] == "i"
    odt = tmp_path / "output.odt"
    export_odt(book, odt)
    with zipfile.ZipFile(odt) as archive:
        root = ET.fromstring(archive.read("content.xml"))
    assert root.findall(".//" + T + "list-item")[-1].get(T + "style-override") == "NumberedListLowerRoman"
    docx = tmp_path / "output.docx"
    export_docx(book, docx)
    with zipfile.ZipFile(docx) as archive:
        root = ET.fromstring(archive.read("word/numbering.xml"))
    assert "lowerRoman" in {n.get(W + "val") for n in root.iter(W + "numFmt")}
