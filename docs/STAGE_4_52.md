# Stage 4.52 — EPUB package, navigation and text-link semantic audit

## Scope

This checkpoint audits EPUB 2/3 round-trip behavior at package and document-link boundaries. It does not close the broader Stage 4.52 native-text semantic audit.

## Implemented

- Import EPUB 3 Navigation Document TOC and EPUB 2 NCX entries, preserving labels, nested levels and target paths.
- Reuse imported TOC entries on EPUB export when targets map to generated spine documents; fall back to generated heading navigation when they do not.
- Preserve compatible package and metadata attributes, non-core metadata, identifier IDs, unique-identifier semantics, spine attributes, manifest properties and fallback relationships.
- Keep EPUB 2 output free of EPUB 3-only package metadata syntax.
- Normalize percent-encoded package and content paths; retain resources in encoded directory names through export.
- Remap relative links between spine documents after output chapter filenames are regenerated.
- Preserve links to non-spine XHTML resources as package resources.
- Reject ambiguous duplicate manifest resource paths and unsafe ZIP member names, duplicate ZIP entries, encrypted entries, unsupported compression methods and excessive member/size limits.
- Emit a diagnostic when the required EPUB `mimetype` entry is missing, misplaced, compressed or contains an invalid value; import remains tolerant of these package-conformance defects when the remaining package is readable.

## Regression tests

Added focused fixtures for:

- EPUB 3 navigation and EPUB 2 NCX labels/hierarchy.
- Package unique identifier and alternate identifier semantics across export/import.
- Manifest resource properties and fallback relationships after generated IDs are remapped.
- Encoded resource paths and cross-spine links through EPUB 2 and EPUB 3.
- Links to non-spine XHTML resources.
- Duplicate resource aliases, unsafe paths and unsupported ZIP compression.
- Missing `mimetype` diagnostics.

## CI validation

GitHub Actions run for commit `c274ba36a40a97d936cd4a4ba53e1296b758f814` completed successfully:

- Python test suite: **279 passed, 2 skipped**.
- Browser integration: passed.
- Pinned Markdown conformance and report audit: passed.
- Source checkpoint ZIP artifact: uploaded successfully.

The run also exposed and fixed an invalid exporter line continuation and corrected a test to validate fallback relationships rather than expecting the original source manifest ID to survive ID regeneration.

## Boundary

This is not a full EPUBCheck certification or a complete semantic audit of all EPUB 2/3 metadata, CSS, SVG, scripted content, font obfuscation, media overlays or fixed-layout properties. Stage 4.52 remains open for additional cross-format semantic tests and explicit diagnostics for unsupported/lossy constructs.

## Additional FB2 metadata round-trip coverage

- The native FB2 importer now populates common model metadata from `title-info`, `publish-info` and `document-info`: author nickname fallback, subjects/keywords, annotation, date, publisher, ISBN and primary document ID.
- The FB2 exporter writes these common fields when creating a new package from a format-neutral document, including series and publication metadata. Existing source metadata trees continue to be preserved unchanged.
- Primary `document-info/id` is restored ahead of publication ISBN values, retaining identifier order for the generated FB2 round trip.
- Regression test `test_generated_fb2_roundtrip_preserves_common_metadata` verifies exact values and identifier ordering.
- GitHub Actions for commit `77a4ea32a75fe70aaead634657a131864532b4e3` passed: **281 Python tests passed, 2 skipped**, browser integration passed, pinned Markdown conformance/report audit passed, and the source checkpoint artifact uploaded.

## Official FB2 schema validation

- Bundled the FictionBook 2.1 XSD and its three imported schema files from `gribuser/fb2`, upstream commit `4d3740e319039911c30d291abb0c8b26ec99703b`; the upstream `LICENSE.md` is included beside the schema fixtures.
- Added `lxml` to the test extra and validate generated metadata-rich and minimal FB2 files against the bundled XSD. This caught an invalid fallback genre (`other`); the exporter now uses the schema-listed `unrecognised` genre with `match="0"`.
- Fixed the FB2 poetry regression assertion to count content dates within the body, excluding the required `document-info/date` metadata element.
- GitHub Actions run for commit `26944dabf07c66d2cc0bd03b3a4cccb4cb9867a7` passed: **284 Python tests passed, 2 skipped**, browser integration and pinned Markdown conformance/report audit passed, and the source checkpoint artifact uploaded.

## FB2 output schema closure for this checkpoint

- Added required FB2 body-section wrapping for direct paragraph content and restored the FB2 `stylesheet` namespace/order.
- Normalized FB2 `cite` to the model's blockquote semantic node so nested quote and GFM-alert round trips remain semantic.
- The bundled official FictionBook 2.1 XSD now validates generated metadata-rich/minimal FB2, native TXT → FB2, EPUB → FB2 and root stylesheet output.
- Existing TXT/FB2 round-trip assertions now traverse schema-required body sections rather than assuming paragraphs are direct children of `body`.
- GitHub Actions run for commit `91a53599cd697d898f02b8628402e1e96764c097` passed: **286 Python tests passed, 2 skipped**, browser integration and pinned Markdown conformance/report audit passed, and the source checkpoint artifact uploaded.

## Nested block structure in schema-valid FB2

