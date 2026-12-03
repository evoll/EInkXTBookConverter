# Stage 4.66 — initial native standalone KF8/AZW3 XHTML reconstruction

## Implementation
- Reads standalone PalmDB/KF8 containers with bounded record-table validation.
- Decompresses the declared text records using uncompressed, PalmDOC, or HUFF/CDIC modes.
- Parses FDST flow boundaries and bounded INDX/TAGX/CNCX skeleton/fragment indexes.
- Reconstructs primary XHTML sections by inserting fragment payloads into skeleton documents.
- Extracts recognized image records and resolves 1-based `kindle:embed` references.
- Routes `.azw3`, `.azw8`, and MOBI header version 8 to the native importer.

## Regression coverage
- Synthetic standalone KF8 book with one skeleton and one fragment.
- Version-8 MOBI extension dispatch.
- Native source routing for AZW3/AZW8.

## Limitations
This is not complete Kindle-format fidelity. MOBI/KF8 combo-file boundaries, full navigation, embedded fonts, all Kindle resource types, KFX and DRM are not supported.
