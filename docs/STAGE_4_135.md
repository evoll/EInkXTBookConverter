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

Round-trip `strong`, `em`, link and image nodes containing class/data attributes, and verify that the supported content and attributes remain present.

## Validation

GitHub Actions validation pending.

## Version

Package version: `0.4.97`.
