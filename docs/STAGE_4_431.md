# Stage 4.431 — selectable browser-generated PDF text

## Changes

- Record each rendered text line and baseline while creating the existing raster PDF pages.
- Add an invisible PDF text layer to each unchanged raster page, embedding the bundled DejaVu Sans Unicode font.
- Package the pinned PDF engine and fonts for installed Web distributions and GitHub Pages.
- Synchronize package version 0.4.431, web stage 4.431 and Android build 4431.

## Validation

- Generated a browser PDF with English and Russian text and verified both strings are extractable with pypdf.
- `python tools/audit_web_version.py`, `node --check` for both edited browser modules and `git diff --check` pass.
- Final Python and Flutter Android GitHub Actions workflows passed for the merged PR.
