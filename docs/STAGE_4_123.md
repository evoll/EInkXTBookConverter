## Stage 4.123 — portable desktop bundle layout regression tests

- Add a packaging regression test confirming the portable Windows archive contains the executable and PyInstaller's `data/` runtime directory, not `_internal/`.
- Assert that the portable archive does not include the separate installer executable.
- Exercise the desktop build command with mocked subprocesses and verify PyInstaller receives `--contents-directory data`.
- Package/runtime/README version: 0.4.85.

Validation: tests are added; CI execution is pending.