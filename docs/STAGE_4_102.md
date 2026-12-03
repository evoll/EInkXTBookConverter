# Stage 4.102 — restore extended conversion settings

## Scope
Restore the previously specified advanced conversion controls that had become
partially hidden or disconnected between the desktop and GitHub Pages editions.

## Changes
- Desktop: restore named presets (Balanced, X4 Classic, X4 Pro, CrossPoint,
  Archive, Compact), optional Calibre and native-first Auto backend choices,
  persisted cleanup/backend values, TXT paragraph detection and PDF page size.
- GitHub Pages: restore the advanced settings panel for device profile,
  raster image optimization, grayscale, maximum image side, JPEG quality,
  heading-based chapter splitting, TXT paragraph detection/line handling and
  PDF page size. Settings persist in localStorage and are passed to the local
  browser converter.
- Browser image optimization currently processes PNG/JPEG resources, preserves
  PNG output for PNG inputs and skips formats it cannot safely re-encode.
- Browser chapter splitting uses existing top-level headings; it does not
  invent chapter boundaries or split inside a paragraph.
- Native TXT import and CLI now support paragraph detection modes:
  auto/blank-lines, single-line and none.
- Native and browser PDF writers accept A4, A5, A6, US Letter and US Legal.
- Corrected X4 Pro and CrossPoint preset image bounds to 800 px, matching
  their device profiles.

## Validation
Added regression coverage for TXT paragraph detection, PDF page-size option
validation, native PDF MediaBox geometry, browser PDF geometry and browser
chapter splitting. GitHub Actions status has not yet been returned for the
latest commits; test/CI success is not claimed.
