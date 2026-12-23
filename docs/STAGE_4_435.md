# Stage 4.435 — validate Android EPUB exports

- Generate representative EPUB 2, EPUB 3 and KEPUB packages through the offline Flutter conversion service, including prose and ordered lists.
- Validate Android-generated packages with hash-pinned official EPUBCheck 5.4.0 in Android CI.
- Keep prose beginning with words or numbers as paragraphs unless a list marker has its required period.
- Serialize EPUB 2 ordered-list markers without XHTML 1.1-forbidden `type`, `start` or `value` attributes.
- Remove a redundant stylesheet link attribute rejected by EPUB 2's XHTML 1.1 DTD.
- Synchronize package version 0.4.435, web stage 4.435 and Android build 4435.

## Validation

- Android Flutter CI: conversion, analysis, EPUBCheck and APK build jobs are required for completion.
- Cross-platform audit: the marker-based fallback is confined to Flutter's EPUB text reconstruction. Native/Desktop and browser importers retain semantic HTML/EPUB list nodes, so the same bare-token regression does not apply there.
