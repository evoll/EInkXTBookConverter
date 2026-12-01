## Stage 4.115 — preserve image aspect ratios in browser DOCX export

The browser DOCX exporter now decodes image resources with `createImageBitmap` and computes DrawingML extents from pixel dimensions at 96 DPI. Images are constrained to a 6 × 8.5 inch content box and retain their original aspect ratio. If browser decoding fails, a valid 1-inch square fallback is used.

The browser integration fixture includes a valid 800 × 400 PNG in an EPUB and asserts that the DOCX drawing extent preserves a 2:1 ratio.

Package version: 0.4.77.
