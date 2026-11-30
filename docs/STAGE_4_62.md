# Stage 4.62 — native HUFF/CDIC text decompression

## Implementation
- Added a clean-room HUFF/CDIC decoder for PalmDOC compression code 17480.
- Validates HUFF table bounds, CDIC phrase offsets, dictionary count, and code-to-phrase references.
- Caps dictionary storage at 16 MiB, nested phrase output at 64 KiB, phrase recursion at 32 levels, and text output at the caller's declared limit.
- Integrates with native MOBI6 import and decodes records incrementally.

## Regression coverage
- Synthetic HUFF table and CDIC dictionary with two canonical one-bit codes.
- End-to-end PalmDB/MOBI6 file with HUFF/CDIC-compressed XHTML.

## Scope
This supports HUFF/CDIC text in the existing MOBI6 reader. KF8/AZW3 requires separate skeleton/fragment and flow reconstruction; KFX and DRM remain unsupported.
