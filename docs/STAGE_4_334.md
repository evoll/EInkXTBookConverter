## Stage 4.334 — bound Android SAF folder-cache ingestion by the remaining Flutter queue

- Move the Dart-side SAF cache handoff into a dedicated, testable `FolderImportService`.
- Preflight each imported cache file's supported extension, reported size, duplicate key, remaining aggregate queue bytes and remaining queue slots before reading it into memory.
- Replace unbounded `File.readAsBytes()` calls with chunked reads that enforce the smaller of the per-file and remaining queue byte ceilings while the stream is consumed.
- Preserve the existing 128 MiB per-book, 256 MiB aggregate queue and 1,000-book limits; account for books already queued before importing another folder.
- Delete every handed-off cache file on success, duplicate/unsupported/oversized skips and read failures; surface aggregate skip/failure counts in the Android UI.
- Add Flutter unit tests for queue-budget preflight, duplicate suppression, unsupported files, missing cache entries, per-file limits, empty files and cache cleanup, plus Python source-contract checks.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.252, Stage 4.334 / Android build 4334; refresh browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit, Android JVM/APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Pin the Qt Desktop smoke job to Ubuntu 24.04 so the required EGL runtime package remains available during the rolling `ubuntu-latest` image migration.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

