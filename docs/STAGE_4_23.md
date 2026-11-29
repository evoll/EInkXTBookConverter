# Stage 4.23 — Repeatable Markdown resource export

Markdown image destinations are rewritten only on a deep copy of the book model. The caller's `BookDocument` retains its original resource identifiers, so exporting the same imported book to multiple Markdown paths no longer makes later exports depend on earlier output paths.

For local image references that map to embedded resources, the exporter also retains the original query and fragment suffixes when rewriting the destination. This preserves cache/version parameters and in-resource fragment references in the emitted Markdown.

Regression coverage exports one document twice to separate directories, checks both generated relative paths and asset bytes, and verifies that the original image `src` remains unchanged.
