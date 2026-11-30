# Stage 4.76 — expose native outputs in web converter

## Changes
- Added native MOBI6, AZW3, AZW8 and reflowed PDF outputs to the web API format catalog.
- Updated web output choices to show native outputs and separate optional Calibre routes.
- Client selects `backend=native` for native output IDs and `backend=calibre` for Calibre-specific IDs.
- Updated fallback download extension mapping for Calibre option IDs.

## Regression tests
The web API converts a TXT upload to AZW3, AZW8, MOBI6 and PDF using the native backend and re-imports each result to verify that the source text remains present.
