## Stage 4.121 — package and README version consistency guard

A regression test now parses the package version from `pyproject.toml`, compares it with the runtime package `__version__`, and verifies that the README development-status line reports the same version. This guards against the version/status mismatch discovered while updating the browser support summary.

Package version: 0.4.83.
