## Stage 4.126 — Markdown conformance report audit reconciliation

- Require the report's three fixture identities to be exactly CommonMark, GFM core, and GFM extensions, with no duplicate suite names.
- Require the three result suite identities to match those expected upstream suites.
- Reconcile the top-level `skipped` count with the sum of per-suite skipped cases; previously this total was omitted from top-level consistency checks.
- Add regression tests for tampered skipped totals and duplicate fixture/result identities.
- Package/runtime/README version: 0.4.88.

Validation: code and tests committed; CI execution is pending.