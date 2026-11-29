# Stage 4.27 — Markdown extension diagnostics

## Purpose

The native importer supports CommonMark through markdown-it-py and a defined subset of GFM extensions. Some popular Markdown dialects add semantics that the converter does not model natively. Silent conversion can obscure that limitation, so this stage adds source diagnostics.

## Detected syntax

- Footnote references and definitions
- Inline and block math notation
- Wiki-style `[[link]]` syntax
- GFM alert blocks (`[!NOTE]`, `[!TIP]`, `[!IMPORTANT]`, `[!WARNING]`, `[!CAUTION]`)
- Heading attributes such as `{#id}` and `{.class}`
- MDX/custom component tags

Each diagnostic identifies the feature and number of occurrences, and recommends reviewing the document before converting to another format. The scan masks fenced code blocks, indented code blocks, and inline code spans to avoid reporting syntax used as examples.

## Scope and limitations

This is an advisory detector, not a complete Markdown dialect parser. It may miss unusual formatting or report a false positive in edge cases. It does not claim these features are fully imported/exported. It does not replace the upstream CommonMark/GFM conformance suite.

## Validation

- `PYTHONPATH=src python -m pytest -q`: 167 passed.
- Upstream fixtures could not be fetched in this offline environment; full CommonMark/GFM conformance remains unverified.
