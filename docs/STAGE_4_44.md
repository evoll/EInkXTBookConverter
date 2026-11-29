# Stage 4.44 — CommonMark/GFM conformance closure

## Scope

Resolve the remaining pinned CommonMark/GFM fixture differences without weakening Markdown HTML filtering or the converter's semantic footnote handling.

## Changes

- Corrected GFM emphasis delimiter compatibility, including repeated identical strong delimiters and strong nested inside emphasis.
- Corrected GFM tagfilter handling for ordinary HTML blocks while preserving opaque CommonMark HTML block types 1–5.
- Routed GFM footnote extension examples through the converter's semantic footnote adapter rather than testing an unextended parser path.
- Fixed blank-line continuation parsing so a four-space-indented continuation remains inside its footnote definition.
- Added regression coverage for emphasis nesting, tagfilter behavior, footnote output and continuation ownership.

## Pinned upstream validation

The retrieved CI report records:

| Suite | Scanned | Passed | Failed |
|---|---:|---:|---:|
| CommonMark 0.31.2 | 652 | 652 | 0 |
| GFM core | 670 | 670 | 0 |
| GFM extensions | 29 | 29 | 0 |
| **Total scanned** | **1351** | **1351** | **0** |

One of 1352 fixture records is an upstream crash-only ignore sentinel. It is explicitly reported as skipped, not passed or failed.

Upstream source revisions:

- commonmark-spec: `9103e341a973013013bb1a80e13567007c5cef6f`
- cmark-gfm: `587a12bb54d95ac37241377e6ddc93ea0e45439b`

## CI

On commit `629562e85a3aee9b0b1f225fd4708102d02c4065`, GitHub Actions reported success for:

- Python tests
- Markdown conformance
- Browser integration

## Boundary of the result

This closes the pinned parser-rendering conformance gate. It does not claim byte-for-byte Markdown preservation or prove semantic round-trip fidelity across Markdown, EPUB and FB2. Those remain the focus of Stage 4.45.
