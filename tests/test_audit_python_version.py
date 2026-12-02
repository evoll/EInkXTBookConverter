"""Regression tests for the shared Python version audit."""

from __future__ import annotations

from pathlib import Path

import pytest
from importlib.util import module_from_spec, spec_from_file_location

AUDIT_PATH = Path(__file__).resolve().parents[1] / "tools" / "audit_python_version.py"
AUDIT_SPEC = spec_from_file_location("audit_python_version_under_test", AUDIT_PATH)
assert AUDIT_SPEC is not None and AUDIT_SPEC.loader is not None
audit = module_from_spec(AUDIT_SPEC)
AUDIT_SPEC.loader.exec_module(audit)


def _write_project(root: Path, *, workflow_name: str = "ci.yml", workflow: str | None = None) -> None:
    (root / ".github" / "workflows").mkdir(parents=True)
    (root / ".python-version").write_text("3.15.2\n", encoding="utf-8")
    (root / "pyproject.toml").write_text(
        '[project]\nrequires-python = ">=3.15.2"\n', encoding="utf-8"
    )
    (root / "Dockerfile").write_text("FROM python:3.15.2-slim\n", encoding="utf-8")
    (root / ".github" / "workflows" / workflow_name).write_text(
        workflow
        if workflow is not None
        else (
            "jobs:\n  build:\n    steps:\n"
            "      - uses: actions/setup-python@v7\n"
            "        with:\n          python-version-file: .python-version\n"
        ),
        encoding="utf-8",
    )


def test_audit_accepts_shared_version_file_in_yaml_workflow(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_project(tmp_path, workflow_name="ci.yaml")
    monkeypatch.setattr(audit, "ROOT", tmp_path)

    assert audit.main() == 0
    assert "1 CI/release setup steps: 3.15.2" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("filename", "workflow"),
    [
        (
            "ci.yml",
            "jobs:\n  build:\n    steps:\n"
            "      - uses: actions/setup-python@v7\n"
            "        with:\n          python-version: '3.15'\n",
        ),
        (
            "ci.yaml",
            "jobs:\n  build:\n    steps:\n"
            "      - uses: actions/setup-python@v7\n"
            "        with:\n          python-version: 3.15\n",
        ),
    ],
)
def test_audit_rejects_hardcoded_python_version_in_yml_and_yaml(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    filename: str,
    workflow: str,
) -> None:
    _write_project(tmp_path, workflow_name=filename, workflow=workflow)
    monkeypatch.setattr(audit, "ROOT", tmp_path)

    with pytest.raises(SystemExit, match="hard-coded Python version"):
        audit.main()


def test_audit_rejects_setup_python_without_shared_version_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_project(
        tmp_path,
        workflow="jobs:\n  build:\n    steps:\n"
        "      - uses: actions/setup-python@v7\n"
        "        with:\n          python-version: '${{ matrix.python }}'\n",
    )
    monkeypatch.setattr(audit, "ROOT", tmp_path)

    with pytest.raises(SystemExit, match="Only 0/1 setup-python steps use"):
        audit.main()


def test_audit_rejects_workflows_without_setup_python(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write_project(tmp_path, workflow="jobs:\n  build:\n    steps:\n      - run: echo build\n")
    monkeypatch.setattr(audit, "ROOT", tmp_path)

    with pytest.raises(SystemExit, match="No setup-python steps found"):
        audit.main()
