# Stage 4.135 — preserve attributes on semantic inline Markdown nodes

## Problem

Markdown syntax cannot express arbitrary attributes on semantic inline nodes. The exporter previously converted formatting tags, links and images to Markdown syntax even when the internal model contained additional attributes, silently dropping those attributes.

## Change

When Markdown cannot represent the complete attribute set, export the node through the existing safe raw-HTML serializer:
- formatting and inline code nodes with attributes;
- links with attributes beyond `href` and `title`;
- images with attributes beyond `src`, `alt` and `title`.

Nodes without extra attributes continue using ordinary Markdown syntax.

## Regression coverage

Construct semantic `strong`, `em`, `del`, `code`, link and image nodes with attributes and verify that Markdown export emits their complete safe HTML representations.

## Validation

Full GitHub Actions run 46865444009 passed for commit 8bc6bb72a5bff7e637e2fd5d6dfd002b22be7005.

## Version

Package version: `0.4.97`.
