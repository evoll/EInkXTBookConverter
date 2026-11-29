"""End-to-end browser regression test for the local EPUB repair workflow.

Requires the optional browser-test extra and a Playwright Chromium browser.
CHROMIUM_PATH can point to a system Chromium. Run with: pytest -q tests_web/test_epub_repair_browser.py
"""
from __future__ import annotations

import os
import zipfile
from pathlib import Path

import pytest
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # optional browser test dependency
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def make_epub(path: Path) -> None:
    opf = '''<?xml version="1.0" encoding="UTF-8"?>
    <package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
      <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">test-book</dc:identifier><dc:title>Integration fixture</dc:title><dc:language>en</dc:language></metadata>
      <manifest>
        <item id="chapter" href="text/chapter.xhtml" media-type="application/xhtml+xml"/>
        <item id="css" href="styles/book.css" media-type="text/css"/>
        <item id="good" href="assets/missing.png" media-type="image/png"/>
        <item id="amb1" href="assets/one/ambiguous.png" media-type="image/png"/>
        <item id="amb2" href="assets/two/ambiguous.png" media-type="image/png"/>
        <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
        <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
      </manifest><spine toc="ncx"><itemref idref="chapter"/></spine>
    </package>'''
    chapter = '''<?xml version="1.0" encoding="UTF-8"?>
    <html xmlns="http://www.w3.org/1999/xhtml"><head><title>Chapter</title><link rel="stylesheet" href="../styles/book.css"/></head>
    <body><h1>Chapter</h1><img id="fixable" src="../images/missing.png"/><img id="ambiguous" src="../images/ambiguous.png"/></body></html>'''
    entries = [
        ("mimetype", "application/epub+zip"),
        ("META-INF/container.xml", '''<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'''),
        ("OEBPS/content.opf", opf),
        ("OEBPS/text/chapter.xhtml", chapter),
        ("OEBPS/nav.xhtml", '''<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><p id="nav-self">Self target</p><nav epub:type="toc" xmlns:epub="http://www.idpf.org/2007/ops"><ol><li><a href="#nav-self">Self</a></li><li><a href="text/chapter.xhtml#ghost">Chapter</a></li><li><a href="text/no-such.xhtml">Missing</a></li></ol></nav></body></html>'''),
        ("OEBPS/toc.ncx", '''<?xml version="1.0"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/"><navMap><navPoint><content src="text/chapter.xhtml#missing-ncx-id"/></navPoint></navMap></ncx>'''),
        ("OEBPS/styles/book.css", "body { font-family: serif; }"),
        ("OEBPS/assets/missing.png", bytes([137, 80, 78, 71, 13, 10, 26, 10])),
        ("OEBPS/assets/one/ambiguous.png", bytes([1, 2, 3])),
        ("OEBPS/assets/two/ambiguous.png", bytes([4, 5, 6])),
    ]
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for name, value in entries[1:]:
            archive.writestr(name, value, compress_type=zipfile.ZIP_STORED)


def test_epub_repair_full_browser_cycle(tmp_path: Path):
    if sync_playwright is None:
        pytest.skip("Install the optional browser-test extra to run Playwright integration tests")
    chromium_path = os.environ.get("CHROMIUM_PATH")
    if chromium_path is None and Path("/usr/bin/chromium").exists():
        chromium_path = "/usr/bin/chromium"
    fixture = tmp_path / "integration.epub"
    make_epub(fixture)
    with sync_playwright() as playwright:
        launch_options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage", "--allow-file-access-from-files"]}
        if chromium_path:
            launch_options["executable_path"] = chromium_path
        browser = playwright.chromium.launch(**launch_options)
        try:
            context = browser.new_context(accept_downloads=True)
            page = context.new_page()
            errors: list[str] = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
            html = (WEB / "index.html").read_text(encoding="utf-8")
            html = html.replace('<link rel="stylesheet" href="style.css" />', "")
            for script_name in ("repair-report.js", "zip-security.js", "nav-audit.js", "app.js"):
                replacement = f'<script>{(WEB / script_name).read_text(encoding="utf-8")}</script>'
                if script_name == "app.js":
                    replacement = "<script>Object.defineProperty(window, 'localStorage', { configurable: true, value: (() => { const m = new Map(); return { getItem: k => m.has(k) ? m.get(k) : null, setItem: (k,v) => m.set(k, String(v)), removeItem: k => m.delete(k) }; })() });</script>" + replacement
                html = html.replace(f'<script src="{script_name}"></script>', replacement)
            page.set_content(html)
            page.locator("#language").select_option("en")
            page.locator("#files").set_input_files(str(fixture))
            page.locator("#audit-epub").click()
            page.wait_for_function("document.querySelector('#audit-report').textContent.includes('Repair suggestions')")
            before = page.locator("#audit-report").inner_text()
            assert "Missing references: 2" in before
            assert "Navigation issues:" in before
            assert "Fragment not found: OEBPS/text/chapter.xhtml#ghost" in before
            assert "Target file missing: OEBPS/text/no-such.xhtml" in before
            assert "Fragment not found: OEBPS/text/chapter.xhtml#missing-ncx-id" in before
            assert "images/missing.png -> OEBPS/assets/missing.png [unique filename]" in before
            assert "images/ambiguous.png -> OEBPS/assets/one/ambiguous.png | OEBPS/assets/two/ambiguous.png [ambiguous]" in before

            page.on("dialog", lambda dialog: dialog.accept())
            with page.expect_download() as download_info:
                page.locator("#repair-epub").click()
            download = download_info.value
            output = tmp_path / download.suggested_filename
            download.save_as(output)
            report = page.locator("#audit-report").inner_text()
            assert "Post-repair verification: Verification completed with remaining issues" in report
            assert "Replacements applied: 1" in report
            assert "Issues resolved: 1" in report
            assert "Previously reported issues remaining: 1" in report
            assert "Newly detected issues: 0" in report
            assert "images/ambiguous.png" in report
            assert errors == [], f"Browser console errors: {errors}"

            with zipfile.ZipFile(output) as archive:
                assert archive.testzip() is None
                assert archive.namelist()[0] == "mimetype"
                assert archive.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
                assert archive.read("mimetype") == b"application/epub+zip"
                chapter_out = archive.read("OEBPS/text/chapter.xhtml").decode("utf-8")
                assert 'src="../assets/missing.png"' in chapter_out
                assert 'src="../images/ambiguous.png"' in chapter_out
        finally:
            browser.close()
