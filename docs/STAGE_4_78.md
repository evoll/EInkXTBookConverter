# Stage 4.78 — import MOBI/KF8 combo files

## Implementation
- Parses EXTH record 121 from the legacy MOBI6 record-0 to locate the KF8 boundary.
- Requires a BOUNDARY record followed by a valid KF8 MOBI record-0 header.
- Falls back to a bounded scan for the BOUNDARY sentinel when EXTH 121 is absent or invalid.
- Slices records at the KF8 record-0 segment. KF8 record indexes are segment-relative, so no index rebasing is performed.
- `import_mobi` recognizes combo files and routes to the KF8 skeleton/fragment importer.

## Regression tests
- Synthetic hybrid PalmDB with legacy MOBI text, BOUNDARY, and standalone KF8 segment.
- Direct `import_kf8` on a combo file.
- `.mobi` import dispatch to KF8 content.
