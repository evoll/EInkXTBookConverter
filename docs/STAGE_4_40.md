# Stage 4.40 — Markdown conformance diagnostics

## CI evidence reviewed

Source: uploaded GitHub Actions logs for workflow run `46285185416` (2026-11-29).

Pinned upstream sources:
- CommonMark spec tag `0.31.2`, resolved commit `9103e341a973013013bb1a80e13567007c5cef6f`.
- cmark-gfm tag `0.29.0.gfm.13`, resolved commit `587a12bb54d95ac37241377e6ddc93ea0e45439b`.

Results:
- CommonMark: 652/652 passed, 0 failed.
- GFM core: 641/670 passed, 29 failed.
- GFM extensions: 17/30 passed, 13 failed.
- Combined: 1310/1352 passed, 42 failed.

The log printed only 20 GFM core failure details, so 9 core diffs were omitted by the previous runner default. All 13 GFM extension failures were printed. Therefore, the logs establish the counts and provide 33 of the 42 failure examples, but they are not a complete diagnostic report.

## Changes

- Changed `tools/run_markdown_conformance.py` default `--max-failures` from 20 to 0 (unlimited).
- Added a CLI regression test confirming all failure details are included by default.
- Bumped package version to `0.4.40`.
- Updated project status and roadmap.

## CI status observed in supplied logs

- Python test job: 222 passed, 2 skipped.
- Browser integration: 1 passed.
- Conformance job: runner exited 1 because 42 cases failed; provenance audit validated the report and also exited 1 because conformance status was failed/incomplete. The report artifact was uploaded successfully.
- Pages deployment: failed separately because the repository Pages site was not found/enabled/configured for GitHub Actions.

## Scope and limitation

This stage does not claim GFM conformance and does not change Markdown parsing behavior. Some visible mismatches concern raw HTML/tagfilter, task-list markup, footnotes, autolink destination normalization, table alignment serialization, and emphasis edge cases. These must be evaluated against the intended output and security policy. The complete 42-case report should be generated in the next CI run before parser changes.

## Next

Stage 4.41: rerun CI with the new unlimited failure-detail default, classify all 42 mismatches, then implement only confirmed parser defects with focused regression tests.
