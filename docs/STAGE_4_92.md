# Stage 4.92 — browser AZW8/KF8 output

## Scope
Expose the existing native KF8 writer as AZW8 output in the GitHub Pages browser converter. AZW8 and AZW3 use the same KF8 payload writer; the selected extension remains distinct.

## Changes
- Enable browser output policy route ID 8 in the WebAssembly source policy.
- Add AZW8 to the output selector and local conversion dispatch.
- Add TXT → AZW8 → FB2 browser integration coverage.
- Keep KFX (output route ID 10) disabled. KFX is a distinct format and must not be emitted as KF8 under a KFX extension.
- Package version advanced to 0.4.55.

## Validation
CI validation pending. Stage is not considered complete until browser integration, Python tests, packaging, platform builds and Pages deployment succeed.
