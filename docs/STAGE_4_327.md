## Stage 4.327 — bound Android native API response bodies

- Bound Android native API JSON responses to 8 MiB and binary conversion/repair responses to a configurable 512 MiB default.
- Reject oversized responses using both Content-Length preflight checks and incremental streamed-byte accounting, including chunked responses without a declared length.
- Preserve the existing response idle timeout while preventing an untrusted or misconfigured server from growing the Android app's response buffer without limit.
- Add Dart regression coverage for oversized binary responses and extend Python source-contract checks for bounded readers.
- Synchronize Python/Desktop, Web, self-hosted API and Flutter/Android metadata to 0.4.245, Stage 4.327 / Android build 4327; refresh all audited browser cache keys and retain GitHub Pages KFX disabled.
- Automated Python, Flutter/Android, browser integration, Desktop bundle and GitHub Pages validation is required before merge.
- Physical-device Android SAF provider validation from Stages 4.313–4.315 remains open.
