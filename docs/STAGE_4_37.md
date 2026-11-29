# Stage 4.37 — Markdown security regression and export audit

Stage 4.36 removed active HTML element subtrees from the Markdown-derived semantic tree. Stage 4.37 adds an export-boundary regression audit to ensure filtered content does not reappear in native output.

## Changes

- Added a combined hostile Markdown fixture containing script payloads, nested active elements, event handlers, SVG `foreignObject`, and a JavaScript link.
- Audited generated EPUB XHTML and native FB2 XML for forbidden elements, URL schemes, handler attributes, and sentinel payload strings.
- Verified surrounding safe text remains present and sanitizer diagnostics are emitted.
- No production sanitizer behavior was changed in this stage; this is a regression-coverage and serialization-audit milestone.

## Validation

- Focused Markdown security suite: 22 passed.
- Full Python suite: 217 passed.
- Python compile check: passed.

## Scope

This audit covers Markdown-derived content and the current native EPUB/FB2 exporters. It does not establish that arbitrary imported HTML, SVG, CSS, or all possible parser ambiguities are safe. The sanitizer remains conservative and format-scoped.

## Next

Stage 4.38: review the pinned upstream CommonMark 0.31.2 and GFM 0.29-gfm.13 CI conformance report; classify failures as parser mismatch, unsupported extension, normalization difference, or semantic-model loss. Do not claim full conformance until the upstream jobs actually pass and the report is reviewed.
