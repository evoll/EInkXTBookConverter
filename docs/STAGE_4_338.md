## Stage 4.338 — reject truncated Android SAF folder-cache reads

- Treat the native handoff file length observed before streaming as an integrity boundary: a cache file that shrinks or otherwise yields fewer bytes during the read is rejected instead of being queued as a silently truncated ebook.
- Preserve the existing incremental upper-bound check for cache files that grow while being read; successful imports must now match the original reported byte length exactly.
- Keep per-file and aggregate queue limits, canonical app-cache ownership checks, supported-extension filtering, duplicate detection and unconditional cleanup of validated handoff files.
- Add a deterministic Flutter regression test for a file changing between the size check and the stream read, proving that no partial book is queued and the temporary handoff is removed; add a Python source-contract guard.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.256, Stage 4.338 / Android build 4338; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter analysis/unit, Android JVM/APK/emulator, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.

