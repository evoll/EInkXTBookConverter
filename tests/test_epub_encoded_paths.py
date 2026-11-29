from __future__ import annotations

import zipfile
from pathlib import Path

from einkxt_book_converter.importers.epub import import_epub


def test_epub_import_resolves_resource_links_from_percent_encoded_spine_path(tmp_path: Path):
    source = tmp_path / "encoded-path.epub"
    opf = """<?xml version="1.0" encoding="UTF-8"?>
    <package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
      <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
        <dc:identifier id="uid">urn:test:encoded-path</dc:identifier>
        <dc:title>Encoded paths</dc:title><dc:language>en</dc:language>
      </metadata>
      <manifest>
        <item id="chapter" href="Text%20Files/chapter.xhtml" media-type="application/xhtml+xml"/>
        <item id="image" href="Text%20Files/Images/picture.png" media-type="image/png"/>
        <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
      </manifest>
      <spine><itemref idref="chapter"/></spine>
    </package>"""
    chapter = """<?xml version="1.0" encoding="UTF-8"?>
    <html xmlns="http://www.w3.org/1999/xhtml"><body>
      <p><img src="Images/picture.png" alt="embedded"/></p>
    </body></html>"""
    nav = """<?xml version="1.0" encoding="UTF-8"?>
    <html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">
      <body><nav epub:type="toc"><ol><li><a href="Text%20Files/chapter.xhtml">Chapter</a></li></ol></nav></body>
    </html>"""
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("META-INF/container.xml", """<?xml version="1.0"?>
        <container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
          <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
        </container>""")
        archive.writestr("OEBPS/content.opf", opf)
        archive.writestr("OEBPS/Text Files/chapter.xhtml", chapter)
        archive.writestr("OEBPS/Text Files/Images/picture.png", b"png-fixture")
        archive.writestr("OEBPS/nav.xhtml", nav)

    book = import_epub(source)
    image = next(node for node in book.walk() if node.tag.endswith("img"))
    assert image.attributes["src"] == "Text Files/Images/picture.png"
    assert "Text Files/Images/picture.png" in book.resources

    from einkxt_book_converter.exporters.epub import export_epub

    roundtrip = tmp_path / "encoded-path-roundtrip.epub"
    export_epub(book, roundtrip)
    with zipfile.ZipFile(roundtrip) as archive:
        xhtml = archive.read("OEBPS/text/chapter-0001.xhtml").decode("utf-8")
        assert "Text%20Files/Images/picture.png" in xhtml
        assert "OEBPS/Text Files/Images/picture.png" in archive.namelist()
    restored = import_epub(roundtrip)
    restored_image = next(node for node in restored.walk() if node.tag.endswith("img"))
    assert restored_image.attributes["src"] == "Text Files/Images/picture.png"


def test_epub_import_rejects_duplicate_manifest_resource_paths(tmp_path: Path):
    import pytest
    from einkxt_book_converter.importers.epub import EPUBImportError

    source = tmp_path / "duplicate-resource.epub"
    container = """<?xml version="1.0"?>
    <container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
      <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
    </container>"""
    opf = """<?xml version="1.0"?>
    <package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
      <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
        <dc:identifier id="uid">urn:test:duplicate</dc:identifier>
        <dc:title>Duplicate paths</dc:title><dc:language>en</dc:language>
      </metadata>
      <manifest>
        <item id="chapter" href="chapter.xhtml" media-type="application/xhtml+xml"/>
        <item id="alias" href="chapter.xhtml" media-type="application/xhtml+xml"/>
      </manifest>
      <spine><itemref idref="chapter"/></spine>
    </package>"""
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("META-INF/container.xml", container)
        archive.writestr("OEBPS/content.opf", opf)
    with pytest.raises(EPUBImportError, match="same resource path"):
        import_epub(source)


def test_epub_export_remaps_internal_spine_links_after_chapter_renaming(tmp_path: Path):
    source = tmp_path / "cross-spine.epub"
    container = """<?xml version="1.0"?>
    <container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
      <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
    </container>"""
    opf = """<?xml version="1.0"?>
    <package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
      <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
        <dc:identifier id="uid">urn:test:cross-spine</dc:identifier>
        <dc:title>Cross-spine links</dc:title><dc:language>en</dc:language>
      </metadata>
      <manifest>
        <item id="one" href="Text%20Files/chapter%201.xhtml" media-type="application/xhtml+xml"/>
        <item id="two" href="Text%20Files/chapter%202.xhtml" media-type="application/xhtml+xml"/>
      </manifest>
      <spine><itemref idref="one"/><itemref idref="two"/></spine>
    </package>"""
    chapter_one = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
      <p><a href="chapter%202.xhtml#target">Go to second chapter</a></p>
    </body></html>"""
    chapter_two = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
      <p id="target">Destination</p>
    </body></html>"""
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("META-INF/container.xml", container)
        archive.writestr("OEBPS/content.opf", opf)
        archive.writestr("OEBPS/Text Files/chapter 1.xhtml", chapter_one)
        archive.writestr("OEBPS/Text Files/chapter 2.xhtml", chapter_two)

    book = import_epub(source)
    from einkxt_book_converter.exporters.epub import export_epub

    for version, suffix in (("3.0", ".epub"), ("2.0", ".epub2")):
        output = tmp_path / ("cross-spine-roundtrip" + suffix)
        export_epub(book, output, version=version)
        with zipfile.ZipFile(output) as archive:
            chapter = archive.read("OEBPS/text/chapter-0001.xhtml").decode("utf-8")
            assert 'href="chapter-0002.xhtml#target"' in chapter


def test_epub_member_path_rejects_backslash_and_nul(tmp_path: Path):
    import pytest
    from einkxt_book_converter.importers.epub import EPUBImportError, _safe_member

    for href in ("..\\escape.xhtml", "folder%5Cchapter.xhtml", "bad%00name.xhtml"):
        with pytest.raises(EPUBImportError, match="Unsafe path"):
            _safe_member("OEBPS", href)
