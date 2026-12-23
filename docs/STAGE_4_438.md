# Stage 4.438 — apply reader screen bounds across Desktop and Web

- Use each built-in reader profile's width and height limits in native image processing, Desktop conversion and preview, and browser-local Web conversion.
- Retain square bounds for explicit custom maximum-side settings; manual Desktop edits now mark the profile Custom.
- Synchronize package version 0.4.438, web stage 4.438 and Android build 4438.

## Validation

- Passed: Python unit tests, browser integration, web/package smoke checks, EPUBCheck, version audit, Desktop smoke, Linux x64/ARM64 and Windows bundles.
- Passed: Android analyzer and conversion tests, EPUBCheck, ARM32/ARM64/universal APK builds, certificate verification and emulator install/launch smoke.
- macOS bundle runners remain outside this stage's validation gate.
