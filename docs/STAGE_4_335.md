## Stage 4.335 — clean orphaned Android SAF handoff files on process startup

- Remove stale top-level cache files owned by the SAF folder-import and batch-output handoff when the Android Flutter engine is first configured after process start.
- Restrict cleanup to regular files using the dedicated `einkxt-folder-` and `einkxt-output-` prefixes; preserve unrelated cache files, directories and nested contents.
- Guard startup cleanup with a process-wide synchronized one-time gate so Activity/FlutterEngine reconfiguration cannot delete a handoff created later in the same process.
- Keep cleanup best-effort so an inaccessible cache entry cannot prevent the Android application from starting.
- Add framework-independent Kotlin/JVM tests for owned-file deletion, preservation of unrelated files/directories and missing/non-directory cache roots, plus Python source-contract checks for the startup gate and cleanup policy.
- Replace deprecated Kotlin `createTempDir` usage in the new JVM test with `kotlin.io.path.createTempDirectory` to keep current Kotlin compiler diagnostics clean.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.253, Stage 4.335 / Android build 4335; refresh audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit, Android JVM/APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.
