"""Audit that CI, Docker and package metadata agree on the project Python version."""
from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    version = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit(f"Invalid .python-version value: {version!r}")

    project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    if not re.search(rf'requires-python\s*=\s*">={re.escape(version)}"', project):
        raise SystemExit(f"pyproject.toml must require Python >= {version}")

    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    if not re.search(rf"^FROM\s+python:{re.escape(version)}(?:-|\s|$)", dockerfile, re.MULTILINE):
        raise SystemExit(f"Dockerfile must use Python {version}")

    workflow_dir = ROOT / ".github" / "workflows"
    setup_count = 0
    total_setup_count = 0
    for workflow in sorted((*workflow_dir.glob("*.yml"), *workflow_dir.glob("*.yaml"))):
        text = workflow.read_text(encoding="utf-8")
        total_setup_count += len(re.findall(
            r"^\s*-\s*uses:\s*actions/setup-python@", text, re.MULTILINE
        ))
        setup_count += len(re.findall(
            r"uses:\s*actions/setup-python@[^\n]+\n\s+with:\n\s+python-version-file:\s*\.python-version",
            text,
        ))
        if re.search(r"python-version:\s*['\"]?\d+\.\d+", text):
            raise SystemExit(f"{workflow.relative_to(ROOT)} contains a hard-coded Python version")
    if total_setup_count == 0:
        raise SystemExit("No setup-python steps found in CI/release workflows")
    if setup_count != total_setup_count:
        raise SystemExit(f"Only {setup_count}/{total_setup_count} setup-python steps use .python-version")

    print(f"Python version is consistent across package metadata, Docker and {setup_count} CI/release setup steps: {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
