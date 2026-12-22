# Stage 4.433 — Kobo spans in Android KEPUB exports

- Add Kobo `koboSpan` reading-location markers to text in Flutter/Android KEPUB output, with stable chapter-local identifiers and chunks capped near 500 Unicode code points.
- Preserve mixed text order around image and link markers; ordinary EPUB and EPUB 2 output remain unchanged.
- Synchronize package version 0.4.433, web stage 4.433 and Android build 4433.

## Validation

- `python tools/audit_web_version.py` and `git diff --check` pass locally.
- Python CI passed unit tests, browser integration, web/desktop smoke checks, package and version audits, and Linux, Windows, Intel macOS and Apple Silicon macOS desktop bundles.
- Flutter/Android CI passed Dart analysis, conversion and SAF policy tests, all Android APK builds and certificate checks, and universal APK installation and launch in the Android emulator.
- Python Desktop and browser-local Web already emitted Kobo spans for KEPUB output; their behavior is unchanged.
