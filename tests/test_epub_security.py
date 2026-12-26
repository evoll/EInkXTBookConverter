from pathlib import Path
import zipfile

from einkxt_book_converter.importers.epub import import_epub


def _write_security_epub(path: Path):
    container = """<?xml version="1.0"?>
    <container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0">
      <rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
    </container>"""
    opf = """<?xml version="1.0"?>
    <package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
      <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
        <dc:identifier id="uid">urn:test:security</dc:identifier>
        <dc:title>Security fixture</dc:title><dc:language>en</dc:language>
      </metadata>
      <manifest>
        <item id="chapter" href="Text/chapter.xhtml" media-type="application/xhtml+xml"/>
        <item id="script" href="Scripts/evil.js" media-type="application/javascript"/>
        <item id="svg" href="Images/unsafe.svg" media-type="image/svg+xml"/>
        <item id="css" href="Styles/unsafe.css" media-type="text/css"/>
      </manifest>
      <spine><itemref idref="chapter"/></spine>
    </package>"""
    xhtml = """<html xmlns="http://www.w3.org/1999/xhtml"><head>
      <meta http-equiv="refresh" content="0;url=https://evil.example"/>
      <script>alert(1)</script><style>@import url(https://evil.example/x.css);</style>
      </head><body><p onclick="alert(1)" style="background:url(javascript:evil)">
      <a href="javascript:alert(1)">unsafe</a><a href="https://example.com">safe</a>
      </p><iframe src="https://evil.example"></iframe><object data="x"></object>
      </body></html>"""
    svg = b"""<svg xmlns="http://www.w3.org/2000/svg" onload="alert(1)">
      <script>alert(1)</script><foreignObject><iframe/></foreignObject>
      <image href="javascript:alert(1)"/>
    </svg>"""
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("META-INF/container.xml", container)
        archive.writestr("OEBPS/content.opf", opf)
        archive.writestr("OEBPS/Text/chapter.xhtml", xhtml)
        archive.writestr("OEBPS/Scripts/evil.js", "alert(1)")
        archive.writestr("OEBPS/Images/unsafe.svg", svg)
        archive.writestr("OEBPS/Styles/unsafe.css", "@import url(https://evil.example/a.css); p{color:red}")


def test_epub_import_removes_active_xhtml_content_and_attributes(tmp_path):
    source = tmp_path / "unsafe.epub"
    _write_security_epub(source)
    book = import_epub(source)
    assert not any(node.tag.endswith("script") or node.tag.endswith("iframe") or node.tag.endswith("object")
                   for node in book.walk())
    assert all(not key.lower().startswith("on") for node in book.walk() for key in node.attributes)
    links = [node for node in book.walk() if node.tag.endswith("a")]
    assert not any(node.attributes.get("href", "").startswith("javascript:") for node in links)
    assert any(node.attributes.get("href") == "https://example.com" for node in links)
    assert any("active EPUB content" in diagnostic for diagnostic in book.diagnostics)
    assert not any("evil.js" in key for key in book.resources)


def test_epub_import_sanitizes_svg_and_css_resources(tmp_path):
    source = tmp_path / "unsafe-resources.epub"
    _write_security_epub(source)
    book = import_epub(source)
    svg = book.resources["Images/unsafe.svg"][1].decode("utf-8").lower()
    css = book.resources["Styles/unsafe.css"][1].decode("utf-8").lower()
    assert "<script" not in svg and "onload" not in svg and "javascript:" not in svg
    assert "@import" not in css and "https://evil.example" not in css


def test_malformed_url_does_not_abort_epub_import(tmp_path):
    source = tmp_path / "malformed.epub"
    _write_security_epub(source)
    with zipfile.ZipFile(source) as archive:
        entries = [(entry, archive.read(entry)) for entry in archive.infolist()]
    with zipfile.ZipFile(source, "w") as archive:
        for entry, content in entries:
            if entry.filename.endswith("chapter.xhtml"):
                content = content.replace(b"https://example.com", b"http://[invalid")
            archive.writestr(entry, content)
    book = import_epub(source)
    assert any("malformed href URL" in message for message in book.diagnostics)
    assert not any("[invalid" in value for node in book.walk() for value in node.attributes.values())


def test_epub_rejects_excessive_xhtml_nesting_before_sanitization(tmp_path):
    import pytest
    from einkxt_book_converter.importers.epub import EPUBImportError

    source = tmp_path / "deep.epub"
    _write_security_epub(source)
    with zipfile.ZipFile(source) as archive:
        entries = [(entry, archive.read(entry)) for entry in archive.infolist()]
    with zipfile.ZipFile(source, "w") as archive:
        for entry, content in entries:
            if entry.filename.endswith("chapter.xhtml"):
                content = ("<html><body>" + "<div>" * 300 + "Text" +
                           "</div>" * 300 + "</body></html>").encode()
            archive.writestr(entry, content)
    with pytest.raises(EPUBImportError, match="nesting exceeds"):
        import_epub(source)


def test_epub_rejects_excessive_metadata_nesting(tmp_path):
    import pytest
    from einkxt_book_converter.importers.epub import EPUBImportError

    source = tmp_path / "deep-metadata.epub"
    _write_security_epub(source)
    with zipfile.ZipFile(source) as archive:
        entries = [(entry, archive.read(entry)) for entry in archive.infolist()]
    with zipfile.ZipFile(source, "w") as archive:
        for entry, content in entries:
            if entry.filename.endswith(".opf"):
                content = content.replace(b"<metadata ", b"<metadata ").replace(
                    b"</metadata>", b"<x>" * 300 + b"</x>" * 300 + b"</metadata>")
            archive.writestr(entry, content)
    with pytest.raises(EPUBImportError, match="nesting exceeds"):
        import_epub(source)
