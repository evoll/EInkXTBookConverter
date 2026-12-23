# Stage 4.439 — preserve DOCX footnotes and endnotes

- Native DOCX import reads footnote and endnote parts through package relationships, skips Word separator records, and retains note bodies and references in the semantic book model.
- Native DOCX export writes footnotes/endnotes parts, reference markers, package relationships and content-type declarations. Repeated references remain attached to the same note.
- Synchronized package version 0.4.439, web stage 4.439 and Android build 4439. Android offline DOCX import remains outside this native-engine feature; Stage 4.440 adds static browser import support.

## Validation

- Passed: full Python suite with Web API dependencies (687 passed, 3 skipped); the remaining warning is the existing duplicate ZIP member fixture in the archive-security test.
- Passed: targeted DOCX round-trip, office archive-security, and release-workflow tests (35 passed).
- Passed: `python tools/audit_web_version.py` for package, Web assets, Flutter metadata and cache-busting keys.
- Blocked locally: browser integration could not launch because the workspace's `/usr/bin/chromium` wrapper points to a missing executable; Playwright's browser download endpoint returned HTTP 403. GitHub CI remains the browser integration gate.
- Passed after merge: browser integration, Flutter/Android validation, non-macOS desktop package tests, and Android emulator smoke.
- Release v0.4.439 was created by request, then its asset workflow was cancelled when desktop package releases were deferred. It contains only GitHub-generated source archives.
