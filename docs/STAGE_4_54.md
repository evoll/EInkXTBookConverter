# Stage 4.54 — native text PDF adapter

## Delivered in source

- Added a native PDF importer based on pypdf for PDFs with selectable text.
- Reads document title and author metadata when present.
- Extracts page text in order and maps paragraph chunks into the common book model.
- Records page count, pages without extractable text, and explicit limitations in diagnostics.
- Added a native PDF writer based on ReportLab that creates a reflowed, selectable-text PDF from the normalized book model.
- Register and embed a system Unicode TrueType font (DejaVu Sans, Liberation Sans, Arial, or a supported fallback) for multilingual output; a Cyrillic extraction regression test guards against missing glyph mappings.
- Wired PDF input/output into the native dispatcher and structural output verification.
- Added PDF support to CLI `--analyze`; previously PDF analysis fell through to the EPUB importer.
- Added regression tests for metadata/text extraction, PDF → TXT → PDF conversion, native PDF output validation, and CLI analysis.

## Explicit limitations

This adapter is a text conversion path, not a PDF layout reconstruction engine:

- It does not perform OCR on scanned/image-only pages.
- It does not guarantee recovery of columns, tables, page geometry, typography, or exact line breaks.
- The PDF writer reflows text and currently represents image nodes only through available alternative text; it does not preserve the source PDF's original layout or embedded resources.
- Password-protected PDFs that cannot be opened with an empty password are rejected.

The converter reports these limitations rather than claiming lossless PDF round-tripping.

## Verification

GitHub Actions validation is pending for the commit that includes the full PDF workflow. This stage is not marked CI-verified until the complete supported Python matrix and packaging/browser/desktop jobs finish successfully.
