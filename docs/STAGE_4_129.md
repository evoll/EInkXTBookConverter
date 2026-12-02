# Stage 4.129 — Python-version audit failure-path regression

## Finding

The Stage 4.128 workflow run exposed a regression from the earlier Python-version audit work: the audit raised a different message when zero setup-python steps used the shared version file, while the existing regression test expected the standard mismatch diagnostic. The test suite reported 425 passed, 1 skipped, and 1 failed.

## Correction

- Preserve the `Only X/Y setup-python steps use .python-version` diagnostic whenever setup-python steps exist but not all use the shared pin.
- Fail explicitly if no setup-python steps exist in the CI/release workflows.
- Add a test for workflows with no setup-python step.

## Validation

The failure was confirmed from GitHub Actions logs. The corrective commit has not yet completed CI validation.

## Version

Package version: `0.4.91`.
