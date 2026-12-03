# Stage 4.21 — Markdown local-resource security boundary

## Change

Markdown import previously resolved relative image destinations against the source file's directory and embedded the bytes if the resulting path existed. This could also package a file outside that directory when a document used `../` traversal or a symlink pointing outside.

The importer now resolves the candidate and verifies that the resolved path is beneath the resolved Markdown source directory before reading it. Paths that escape the source directory are not embedded; the original `src` is retained and a diagnostic is added. This policy also blocks symlink escapes.

Remote, data, absolute, missing, and in-directory resources retain their existing handling.

## Validation

- `PYTHONPATH=src python -m pytest -q`: **148 passed**
- `node --test tests_web/zip-security.test.js tests/js/repair-report.test.cjs`: **17 passed**
- `python -m compileall -q src tests_web`: passed
- `node --check web/app.js`: passed
- `node --check web/zip-security.js`: passed
- `node --check web/repair-report.js`: passed
- ZIP archive integrity: checked after packaging

The tests include both `../` traversal and a symlink that resolves outside the source directory.
