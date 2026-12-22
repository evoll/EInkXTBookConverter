# Stage 4.435 — validate Android EPUB exports

- Generate representative EPUB 2, EPUB 3 and KEPUB packages through the offline Flutter conversion service.
- Validate Android-generated packages with hash-pinned official EPUBCheck 5.4.0 in Android CI.
- Remove a CSS link attribute rejected by EPUB 2's XHTML 1.1 DTD.
- Synchronize package version 0.4.435, web stage 4.435 and Android build 4435.

## Validation

- Android Flutter CI: conversion, analysis, EPUBCheck and APK build jobs are required for completion.
