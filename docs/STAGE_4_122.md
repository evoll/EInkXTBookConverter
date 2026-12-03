## Stage 4.122 — Python-version audit YAML coverage and regression tests

- Extend the shared Python pin audit to inspect both `.yml` and `.yaml` workflow files.
- Add focused regression tests for shared `.python-version` use, hard-coded pins in either YAML extension, and setup-python steps that bypass the shared version file.
- Bump package/runtime/README version to 0.4.84 and add the stage to the project history.

Validation: regression tests are added and await the repository CI run.