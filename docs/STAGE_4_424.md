# Stage 4.424 — release browser PDF page memory promptly

## Delivered

- Wrap per-page PDF text extraction and OCR in `try/finally` cleanup.
- Call PDF.js page cleanup after each page instead of retaining cached state across a large document.
- Release the OCR canvas when a page succeeds or throws during render/recognition.
- Keep document and worker teardown plus existing size/page/pixel/text bounds.

## Validation

- The full GitHub Actions Python, browser integration, web/package, Desktop and Android release matrices run against the synchronized checkpoint.

## Limits

- Browser memory use still depends on the PDF.js and browser implementations; the change releases resources promptly but does not reduce the initial source PDF buffer size.

## Checkpoint

- Product version: 0.4.323; web stage: 4.424; Android build: 4424.
