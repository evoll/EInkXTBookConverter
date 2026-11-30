# Stage 4.69 — preserve KF8 navigation labels in EPUB output

- Reads the MOBI NCX index pointer, parses its INDX/TAGX entry records and CNCX label strings.
- Resolves NCX fragment IDs to reconstructed section bodies and inserts stable anchor spans.
- EPUB export prefers imported native KF8 TOC labels/targets over auto-generated heading navigation.
- Regression tests validate imported TOC metadata and the emitted EPUB 3 `nav.xhtml`.
