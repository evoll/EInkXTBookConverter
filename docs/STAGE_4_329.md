## Stage 4.329 — harden Android SAF output names and MIME types

- Sanitize every output filename at the native Android Storage Access Framework boundary, including filenames produced by local/offline conversion and method-channel callers.
- Replace path separators, platform-reserved filename characters, ISO controls and Unicode formatting/bidirectional controls; trim trailing dots/spaces, protect reserved Windows device names, and bound the result without splitting Unicode surrogate pairs.
- Derive the SAF document MIME type from the sanitized filename extension inside Android rather than trusting a MIME string supplied over the Flutter method channel.
- Preserve compound EPUB/KEPUB and FB2/FB3 ZIP extensions, plain FB3 packages and the FBZ alias and map supported document formats to their canonical MIME types; unknown formats use `application/octet-stream`.
- Add Python source-contract regression tests for sanitization order, path/control/format filtering, reserved names, Unicode-safe length bounds, extension-based MIME selection and rejection of the caller-provided MIME field.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.247, Stage 4.329 / Android build 4329; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit tests, Android APK/emulator smoke, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

