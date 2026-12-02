# Stage 4.150 — ambiguous fragment target detection

## Changes
- Report local links that resolve to duplicated IDs as ambiguous instead of treating the target as safely resolved.
- Exclude duplicated IDs from repair suggestions.
- Reject approved fragment repairs that target duplicated IDs while still permitting unique targets in a document containing unrelated duplicates.
- Add regression tests for ambiguity reporting, suggestion filtering and repair validation.
- Package version 0.4.110; development checkpoint Stage 4.150.

## Validation
Initial CI found two pre-existing test expectations that treated duplicate IDs as repair suggestions and a fixture missing an ambiguous link. Tests were updated to assert the safer policy; validation rerun pending.
