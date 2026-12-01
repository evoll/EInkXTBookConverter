# Stage 4.107 — browser chapter split target enforcement

## Browser chapter splitting
- The browser converter now applies the configured **Chapter split target (KB)** to its existing heading-based split operation.
- Target size is measured using the UTF-8 byte length of serialized HTML blocks accumulated in the current chapter part.
- A part is closed only when an existing H1–H6 heading is encountered after the current part has reached the configured target.
- The converter does not split paragraphs or other block elements, invent headings, or create artificial boundaries.
- Content before the first eligible boundary remains attached to the preceding part; if no eligible boundary exists, the chapter remains unchanged.
- The integration fixture now includes content above the threshold and explicitly sets a 1 KB target to verify the configured behavior.

## Validation
- GitHub Actions validation is running for the commits that contain this change. Results are not assumed until the workflow completes.
