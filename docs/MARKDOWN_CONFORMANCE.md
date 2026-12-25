# Markdown conformance and preservation policy

## Latest pinned upstream result — Stage 4.44

The complete pinned CI fixtures have passed: CommonMark 0.31.2 **652/652**, GFM core **670/670**, and GFM extensions **29/29 scanned**. Overall, **1351/1351 scanned examples passed**; one of 1352 fixture records is an upstream crash-only ignore sentinel and is explicitly skipped. The report's provenance audit passed. This establishes conformance for these exact fixture revisions, not a guarantee of identical behavior for every future upstream revision or of lossless ebook-format round trips.

## Parser and dialect

The native importer uses `markdown-it-py`'s `commonmark` preset and enables the
GFM extensions implemented by the project: tables, strikethrough, task lists,
autolink literals, and the GFM raw-HTML tag filter.

## Focused regression fixtures

Nested-container semantics are tested separately from upstream HTML rendering conformance. The semantic round-trip suite verifies nested blockquotes, lists within blockquotes, blockquotes within list items, and mixed ordered/unordered list depth across Markdown export and re-import. This closes the earlier semantic-coverage gap for nested container grammar; the upstream CommonMark/GFM runner remains the independent renderer-conformance gate.

`tests/test_markdown_conformance.py` provides semantic-model fixtures for:

| Syntax / behavior | Current coverage |
|---|---|
| ATX and Setext headings | Tested |
| ATX heading attributes (`{#id .class key="value"}`) | Tested as a project extension; not CommonMark/GFM core |
| Indented and fenced code; backtick and tilde fences | Tested |
| Block quotes, loose lists, ordered-list delimiters | Tested |
| Thematic breaks and block precedence | Tested |
| Inline code, nested emphasis, escaping and entities | Tested |
| Links, images, reference links and titles | Tested |
| Hard line breaks | Tested |
| Raw HTML blocks and GFM tagfilter | Tested |
| GFM tables and alignment | Tested |
| GFM task lists and checked state | Tested |
| GFM strikethrough and autolink literals | Tested |

## Upstream conformance runner

`tools/run_markdown_conformance.py` compares the parser's rendered HTML with
upstream JSON test cases. It uses the upstream `normalize.py` so insignificant
HTML differences (attribute order, void-tag syntax, and block whitespace) are
normalized consistently with the specification runner.

The `markdown-conformance` GitHub Actions job fetches and extracts:

- CommonMark 0.31.2 from `commonmark/commonmark-spec`;
- GFM 0.29-gfm.14 from `github/cmark-gfm`, including its core and extension
  examples.

The runner validates every fixture record before execution and rejects empty or malformed datasets instead of silently skipping invalid records. It scans every supplied example even when the number of printed
failure details is capped. Its summary distinguishes the total number of
mismatches from the number of retained examples, so a capped report does not
understate the failure count. CI writes `markdown-conformance-report.json` and
uploads it as an artifact even when the conformance job fails.

The report records the exact Git commit IDs of both upstream repositories, plus SHA-256 fingerprints for every fixture and the normalizer. The JSON report schema is version 2. This provenance identifies the actual source revisions used for a run.

The test datasets are generated at CI runtime and are not bundled with the
application. The upstream specifications and test examples are CC BY-SA 4.0;
see the upstream repositories for notices and provenance. The CI job is the
full-suite gate, while the local focused pytest suite remains offline-capable.

Run the runner manually after extracting JSON fixtures from the upstream
`test/spec_tests.py` scripts:

```bash
python tools/run_markdown_conformance.py \
  --commonmark-json commonmark.json \
  --gfm-json gfm-core.json \
  --gfm-json gfm-extensions.json \
  --normalizer /path/to/commonmark-spec/test/normalize.py \
  --json-report markdown-conformance-report.json
```

## Preservation limitations

- The internal book model preserves semantic structure, not the original
  Markdown source formatting. Reference links are resolved to semantic links and
  may be exported as inline links.
- The model does not promise byte-for-byte Markdown round-trip. Whitespace,
  marker choice, reference-label spelling, and equivalent syntax may be
  normalized by export.
- Raw HTML is retained where represented by the model. GFM-disallowed raw HTML
  tag names are escaped by the parser and represented as literal text rather
  than active elements.
- CommonMark and GFM do not standardize footnote syntax. The converter supports
  named Markdown footnotes as a project extension. Browser conversion uses
  markdown-it-footnote and preserves named notes through EPUB 2/3 and Markdown.
- The browser disables raw HTML in Markdown. The native importer supports
  filtered raw HTML and project heading attributes. The native upstream
  conformance results above do not establish browser conformance.
- The converter supports a limited project heading-attribute extension on ATX
  headings: ID, class, and safe key/value attributes. Setext headings,
  attributes inside blockquotes/lists, and arbitrary attribute-list grammars
  are not covered. Event-handler attributes and `style` are rejected.
- The pinned upstream CI run for Stage 4.44 has been retrieved and reviewed.
  Its report records CommonMark revision `9103e341a973013013bb1a80e13567007c5cef6f`
  and cmark-gfm revision `587a12bb54d95ac37241377e6ddc93ea0e45439b`, and all
  scanned fixtures pass. The report is available as the `markdown-conformance-report`
  artifact on the Stage 4.44 GitHub Actions run. Conformance is limited to these
  pinned fixtures; semantic preservation across Markdown, EPUB and FB2 remains a
  separate audit.

## Upstream references

- CommonMark 0.31.2: <https://spec.commonmark.org/0.31.2/>
- GFM specification: <https://github.github.com/gfm/>
- CommonMark spec test-suite guidance: <https://github.com/commonmark/commonmark-spec>

## TXT encoding diagnostics

TXT and Markdown import and `inspect_text_encoding()` share one decoder-selection function. For BOM and strict UTF-8 cases the selected encoding is high-confidence; for legacy fallback the report explicitly labels selection as heuristic. This does not constitute probabilistic charset detection.


## Stage 4.19 note — image alt text

The Markdown import renderer includes escaped punctuation (`text_special`) and inline code in image alt text. This addresses a targeted markdown-it-py rendering gap. It is not a substitute for running the complete upstream CommonMark/GFM fixtures.


## Stage 4.32 — ATX heading attributes (implemented)

- Extracts valid trailing attribute lists from ATX headings: `{#id .class key="value"}`.
- Stores heading IDs, classes, and safe key/value attributes on semantic heading nodes; the attribute syntax is not rendered as visible heading text.
- Markdown export serializes attributes deterministically and preserves links targeting custom heading IDs.
- EPUB round-trip preserves attributes on XHTML headings. FB2 has no native HTML heading element, so attributes are retained on its structural `<title>` element and restored by Markdown export.
- Rejects event-handler and `style` attributes; malformed/duplicate attribute syntax is left as literal heading text.
- Fenced and indented code examples are not transformed.
- Added Markdown, EPUB, and FB2 round-trip tests. This project extension is not part of CommonMark/GFM conformance.


## Stage 4.38 — report provenance

The runner accepts `--source-revision NAME=REV` (repeatable) and stores the
values under `inputs.source_revisions`. CI supplies the checked-out commit IDs
for `commonmark-spec` and `cmark-gfm`. This improves reproducibility but does
not replace inspecting the conformance counts and failure details in the CI
artifact.
