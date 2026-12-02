"""Keep the package and README development version in sync."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_package_version_matches_readme_and_runtime() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project_version = project["project"]["version"]
    runtime = (ROOT / "src" / "einkxt_book_converter" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__ = "([^"]+)"$', runtime, re.MULTILINE)
    assert match is not None
    assert match.group(1) == project_version

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    status = re.search(
        r"Project status: active development, version ([0-9]+\.[0-9]+\.[0-9]+) "
        r"\(Stages [^)]+\)\.",
        readme,
    )
    assert status is not None
    assert status.group(1) == project_version

    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog.startswith("## Stage 4.146 — ")
    assert f"Package version {project_version}" in changelog[:1200]

    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    assert roadmap.startswith("## Stage 4.146 ")
    assert f"version {project_version}" in roadmap[:800]
