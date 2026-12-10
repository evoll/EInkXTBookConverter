## Stage 4.332 — bound Android SAF collision filenames

- Keep collision-generated output names within the same 180 UTF-16-unit SAF filename limit as the original sanitized name; suffixes no longer push long filenames beyond the policy bound.
- Preserve recognized compound ebook extensions (.kepub.epub, .fb2.zip, .fb3.zip) when adding collision suffixes, so the resulting document keeps the correct extension-derived MIME type.
- Truncate collision stems by Unicode code point, never splitting a surrogate pair, and keep the suffix before the original extension.
- Add framework-free JVM regression tests for long simple and compound extensions, canonical MIME types and supplementary Unicode characters; extend Python source-contract coverage for the production collision path.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.250, Stage 4.332 / Android build 4332; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, JVM unit, Flutter analysis/unit, Android APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

