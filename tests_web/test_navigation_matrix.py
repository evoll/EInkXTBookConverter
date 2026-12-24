"""Small browser-independent regression for local EPUB and FictionBook conversion."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import base64
import os
from pathlib import Path
import threading

import pytest

from test_epub_repair_browser import cross_spine_notes

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def test_local_navigation_across_browsers():
    playwright = pytest.importorskip("playwright.sync_api")
    browser_name = os.environ.get("EINKXT_TEST_BROWSER", "chromium")
    if browser_name not in {"chromium", "firefox", "webkit"}:
        raise ValueError(f"Unknown browser: {browser_name}")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT / "web")))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with playwright.sync_playwright() as runtime:
            options = {}
            if os.environ.get("EINKXT_BROWSER_EXECUTABLE"):
                options["executable_path"] = os.environ["EINKXT_BROWSER_EXECUTABLE"]
            browser = getattr(runtime, browser_name).launch(**options)
            try:
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                data = base64.b64encode(cross_spine_notes()).decode("ascii")
                result = page.evaluate("""async data => {
                    const {auditEpub, convertBook, unzip} = await import('./local-converter.js');
                    const file = new File([Uint8Array.from(atob(data), c => c.charCodeAt(0))], 'notes.epub');
                    const results = [];
                    for (const format of ['epub2', 'epub3', 'fb2', 'fb3zip']) {
                        const output = await convertBook(file, format, {});
                        const epub = format.startsWith('epub') ? output :
                            await convertBook(new File([output.blob], output.filename), 'epub3', {});
                        const epubFile = new File([epub.blob], epub.filename);
                        const navigation = (await auditEpub(epubFile)).navigation;
                        const archive = await unzip(epubFile);
                        const chapterText = [...archive].filter(([path]) => /text\\/chapter\\d+\\.xhtml$/.test(path))
                            .map(([, bytes]) => new TextDecoder().decode(bytes)).join('');
                        results.push({notes: navigation.footnotes, backlinks: navigation.note_backlinks,
                            issues: navigation.issues.length, chapterLinks: (chapterText.match(/href="chapter\\d+\\.xhtml#/g) || []).length});
                    }
                    return results;
                }""", data)
                for route in result:
                    assert route["notes"] == 2
                    assert route["backlinks"] == 2
                    assert route["issues"] == 0
                    assert route["chapterLinks"] >= 6
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_batch_continues_after_invalid_book():
    playwright = pytest.importorskip("playwright.sync_api")
    browser_name = os.environ.get("EINKXT_TEST_BROWSER", "chromium")
    if browser_name not in {"chromium", "firefox", "webkit"}:
        raise ValueError(f"Unknown browser: {browser_name}")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT / "web")))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with playwright.sync_playwright() as runtime:
            options = {"executable_path": os.environ["EINKXT_BROWSER_EXECUTABLE"]} if os.environ.get("EINKXT_BROWSER_EXECUTABLE") else {}
            browser = getattr(runtime, browser_name).launch(**options)
            try:
                page = browser.new_page(accept_downloads=True)
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                page.locator("#language-button").click()
                page.locator('[data-language="en"]').click()
                page.locator("#files").set_input_files([
                    {"name": "broken.epub", "mimeType": "application/epub+zip", "buffer": b"invalid zip"},
                    {"name": "valid.txt", "mimeType": "text/plain", "buffer": b"A valid book."},
                ])
                with page.expect_download() as download:
                    page.locator("#convert-books").click()
                assert download.value.suggested_filename.startswith("valid.")
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Succeeded: 1/2')")
                report = page.locator("#convert-report").inner_text()
                assert "Conversion failed" in report and "broken.epub" in report
                assert page.locator("#convert-books").is_enabled()
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
