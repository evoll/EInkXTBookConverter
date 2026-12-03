# Stage 4.28 — Native GFM alert blocks

## Scope

Implement the GitHub Flavored Markdown alert syntax as a native semantic feature instead of treating its marker as ordinary quote text or reporting it as unsupported.

## Supported alert types

- NOTE
- TIP
- IMPORTANT
- WARNING
- CAUTION

## Format behavior

- Markdown import promotes the leading `[!TYPE]` marker to `data-gfm-alert` on the blockquote.
- Markdown export restores the marker and quoted content.
- EPUB export preserves alert type in `markdown-alert` classes and includes stylesheet styling.
- FB2 has no native alert construct; export retains the marker in the blockquote as text, so the information is not silently discarded.

## Limitations

This implements GFM alert semantics for the supported alert types. It does not imply full upstream CommonMark/GFM conformance; the pinned upstream suites remain a separate verification gate.
