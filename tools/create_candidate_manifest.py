#!/usr/bin/env python3
"""Write the provenance record for an Android and VPS beta candidate."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re

try:
    from .stage_version import stage_build_number, version_stage
except ImportError:
    from stage_version import stage_build_number, version_stage


def candidate_manifest(version: str, repository: str, commit: str,
                       run_id: str, run_attempt: str) -> dict[str, object]:
    stage = version_stage(version)
    if (not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+", repository)
            or any(part in {".", ".."} for part in repository.split("/"))):
        raise ValueError("Invalid repository name")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Invalid commit SHA")
    if not re.fullmatch(r"[1-9][0-9]*", run_id) or not re.fullmatch(r"[1-9][0-9]*", run_attempt):
        raise ValueError("Invalid workflow run or attempt")
    return {
        "schema_version": 1,
        "candidate": "android-vps",
        "version": version,
        "stage": stage,
        "android_build": int(stage_build_number(stage)),
        "repository": repository,
        "commit": commit,
        "workflow_run_id": run_id,
        "workflow_run_attempt": run_attempt,
        "workflow_url": f"https://github.com/{repository}/actions/runs/{run_id}/attempts/{run_attempt}",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--commit", default=os.environ.get("GITHUB_SHA", ""))
    parser.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""))
    parser.add_argument("--run-attempt", default=os.environ.get("GITHUB_RUN_ATTEMPT", ""))
    args = parser.parse_args()
    try:
        manifest = candidate_manifest(args.version, args.repository, args.commit, args.run_id, args.run_attempt)
        args.directory.mkdir(parents=True, exist_ok=True)
        (args.directory / "candidate-manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Manifest creation failed: {exc}\n")


if __name__ == "__main__":
    main()
