# EPUB repair and local browser tests

The project has two distinct EPUB test paths:

- `tests_web/test_epub_local.mjs` exercises the browser-local ZIP reader, resource audit, conservative unique-path repair, ZIP writer and post-repair audit. It uses a synthetic EPUB fixture and does not start a server or upload files.
- `tests_web/test_epub_repair_browser.py` is the FastAPI integration test for the self-hosted web app. It verifies the server-side API workflow, including temporary upload handling and repaired-file validation.

Run local browser-module tests:

```bash
node --check web/app.js
node --check web/epub-local.js
node tests_web/test_epub_local.mjs
```

Run the server integration test:

```bash
python -m pip install -e ".[web,test,browser-test]"
python -m playwright install chromium
python -m pytest -q tests_web/test_epub_repair_browser.py
```

CI runs both paths in the `web-smoke` and `browser-integration` jobs, respectively.
