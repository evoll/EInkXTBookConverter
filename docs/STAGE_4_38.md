# Stage 4.38 — Pinned Markdown Conformance Provenance

## Scope

Make upstream CommonMark/GFM conformance reports traceable to the exact source
revisions from which their fixture JSON and HTML normalizer were generated.

## Changes

- Added repeatable `--source-revision NAME=REV` input to
  `tools/run_markdown_conformance.py`.
- Rejects malformed values and duplicate source names.
- Stores source revisions in `inputs.source_revisions`.
- Bumped JSON report schema to version 2. Existing fixture and normalizer
  SHA-256 fingerprints remain included.
- Updated CI to record `git rev-parse HEAD` for the pinned CommonMark and GFM
  checkouts.
- Added tests for report metadata and updated schema assertions.

## Validation status

- Python test suite: **218 passed**.
- `compileall` for `src`, `tools`, and `tests`: passed.

The upstream repositories could not be fetched in this local execution
environment: `git clone` failed because `github.com` DNS resolution was
unavailable. Therefore, no CommonMark/GFM conformance counts are reported and
no compatibility claim is made. The network-enabled CI job remains the source
of the actual conformance result.

## Next

Retrieve the CI artifact produced by the pinned conformance job, verify its
source revisions and fixture fingerprints, and classify the actual mismatch
sections before making parser changes.
