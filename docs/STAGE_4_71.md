# Stage 4.71 — expose native AZW3/AZW8 in desktop and analysis CLI

- Desktop output selector now exposes native AZW3 and AZW8 choices without requiring Calibre.
- Existing Calibre AZW3 output remains a separate optional backend option.
- CLI `--analyze` recognizes `.azw3` and `.azw8` and invokes the native KF8 importer.
- Regression tests cover the new desktop labels.
