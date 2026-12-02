# Stage 4.146 — package version and release-status consistency

## Problem

The Stage 4.145 changelog declared version 0.4.107, while the package metadata, runtime version and README remained at 0.4.106. The existing consistency test checked only package/runtime/README and did not verify that the newest stage records agreed.

## Changes

- Synchronize `pyproject.toml`, `src/einkxt_book_converter/__init__.py`, README, CHANGELOG and ROADMAP to package version 0.4.108.
- Add a regression assertion that the newest CHANGELOG and ROADMAP entries match the package version and Stage 4.146.
- Update Stage 4.145 documentation with the verified CI result.

## Validation

Full GitHub Actions validation pending.
