"""Browser-local library import, reading progress, deduplication and queue handoff."""
import base64
from io import BytesIO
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
                payload = {"name": "sample.txt", "mimeType": "text/plain", "buffer": b"First section.\n\n" + b"word " * 2500}
                page.locator("#library-import").set_input_files(payload)
                page.locator("#library-books strong").wait_for()
                page.locator("#library-books").get_by_role("button", name="Read", exact=True).click()
                page.locator("#library-reader").wait_for(state="visible")
                assert "First section" in page.locator("#library-reader-text").inner_text()
                page.locator("#library-next").click()
                page.wait_for_function("document.querySelector('#library-reader-progress').textContent.startsWith('2 /')")
                page.locator("#library-section").fill("3")
                page.locator("#library-jump").click()
                page.wait_for_function("document.querySelector('#library-reader-progress').textContent.startsWith('3 /')")
                page.locator("#library-font").fill("26")
                page.locator("#library-font").press("Tab")
                assert page.locator("#library-reader-text").evaluate("el=>getComputedStyle(el).fontSize") == "26px"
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
                page.wait_for_function("document.querySelector('#library-reader-progress').textContent.startsWith('3 /')")
                page.locator("#library-reader-close").click()
                page.locator("#library-books").get_by_role("button", name="Convert", exact=True).click()
                assert "sample.txt" in page.locator("#filelist").inner_text()
                from PIL import Image
                cover = BytesIO()
                Image.new("RGB", (640, 960), "navy").save(cover, "PNG")
                encoded = base64.b64encode(cover.getvalue()).decode()
                fb2 = (f'<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink">'
                       f'<description><title-info><book-title>Cover Book</book-title><coverpage><image l:href="#cover"/></coverpage></title-info></description>'
                       f'<body><section><p>Text</p></section></body><binary id="cover" content-type="image/png">{encoded}</binary></FictionBook>')
                page.locator("#open-library").click()
                page.locator("#library-import").set_input_files({"name":"cover.fb2","mimeType":"application/xml","buffer":fb2.encode()})
                page.locator("#library-books img").wait_for()
                page.wait_for_function("document.querySelector('#library-books img').naturalHeight > 0")
                assert page.locator("#library-books img").evaluate("img=>Math.max(img.naturalWidth,img.naturalHeight)") <= 320
                page.locator("#library-layout").click()
                assert not page.locator("#library-books").evaluate("el=>el.classList.contains('library-grid')")
                assert not errors, errors
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
