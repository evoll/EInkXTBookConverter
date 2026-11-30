"""Browser integration for GitHub Pages' local-only conversion workflow."""
from __future__ import annotations

import base64
import os
import socket
import subprocess
import time
import zipfile
from pathlib import Path

import pytest

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def capture_local_download(page, *, timeout=30000) -> bytes:
    page.evaluate("""() => {
        window.__lastLocalDownloadBlob = null;
        if (!window.__captureLocalDownload) {
            const original = URL.createObjectURL.bind(URL);
            URL.createObjectURL = (blob) => {
                window.__lastLocalDownloadBlob = blob;
                return original(blob);
            };
            window.__captureLocalDownload = true;
        }
    }""")
    page.locator("#convert-report").evaluate("(e) => { e.textContent = ''; }")
    page.locator("#convert-books").click()
    page.wait_for_function(
        "document.querySelector('#convert-report').textContent.includes('Conversion finished') "
        "|| document.querySelector('#convert-report').textContent.includes('Conversion failed')",
        timeout=timeout,
    )
    report = page.locator("#convert-report").inner_text()
    assert "Conversion finished" in report, report
    encoded = page.evaluate("""async () => {
        const blob = window.__lastLocalDownloadBlob;
        if (!blob) return null;
        const bytes = new Uint8Array(await blob.arrayBuffer());
        let binary = '';
        for (let offset = 0; offset < bytes.length; offset += 0x8000) {
            binary += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000));
        }
        return btoa(binary);
    }""")
    assert encoded is not None, report
    return base64.b64decode(encoded)




def make_epub(path: Path) -> None:
    opf = '''<?xml version="1.0" encoding="UTF-8"?>
    <package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
      <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">test-book</dc:identifier><dc:title>Integration fixture</dc:title><dc:language>en</dc:language></metadata>
      <manifest>
        <item id="chapter" href="text/chapter.xhtml" media-type="application/xhtml+xml"/>
        <item id="good" href="assets/missing.png" media-type="image/png"/>
        <item id="amb1" href="assets/one/ambiguous.png" media-type="image/png"/>
        <item id="amb2" href="assets/two/ambiguous.png" media-type="image/png"/>
        <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
      </manifest><spine><itemref idref="chapter"/></spine>
    </package>'''
    chapter = '''<?xml version="1.0" encoding="UTF-8"?>
    <html xmlns="http://www.w3.org/1999/xhtml"><body><h1>Chapter</h1><p>Local EPUB repair fixture.</p><img src="../images/missing.png"/><img src="../images/ambiguous.png"/></body></html>'''
    entries = [
        ("mimetype", "application/epub+zip"),
        ("META-INF/container.xml", '''<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'''),
        ("OEBPS/content.opf", opf),
        ("OEBPS/text/chapter.xhtml", chapter),
        ("OEBPS/nav.xhtml", '''<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><nav><ol><li><a href="text/chapter.xhtml">Chapter</a></li></ol></nav></body></html>'''),
        ("OEBPS/assets/missing.png", bytes([137, 80, 78, 71, 13, 10, 26, 10])),
        ("OEBPS/assets/one/ambiguous.png", bytes([1, 2, 3])),
        ("OEBPS/assets/two/ambiguous.png", bytes([4, 5, 6])),
    ]
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for name, value in entries[1:]:
            archive.writestr(name, value, compress_type=zipfile.ZIP_STORED)


