# Stage 4.437 — enforce Android reader profile dimensions

- Carry each built-in reader profile's width and height limits through offline Android image conversion and local image preview.
- Preserve a square maximum-side limit for the custom profile.
- Synchronize package version 0.4.437, web stage 4.437 and Android build 4437.

## Validation

- GitHub Actions validation passed: Python tests, browser integration, EPUBCheck, web smoke, Desktop smoke, Linux x64/ARM64 and Windows builds.
- Flutter analysis and conversion tests passed; all Android APK variants, EPUBCheck and Android SAF JVM checks passed.
