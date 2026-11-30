"""End-to-end browser regression test for the server-side EPUB repair workflow.

Requires the web and browser-test extras and a Playwright Chromium browser.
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
    """Exercise the server-hosted site and ensure EPUB work never runs in browser JS."""
    import socket
    import subprocess
    import time
    import urllib.request

    if sync_playwright is None:
        pytest.skip("Install the optional browser-test extra to run Playwright integration tests")

    chromium_path = os.environ.get("CHROMIUM_PATH")
    if chromium_path is None and Path("/usr/bin/chromium").exists():
        chromium_path = "/usr/bin/chromium"

    fixture = tmp_path / "integration.epub"
    make_epub(fixture)
    ordinary_text = tmp_path / "ordinary.txt"
    ordinary_text.write_text("A regular text file.", encoding="utf-8")

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    env = os.environ.copy()
    env.update({
        "EINKXT_HOST": "127.0.0.1",
        "EINKXT_PORT": str(port),
        "EINKXT_WEB_DIR": str(WEB),
        "EINKXT_TEMP_DIR": str(tmp_path / "server-tmp"),
    })
    server = subprocess.Popen(
        [os.environ.get("PYTHON", "python"), "-m", "uvicorn",
         "einkxt_book_converter.webapp:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("FastAPI test server exited before becoming healthy.")
            try:
                with urllib.request.urlopen(base_url + "/api/health", timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("FastAPI test server did not become healthy.")

        with sync_playwright() as playwright:
            launch_options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
            if chromium_path:
                launch_options["executable_path"] = chromium_path
            browser = playwright.chromium.launch(**launch_options)
            try:
                context = browser.new_context(accept_downloads=True)
                page = context.new_page()
                page.set_viewport_size({"width": 375, "height": 812})
                errors: list[str] = []
                api_requests: list[str] = []
                page.on("request", lambda request: api_requests.append(request.url) if "/api/" in request.url else None)
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
                page.goto(base_url, wait_until="networkidle")
                for viewport_width in (320, 414, 375):
                    page.set_viewport_size({"width": viewport_width, "height": 812})
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), f"Layout overflows at {viewport_width}px"
                assert page.locator("details.settings").evaluate("(element) => !element.open"), "Advanced settings should be collapsed initially"
                page.locator("#language-button").click()
                assert page.locator("#language-menu").is_visible()
                page.locator('[data-language="auto"]').click()
                assert page.evaluate("localStorage.getItem(\'einkxt-language\') === \'auto\'")
                assert page.locator("#language-flag").inner_text() == "🌐"
                page.locator("#language-button").click()
                page.locator('[data-language="ru"]').click()
                assert page.locator('#profile option[value="generic"]').text_content() == "Универсальный"
                assert page.locator('#output-format option[value="azw3"]').text_content() == "AZW3 (встроенный KF8)"
                page.locator("#language-button").click()
                page.locator('[data-language="en"]').click()

                assert page.locator("#epub-tools").is_hidden()
                page.locator("#files").set_input_files(str(ordinary_text))
                assert page.locator("#epub-tools").is_hidden()
                page.wait_for_function("document.querySelector('#api-status').textContent.includes('ready')")
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                assert not page.locator("#convert-books").is_disabled()
                with page.expect_download() as conversion_download_info:
                    page.locator("#convert-books").click()
                conversion_download = conversion_download_info.value
                converted_text = tmp_path / conversion_download.suggested_filename
                conversion_download.save_as(converted_text)
                assert converted_text.suffix.lower() == ".fb2"
                assert "A regular text file." in converted_text.read_text(encoding="utf-8")
                assert api_requests and all(url.startswith(base_url + "/api/") for url in api_requests)

                page.locator("#files").set_input_files(str(fixture))
                assert page.locator("#epub-tools").is_visible()
                page.locator("#audit-epub").click()
                page.wait_for_function(
                    "document.querySelector('#audit-report').textContent.includes('Unique repair suggestions')"
                )
                report = page.locator("#audit-report").inner_text()
                assert "EPUB resource audit completed" in report
                assert "Unique repair suggestions:" in report
                assert "Ambiguous repair suggestions:" in report
                assert not page.locator("#repair-epub").is_disabled()

                with page.expect_download() as download_info:
                    page.locator("#repair-epub").click()
                download = download_info.value
                output = tmp_path / download.suggested_filename
                download.save_as(output)
                assert output.is_file() and output.stat().st_size > 0

                page.locator("#verify-epub").click()
                page.wait_for_function("document.querySelector('#audit-report').textContent.includes('ZIP CRC: OK')")
                verified_report = page.locator("#audit-report").inner_text()
                assert "ZIP CRC: OK" in verified_report
                assert errors == [], f"Browser console errors: {errors}"

                with zipfile.ZipFile(output) as archive:
                    assert archive.testzip() is None
                    assert archive.namelist()[0] == "mimetype"
                    assert archive.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
                    assert archive.read("mimetype") == b"application/epub+zip"
            finally:
                browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)
