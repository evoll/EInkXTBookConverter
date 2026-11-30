# Stage 4.77 — native DRM-free KFX adapter

## Engine and licensing
- Uses the published `ebook-rs` 0.20.x Python extension for KFX/KF10 parsing and generation.
- `ebook-rs` is MIT-licensed; EInkXT does not copy or modify its source. Its license and attribution are included in the repository and desktop bundle.
- The extension is installed by the desktop and web extras; CLI-only installs can use `.[kfx]`.

## Conversion
- KFX import: parse the KFX container, export an EPUB 3 byte buffer from ebook-rs, and feed it through the existing native EPUB importer.
- KFX export: export the EInkXT BookDocument to native EPUB 3, open it with ebook-rs, and write KFX bytes.
- Validate the CONT signature and 512 MiB input/output safety limits.
- Dispatch `.azw8` input by container magic: KFX CONT or KF8/AZW3 PalmDB.
- Add native KFX options to desktop and web; Calibre-specific KFX IDs remain separate.

## Regression tests
- KFX export/import round-trip of metadata and multiple chapters.
- AZW8 magic routing.
- KFX rejection of non-CONT input.
- Web API native KFX output and re-import.

## Limitations
DRM-protected files are not decrypted. KFX-ZIP packages, Kindle in Motion, notebook/specialized variants, and unknown future KFX fragment features are not claimed as supported.
