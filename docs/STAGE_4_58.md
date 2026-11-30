# Stage 4.58 — bounded MOBI6/PalmDOC decompression

## Problem
The native MOBI6 importer joined all text records before truncating to the PalmDOC header's declared text length. For compressed records, decoding also expanded the complete record before the declared length was applied. A malformed file could therefore cause unnecessary, attacker-controlled memory expansion.

## Implementation
- Added an optional strict output ceiling to the PalmDOC decoder.
- Enforced the ceiling during literal runs, back-reference copies and ordinary-byte output.
- Decode text records incrementally and stop when the declared text length is reached.
- For PalmDOC compression, each record is decoded with the remaining output budget. Exceeding it raises a controlled `MobiImportError`.

## Regression coverage
- Direct PalmDOC output-ceiling test.
- Malformed MOBI6 fixture whose PalmDOC expansion exceeds the declared text length.

## Scope
This hardens only the existing unencrypted MOBI6/PalmDOC importer. It does not implement KF8/AZW3, KFX, DRM, or embedded font reconstruction.
