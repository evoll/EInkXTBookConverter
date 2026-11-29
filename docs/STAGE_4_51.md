# Stage 4.51 — FB2 poetry and empty-line semantics through EPUB

## Scope

Audit FB2-specific structural elements that are represented using XHTML elements during EPUB packaging and restored through explicit `data-einkxt-fb2-tag` markers.

## Regression coverage added

The fixture checks that the following FB2 element counts remain unchanged after FB2 → EPUB → FB2:

- `title` and `subtitle`
- `poem` and `stanza`
- `v` (verse lines)
- `text-author` and `date`
- `empty-line`

It also checks that verse text order and text following the blank-line node remain present.

## Validation

GitHub Actions run for commit `ca78836623e76836b2ae3e750c031bc414e88ccc` passed all jobs:

- Python tests
- Markdown conformance
- Browser integration

## Boundary

This test verifies the listed FB2 constructs. It is not a full FB2 schema-conformance suite or a complete semantic audit of all FB2 elements and attributes.
