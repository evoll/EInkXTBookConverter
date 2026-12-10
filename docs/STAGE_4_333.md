## Stage 4.333 — close Android SAF output streams on every failure path

- Move the SAF destination copy into a framework-independent Kotlin writer that opens the provider output stream before opening the validated cache source and immediately scopes the destination with `use`.
- Ensure a source-open failure (including a cache file disappearing between validation and copy) closes the already-open provider stream before the existing partial-document cleanup runs.
- Preserve the 256 MiB cache-file bound, 64 KiB streaming copy buffer, provider-specific output mode, unique-name allocation and best-effort deletion of partially written documents.
- Add JVM tests for successful byte-for-byte copying and output-stream closure, plus a missing-source regression proving the provider stream is closed when source opening throws; add a Python source-contract guard for resource acquisition order.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.251, Stage 4.333 / Android build 4333; refresh audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, JVM unit, Flutter analysis/unit, Android APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

