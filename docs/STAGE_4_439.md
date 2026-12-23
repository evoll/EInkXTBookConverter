# Stage 4.439 — preserve DOCX footnotes and endnotes

- Native DOCX import reads footnote and endnote parts through package relationships, skips Word separator records, and retains note bodies and references in the semantic book model.
- Native DOCX export writes footnotes/endnotes parts, reference markers, package relationships and content-type declarations. Repeated references remain attached to the same note.
- Synchronized package version 0.4.439, web stage 4.439 and Android build 4439. Android offline and static browser DOCX adapters are not covered by this native-engine feature.

## Validation

- Passed: full Python suite with Web API dependencies (687 passed, 3 skipped); the remaining warning is the existing duplicate ZIP member fixture in the archive-security test.
- Passed: targeted DOCX round-trip, office archive-security, and release-workflow tests (35 passed).
- Passed: `python tools/audit_web_version.py` for package, Web assets, Flutter metadata and cache-busting keys.
- Blocked locally: browser integration could not launch because the workspace's `/usr/bin/chromium` wrapper points to a missing executable; Playwright's browser download endpoint returned HTTP 403. GitHub CI remains the browser integration gate.
- Pending: Flutter/Android workflow, packaged Desktop build and tagged release workflow.
- macOS runners remain outside this stage's validation work.
