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
<fb3-description xmlns="{FB3_DESC_NS}" version="1.0"><title><main>FB3 sample</main></title><fb3-relations><subject id="author-1" link="author"><first-name>Test</first-name><last-name>Author</last-name></subject><object id="coverRel" link="cover"/></fb3-relations><fb3-classification><subject>ebooks</subject></fb3-classification><lang>ru</lang><annotation><p>Fixture description.</p></annotation><paper-publish-info><title>Test Publisher</title></paper-publish-info><document-info id="fb3-doc-123"/></fb3-description>'''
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
    assert book.metadata.publisher == "Test Publisher"
    assert book.metadata.identifiers == ["fb3-doc-123"]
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
    assert restored.metadata.publisher == "Test Publisher"
    assert restored.metadata.identifiers == ["fb3-doc-123"]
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


def test_fb3_resolves_relative_relationship_targets(tmp_path):
    source = tmp_path / "relative-targets.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source, "r") as original:
        members = {name: original.read(name) for name in original.namelist()}
    body_rels = members["fb3/_rels/body.xml.rels"].decode().replace("/fb3/img/cover.png", "img/cover.png")
    members["fb3/_rels/body.xml.rels"] = body_rels.encode()
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    book = import_fb3(source)
    assert len(book.resources) == 1
    assert next(iter(book.resources.values()))[0] == "image/png"


def test_fb3_rejects_excessive_nested_packages(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    inner = tmp_path / "inner.fb3"
    _make_fb3(inner)
    current = inner.read_bytes()
    for index in range(3):
        wrapped = tmp_path / f"layer-{index}.fb3"
        with zipfile.ZipFile(wrapped, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(f"layer-{index}.fb3", current)
        current = wrapped.read_bytes()
    too_deep = tmp_path / "too-deep.fb3"
    too_deep.write_bytes(current)
    with pytest.raises(FB3ImportError, match="nested package depth"):
        import_fb3(too_deep)


def test_fb3_rejects_duplicate_relationship_ids(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    source = tmp_path / "duplicate-relationship-id.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source, "r") as original:
        members = {name: original.read(name) for name in original.namelist()}
    body_rels = members["fb3/_rels/body.xml.rels"].decode().replace(
        "</Relationships>",
        '<Relationship Id="coverRel" Type="http://example.test/other" Target="other.png"/></Relationships>',
    )
    members["fb3/_rels/body.xml.rels"] = body_rels.encode()
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    with pytest.raises(FB3ImportError, match="duplicated"):
        import_fb3(source)


def test_fb3_rejects_ambiguous_relationship_parts(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    source = tmp_path / "ambiguous-relationships.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source, "a", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("alternate/fb3/_rels/body.xml.rels", b'<Relationships/>')
    with pytest.raises(FB3ImportError, match="ambiguous relationship parts"):
        import_fb3(source)


def test_fb3_rejects_missing_internal_body_relationship_target(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    source = tmp_path / "missing-body-target.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source, "r") as original:
        members = {name: original.read(name) for name in original.namelist()}
    rels = members["fb3/_rels/description.xml.rels"].decode().replace(
        'Target="body.xml"', 'Target="missing-body.xml"'
    )
    members["fb3/_rels/description.xml.rels"] = rels.encode()
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    with pytest.raises(FB3ImportError, match="body relationship target is missing"):
        import_fb3(source)


def test_fb3_rejects_missing_internal_image_relationship_target(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    source = tmp_path / "missing-image-target.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source, "r") as original:
        members = {name: original.read(name) for name in original.namelist()}
    rels = members["fb3/_rels/body.xml.rels"].decode().replace(
        "cover.png", "missing.png"
    )
    members["fb3/_rels/body.xml.rels"] = rels.encode()
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    with pytest.raises(FB3ImportError, match="image relationship target is missing"):
        import_fb3(source)


def test_fb3_rejects_invalid_relationship_target_mode(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    source = tmp_path / "invalid-target-mode.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source, "r") as original:
        members = {name: original.read(name) for name in original.namelist()}
    rels = members["fb3/_rels/body.xml.rels"].decode().replace(
        'Target="/fb3/img/cover.png"', 'Target="/fb3/img/cover.png" TargetMode="Sideways"'
    )
    members["fb3/_rels/body.xml.rels"] = rels.encode()
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    with pytest.raises(FB3ImportError, match="invalid TargetMode"):
        import_fb3(source)


def test_fb3_rejects_case_mismatched_relationship_target_cleanly(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    source = tmp_path / "case-mismatch.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source, "r") as original:
        members = {name: original.read(name) for name in original.namelist()}
    rels = members["fb3/_rels/body.xml.rels"].decode().replace(
        "/fb3/img/cover.png", "/fb3/img/Cover.png"
    )
    members["fb3/_rels/body.xml.rels"] = rels.encode()
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    with pytest.raises(FB3ImportError, match="image relationship target is missing"):
        import_fb3(source)


def test_fb3_rejects_case_mismatched_body_relationship_target_cleanly(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    source = tmp_path / "body-case-mismatch.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source, "r") as original:
        members = {name: original.read(name) for name in original.namelist()}
    rels = members["fb3/_rels/description.xml.rels"].decode().replace(
        'Target="body.xml"', 'Target="Body.xml"'
    )
    members["fb3/_rels/description.xml.rels"] = rels.encode()
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    with pytest.raises(FB3ImportError, match="body relationship target is missing"):
        import_fb3(source)


def test_fb3_resolves_fragment_style_image_relationship_ids(tmp_path):
    source = tmp_path / "fragment-image-id.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source, "r") as original:
        members = {name: original.read(name) for name in original.namelist()}
    body = members["fb3/body.xml"].decode().replace('src="coverRel"', 'src="#coverRel"')
    members["fb3/body.xml"] = body.encode()
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    book = import_fb3(source)
    image = next(node for node in book.walk() if node.tag == "img")
    assert image.attributes["src"] == "fb3/img/cover.png"
    assert "fb3/img/cover.png" in book.resources


def test_fb3_export_uses_real_utc_creation_timestamp(tmp_path):
    from datetime import datetime, timezone
    import xml.etree.ElementTree as ET
    source = tmp_path / "source.fb3"
    _make_fb3(source)
    exported = tmp_path / "timestamp.fb3"
    from einkxt_book_converter.exporters.fb3 import export_fb3
    export_fb3(import_fb3(source), exported)
    with zipfile.ZipFile(exported) as archive:
        description = ET.fromstring(archive.read("fb3/description.xml"))
    created = next(node for node in description.iter() if node.tag.endswith("created"))
    timestamp = datetime.fromisoformat(created.text)
    assert timestamp.tzinfo is not None
    assert timestamp.utcoffset().total_seconds() == 0
    assert timestamp.year >= 2026
    assert created.text != "2000-01-01T00:00:00"


def test_fb3_resolves_relocated_book_body_and_image_from_opc_root(tmp_path):
    source = tmp_path / "relocated.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    relocated = {
        "_rels/.rels": members["_rels/.rels"].replace(b"fb3/description.xml", b"metadata/book.xml"),
        "metadata/book.xml": members["fb3/description.xml"],
        "metadata/_rels/book.xml.rels": members["fb3/_rels/description.xml.rels"].replace(
            b'Target="body.xml"', b'Target="../content/story.xml"'),
        "content/story.xml": members["fb3/body.xml"],
        "content/_rels/story.xml.rels": members["fb3/_rels/body.xml.rels"].replace(
            b'Target="/fb3/img/cover.png"', b'Target="../art/cover.png"'),
        "art/cover.png": members["fb3/img/cover.png"],
    }
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in relocated.items():
            archive.writestr(name, data)
    book = import_fb3(source)
    assert book.metadata.title == "FB3 sample"
    assert book.metadata.authors == ["Test Author"]
    assert len(book.resources) == 1
    assert "FB3 native package" in "".join(node.text or "" for node in book.walk())


def test_fb3_rejects_ambiguous_book_relationships(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    source = tmp_path / "ambiguous-book.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members["_rels/.rels"] = members["_rels/.rels"].replace(
        b"</Relationships>",
        b'<Relationship Id="other" Type="http://www.fictionbook.org/FictionBook3/relationships/Book" Target="fb3/description.xml"/></Relationships>',
    )
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    with pytest.raises(FB3ImportError, match="ambiguous Book"):
        import_fb3(source)


def test_fb3_rejects_missing_book_relationship_target(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    source = tmp_path / "missing-book.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members["_rels/.rels"] = members["_rels/.rels"].replace(b"fb3/description.xml", b"missing.xml")
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    with pytest.raises(FB3ImportError, match="description relationship target is missing"):
        import_fb3(source)


def test_fb3_cover_relation_does_not_require_a_cover_filename(tmp_path):
    source = tmp_path / "named-image.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members["fb3/img/frontispiece.png"] = members.pop("fb3/img/cover.png")
    members["fb3/_rels/body.xml.rels"] = members["fb3/_rels/body.xml.rels"].replace(
        b"/fb3/img/cover.png", b"/fb3/img/frontispiece.png")
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    book = import_fb3(source)
    assert book.cover_bytes == members["fb3/img/frontispiece.png"]
    assert book.cover_media_type == "image/png"
    output = tmp_path / "book.epub"
    convert_native(source, output, clean=False)
    with zipfile.ZipFile(output) as archive:
        assert b'cover-image' in archive.read("OEBPS/content.opf")


def test_fb3_content_types_and_repeated_image_targets(tmp_path):
    source = tmp_path / "typed-image.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members["fb3/img/art.bin"] = members.pop("fb3/img/cover.png")
    members["[Content_Types].xml"] = members["[Content_Types].xml"].replace(
        b"</Types>", b'<Override PartName="/fb3/img/art.bin" ContentType="image/png"/></Types>')
    relations = members["fb3/_rels/body.xml.rels"].replace(b"/fb3/img/cover.png", b"/fb3/img/art.bin")
    members["fb3/_rels/body.xml.rels"] = relations.replace(
        b"</Relationships>",
        b'<Relationship Id="other" Type="https://example.org/image" Target="/fb3/img/art.bin"/></Relationships>')
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    book = import_fb3(source)
    media, data = book.resources["fb3/img/art.bin"]
    assert media == "image/png" and book.cover_media_type == media
    assert book.cover_bytes is data


def test_fb3_rejects_excessive_xml_nesting(tmp_path):
    import pytest
    from einkxt_book_converter.importers.fb3 import FB3ImportError

    source = tmp_path / "deep.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members["fb3/body.xml"] = (b"<fb3-body>" + b"<section>" * 300 + b"text"
                               + b"</section>" * 300 + b"</fb3-body>")
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    with pytest.raises(FB3ImportError, match="nesting"):
        import_fb3(source)


def test_fb3_export_keeps_cover_relationship_without_body_reference(tmp_path):
    import xml.etree.ElementTree as ET

    source = tmp_path / "source.fb3"
    _make_fb3(source)
    with zipfile.ZipFile(source) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    members["fb3/body.xml"] = (f'<fb3-body xmlns="{FB3_BODY_NS}"><section><p>Text only</p>'
                               '</section></fb3-body>').encode()
    with zipfile.ZipFile(source, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    output = tmp_path / "output.fb3"
    convert_native(source, output, clean=False)
    with zipfile.ZipFile(output) as archive:
        description = ET.fromstring(archive.read("fb3/description.xml"))
    covers = [element for element in description.iter()
              if element.tag.endswith("}object") and element.get("link") == "cover"]
    assert len(covers) == 1
    assert import_fb3(output).cover_bytes == import_fb3(source).cover_bytes
