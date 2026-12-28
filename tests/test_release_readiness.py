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
    evidence["checks"]["vps_https_auth_conversion"] = {"status": "pass", "evidence": "Recorded VPS test"}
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
    evidence["checks"]["vps_https_auth_conversion"] = {"status": "deferred", "evidence": "Independent VPS deferred by owner"}
    evidence_path = tmp_path / "evidence.json"
    evidence_path.write_text(json.dumps(evidence))
    report = tmp_path / "report.json"
    command = [sys.executable, str(root / "tools/assess_release_readiness.py"),
               str(candidate), str(evidence_path), "--report", str(report)]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert json.loads(report.read_text())["ready"]
    pages = tmp_path / "pages.json"
    run = {"repository": {"full_name": manifest["repository"]}, "head_sha": manifest["commit"],
           "path": ".github/workflows/pages.yml", "head_branch": "main", "event": "push",
           "id": 456, "run_attempt": 1, "status": "completed", "conclusion": "success"}
    pages.write_text(json.dumps(run))
    with_pages = [*command, "--web-deployment-run", str(pages)]
    assert subprocess.run(with_pages, capture_output=True).returncode == 0
    assert json.loads(report.read_text())["web_deployment"]["status"] == "pass"
    pages.write_text(json.dumps(dict(run, status="in_progress", conclusion=None)))
    assert subprocess.run(with_pages, capture_output=True).returncode == 2
    assert "web_deployment" in json.loads(report.read_text())["blockers"]
    pages.write_text(json.dumps(dict(run, head_sha="b" * 40)))
    assert subprocess.run(with_pages, capture_output=True).returncode == 1
    assert subprocess.run([*with_pages, "--report", str(pages)], capture_output=True).returncode == 1
    evidence["checks"][REQUIRED[0]] = {"status": "pending", "evidence": ""}
    evidence_path.write_text(json.dumps(evidence))
    assert subprocess.run(command, capture_output=True).returncode == 2
    (candidate / "verify-checksums.py").write_text("tampered")
    assert subprocess.run(command, capture_output=True).returncode == 1


def test_workflow_evidence_is_bound_to_candidate_and_attempt():
    from tools.assess_release_readiness import with_workflow_run

    manifest, evidence = sample()
    run = {"repository": {"full_name": manifest["repository"]}, "head_sha": manifest["commit"],
           "id": 123, "run_attempt": 1, "path": ".github/workflows/beta-candidate.yml",
           "status": "completed", "conclusion": "success"}
    updated = with_workflow_run(manifest, evidence, run)
    assert updated["checks"]["candidate_workflow"]["status"] == "pass"
    assert evidence["checks"]["candidate_workflow"]["status"] == "pending"
    assert not assess(manifest, updated)["ready"]
    assert with_workflow_run(manifest, evidence, dict(run, status="in_progress"))["checks"]["candidate_workflow"]["status"] == "pending"
    assert with_workflow_run(manifest, evidence, dict(run, conclusion="failure"))["checks"]["candidate_workflow"]["status"] == "fail"
    for change in ({"head_sha": "b" * 40}, {"id": 124}, {"run_attempt": 2},
                   {"path": ".github/workflows/tests.yml"}, {"repository": {"full_name": "other/repo"}}):
        with pytest.raises(ValueError, match="provenance"):
            with_workflow_run(manifest, evidence, dict(run, **change))


def test_independent_vps_deferral_is_explicit_and_never_treated_as_pass():
    manifest, evidence = sample()
    for key in REQUIRED + DEFERABLE:
        evidence["checks"][key] = {"status": "pass", "evidence": "Recorded result"}
    key = "vps_https_auth_conversion"
    for status in ("pending", "fail"):
        evidence["checks"][key] = {"status": status, "evidence": "Not accepted"}
        assert assess(manifest, evidence)["blockers"] == [key]
    evidence["checks"][key] = {"status": "deferred", "evidence": "Owner deferred independent VPS to beta"}
    report = assess(manifest, evidence)
    assert report["ready"] and report["deferred"] == [key]
    assert report["checks"][key]["status"] == "deferred"
    evidence["checks"][key]["evidence"] = ""
    with pytest.raises(ValueError, match="Evidence or reason"):
        assess(manifest, evidence)


def test_web_deployment_requires_exact_candidate_main_push():
    from tools.assess_release_readiness import assess_web_deployment

    manifest, _ = sample()
    run = {"repository": {"full_name": manifest["repository"]}, "head_sha": manifest["commit"],
           "path": ".github/workflows/pages.yml", "head_branch": "main", "event": "push",
           "id": 456, "run_attempt": 2, "status": "completed", "conclusion": "success"}
    result = assess_web_deployment(manifest, run)
    assert result == {"status": "pass", "workflow_url": "https://github.com/evoll/repo/actions/runs/456/attempts/2"}
    assert assess_web_deployment(manifest, dict(run, status="in_progress"))["status"] == "pending"
    assert assess_web_deployment(manifest, dict(run, conclusion="failure"))["status"] == "fail"
    for change in ({"head_sha": "b" * 40}, {"head_branch": "feature"}, {"event": "workflow_dispatch"},
                   {"path": ".github/workflows/tests.yml"}, {"id": 0}, {"run_attempt": None},
                   {"repository": {"full_name": "other/repo"}}):
        with pytest.raises(ValueError):
            assess_web_deployment(manifest, dict(run, **change))
