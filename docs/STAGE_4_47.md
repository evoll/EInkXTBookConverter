# Stage 4.47 — TXT BOM encodings across native ebook formats

## Scope

Verify that automatic BOM decoding remains correct not only at TXT import but through native FB2 and EPUB serialization.

## Regression coverage added

- UTF-8 with BOM.
- UTF-16 BOM forms (native encoded form and explicit little-/big-endian BOM variants).
- UTF-32 BOM forms (native encoded form and explicit little-/big-endian BOM variants).
- Mixed-script text including Cyrillic, Latin accents and Japanese characters.
- Each sample is converted TXT → FB2 → EPUB; imported FB2 and EPUB paragraphs must match the source text exactly.

## Validation

GitHub Actions run for commit `28b23add517f475a76c7df4c62ba527cec718a75` completed successfully:

- Python tests
- Markdown conformance
- Browser integration

## Boundary

This covers BOM-based decoding across the native conversion path. It does not resolve ambiguity in legacy encodings without BOMs; the importer intentionally uses a documented deterministic fallback and marks legacy selection as low confidence.
