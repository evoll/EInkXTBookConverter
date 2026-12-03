# Stage 4.154 — approval-bound EPUB resource repair

## Scope

Make resource repair functions enforce the evidence shown to the user at approval time. An approval is valid only while its source reference remains missing and the chosen replacement remains among the candidates produced by a fresh audit of the current in-memory book.

## Changes

- CSS repair validates the exact stylesheet href and original missing URL against current repair suggestions.
- Content repair validates body index, normalized attribute name and original URL against current suggestions.
- Both APIs reject destinations that are not candidates for that specific source, including otherwise valid package resources.
- Unique suggestions and explicit manual choices among ambiguous candidates remain supported.
- Added regression tests for existing references, stale sources, arbitrary destinations and valid candidates.

## Safety

Analysis remains read-only. No repair is applied without an explicit caller-supplied approval mapping. Rejected mappings raise ValueError before any mutation begins.

## Validation

Pending GitHub Actions for package version 0.4.114.
