# Stage 4.151 — heading-aware chapter split proposals

## Changes
- Add candidate split points at existing direct-child headings near the configured target word count.
- Include child indices, heading titles and approximate word counts for each proposed segment.
- Keep the audit read-only; no split is applied to the source book.
- Mark long content with no safe heading boundary as requiring manual review.
- Add regression coverage for two heading boundaries, segment estimates, and the no-boundary case.
- Correct segment accounting so boundary heading text is assigned to the following segment; validate multi-word heading estimates.
- Package version 0.4.111; development checkpoint.

## Corrective follow-up
- Count each boundary at the start of its heading child, so heading words are assigned to the segment that begins at that heading.
- Include each child tail exactly once when calculating cumulative word counts.
- Add a regression with multi-word headings to verify segment estimates.
