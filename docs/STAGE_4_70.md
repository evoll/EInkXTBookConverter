# Stage 4.70 — enforce declared MOBI/KF8 decoded text length

## Change
Both native MOBI6 and KF8 decoders now compare the actual decoded byte count with the PalmDOC header's declared text length. A short stream raises `MobiImportError` instead of proceeding with incomplete content.

## Regression coverage
- Truncated MOBI6 text record is rejected.
- KF8 text-length declaration larger than available decoded bytes is rejected.

This is a data-integrity guard: it prevents malformed or truncated input from silently becoming a seemingly successful conversion.
