"""Browser integration for optional batch output-directory saving."""

from __future__ import annotations

import os
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def test_browser_batch_conversion_writes_to_selected_directory(tmp_path: Path):
    if sync_playwright is None:
        pytest.skip("Install the optional browser-test extra to run Playwright integration tests")
    chromium_path = os.environ.get("CHROMIUM_PATH")
    if chromium_path is None and Path("/usr/bin/chromium").exists():
        chromium_path = "/usr/bin/chromium"

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [os.environ.get("PYTHON", "python"), "-m", "http.server", str(port),
         "--bind", "127.0.0.1", "--directory", str(WEB)],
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
                page = browser.new_page()
                page.add_init_script("""() => {
                    window.__testOutputFiles = {};
                    window.showDirectoryPicker = async () => ({
                        async getFileHandle(name, options = {}) {
                            if (!options.create && !Object.prototype.hasOwnProperty.call(window.__testOutputFiles, name)) {
                                throw new DOMException('File not found', 'NotFoundError');
                            }
                            return {
                                async createWritable() {
                                    let pending;
                                    return {
                                        async write(blob) { pending = blob; },
                                        async close() { window.__testOutputFiles[name] = pending; },
                                        async abort() { pending = null; }
                                    };
                                }
                            };
                        }
                    });
                }""")
                page.route(
                    "**/api/health",
                    lambda route: route.fulfill(
                        status=200, content_type="application/json",
                        body='{"status":"unavailable"}',
                    ),
                )
                page.goto(base_url, wait_until="networkidle")
                page.wait_for_function(
                    "['ready', 'готов'].some(word => document.querySelector('#api-status').textContent.toLowerCase().includes(word))",
                    timeout=30000,
                )
                assert page.locator("#choose-output-folder").is_visible()
                page.locator("#choose-output-folder").click()
                assert page.locator("#output-folder-status").inner_text() in {
                    "Output folder selected", "Папка сохранения выбрана"
                }
                page.locator("#output-format").select_option("fb2")
                page.locator("#files").set_input_files([
                    {
                        "name": "folder-output.txt",
                        "mimeType": "text/plain",
                        "buffer": b"Folder output fixture.\\n\\nSecond paragraph.",
                    },
                    {
                        "name": "folder-output.txt",
                        "mimeType": "text/plain",
                        "buffer": b"Second input with the same filename but different content.",
                    },
                ])
                page.locator("#convert-books").click()
                page.wait_for_function(
                    "document.querySelector('#convert-report').textContent.includes('Conversion finished') "
                    "|| document.querySelector('#convert-report').textContent.includes('Конвертация завершена')",
                    timeout=60000,
                )
                saved = page.evaluate("Object.keys(window.__testOutputFiles)")
                assert saved == ["folder-output.fb2", "folder-output (2).fb2"]
                assert "Saved to the selected folder" in page.locator("#convert-report").inner_text() or "Сохранено в выбранную папку" in page.locator("#convert-report").inner_text()
            finally:
                browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
