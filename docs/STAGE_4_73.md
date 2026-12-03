# Stage 4.73 — preserve KF8 multi-body structure and harden output

## Changes
- Creates a distinct skeleton/fragment pair for each source body and preserves body/spine count.
- Maps NCX targets to the body index represented by the fragment identifier.
- Splits decompressed KF8 text into 4096-byte PalmDOC records and computes all subsequent record indexes dynamically.
- Validates recognized image signatures; adds a cover image to the resource list if it is not already present.
- Rejects references to local non-image resources that this basic writer cannot package instead of silently generating broken links.
- Enforces a complete 256 MiB output limit and writes PalmDB record attributes and 24-bit unique IDs in their correct fields.

## Regression tests
- Two source bodies survive export/import.
- Text larger than one PalmDOC record is reconstructed exactly.
- NCX entries map to their correct body indexes.
- Unsupported referenced local resource fails explicitly.
