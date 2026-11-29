# Stage 4.39 — Markdown conformance report audit

## Scope

Add a deterministic validation step for the pinned upstream Markdown report
created by the Stage 4.38 CI runner. This validates report provenance and
internal accounting; it does not rerun the upstream fixtures or claim parser
conformance.

## Changes

- Added `tools/audit_markdown_conformance_report.py`.
- Requires report schema v2, normalizer and three fixture fingerprints,
  SHA-256 values, sizes, and full hexadecimal Git revisions for both pinned
  upstream repositories.
- Validates suite counts, failure detail shape, and top-level totals against
  the per-suite totals.
- Emits a report SHA-256 and a machine-readable audit summary.
- CI runs the audit even if the conformance runner reports failures and uploads
  both the raw report and audit summary.
- Added valid/invalid report regression tests.

## Validation

Local test and archive validation results are recorded in the Stage 4.39
handoff. The upstream report itself was not available in the local archive;
therefore no CommonMark/GFM conformance counts or compatibility claims are made.

## Next

Obtain the CI artifact, confirm the audited upstream revisions and fixture
fingerprints, and inspect the actual failure sections before modifying parser
behavior.
