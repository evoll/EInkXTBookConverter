# Stage 4.53 — Cross-platform desktop packaging

## Delivered

- Qt desktop dependencies are optional; headless CLI and web server installations do not require PySide6.
- PyInstaller builds a standalone desktop application for Windows, Linux and macOS.
- The packaged application supports a noninteractive smoke mode that verifies Qt startup, the main window title and conversion controls.
- Wheel and source distribution audits ensure the web static assets and console entry points are packaged.
- CI retains source checkpoints and platform bundles as artifacts.
- Tag-driven release automation checks that the tag matches the package version, builds each platform bundle, creates a source ZIP and SHA-256 checksums, and publishes a GitHub Release.
- GitHub Actions use current Node 24-compatible action releases.

## Verification

Full GitHub Actions run `46327784566` completed successfully for commit `245a4934b96e05310814b174a84a6180ebb4c170`:

- 312 Python tests passed, 2 skipped
- Browser integration and pinned CommonMark/GFM conformance/report audit passed
- Desktop UI and web API smoke tests passed
- Wheel and source distribution audit/install passed
- Windows, Linux and macOS standalone bundles built and launched in smoke mode
- Source checkpoint and platform build artifacts uploaded

This milestone covers packaging and release automation. Native format coverage and the Stage 4.52 semantic-preservation audit remain separate release-readiness work.
