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

GitHub Actions validation pending.

## Version

Package version: `0.4.96`.
