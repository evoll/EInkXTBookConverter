## Stage 4.127 — strict conformance report count typing

- Require top-level conformance counters (`total`, `scanned`, `passed_scanned`, `failed`, and `skipped`) to be non-negative integers and explicitly reject booleans.
- Add a regression test for JSON boolean values masquerading as integer counts.
- Package/runtime/README version: 0.4.89.

Validation: code and test committed; CI execution is pending.