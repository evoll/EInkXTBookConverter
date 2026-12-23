# Stage 4.440 — preserve DOCX notes in browser conversion

- Browser-local DOCX import reads `word/footnotes.xml` and `word/endnotes.xml`, including parts addressed through package relationships and conventional fallback paths.
- Footnote/endnote references become EPUB semantic noteref links. Repeated references receive distinct source IDs; note bodies include backlinks to each occurrence.
- Static browser HTML and EPUB 3 output preserve both note types, their bodies, and reference navigation. Word note parts are not synthesized on browser DOCX export.
- The desktop release workflow again includes macOS Apple Silicon and Intel targets. Desktop release artifacts remain unpublished during this development stage.
- Synchronized package and Web version: 0.4.440 / Stage 4.440; Android metadata build number: 4440. No Android feature change is included in this stage.

## Validation

- `node --check web/local-converter.js` — passed.
- `python tools/audit_web_version.py` — passed for v0.4.440 / Stage 4.440.
- Python suite excluding the browser integration module — 687 passed, 1 skipped, 1 existing duplicate-ZIP-member warning.
- Targeted release workflow and browser-test module checks excluding the two browser-launch tests — 18 passed.
- The two browser-launch tests cannot run in this workspace: `/usr/bin/chromium` is a wrapper whose `/usr/lib/chromium/chromium` target is missing. GitHub Actions browser integration installs Chromium and remains the full browser acceptance gate.
- Flutter is not installed in this workspace. The Android workflow runs Flutter analysis and unit tests when the branch is pushed or opened as a pull request.
