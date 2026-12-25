import xml.etree.ElementTree as ET
import zipfile

from einkxt_book_converter.book_model import BookDocument, ContentNode
from einkxt_book_converter.exporters.docx import export_docx
from einkxt_book_converter.importers.office import import_docx

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def test_docx_preserves_list_formats_starts_and_independent_lists(tmp_path):
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("ol", attributes={"type": "A", "start": "3"}, children=[
            ContentNode("li", text="First", children=[
                ContentNode("ol", attributes={"type": "i", "start": "4"},
                            children=[ContentNode("li", text="Nested")])]),
            ContentNode("li", text="Jump", attributes={"value": "8"}),
            ContentNode("li", text="After"),
        ]),
        ContentNode("ol", children=[ContentNode("li", text="Independent")]),
        ContentNode("ul", children=[ContentNode("li", text="Bullet")]),
    ])])
    output = tmp_path / "lists.docx"
    export_docx(book, output)
    with zipfile.ZipFile(output) as archive:
        assert b"<Types " in archive.read("[Content_Types].xml")
        assert b"<Relationships " in archive.read("_rels/.rels")
        assert b"<Relationships " in archive.read("word/_rels/document.xml.rels")
        numbering = ET.fromstring(archive.read("word/numbering.xml"))
        formats = {n.get(W + "val") for n in numbering.iter(W + "numFmt")}
        assert {"upperLetter", "lowerRoman", "decimal", "bullet"} <= formats
        starts = {n.get(W + "val") for n in numbering.iter(W + "startOverride")}
        assert {"3", "4", "8"} <= starts
    imported = import_docx(output)
    lists = [n for n in imported.walk() if n.tag in {"ol", "ul"}]
    assert [(n.tag, n.attributes.get("type"), n.attributes.get("start")) for n in lists] == [
        ("ol", "A", "3"), ("ol", "i", "4"), ("ol", "A", "8"),
        ("ol", None, None), ("ul", None, None),
    ]


def test_docx_numbering_survives_libreoffice_resave(tmp_path):
    import os
    import shutil
    import subprocess
    import pytest
    from einkxt_book_converter.importers.office import import_odt

    if os.environ.get("EINKXT_TEST_LIBREOFFICE") != "1":
        pytest.skip("Set EINKXT_TEST_LIBREOFFICE=1 for LibreOffice interoperability")
    executable = shutil.which(os.environ.get("EINKXT_LIBREOFFICE", "soffice"))
    if not executable:
        pytest.skip("LibreOffice executable not found")
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("ol", attributes={"type": "A", "start": "3"}, children=[
            ContentNode("li", text="First"), ContentNode("li", text="Second"),
            ContentNode("li", text="Jump", attributes={"value": "8"})]),
    ])])
    source = tmp_path / "source.docx"
    export_docx(book, source)
    output = tmp_path / "resaved"
    output.mkdir()
    subprocess.run([executable, f"-env:UserInstallation={(tmp_path / 'profile').as_uri()}",
                    "--headless", "--convert-to", "odt", "--outdir", str(output), str(source)],
                   check=True, capture_output=True, timeout=60)
    lists = [n for n in import_odt(output / "source.odt").walk() if n.tag == "ol"]
    assert [(n.attributes.get("type"), n.attributes.get("start")) for n in lists] == [("A", "3")]
    assert [n.attributes.get("value") for n in lists[0].children] == ["3", None, "8"]
