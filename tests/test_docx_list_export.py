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
    assert lists[1] in lists[0].children[0].children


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


def test_docx_list_item_preserves_block_order_and_continuation_paragraphs(tmp_path):
    item = ContentNode("li", text="Lead", children=[
        ContentNode("p", text="Second paragraph"),
        ContentNode("ol", children=[ContentNode("li", text="Nested")], tail="After nested"),
        ContentNode("p", text="Final paragraph"),
    ])
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("ol", children=[item, ContentNode("li", text="Next item")]),
    ])])
    output = tmp_path / "blocks.docx"
    export_docx(book, output)
    with zipfile.ZipFile(output) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    paragraphs = list(root.iter(W + "p"))
    texts = ["".join(n.itertext()) for n in paragraphs]
    assert texts == ["Lead", "Second paragraph", "Nested", "After nested", "Final paragraph", "Next item"]
    assert [p.find("./" + W + "pPr/" + W + "numPr") is not None for p in paragraphs] == [
        True, False, True, False, False, True,
    ]

def test_docx_import_restores_indented_list_continuations(tmp_path):
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("ol", children=[
            ContentNode("li", text="Lead", children=[
                ContentNode("p", text="Second"),
                ContentNode("ol", children=[ContentNode("li", text="Nested")]),
                ContentNode("p", text="Final")]),
            ContentNode("li", text="Next"),
        ]),
        ContentNode("p", text="Outside"),
    ])])
    output = tmp_path / "continuations.docx"
    export_docx(book, output)
    imported = import_docx(output)
    root = next(n for n in imported.walk() if n.tag == "ol")
    assert len(root.children) == 2
    assert [n.tag for n in root.children[0].children] == ["span", "p", "ol", "p"]


def test_docx_randomized_nested_list_numbering_roundtrip(tmp_path):
    import random

    rng = random.Random(4536)

    def make_list(depth):
        tag = rng.choice(["ol", "ol", "ul"])
        attrs = {}
        if tag == "ol":
            attrs = {"type": rng.choice(["1", "a", "A", "i", "I"]),
                     "start": str(rng.randint(1, 12))}
        items = []
        for index in range(rng.randint(1, 4)):
            item = ContentNode("li", text=f"Item {depth}:{index}")
            if tag == "ol" and rng.random() < 0.25:
                item.attributes["value"] = str(rng.randint(1, 20))
            if depth < 2 and rng.random() < 0.45:
                item.children.append(make_list(depth + 1))
            items.append(item)
        return ContentNode(tag, attributes=attrs, children=items)

    def markers(node, depth=0):
        result = []
        if node.tag in {"ol", "ul"}:
            current = int(node.attributes.get("start", "1"))
            fmt = node.attributes.get("type", "1") if node.tag == "ol" else "bullet"
            for item in node.children:
                current = int(item.attributes.get("value", current))
                result.append((depth, fmt, current if node.tag == "ol" else None))
                current += 1
                for child in item.children:
                    if child.tag in {"ol", "ul"}:
                        result.extend(markers(child, depth + 1))
        else:
            for child in node.children:
                result.extend(markers(child, depth))
        return result

    for index in range(30):
        body = ContentNode("body", children=[make_list(0), make_list(0)])
        output = tmp_path / f"case-{index}.docx"
        export_docx(BookDocument(bodies=[body]), output)
        assert markers(import_docx(output).bodies[0]) == markers(body)


def test_docx_exports_lists_inside_table_cells(tmp_path):
    cell = ContentNode("td", children=[ContentNode("ol", attributes={"type": "i", "start": "4"},
                       children=[ContentNode("li", text="Cell item")])])
    book = BookDocument(bodies=[ContentNode("body", children=[
        ContentNode("table", children=[ContentNode("tr", children=[cell])])
    ])])
    output = tmp_path / "table-list.docx"
    export_docx(book, output)
    with zipfile.ZipFile(output) as archive:
        root = ET.fromstring(archive.read("word/document.xml"))
    paragraph = root.find(".//" + W + "tc/" + W + "p")
    assert paragraph is not None
    assert paragraph.find("./" + W + "pPr/" + W + "numPr") is not None
