#!/usr/bin/env python3
"""Validate provenance and internal consistency of a Markdown conformance report.

This audits the report artifact; it does not rerun or certify CommonMark/GFM.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

EXPECTED_REVISIONS = {"commonmark-spec", "cmark-gfm"}
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
GIT_REV_RE = re.compile(r"^[0-9a-f]{40,64}$")


class ReportError(ValueError):
    """The report is missing required provenance or has inconsistent totals."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ReportError(message)


def validate_report(report: object) -> dict:
    _require(isinstance(report, dict), "report root must be a JSON object")
    _require(report.get("report_version") == 2, "expected report_version 2")

    inputs = report.get("inputs")
    _require(isinstance(inputs, dict), "inputs must be an object")
    normalizer = inputs.get("normalizer")
    _require(isinstance(normalizer, dict), "normalizer fingerprint is missing")
    _validate_fingerprint(normalizer, "normalizer")

    fixtures = inputs.get("fixtures")
    _require(isinstance(fixtures, list) and len(fixtures) == 3,
             "expected fingerprints for CommonMark, GFM core, and GFM extensions")
    for item in fixtures:
        _require(isinstance(item, dict), "fixture fingerprint must be an object")
        _validate_fingerprint(item, "fixture")
    fixture_suites = [str(item.get("suite", "")) for item in fixtures]
    expected_fixture_suites = {
        "CommonMark",
        "GFM (gfm-core.json)",
        "GFM (gfm-extensions.json)",
    }
    _require(set(fixture_suites) == expected_fixture_suites
             and len(fixture_suites) == len(expected_fixture_suites),
             "fixture suite names must be exactly CommonMark, GFM core, and GFM extensions")

    revisions = inputs.get("source_revisions")
    _require(isinstance(revisions, dict), "source_revisions must be an object")
    _require(set(revisions) == EXPECTED_REVISIONS,
             f"source revisions must be exactly {sorted(EXPECTED_REVISIONS)}")
    for name, revision in revisions.items():
        _require(isinstance(revision, str) and GIT_REV_RE.fullmatch(revision) is not None,
                 f"{name} must be a full hexadecimal Git commit ID")

    suites = report.get("suites")
    _require(isinstance(suites, list) and len(suites) == 3,
             "expected three conformance suites")
    totals = {"total": 0, "scanned": 0, "passed_scanned": 0, "failed": 0, "skipped": 0}
    for suite in suites:
        _require(isinstance(suite, dict), "suite entry must be an object")
        for key in ("total", "scanned", "passed_scanned", "failed", "skipped"):
            value = suite.get(key)
            _require(isinstance(value, int) and not isinstance(value, bool) and value >= 0,
                     f"suite {suite.get('name')} has invalid {key}")
        _require(suite.get("skipped", 0) >= 0,
                 f"suite {suite.get('name')} has invalid skipped count")
        _require(suite["scanned"] + suite.get("skipped", 0) == suite["total"],
                 f"suite {suite.get('name')} scanned plus skipped does not equal total")
        _require(suite["passed_scanned"] + suite["failed"] == suite["scanned"],
                 f"suite {suite.get('name')} pass/fail totals do not reconcile")
        details = suite.get("failures")
        _require(isinstance(details, list), f"suite {suite.get('name')} failures must be a list")
        _require(len(details) <= suite["failed"],
                 f"suite {suite.get('name')} has more details than failures")
        for detail in details:
            _require(isinstance(detail, dict), "failure detail must be an object")
            _require(isinstance(detail.get("section"), str), "failure section is missing")
            _require(isinstance(detail.get("markdown"), str), "failure markdown is missing")
            _require(isinstance(detail.get("diff"), str), "failure diff is missing")
        totals["total"] += suite["total"]
        totals["scanned"] += suite["scanned"]
        totals["passed_scanned"] += suite["passed_scanned"]
        totals["failed"] += suite["failed"]
        totals["skipped"] += suite.get("skipped", 0)

    suite_names = [str(suite.get("name", "")) for suite in suites]
    expected_suite_names = {
        "CommonMark",
        "GFM gfm-core.json",
        "GFM gfm-extensions.json",
    }
    _require(set(suite_names) == expected_suite_names
             and len(suite_names) == len(expected_suite_names),
             "suite names must be exactly CommonMark, GFM core, and GFM extensions")

    for key in ("total", "scanned", "passed_scanned", "failed", "skipped"):
        value = report.get(key)
        _require(isinstance(value, int) and not isinstance(value, bool) and value >= 0,
                 f"top-level {key} must be a non-negative integer")
        _require(value == totals[key], f"top-level {key} does not match suite totals")
    return {
        "valid": True,
        "report_version": 2,
        "source_revisions": revisions,
        "totals": totals,
        "conformance": "passed" if totals["failed"] == 0 and totals["scanned"] + totals["skipped"] == totals["total"]
                      else "failed_or_incomplete",
    }


def _validate_fingerprint(value: dict, label: str) -> None:
    _require(isinstance(value.get("name"), str) and value["name"],
             f"{label} name is missing")
    _require(isinstance(value.get("sha256"), str) and SHA256_RE.fullmatch(value["sha256"]),
             f"{label} SHA-256 is invalid")
    size = value.get("size_bytes")
    _require(isinstance(size, int) and not isinstance(size, bool) and size >= 0,
             f"{label} size_bytes is invalid")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="Stage 4.38 JSON conformance report")
    parser.add_argument("--json-output", type=Path, help="write audit result JSON")
    args = parser.parse_args(argv)
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"))
        result = validate_report(report)
    except (OSError, json.JSONDecodeError, ReportError) as exc:
        print(f"REPORT INVALID: {exc}", file=sys.stderr)
        return 2

    result["report_sha256"] = hashlib.sha256(args.report.read_bytes()).hexdigest()
    print(f"REPORT VALID: {result['totals']['scanned']} scanned; "
          f"{result['totals']['failed']} failed; "
          f"conformance={result['conformance']}")
    if args.json_output:
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return 0 if result["conformance"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
