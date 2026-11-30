# Stage 4.79 — correct MOBI/KF8 record-0 field offsets

The PalmDOC/MOBI record-0 layout defines the full-title offset at 0x54, title length at 0x58, first image record at 0x6C and EXTH flags at 0x80. The importer previously read these fields from a 16-byte-shifted MOBI-header slice, and the MOBI writer wrote them 16 bytes late.

## Changes
- MOBI6 importer reads title and EXTH fields from record 0 and extracts image resources from the correct first-image index.
- MOBI6 exporter writes title, image-start and EXTH flags to the correct record-0 offsets.
- KF8 exporter writes title offset and length at record-0 offsets 0x54/0x58.
- Corrected synthetic MOBI EXTH and image-index fixtures.

## Regression tests
- Header title is decoded without EXTH metadata.
- MOBI export raw bytes point to the title, set EXTH flags, and set a valid image start.
- KF8 export raw bytes point to the title and contain EXTH/resource header fields.
