import xml.etree.ElementTree as ET
import zipfile

from einkxt_book_converter.book_model import BookDocument, ContentNode
from einkxt_book_converter.exporters.odt import export_odt
from einkxt_book_converter.importers.office import import_odt

T = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
S = "{urn:oasis:names:tc:opendocument:xmlns:style:1.0}"


def list_book():
    return BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("ol", attributes={"type": "A", "start": "3"}, children=[
            ContentNode("li", text="First", children=[
                ContentNode("ol", attributes={"type": "i", "start": "4"}, children=[
                    ContentNode("li", text="Nested"),
                ], tail=" after nested"),
            ]),
            ContentNode("li", text="Jump", attributes={"value": "8"}),
        ]),
        ContentNode("ul", children=[ContentNode("li", text="Bullet")]),
    ])])


def test_odt_list_formats_starts_and_nested_blocks(tmp_path):
    output = tmp_path / "lists.odt"
    export_odt(list_book(), output)
    with zipfile.ZipFile(output) as archive:
        root = ET.fromstring(archive.read("content.xml"))
        lists = root.findall(".//" + T + "list")
        assert [node.get(T + "style-name") for node in lists] == [
            "NumberedListUpperAlpha", "NumberedListLowerRoman", "BulletList"]
        assert lists[0].find(T + "list-item").get(T + "start-value") == "3"
        assert lists[0].findall(T + "list-item")[1].get(T + "start-value") == "8"
        assert lists[1].find(T + "list-item").get(T + "start-value") == "4"
        assert not root.findall(".//" + T + "p/" + T + "list")
    imported = import_odt(output)
    lists = [node for node in imported.walk() if node.tag in {"ol", "ul"}]
    assert [(node.tag, node.attributes.get("type"), node.attributes.get("start")) for node in lists] == [
        ("ol", "A", "3"), ("ol", "i", "4"), ("ul", None, None)]
    assert lists[0].children[1].attributes["value"] == "8"
    assert any(child.text and "after nested" in child.text for child in lists[0].children[0].children)


def test_odt_list_styles_use_definitions_not_style_names(tmp_path):
    original = tmp_path / "original.odt"
    export_odt(list_book(), original)
    opaque = tmp_path / "opaque.odt"
    with zipfile.ZipFile(original) as src, zipfile.ZipFile(opaque, "w") as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == "content.xml":
                root = ET.fromstring(data)
                for element in root.iter():
                    if element.get(T + "style-name") == "NumberedListUpperAlpha":
                        element.set(T + "style-name", "Opaque42")
                    if element.get(S + "name") == "NumberedListUpperAlpha":
                        element.set(S + "name", "Opaque42")
                data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
            dst.writestr(info, data)
    first = next(node for node in import_odt(opaque).walk() if node.tag == "ol")
    assert first.attributes["type"] == "A"


def test_odt_continued_numbering_and_independent_lists(tmp_path):
    from pathlib import Path

    source = tmp_path / "continued.odt"
    fixture = Path(__file__).parent / "fixtures" / "odt-continued-lists.xml"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        archive.writestr("content.xml", fixture.read_bytes())
    lists = [node for node in import_odt(source).walk() if node.tag == "ol"]
    assert [(node.attributes.get("type"), node.attributes.get("start")) for node in lists] == [
        (None, None), (None, None), ("a", None), (None, "2"), (None, "3"),
        (None, "8"), (None, "10"),
    ]
