# EPUB and web conversion tests

EPUB processing is server-side; the browser does not parse or rewrite ZIP archives.

- `tests/test_web_api.py` covers the native conversion API, format catalog, CORS origin configuration, EPUB audit/repair/verification, supported inputs/outputs and temporary-file cleanup.
- `tests_web/test_epub_repair_browser.py` launches the FastAPI website and Chromium, uploads a synthetic EPUB, verifies audit suggestions, downloads a repaired copy and runs server-side post-repair verification.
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
