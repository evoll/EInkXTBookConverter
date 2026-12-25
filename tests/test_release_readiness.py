import json
from pathlib import Path
import subprocess
import sys

import pytest

from tools.assess_release_readiness import REQUIRED, DEFERABLE, assess
from tools.create_candidate_manifest import candidate_manifest


def sample():
    manifest = candidate_manifest("0.4.539", "evoll/repo", "a" * 40, "123", "1")
    evidence = {"schema_version": 1, "version": manifest["version"], "commit": manifest["commit"],
                "checks": {key: {"status": "pending", "evidence": ""} for key in REQUIRED + DEFERABLE}}
    return manifest, evidence


def test_readiness_requires_evidence_and_preserves_deferred_p0():
    manifest, evidence = sample()
    assert not assess(manifest, evidence)["ready"]
    for key in REQUIRED:
        evidence["checks"][key] = {"status": "pass", "evidence": "Recorded test result"}
    evidence["checks"][DEFERABLE[0]] = {"status": "deferred", "evidence": "Owner deferred P0"}
    result = assess(manifest, evidence)
    assert result["ready"] and result["checks"][DEFERABLE[0]]["status"] == "deferred"
    evidence["checks"][REQUIRED[0]]["status"] = "deferred"
    assert assess(manifest, evidence)["blockers"] == [REQUIRED[0]]


@pytest.mark.parametrize("change", ["commit", "version", "missing", "empty", "unknown", "status"])
def test_readiness_rejects_invalid_evidence(change):
    manifest, evidence = sample()
    if change in {"commit", "version"}:
        evidence[change] = "wrong"
    elif change == "missing":
        del evidence["checks"][REQUIRED[0]]
    elif change == "empty":
        evidence["checks"][REQUIRED[0]] = {"status": "pass", "evidence": ""}
    elif change == "unknown":
        evidence["checks"]["extra"] = {"status": "pass", "evidence": "x"}
    else:
        evidence["checks"][REQUIRED[0]]["status"] = "maybe"
    with pytest.raises(ValueError):
        assess(manifest, evidence)


def test_cli_refuses_evidence_inside_candidate(tmp_path):
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run([sys.executable, str(root / "tools/assess_release_readiness.py"),
                             str(tmp_path), str(tmp_path / "evidence.json")],
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert "outside" in result.stderr


def test_readiness_cli_checks_candidate_and_external_evidence(tmp_path):
    import runpy
    from tools.audit_beta_assets import audit_assets

    root = Path(__file__).resolve().parents[1]
    helper = runpy.run_path(str(root / "tests/test_beta_assets.py"))
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    helper["make_assets"](candidate)
    hashes = audit_assets(candidate, helper["VERSION"])
    (candidate / "SHA256SUMS").write_text("".join(
        f"{digest}  {name}\n" for name, digest in sorted(hashes.items())))
    manifest = json.loads((candidate / "candidate-manifest.json").read_text())
    _, evidence = sample()
    evidence.update(version=manifest["version"], commit=manifest["commit"])
    for key in REQUIRED:
        evidence["checks"][key] = {"status": "pass", "evidence": "Test record"}
    evidence["checks"][DEFERABLE[0]] = {"status": "deferred", "evidence": "Owner decision"}
    evidence_path = tmp_path / "evidence.json"
    evidence_path.write_text(json.dumps(evidence))
    report = tmp_path / "report.json"
    command = [sys.executable, str(root / "tools/assess_release_readiness.py"),
               str(candidate), str(evidence_path), "--report", str(report)]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(report.read_text())["ready"]
    evidence["checks"][REQUIRED[0]] = {"status": "pending", "evidence": ""}
    evidence_path.write_text(json.dumps(evidence))
    assert subprocess.run(command, capture_output=True).returncode == 2
    (candidate / "verify-checksums.py").write_text("tampered")
    assert subprocess.run(command, capture_output=True).returncode == 1
