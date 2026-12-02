# Stage 4.134 — preserve attributes on inline HTML spans

## Problem

The format-neutral model retains attributes on inline XHTML/HTML `span` elements, but Markdown export treated `span` as a transparent wrapper and emitted only its text and children. This silently discarded class and data attributes.

## Change

Markdown serialization now sends attributed `span` nodes through the existing safe raw-HTML serializer. Unattributed spans remain transparent.

## Regression coverage

- Import an inline span with `class` and `data-kind` attributes.
- Export to Markdown and verify attributes are emitted.
- Re-import and verify attributes and nested emphasis survive.

## Validation

Full GitHub Actions run 46863217200 passed for commit 8e31f7ecd6ad4771bba58a924e60f6fd534873c7. The test suite, browser integration, Markdown conformance, package checks and all platform bundles passed.

## Version

Package version: `0.4.96`.
