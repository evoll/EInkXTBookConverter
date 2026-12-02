# Stage 4.151 — heading-aware chapter split proposals

## Changes
- Add candidate split points at existing direct-child headings near the configured target word count.
- Include child indices, heading titles and approximate word counts for each proposed segment.
- Keep the audit read-only; no split is applied to the source book.
- Mark long content with no safe heading boundary as requiring manual review.
- Add regression coverage for two heading boundaries, segment estimates, and the no-boundary case.
- Package version 0.4.111; development checkpoint.

## Validation
GitHub Actions has not yet reported a run for the current head; validation remains pending.
