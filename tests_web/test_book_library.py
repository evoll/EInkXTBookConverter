"""Browser-local library import, reading progress, deduplication and queue handoff."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import threading

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_book_library_persists_over_reload():
    playwright = pytest.importorskip("playwright.sync_api")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=ROOT / "web"))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with playwright.sync_playwright() as runtime:
            options = {"executable_path": os.environ["EINKXT_BROWSER_EXECUTABLE"]} if os.environ.get("EINKXT_BROWSER_EXECUTABLE") else {}
            browser = runtime.chromium.launch(**options)
            try:
                page = browser.new_page()
                page.add_init_script("localStorage.setItem('einkxt-language', 'en')")
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                page.locator("#open-library").click()
                payload = {"name": "sample.txt", "mimeType": "text/plain", "buffer": b"First section.\n\n" + b"word " * 1200}
                page.locator("#library-import").set_input_files(payload)
                page.locator("#library-books strong").wait_for()
                page.locator("#library-books").get_by_role("button", name="Read", exact=True).click()
                page.locator("#library-reader").wait_for(state="visible")
                assert "First section" in page.locator("#library-reader-text").inner_text()
                page.locator("#library-next").click()
                page.wait_for_function("document.querySelector('#library-reader-progress').textContent.startsWith('2 /')")
                page.locator("#library-reader-close").click()
                page.locator("#library-close").click()
                page.reload()
                page.locator("#open-library").click()
                page.locator("#library-books strong").wait_for()
                assert "Continue reading" in page.locator("#library-books").inner_text()
                page.locator("#library-import").set_input_files(payload)
                page.locator("#library-add").wait_for(state="visible")
                page.wait_for_function("!document.querySelector('#library-add').disabled")
                assert page.locator("#library-books strong").count() == 1
                page.locator("#library-books").get_by_role("button", name="Read", exact=True).click()
                page.wait_for_function("document.querySelector('#library-reader-progress').textContent.startsWith('2 /')")
                page.locator("#library-reader-close").click()
                page.locator("#library-books").get_by_role("button", name="Convert", exact=True).click()
                assert "sample.txt" in page.locator("#filelist").inner_text()
                assert not errors, errors
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
