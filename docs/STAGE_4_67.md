# Stage 4.67 — correct PalmDOC header field offsets

The PalmDOC header is not a packed `>HHIHH` structure. The importer now reads each field at its defined offset:
- compression: 16-bit at 0
- text length: 32-bit at 4
- text record count: 16-bit at 8
- record size: 16-bit at 10
- encryption: 16-bit at 12

MOBI and KF8 synthetic fixtures were corrected to match the real format layout. This fixes declared-text bounds and DRM detection against actual files.
