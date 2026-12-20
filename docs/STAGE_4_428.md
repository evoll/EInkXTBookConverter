# Stage 4.428 — honor Android PDF OCR mode for text conversion

## Changes

- Extract selectable PDF text on-device and retain it when OCR is off or when auto mode finds at least 24 non-whitespace characters on a page.
- OCR only the pages selected by auto/all mode. Forward the selected mode to both PDF-to-book/document conversion and searchable PDF output.
- Keep the 1,000-page source and OCR bounds, 10-megapixel render limit and 16 Mi-character text limit.
- Synchronize package version 0.4.327, web stage 4.428 and Android build 4428.

## Validation

- `python tools/audit_web_version.py` and `git diff --check` passed.
- GitHub Actions passed the Python suite, browser integration, web/package smoke checks, Desktop bundle checks on Windows, Linux x64/ARM64 and macOS Intel/Apple Silicon, and Android analysis, Flutter/JVM tests, ARMv7/ARM64/universal APK builds, signature checks and emulator install/launch.
