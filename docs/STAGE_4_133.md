# Stage 4.133 — strict ZIP end-of-directory handling

## Changes

- Search backwards for an EOCD candidate whose comment length reaches exactly the end of the input.
- This prevents a signature-like byte sequence inside a valid ZIP comment from being mistaken for the actual EOCD.
- Reject archives containing trailing data beyond the EOCD and its declared comment.
- Add browser integration fixtures for a valid comment containing an EOCD signature and for an archive with appended trailing bytes.

## Validation

GitHub Actions validation pending.

## Version

Package version: `0.4.95`.
