"""Exercise the protected self-hosted web UI against the real API."""
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

playwright = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1]


def test_protected_server_connect_convert_disconnect():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    env = {**os.environ, "EINKXT_API_KEY": "browser-test-key"}
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "einkxt_book_converter.webapp:app",
         "--host", "127.0.0.1", "--port", str(port)],
        cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(150):
            if server.poll() is not None:
                pytest.fail("API server exited before startup")
            try:
                urllib.request.urlopen(url, timeout=1).close()
                break
            except OSError:
                time.sleep(0.1)
        else:
            pytest.fail("API server did not start")

        with playwright.sync_playwright() as browser_tools:
            options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
            if os.environ.get("CHROMIUM_PATH"):
                options["executable_path"] = os.environ["CHROMIUM_PATH"]
            browser = browser_tools.chromium.launch(**options)
            try:
                page = browser.new_page(accept_downloads=True)
                errors = []
                requests = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("request", lambda request: requests.append(request)
                        if "/api/" in request.url else None)
                page.goto(url)
                page.locator("#server-auth").wait_for(state="visible")
                page.locator("#server-key").fill("wrong")
                page.locator("#server-connect").click()
                page.wait_for_function("document.querySelector('#server-auth-status').textContent.length > 0")
                page.locator("#server-key").fill("browser-test-key")
                page.locator("#server-connect").click()
                page.locator("#server-disconnect").wait_for(state="visible")
                assert page.locator("#server-key").input_value() == ""
                assert page.evaluate("Object.values(localStorage).some(v=>v.includes('browser-test-key'))") is False
                page.locator('input[type="file"]').first.set_input_files({
                    "name": "sample.txt", "mimeType": "text/plain", "buffer": b"Chapter text for conversion."
                })
                with page.expect_download(timeout=30000):
                    page.locator("#convert-books").click()
                converts = [r for r in requests if r.url.endswith("/api/convert")]
                assert converts and converts[-1].header_value("x-api-key") == "browser-test-key"
                page.route("**/api/convert", lambda route: route.fulfill(
                    status=503, content_type="application/json",
                    headers={"Retry-After": "5"}, body='{"detail":"busy"}'))
                page.locator("#convert-books").click()
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('5 s')")
                page.unroute("**/api/convert")
                page.locator('input[type="file"]').first.set_input_files([
                    {"name": "first.txt", "mimeType": "text/plain", "buffer": b"First"},
                    {"name": "second.txt", "mimeType": "text/plain", "buffer": b"Second"},
                ])
                page.route("**/api/convert", lambda route: route.fulfill(
                    status=401, content_type="application/json", body='{"detail":"unauthorized"}'))
                page.locator("#convert-books").click()
                page.locator("#server-key").wait_for(state="visible")
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Remaining in queue:')")
                assert page.locator("#server-disconnect").is_hidden()
                page.unroute("**/api/convert")
                page.locator("#server-key").fill("browser-test-key")
                page.locator("#server-connect").click()
                page.locator("#server-disconnect").wait_for(state="visible")
                page.locator("#server-disconnect").click()
                page.locator("#server-key").wait_for(state="visible")
                assert requests[-1].header_value("x-api-key") is None
                assert not errors, errors
            finally:
                browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait()
