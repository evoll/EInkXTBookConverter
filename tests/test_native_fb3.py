from __future__ import annotations

import base64
import zipfile
from pathlib import Path

from einkxt_book_converter.engine.native import can_convert_native, convert_native
from einkxt_book_converter.importers.fb3 import import_fb3


FB3_BODY_NS = "http://www.fictionbook.org/FictionBook3/body"
FB3_DESC_NS = "http://www.fictionbook.org/FictionBook3/description"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def _make_fb3(path: Path):
    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l6sAAAAASUVORK5CYII=")
    body = f'''<?xml version="1.0" encoding="UTF-8"?>
<fb3-body xmlns="{FB3_BODY_NS}"><section><p>FB3 native package <strong>content</strong>.</p><p><img src="coverRel" alt="cover"/></p></section></fb3-body>'''
    description = f'''<?xml version="1.0" encoding="UTF-8"?>
<fb3-description xmlns="{FB3_DESC_NS}" version="1.0"><title><main>FB3 sample</main></title><fb3-relations><subject id="author-1" link="author"><first-name>Test</first-name><last-name>Author</last-name></subject><object id="coverRel" link="cover"/></fb3-relations><fb3-classification><subject>ebooks</subject></fb3-classification><lang>ru</lang><annotation><p>Fixture description.</p></annotation></fb3-description>'''
    root_rels = f'''<Relationships xmlns="{PKG_REL_NS}"><Relationship Id="rId1" Type="http://www.fictionbook.org/FictionBook3/relationships/Book" Target="fb3/description.xml"/></Relationships>'''
    desc_rels = f'''<Relationships xmlns="{PKG_REL_NS}"><Relationship Id="rId1" Type="http://www.fictionbook.org/FictionBook3/relationships/body" Target="body.xml"/></Relationships>'''
    body_rels = f'''<Relationships xmlns="{PKG_REL_NS}"><Relationship Id="coverRel" Type="http://www.fictionbook.org/FictionBook3/relationships/image" Target="/fb3/img/cover.png"/></Relationships>'''
    types = '''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="xml" ContentType="application/xml"/><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/fb3/body.xml" ContentType="application/fb3-body+xml"/><Override PartName="/fb3/description.xml" ContentType="application/fb3-description+xml"/></Types>'''
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("fb3/body.xml", body)
        z.writestr("fb3/description.xml", description)
        z.writestr("fb3/_rels/body.xml.rels", body_rels)
        z.writestr("fb3/_rels/description.xml.rels", desc_rels)
        z.writestr("fb3/img/cover.png", png)


def test_native_fb3_import_metadata_content_and_relationship_resources(tmp_path):
    source = tmp_path / "sample.fb3"
    _make_fb3(source)
    book = import_fb3(source)
    assert book.metadata.title == "FB3 sample"
    assert book.metadata.authors == ["Test Author"]
    assert book.metadata.language == "ru"
    assert "Fixture description." in book.metadata.description
    assert "FB3 native package" in "".join(node.text or "" for node in book.walk())
    assert len(book.resources) == 1
    assert next(iter(book.resources.values()))[0] == "image/png"


def test_native_fb3_and_fb3_zip_input_output_roundtrip(tmp_path):
    source = tmp_path / "sample.fb3"
    _make_fb3(source)
    outer = tmp_path / "sample.fb3.zip"
    with zipfile.ZipFile(outer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.write(source, "sample.fb3")

    epub = tmp_path / "converted.epub"
    convert_native(outer, epub, clean=False)
    assert epub.is_file()

    exported = tmp_path / "exported.fb3"
    convert_native(source, exported, clean=False)
    restored = import_fb3(exported)
    assert restored.metadata.title == "FB3 sample"
    assert len(restored.resources) == 1

    exported_zip = tmp_path / "exported.fb3.zip"
    convert_native(source, exported_zip, clean=False)
    with zipfile.ZipFile(exported_zip) as archive:
        assert len([name for name in archive.namelist() if name.endswith(".fb3")]) == 1
    assert import_fb3(exported_zip).metadata.title == "FB3 sample"


def test_native_format_dispatch_recognizes_compound_fictionbook_extensions(tmp_path):
    source_fb2zip = tmp_path / "book.fb2.zip"
    source_fb3zip = tmp_path / "book.fb3.zip"
    source_fb3 = tmp_path / "book.fb3"
    output_fb2zip = tmp_path / "out.fb2.zip"
    output_fb3zip = tmp_path / "out.fb3.zip"
    output_fb3 = tmp_path / "out.fb3"
    assert can_convert_native(source_fb2zip, output_fb3)
    assert can_convert_native(source_fb3zip, output_fb2zip)
    assert can_convert_native(source_fb3, output_fb3zip)
