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
    assert any("mimetype member is missing" in diagnostic for diagnostic in book.diagnostics)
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

    from einkxt_book_converter.engine.native import convert_native
    from pypdf import PdfReader
    pdf_output = tmp_path / "cross-spine.pdf"
    convert_native(source, pdf_output, clean=False)
    reader = PdfReader(pdf_output)
    assert len(reader.pages) == 2
    links = [annotation.get_object() for annotation in reader.pages[0]["/Annots"]]
    assert len(links) == 1
    assert links[0]["/Dest"][0].idnum == reader.pages[1].indirect_reference.idnum
    assert "Destination" in reader.pages[1].extract_text()


def test_epub_member_path_rejects_backslash_and_nul(tmp_path: Path):
    import pytest
    from einkxt_book_converter.importers.epub import EPUBImportError, _safe_member

    for href in ("..\\escape.xhtml", "folder%5Cchapter.xhtml", "bad%00name.xhtml"):
        with pytest.raises(EPUBImportError, match="Unsafe path"):
            _safe_member("OEBPS", href)


def test_epub_import_export_preserves_links_to_nonspine_xhtml_resources(tmp_path: Path):
    source = tmp_path / "nonspine-xhtml.epub"
    container = """<?xml version="1.0"?>
    <container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
      <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
    </container>"""
    opf = """<?xml version="1.0"?>
    <package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
      <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
        <dc:identifier id="uid">urn:test:nonspine</dc:identifier>
        <dc:title>Non-spine XHTML</dc:title><dc:language>en</dc:language>
      </metadata>
      <manifest>
        <item id="chapter" href="Text/chapter.xhtml" media-type="application/xhtml+xml"/>
        <item id="supplement" href="Supplemental/notes.xhtml" media-type="application/xhtml+xml"/>
      </manifest>
      <spine><itemref idref="chapter"/></spine>
    </package>"""
    chapter = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
      <p><a href="../Supplemental/notes.xhtml#note">Notes</a></p>
    </body></html>"""
    supplement = """<html xmlns="http://www.w3.org/1999/xhtml"><body>
      <p id="note">Supplemental note</p>
    </body></html>"""
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("META-INF/container.xml", container)
        archive.writestr("OEBPS/content.opf", opf)
        archive.writestr("OEBPS/Text/chapter.xhtml", chapter)
        archive.writestr("OEBPS/Supplemental/notes.xhtml", supplement)

    book = import_epub(source)
    assert "Supplemental/notes.xhtml" in book.resources
    link = next(node for node in book.walk() if node.tag.endswith("a"))
    assert link.attributes["href"] == "Supplemental/notes.xhtml#note"

    from einkxt_book_converter.exporters.epub import export_epub

    output = tmp_path / "nonspine-xhtml-roundtrip.epub"
    export_epub(book, output)
    with zipfile.ZipFile(output) as archive:
        chapter_out = archive.read("OEBPS/text/chapter-0001.xhtml").decode("utf-8")
        assert 'href="../Supplemental/notes.xhtml#note"' in chapter_out
        assert "OEBPS/Supplemental/notes.xhtml" in archive.namelist()


def test_epub_import_rejects_traversal_in_zip_member_names(tmp_path: Path):
    import pytest
    from einkxt_book_converter.importers.epub import EPUBImportError

    source = tmp_path / "unsafe-member.epub"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("../outside.txt", "unsafe")
    with pytest.raises(EPUBImportError, match="unsafe ZIP member path"):
        import_epub(source)


def test_epub_import_rejects_nonstandard_zip_compression(tmp_path: Path):
    import pytest
    from einkxt_book_converter.importers.epub import EPUBImportError

    source = tmp_path / "unsupported-compression.epub"
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_BZIP2) as archive:
        archive.writestr("META-INF/container.xml", "fixture")
    with pytest.raises(EPUBImportError, match="unsupported ZIP compression"):
        import_epub(source)


def test_epub_import_rejects_extreme_zip_expansion_ratio(tmp_path: Path):
    import pytest
    from einkxt_book_converter.importers.epub import EPUBImportError

    source = tmp_path / "high-expansion-ratio.epub"
    with zipfile.ZipFile(source, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        archive.writestr("payload.bin", b"0" * (8 * 1024 * 1024))

    with zipfile.ZipFile(source) as archive:
        info = archive.getinfo("payload.bin")
        assert info.file_size / info.compress_size > 1000

    with pytest.raises(EPUBImportError, match="expansion-ratio limit"):
        import_epub(source)
