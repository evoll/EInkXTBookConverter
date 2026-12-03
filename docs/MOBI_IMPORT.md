# Native MOBI 6 import scope

Stage 3.4 reads the Palm database record directory, PalmDOC header, MOBI header, text records and supported EXTH metadata. It decodes compression type 1 (raw text) and type 2 (PalmDOC compression). Supported text encodings are UTF-8, Windows-1252 and Shift-JIS.

The text is parsed as HTML-like markup and mapped to `ContentNode`. Conversion to FB2/EPUB uses the existing native export pipeline.

Not supported: DRM/encryption, KF8/AZW3, MOBI record-indexed images/cover, embedded fonts, and complete handling of proprietary MOBI markup/navigation. In such cases the importer fails clearly or records a diagnostic; use the optional Calibre backend when suitable.
