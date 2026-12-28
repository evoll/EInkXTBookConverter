#!/usr/bin/env python3
"""Assess an Android/VPS candidate using separate, commit-bound acceptance evidence."""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import sys
import zipfile

try:
    from .audit_beta_assets import audit_assets
    from .verify_candidate_checksums import verify
except ImportError:
    from audit_beta_assets import audit_assets
    from verify_candidate_checksums import verify

REQUIRED = (
    "candidate_workflow",
    "android_file_providers",
    "android_batch_recovery",
    "browser_chrome",
    "browser_firefox",
    "browser_safari",
    "visual_document_review",
    "ru_en_documentation",
)
DEFERABLE = ("android_install_update_p0", "vps_https_auth_conversion")


def with_workflow_run(manifest: dict, evidence: dict, run: dict) -> dict:
    """Attach an exported GitHub Actions run without changing the evidence file."""
    if not isinstance(run, dict):
        raise ValueError("Invalid workflow run")
    repository = run.get("repository")
    if (not isinstance(repository, dict) or repository.get("full_name") != manifest["repository"]
            or run.get("head_sha") != manifest["commit"]
            or str(run.get("id")) != manifest["workflow_run_id"]
            or str(run.get("run_attempt")) != manifest["workflow_run_attempt"]
            or run.get("path") != ".github/workflows/beta-candidate.yml"):
        raise ValueError("Workflow run does not match the candidate provenance")
    status = run.get("status")
    conclusion = run.get("conclusion")
    if not isinstance(status, str) or not status:
        raise ValueError("Invalid workflow status")
    updated = copy.deepcopy(evidence)
    if not isinstance(updated, dict) or not isinstance(updated.get("checks"), dict):
        raise ValueError("Invalid acceptance evidence")
    result = "pending" if status != "completed" else "pass" if conclusion == "success" else "fail"
    updated["checks"]["candidate_workflow"] = {
        "status": result,
        "evidence": f'{manifest["workflow_url"]} — {status}, conclusion: {conclusion}',
    }
    return updated


def assess_web_deployment(manifest: dict, run: dict) -> dict:
    """Assess a Pages deployment run for the exact candidate commit."""
    if not isinstance(run, dict):
        raise ValueError("Invalid web deployment run")
    repository = run.get("repository")
    if (not isinstance(repository, dict) or repository.get("full_name") != manifest["repository"]
            or run.get("head_sha") != manifest["commit"]
            or run.get("path") != ".github/workflows/pages.yml"
            or run.get("head_branch") != "main" or run.get("event") != "push"):
        raise ValueError("Web deployment run does not match the candidate provenance")
    run_id, attempt = str(run.get("id")), str(run.get("run_attempt"))
    if not run_id.isdecimal() or not attempt.isdecimal() or int(run_id) < 1 or int(attempt) < 1:
        raise ValueError("Invalid web deployment run or attempt")
    status, conclusion = run.get("status"), run.get("conclusion")
    if not isinstance(status, str) or not status:
        raise ValueError("Invalid web deployment status")
    result = "pending" if status != "completed" else "pass" if conclusion == "success" else "fail"
    return {"status": result, "workflow_url":
            f'https://github.com/{manifest["repository"]}/actions/runs/{run_id}/attempts/{attempt}'}


def assess(manifest: dict, evidence: dict) -> dict:
    if not isinstance(evidence, dict) or evidence.get("schema_version") != 1:
        raise ValueError("Invalid acceptance evidence schema")
    for field in ("version", "commit"):
        if evidence.get(field) != manifest.get(field):
            raise ValueError(f"Acceptance evidence {field} does not match the candidate")
    checks = evidence.get("checks")
    if not isinstance(checks, dict) or set(checks) != set(REQUIRED + DEFERABLE):
        raise ValueError("Acceptance checks must match the documented checklist")
    results = {}
    for key in REQUIRED + DEFERABLE:
        check = checks[key]
        if not isinstance(check, dict) or set(check) != {"status", "evidence"}:
            raise ValueError(f"Invalid acceptance check: {key}")
        status, detail = check["status"], check["evidence"]
        if (not isinstance(status, str) or status not in {"pass", "fail", "pending", "deferred"}
                or not isinstance(detail, str) or len(detail) > 4000):
            raise ValueError(f"Invalid acceptance status or evidence: {key}")
        if status in {"pass", "fail", "deferred"} and not detail.strip():
            raise ValueError(f"Evidence or reason required: {key}")
        results[key] = {"status": status, "evidence": detail}
    blockers = [key for key in REQUIRED if results[key]["status"] != "pass"]
    blockers += [key for key in DEFERABLE if results[key]["status"] not in {"pass", "deferred"}]
    return {"schema_version": 1, "version": manifest["version"], "commit": manifest["commit"],
            "workflow_url": manifest["workflow_url"], "ready": not blockers,
            "blockers": blockers,
            "deferred": [key for key in DEFERABLE if results[key]["status"] == "deferred"],
            "checks": results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--workflow-run", type=Path, help="GitHub Actions run JSON exported for this candidate")
    parser.add_argument("--web-deployment-run", type=Path, help="Pages push run JSON for the candidate commit")
    args = parser.parse_args()
    try:
        candidate = args.candidate.resolve()
        evidence_path = args.evidence.resolve()
        if (evidence_path.is_relative_to(candidate) or
                (args.report and args.report.resolve().is_relative_to(candidate)) or
                (args.workflow_run and args.workflow_run.resolve().is_relative_to(candidate)) or
                (args.web_deployment_run and args.web_deployment_run.resolve().is_relative_to(candidate))):
            raise ValueError("Evidence and reports must be outside the checksummed candidate directory")
        if args.report and args.report.resolve() in {evidence_path, args.workflow_run.resolve() if args.workflow_run else None,
                                                     args.web_deployment_run.resolve() if args.web_deployment_run else None}:
            raise ValueError("Report must not overwrite acceptance evidence")
        verify(candidate)
        manifest = json.loads((candidate / "candidate-manifest.json").read_text(encoding="utf-8"))
        audit_assets(candidate, manifest["version"], commit=manifest["commit"])
        if evidence_path.stat().st_size > 64 * 1024:
            raise ValueError("Acceptance evidence exceeds the 64 KiB limit")
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        if args.workflow_run:
            if args.workflow_run.stat().st_size > 1024 * 1024:
                raise ValueError("Workflow run JSON exceeds the 1 MiB limit")
            run = json.loads(args.workflow_run.read_text(encoding="utf-8"))
            evidence = with_workflow_run(manifest, evidence, run)
        report = assess(manifest, evidence)
        if args.web_deployment_run:
            if args.web_deployment_run.stat().st_size > 1024 * 1024:
                raise ValueError("Web deployment run JSON exceeds the 1 MiB limit")
            deployment = assess_web_deployment(manifest, json.loads(args.web_deployment_run.read_text(encoding="utf-8")))
            report["web_deployment"] = deployment
            if deployment["status"] != "pass":
                report["blockers"].append("web_deployment")
                report["ready"] = False
        output = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        if args.report:
            args.report.write_text(output, encoding="utf-8")
        print(output, end="")
        return 0 if report["ready"] else 2
    except (OSError, ValueError, KeyError, TypeError, zipfile.BadZipFile) as exc:
        print(f"Readiness assessment failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
