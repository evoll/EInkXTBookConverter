## Stage 4.336 — clean malformed Android SAF folder handoffs

- Resolve each native folder-import cache path before validating its accompanying display-name metadata.
- If the native handoff contains a missing/invalid name but a valid cache path, count the entry as a read failure and still remove its temporary file in the existing `finally` cleanup path.
- Count entries with a missing or invalid cache path as read failures instead of silently dropping them.
- Preserve the existing supported-extension filter, per-book 128 MiB ceiling, aggregate 256 MiB queue budget, 1,000-book limit, bounded streaming reader and duplicate checks.
- Add Flutter regression coverage for malformed name/path metadata and prove that a cache file referenced by a malformed entry is removed; add Python source-contract coverage for the cleanup ordering.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.254, Stage 4.336 / Android build 4336; refresh audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit, Android JVM/APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

