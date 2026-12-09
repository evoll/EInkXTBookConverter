## Stage 4.326 — fail closed on Android SAF provider query failures

- Treat a null child-document cursor as a provider enumeration failure instead of reporting an apparently successful empty folder import.
- Require a successful output-folder listing before selecting a collision-free output filename; never assume a folder is empty when its provider query failed.
- Keep provider exceptions visible to the existing folder-import/output-save error paths and preserve cursor cleanup with `use`.
- Add source-contract regression tests for both input traversal and output-name collision checks.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.244, Stage 4.326 / Android build 4326; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter/Android, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device SAF provider validation from Stages 4.313–4.315 remains open.

