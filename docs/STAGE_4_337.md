## Stage 4.337 — confine Android SAF cache cleanup to owned files

- Treat native folder-import cache paths as untrusted method-channel input before any file read or deletion.
- Obtain the canonical Android app cache root through the native directory channel and require every handoff path to resolve to a regular file directly inside that root.
- Restrict cleanup and ingestion to the exact native handoff filename pattern `einkxt-folder-<monotonic-id>-<file-index>.bin`; reject paths outside the cache, symlinks, directories and unrelated cache files without deleting them.
- Preserve Stage 4.336 cleanup for malformed display-name metadata only after the referenced cache file passes the ownership/path checks.
- Add Flutter regression coverage proving valid malformed handoffs are removed while outside-cache and unrelated files are preserved; add Python source-contract coverage for canonical-root acquisition and path validation.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.255, Stage 4.337 / Android build 4337; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit, Android JVM/APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

