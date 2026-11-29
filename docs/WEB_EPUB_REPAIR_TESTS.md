# Browser EPUB repair integration test

The end-to-end regression test exercises the actual web app JavaScript in Chromium. It creates a synthetic EPUB fixture with:

- one missing resource that has a unique basename candidate;
- one missing resource with two basename candidates, which must remain unresolved;
- a valid `mimetype`, OPF manifest/spine, XHTML and CSS.

The test drives file selection, audit, user confirmation, repair, ZIP rebuild, fresh audit, download, and checks the downloaded EPUB's CRCs, first-member `mimetype`, stored compression for `mimetype`, and rewritten/unmodified XHTML references.

Install and run:

```bash
python -m pip install -e ".[test,browser-test]"
python -m playwright install chromium
python -m pytest -q tests_web/test_epub_repair_browser.py
```

Set `CHROMIUM_PATH` to use a system Chromium executable. The integration test is also run by the `browser-integration` CI job.
