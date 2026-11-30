# Stage 4.70 — native basic KF8/AZW3 export

## Writer
- Builds standalone PalmDB/KF8 records for a single primary XHTML flow.
- Writes FDST, SKEL, FRAG, INDX/TAGX/CNCX and NCX navigation records.
- Emits EXTH metadata, title fields, cover offset, and recognized image records.
- Native conversion routes `.azw3` and `.azw8` destinations to the writer and validates the output through the native importer.

## Regression
Round-trip test verifies title, author, identifier, chapter heading/NCX, cover, image and body text.

## Scope
This is a basic standalone KF8 writer, not full Kindle output fidelity. It does not emit embedded fonts, DRM, KFX or combo files.
