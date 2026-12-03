# Stage 4.33 — reliable Markdown heading-attribute association

## Scope

This stage fixes attribute association for the supported ATX heading-attribute syntax and extends it to headings inside common Markdown containers.

## Changes

- Replaced source/rendered heading positional matching with unique temporary markers attached to each annotated source heading.
- Restored attributes only on the parsed heading that contains its matching marker. Unrelated, nested, repeated, or differently structured headings cannot shift the association.
- Added support for ATX headings prefixed by blockquote containers and headings in indented list continuations.
- Updated fenced-code detection to account for blockquote prefixes, preventing heading-like attribute syntax inside quoted fenced code from being interpreted.
- Temporary markers are removed from the semantic tree. If association fails on an unusual parser case, the importer emits a diagnostic and removes the marker rather than exposing internal text.
- Existing safe attribute validation and Markdown/EPUB/FB2 round-trip behavior remain in place.

## Validation

Added regression tests for:

- an unannotated blockquote heading preceding an annotated top-level heading;
- heading attributes inside blockquotes and list continuations;
- quoted fenced-code examples;
- repeated heading text with distinct IDs/classes;
- marker removal and no visible internal marker leakage.

This is a focused semantic correctness fix. It does not claim complete CommonMark/GFM conformance; the pinned upstream suites remain a release gate.
