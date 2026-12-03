# EPUB and web conversion tests

EPUB processing and native book conversion run on the same EInkXT FastAPI server. The browser does not parse or rewrite ZIP archives.

- `tests/test_web_api.py` covers the native conversion API, format catalog, same-origin-only client configuration, EPUB audit/repair/verification, supported inputs/outputs and temporary-file cleanup.
- `tests_web/test_epub_repair_browser.py` launches the FastAPI website and Chromium, converts a TXT book through the browser, verifies all API calls are same-origin, uploads a synthetic EPUB, audits it, downloads a repaired copy and runs server-side post-repair verification.
- `.github/workflows/tests.yml` runs the API tests and browser integration job.

Run the server API tests:

```bash
python -m pip install -e ".[test,web]"
python -m pytest -q tests/test_web_api.py
```

Run the full browser integration:

```bash
python -m pip install -e ".[test,browser-test,web]"
python -m playwright install --with-deps chromium
python -m pytest -q tests_web/test_epub_repair_browser.py
```

GitHub Pages is static hosting and cannot run these API tests as a live conversion service. Test and use the website from the EInkXT server itself.
