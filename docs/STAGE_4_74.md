# Stage 4.74 — native MOBI6 export

## Implementation
- Writes unencrypted MOBI6 with UTF-8 and uncompressed PalmDOC text records.
- Builds PalmDB record directory and MOBI header fields.
- Writes common EXTH metadata (authors, publisher, description, identifiers, subjects, date, title, language).
- Adds recognized image resources and maps image references to Palm record indexes.
- Preserves cover bytes and EXTH 201 cover offset.
- Native conversion engine accepts `.mobi` as an output and re-imports the result to validate it.

## Regression tests
- Metadata, text, image and cover round-trip.
- PalmDB signature and MOBI6 version header.
- Native TXT-to-MOBI conversion pipeline.

## Scope
This is a MOBI6 writer. It does not create KF8/AZW3 or KFX output and does not bypass DRM.
