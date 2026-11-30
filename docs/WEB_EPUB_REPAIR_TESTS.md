# Server-side EPUB repair integration test

The end-to-end regression test starts the FastAPI application and drives the served web UI in Chromium. EPUB archives are uploaded to the server for inspection, repair and post-repair validation; the browser does not parse or rewrite ZIP/EPUB files.

The synthetic fixture contains one missing resource with a unique basename candidate and one missing resource with two basename candidates. The test verifies that the interface hides EPUB controls for non-EPUB selections, displays them for EPUB selection, completes the server audit, downloads a repaired copy, asks the server to verify that repaired copy, and checks the resulting ZIP CRCs and OCF `mimetype` requirements.

Install and run:

```bash
python -m pip install -e ".[web,test,browser-test]"
python -m playwright install chromium
python -m pytest -q tests_web/test_epub_repair_browser.py
```

Set `CHROMIUM_PATH` to use a system Chromium executable. CI runs this test in the `browser-integration` job.