- Markdown ordered/unordered lists are represented with schema-valid nested FB2 sections and paragraph style markers; importer reconstructs list hierarchy and strips presentation markers.
- Blockquotes use generated section IDs and nested content sections because FB2 `cite` cannot contain nested list sections. Import restores blockquote semantics, including GFM alert markers.
- Inline spans use FB2 `style` nodes with a converter marker and are normalized back to transparent span nodes on import.
- Nested Markdown quote/list output now passes the bundled FictionBook 2.1 XSD and existing semantic round-trip tests.
- GitHub Actions run for commit `09ad256483f82220fe754df1150057d94a4c46e7` passed: **287 Python tests passed, 2 skipped**, browser integration and pinned Markdown conformance/report audit passed, and the source checkpoint artifact uploaded.

## FB2 list/table/rule fidelity

- Ordered-list start values and task-list checked/unchecked state are encoded in valid FB2 section IDs and paragraph markers, then restored on import.
- HTML table head/body wrappers are flattened into FB2 table rows; table cell semantics and alignment remain in supported FB2 table attributes.
- Horizontal rules use a converter-marked FB2 paragraph and are restored as Markdown `hr` nodes.
- XSD validation and round-trip tests cover nested lists, task state, ordered-list start, tables and horizontal rules.
- GitHub Actions run for commit `cc88a9d22d18b1c6537f5c18714239d882b9c147` passed: **289 Python tests passed, 2 skipped**, browser integration and pinned Markdown conformance/report audit passed, and the source checkpoint artifact uploaded.

## FB2 footnote and link conformance

- Markdown footnote notes are serialized as schema-valid FB2 sections with stable converter IDs; source note IDs are remapped on export and restored on import.
- Footnote references/backlinks use valid FB2 link `type` tokens to carry converter metadata, reference IDs and labels without emitting unsupported attributes on `<a>`.
- Ordinary FB2 link titles and IDs are encoded in valid link `type` attributes and restored by the importer.
- FB2 noteref/backlink `epub:type` semantics are restored in both the format-neutral and expanded-namespace attribute forms.
- Official XSD footnote test and existing FB2 note-ID/backlink tests pass.
- GitHub Actions run for commit `9e1dc6543efe611853d45828b956dcfc61c583d5` passed: **290 Python tests passed, 2 skipped**, browser integration and pinned Markdown conformance/report audit passed, and the source checkpoint artifact uploaded.

## EPUB active-content and resource sanitization

- Spine XHTML removes script/iframe/object/embed/applet/form/base and refresh meta content; event-handler attributes and unsafe JavaScript/VBScript/file URLs are removed.
- Inline and embedded CSS strips `@import`, CSS expressions and external/script URL loads.
- JavaScript manifest resources are not retained. SVG resources are parsed and sanitized for script, foreignObject, event attributes and unsafe links; malformed SVG is dropped with a diagnostic.
- A final sanitization pass runs over all retained SVG/CSS resources to cover alternate resource-loading paths.
- Regression fixtures cover XHTML, SVG, CSS and active script resources.
- GitHub Actions run for commit `c294bd23c9c755be830a0d40fd78c8eab479a9fd` passed: **292 Python tests passed, 2 skipped**, browser integration and pinned Markdown conformance/report audit passed, and the source checkpoint artifact uploaded.

## Common XHTML block normalization

- EPUB `div` blocks are represented as schema-valid FB2 section wrappers and restored as `div` nodes.
- XHTML `pre` and `br` use converter-marked FB2 paragraph/style constructs and restore to their original model tags.
- FB2 sections containing both prose and nested sections are normalized into schema-valid section groups; generated content wrappers are flattened on import.
- Native FB2 section-count regression coverage remains passing after the schema normalization.
- GitHub Actions run for commit `72bfa22bdc932e32d16f4b3e901977b726600235` passed: **293 Python tests passed, 2 skipped**, browser integration and pinned Markdown conformance/report audit passed, and the source checkpoint artifact uploaded.

## Desktop packaging baseline

- PySide6 is now an optional `desktop` dependency; the headless CLI installs without Qt.
- Added the `einkxt-book-converter-desktop` entry point and CI offscreen launch test.
- The package version is now `0.4.43`; this is a development checkpoint, not a release.

## Latest semantic and release-readiness validation

- Web conversion is connected to the self-hosted API; the browser's EPUB audit/repair remains local. The UI explicitly explains server-side upload and temporary processing.
- AZW8 input is accepted by the web picker/API and routed through Calibre's AZW3 reader using a temporary recognized-extension copy; source files are not renamed or overwritten.
- Desktop output selection now maps explicitly to backend format/version, including EPUB 2 vs EPUB 3.
- EPUB 3 landmarks and page-list navigation are imported as auxiliary navigation semantics and remapped to generated spine/resource targets on export; EPUB 2 NCX page-list and guide references are also imported/exported as compatible landmarks.
- CI on commit `7e02eab32b61e86897ca9a4948751787ed22f33f` (run `46329213673`): **315 tests passed, 2 skipped on each Python version 3.10–3.13**; browser integration, web/desktop smoke, distribution package audit, release-source archive audit, standalone Windows/Linux/macOS builds, Markdown conformance and source checkpoint passed.
- This confirms CI status for the current checkpoint, but Stage 4.52 remains open for additional format-semantic edge cases and explicit loss diagnostics.
