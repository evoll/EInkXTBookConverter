# Stage 4.433 — Kobo spans in Android KEPUB exports

- Add Kobo `koboSpan` reading-location markers to text in Flutter/Android KEPUB output, with stable chapter-local identifiers and chunks capped near 500 Unicode code points.
- Preserve mixed text order around image and link markers; ordinary EPUB and EPUB 2 output remain unchanged.
- Synchronize package version 0.4.433, web stage 4.433 and Android build 4433.

## Validation

- Flutter and Android CI validation pending.
- Python Desktop already emits Kobo spans for KEPUB output; its behavior is unchanged.
