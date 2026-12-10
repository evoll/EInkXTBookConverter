## Stage 4.328 — validate Android native API response filenames

- Decode RFC 5987 response filenames defensively; malformed percent-encoding falls back to a safe source-derived filename instead of aborting conversion.
- Reject response filenames containing path separators, control/format characters, platform-reserved filename characters, reserved device names, empty or dot-only stems, and excessive lengths.
- Require the server-provided filename extension to match the selected output format, including compound extensions such as `.fb2.zip` and `.kepub.epub`.
- Derive the output MIME type from the selected output format rather than trusting an unverified server response header before creating a document through Android SAF.
- Add Flutter regression coverage for traversal attempts, mismatched extensions, malformed RFC 5987 values, Unicode filenames, compound extensions and MIME spoofing, plus Python source-contract checks.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.246, Stage 4.328 / Android build 4328; refresh every audited browser cache key and retain GitHub Pages KFX disabled.
- Automated Python, Flutter/Android, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