def make_odt(path: Path) -> None:
    content = '''<?xml version="1.0" encoding="UTF-8"?>
    <office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
      xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" office:version="1.2">
      <office:body><office:text><text:h text:outline-level="1">ODT fixture</text:h>
      <text:p>ODT local conversion paragraph.</text:p></office:text></office:body></office:document-content>'''
    styles = '''<?xml version="1.0"?><office:document-styles xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" office:version="1.2"><office:styles/></office:document-styles>'''
    meta = '''<?xml version="1.0"?><office:document-meta xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:dc="http://purl.org/dc/elements/1.1/" office:version="1.2"><office:meta><dc:title>ODT fixture</dc:title><dc:language>en</dc:language></office:meta></office:document-meta>'''
    manifest = '''<?xml version="1.0"?><manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/><manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/><manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/></manifest:manifest>'''
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("mimetype", "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
        archive.writestr("content.xml", content)
        archive.writestr("styles.xml", styles)
        archive.writestr("meta.xml", meta)
        archive.writestr("META-INF/manifest.xml", manifest)


def make_docx(path: Path) -> None:
    document = '''<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>DOCX fixture</w:t></w:r></w:p><w:p><w:r><w:t>DOCX local conversion paragraph.</w:t></w:r></w:p></w:body></w:document>'''
    styles = '''<?xml version="1.0"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style></w:styles>'''
    rels = '''<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'''
    core = '''<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>DOCX fixture</dc:title></cp:coreProperties>'''
    types = '''<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'''
    root_rels = '''<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'''
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", types)
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("word/document.xml", document)
        archive.writestr("word/styles.xml", styles)
        archive.writestr("word/_rels/document.xml.rels", rels)
        archive.writestr("docProps/core.xml", core)


def make_mobi(path: Path) -> None:
    """Build an independent minimal uncompressed MOBI6 fixture."""
    import struct

    title = b"Synthetic MOBI6 fixture"
    markup = b'<html><head><meta charset="utf-8"/></head><body><h1>MOBI fixture</h1><p>Synthetic MOBI6 import fixture.</p></body></html>'
    palm = bytearray(16)
    struct.pack_into(">H", palm, 0, 1)
    struct.pack_into(">I", palm, 4, len(markup))
    struct.pack_into(">H", palm, 8, 1)
    struct.pack_into(">H", palm, 10, 4096)
    mobi = bytearray(232)
    mobi[:4] = b"MOBI"
    struct.pack_into(">I", mobi, 4, len(mobi))
    struct.pack_into(">I", mobi, 8, 2)
    struct.pack_into(">I", mobi, 12, 65001)
    struct.pack_into(">I", mobi, 20, 6)
    struct.pack_into(">I", mobi, 0x44, 16 + len(mobi))
    struct.pack_into(">I", mobi, 0x48, len(title))
    struct.pack_into(">I", mobi, 0x5C, 0xFFFFFFFF)
    records = [bytes(palm + mobi + title), markup]
    header = bytearray(78)
    header[:len(title)] = title
    header[60:68] = b"BOOKMOBI"
    struct.pack_into(">I", header, 68, 1)
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray(len(records) * 8)
    offset = 78 + len(table)
    for index, record in enumerate(records):
        struct.pack_into(">I", table, index * 8, offset)
        table[index * 8 + 5:index * 8 + 8] = index.to_bytes(3, "big")
        offset += len(record)
    path.write_bytes(bytes(header + table) + b"".join(records))


def test_github_pages_local_conversion_and_epub_repair(tmp_path: Path):
    """Prove conversion/audit/repair run in the browser without an API server."""
    import urllib.request
    from reportlab.pdfgen import canvas as pdf_canvas

    if sync_playwright is None:
        pytest.skip("Install the optional browser-test extra to run Playwright integration tests")
    chromium_path = os.environ.get("CHROMIUM_PATH")
    if chromium_path is None and Path("/usr/bin/chromium").exists():
        chromium_path = "/usr/bin/chromium"

    fixture = tmp_path / "integration.epub"
    make_epub(fixture)
    text_file = tmp_path / "ordinary.txt"
    text_file.write_text("A regular text file.\n\nSecond paragraph.", encoding="utf-8")
    mobi_fixture = tmp_path / "synthetic.mobi"
    make_mobi(mobi_fixture)
    pdf_file = tmp_path / "selectable-text.pdf"
    pdf_canvas_file = pdf_canvas.Canvas(str(pdf_file))
    pdf_canvas_file.drawString(72, 720, "PDF selectable text fixture.")
    pdf_canvas_file.save()
    markdown_file = tmp_path / "formatting.md"
    markdown_file.write_text("""# Markdown title

A **bold** and *italic* [link](https://example.com).

- first
- second
""", encoding="utf-8")
    docx_file = tmp_path / "docx-fixture.docx"
    make_docx(docx_file)
    odt_file = tmp_path / "odt-fixture.odt"
    make_odt(odt_file)
    fb2_image = tmp_path / "image-book.fb2"
    fb2_image.write_text('<?xml version="1.0"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink"><description><title-info><book-title>Image fixture</book-title><lang>en</lang></title-info></description><body><section><title><p>Chapter</p></title><p>Image follows <image l:href="#cover"/></p></section></body><binary id="cover" content-type="image/png">iVBORw0KGgo=</binary></FictionBook>', encoding="utf-8")
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [os.environ.get("PYTHON", "python"), "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(WEB)],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("Static test server exited before becoming ready.")
            try:
                with urllib.request.urlopen(base_url, timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Static test server did not become ready.")

        with sync_playwright() as playwright:
            options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
            if chromium_path:
                options["executable_path"] = chromium_path
            browser = playwright.chromium.launch(**options)
            try:
                page = browser.new_page(accept_downloads=True)
                page.set_viewport_size({"width": 375, "height": 812})
                errors: list[str] = []
                api_requests: list[str] = []
                external_requests: list[str] = []
                page.on("request", lambda request: api_requests.append(request.url) if "/api/" in request.url else None)
                page.on(
                    "request",
                    lambda request: external_requests.append(request.url)
                    if request.url.startswith(("http://", "https://"))
                    and request.url != base_url
                    and not request.url.startswith(base_url + "/")
                    else None,
                )
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
                page.goto(base_url, wait_until="networkidle")
                page.wait_for_function("document.querySelector('#api-status').textContent.includes('ready')")
                for width in (320, 414, 375):
                    page.set_viewport_size({"width": width, "height": 812})
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                assert not page.locator("details.settings").evaluate("(e) => e.open")
                page.locator("#language-button").click()
                page.locator('[data-language="ru"]').click()
                assert page.locator('#profile option[value="generic"]').count() == 0
                page.locator("#language-button").click()
                page.locator('[data-language="en"]').click()

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as info:
                    page.locator("#convert-books").click()
                download = info.value
                fb2_path = tmp_path / download.suggested_filename
                download.save_as(fb2_path)
                fb2_text = fb2_path.read_text(encoding="utf-8")
                assert fb2_path.suffix == ".fb2"
                assert "A regular text file." in fb2_text and "Second paragraph." in fb2_text

                page.locator("#output-format").select_option("mobi")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                mobi_bytes = capture_local_download(page)
                assert mobi_bytes[60:68] == b"BOOKMOBI"
                mobi_path = tmp_path / "ordinary.mobi"
                mobi_path.write_bytes(mobi_bytes)
                page.locator("#files").set_input_files(str(mobi_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                mobi_to_fb2 = capture_local_download(page).decode("utf-8")
                assert "A regular text file." in mobi_to_fb2 and "Second paragraph." in mobi_to_fb2

                page.locator("#files").set_input_files(str(mobi_fixture))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                synthetic_mobi_to_fb2 = capture_local_download(page).decode("utf-8")
                assert "Synthetic MOBI6 import fixture." in synthetic_mobi_to_fb2

                page.locator("#files").set_input_files(str(pdf_file))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                pdf_to_fb2 = capture_local_download(page).decode("utf-8")
                assert "PDF selectable text fixture." in pdf_to_fb2

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("pdf")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                pdf_bytes = capture_local_download(page)
                assert pdf_bytes.startswith(b"%PDF-1.4")
                assert b"/Subtype /Image" in pdf_bytes
                assert pdf_bytes.rstrip().endswith(b"%%EOF")

                page.locator("#files").set_input_files(str(markdown_file))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as markdown_fb2_info:
                    page.locator("#convert-books").click()
                markdown_fb2 = markdown_fb2_info.value
                markdown_fb2_path = tmp_path / markdown_fb2.suggested_filename
                markdown_fb2.save_as(markdown_fb2_path)
                markdown_fb2_text = markdown_fb2_path.read_text(encoding="utf-8")
                assert "<strong>bold</strong>" in markdown_fb2_text
                assert "<emphasis>italic</emphasis>" in markdown_fb2_text

                page.locator("#files").set_input_files(str(markdown_file))
                page.locator("#output-format").select_option("md")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as markdown_roundtrip_info:
                    page.locator("#convert-books").click()
                markdown_roundtrip = markdown_roundtrip_info.value
                markdown_roundtrip_path = tmp_path / markdown_roundtrip.suggested_filename
                markdown_roundtrip.save_as(markdown_roundtrip_path)
                markdown_text = markdown_roundtrip_path.read_text(encoding="utf-8")
                assert "**bold**" in markdown_text and "*italic*" in markdown_text
                assert "[link](https://example.com)" in markdown_text

                page.locator("#files").set_input_files(str(markdown_file))
                page.locator("#output-format").select_option("html")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as html_info:
                    page.locator("#convert-books").click()
                html_download = html_info.value
                html_path = tmp_path / html_download.suggested_filename
                html_download.save_as(html_path)
                html_text = html_path.read_text(encoding="utf-8")
                assert "<strong>bold</strong>" in html_text
                assert '<a href="https://example.com">link</a>' in html_text

                page.locator("#files").set_input_files(str(html_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as html_fb2_info:
                    page.locator("#convert-books").click()
                html_fb2 = html_fb2_info.value
                html_fb2_path = tmp_path / html_fb2.suggested_filename
                html_fb2.save_as(html_fb2_path)
                assert "bold" in html_fb2_path.read_text(encoding="utf-8")

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("rtf")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                page.locator("#convert-report").evaluate("(e) => { e.textContent = ''; }")
                rtf_downloads = []
                page.on("download", lambda download: rtf_downloads.append(download))
                page.locator("#convert-books").click()
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Conversion finished') || document.querySelector('#convert-report').textContent.includes('Conversion failed')")
                rtf_report = page.locator("#convert-report").inner_text()
                assert "Conversion finished" in rtf_report, rtf_report
                assert len(rtf_downloads) == 1, rtf_report
                rtf_download = rtf_downloads[0]
                rtf_path = tmp_path / rtf_download.suggested_filename
                rtf_download.save_as(rtf_path)
                assert rtf_path.read_text(encoding="utf-8").startswith("{\\rtf1")
                page.locator("#files").set_input_files(str(rtf_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as rtf_fb2_info:
                    page.locator("#convert-books").click()
                rtf_fb2 = rtf_fb2_info.value
                rtf_fb2_path = tmp_path / rtf_fb2.suggested_filename
                rtf_fb2.save_as(rtf_fb2_path)
                rtf_fb2_text = rtf_fb2_path.read_text(encoding="utf-8")
                assert "A regular text file." in rtf_fb2_text and "Second paragraph." in rtf_fb2_text

                page.locator("#files").set_input_files(str(odt_file))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as odt_fb2_info:
                    page.locator("#convert-books").click()
                odt_fb2 = odt_fb2_info.value
                odt_fb2_path = tmp_path / odt_fb2.suggested_filename
                odt_fb2.save_as(odt_fb2_path)
                assert "ODT local conversion paragraph." in odt_fb2_path.read_text(encoding="utf-8")

                page.locator("#files").set_input_files(str(docx_file))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                docx_fb2_text = capture_local_download(page).decode("utf-8")
                assert "DOCX local conversion paragraph." in docx_fb2_text

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("docx")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as docx_create_info:
                    page.locator("#convert-books").click()
                docx_download = docx_create_info.value
                docx_path = tmp_path / docx_download.suggested_filename
                docx_download.save_as(docx_path)
                with zipfile.ZipFile(docx_path) as archive:
                    assert archive.testzip() is None
                    assert "A regular text file." in archive.read("word/document.xml").decode("utf-8")

                page.locator("#files").set_input_files(str(docx_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                docx_roundtrip_text = capture_local_download(page).decode("utf-8")
                assert "A regular text file." in docx_roundtrip_text and "Second paragraph." in docx_roundtrip_text

                page.locator("#files").set_input_files(str(odt_file))
                page.locator("#output-format").select_option("odt")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                odt_roundtrip_path = tmp_path / "odt-roundtrip.odt"
                odt_roundtrip_path.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(odt_roundtrip_path) as archive:
                    assert archive.testzip() is None
                    assert archive.namelist()[0] == "mimetype"
                    assert archive.read("mimetype") == b"application/vnd.oasis.opendocument.text"
                    assert "ODT local conversion paragraph." in archive.read("content.xml").decode("utf-8")

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                epub_created_path = tmp_path / "created.epub"
                epub_created_path.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(epub_created_path) as archive:
                    assert archive.testzip() is None
                    assert archive.namelist()[0] == "mimetype"
                    assert "OEBPS/nav.xhtml" in archive.namelist()

                page.locator("#files").set_input_files(str(epub_created_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as epub_fb2_info:
                    page.locator("#convert-books").click()
                epub_fb2 = epub_fb2_info.value
                epub_fb2_path = tmp_path / epub_fb2.suggested_filename
                epub_fb2.save_as(epub_fb2_path)
                assert "A regular text file." in epub_fb2_path.read_text(encoding="utf-8")

                page.locator("#files").set_input_files(str(fb2_image))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as fb2_image_info:
                    page.locator("#convert-books").click()
                fb2_epub_download = fb2_image_info.value
                fb2_epub_path = tmp_path / fb2_epub_download.suggested_filename
                fb2_epub_download.save_as(fb2_epub_path)
                with zipfile.ZipFile(fb2_epub_path) as archive:
                    assert archive.read("OEBPS/images/cover.png") == bytes([137, 80, 78, 71, 13, 10, 26, 10])
                    assert "../images/cover.png" in archive.read("OEBPS/text/chapter0.xhtml").decode("utf-8")
                page.locator("#files").set_input_files(str(fb2_epub_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as epub_image_fb2_info:
                    page.locator("#convert-books").click()
                image_fb2 = epub_image_fb2_info.value
                image_fb2_path = tmp_path / image_fb2.suggested_filename
                image_fb2.save_as(image_fb2_path)
                image_fb2_text = image_fb2_path.read_text(encoding="utf-8")
                assert '<binary id="img1" content-type="image/png">' in image_fb2_text
                assert 'l:href="#img1"' in image_fb2_text

                page.locator("#files").set_input_files(str(fixture))
                assert page.locator("#epub-tools").is_visible()
                page.locator("#audit-epub").click()
                page.wait_for_function("document.querySelector('#audit-report').textContent.includes('Unique repair suggestions')")
                report = page.locator("#audit-report").inner_text()
                assert "EPUB resource audit completed" in report
                assert "Unique repair suggestions: 1" in report
                assert "Ambiguous repair suggestions: 1" in report
                assert not page.locator("#repair-epub").is_disabled()
                with page.expect_download() as repair_info:
                    page.locator("#repair-epub").click()
                repaired = repair_info.value
                epub_path = tmp_path / repaired.suggested_filename
                repaired.save_as(epub_path)
                assert epub_path.is_file() and epub_path.stat().st_size > 0
                page.locator("#verify-epub").click()
                page.wait_for_function("document.querySelector('#audit-report').textContent.includes('ZIP CRC: OK')")
                assert "ZIP CRC: OK" in page.locator("#audit-report").inner_text()
                assert not api_requests, f"Browser made unexpected API requests: {api_requests}"
                assert not external_requests, (
                    "GitHub Pages conversion must not contact external servers: "
                    f"{external_requests}"
                )
                assert errors == [], f"Browser console errors: {errors}"
                with zipfile.ZipFile(epub_path) as archive:
                    assert archive.testzip() is None
                    assert archive.namelist()[0] == "mimetype"
                    assert archive.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
                    assert archive.read("mimetype") == b"application/epub+zip"
                    repaired_xhtml = archive.read("OEBPS/text/chapter.xhtml").decode("utf-8")
                    assert "../assets/missing.png" in repaired_xhtml

                # Round-trip the repaired EPUB locally and verify its image package resources.
                page.locator("#files").set_input_files(str(epub_path))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                with page.expect_download() as roundtrip_info:
                    page.locator("#convert-books").click()
                roundtrip = roundtrip_info.value
                roundtrip_path = tmp_path / roundtrip.suggested_filename
                roundtrip.save_as(roundtrip_path)
                with zipfile.ZipFile(roundtrip_path) as archive:
                    assert archive.testzip() is None
                    assert archive.read("OEBPS/assets/missing.png") == bytes([137, 80, 78, 71, 13, 10, 26, 10])
                    assert "../assets/missing.png" in archive.read("OEBPS/text/chapter0.xhtml").decode("utf-8")
            finally:
                browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)
