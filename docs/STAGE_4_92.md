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
Validation passed: Python tests, browser integration, WASM format policy, web smoke, package smoke, release archive audit, Python-version audit, Markdown conformance, desktop smoke, Linux x64/ARM64, Windows x64, macOS x64/ARM64 bundles. GitHub Pages build and deployment succeeded. Workflow run 46601230289 completed successfully; Pages run 46601230333 deployed successfully.
