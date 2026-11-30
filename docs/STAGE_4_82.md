# Stage 4.82 — verified atomic output publication

## Changes
- Native and Calibre conversions write to a unique staging file beside the requested destination.
- The staging filename retains the complete destination name, preserving extension-based dispatch, including `.kepub` and `.kepub.epub`.
- Output is published with an atomic filesystem replacement only after conversion succeeds and the staged file exists.
- Failed conversions remove the staging file and leave any previously existing destination unchanged.
- Native FB2/EPUB/KEPUB exports compare per-body text signatures after re-import, in addition to structural body-count validation. Text loss rejects the output.

## Regression coverage
- Partial native write followed by failure preserves the previous destination and removes the staging file.
- Successful native conversion publishes the verified file and cleans up staging.
- Calibre failure preserves the previous destination.
- EPUB text loss with unchanged body count is rejected.

## Validation status
Full CI must pass on the final commit, including Python tests, browser integration, upstream Markdown conformance, desktop/web smoke tests, distribution audit, release archive audit, and Windows/macOS/Linux desktop bundles. No release is asserted until these checks pass.
