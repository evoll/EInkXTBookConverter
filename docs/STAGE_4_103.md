# Stage 4.103 — opt-in automatic unique EPUB resource repair

## Scope
Connect the existing conservative resource-repair engine to the conversion
settings without applying ambiguous filename matches.

## Changes
- Add the opt-in repair_resources conversion setting to Desktop and GitHub
  Pages advanced settings; persist it in QSettings/localStorage.
- Native conversion now gathers repair suggestions and applies only unique
  basename matches to CSS and content resource references.
- Ambiguous and unresolved suggestions remain unchanged and are recorded in
  diagnostics.
- Browser conversion runs its local EPUB audit and applies unique repairs
  before importing the EPUB; ambiguous references remain untouched.
- Add native and browser regression coverage for unique versus ambiguous
  candidates.

## Validation
Changes and regression tests are committed. The connected GitHub status and
workflow-run endpoints have not returned a result for the latest commits;
test/CI success is not claimed.
