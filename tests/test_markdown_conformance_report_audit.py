"""Validation tests for the machine-readable upstream conformance audit."""
from __future__ import annotations

import copy
import importlib.util
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "audit_markdown_conformance_report.py"
SPEC = importlib.util.spec_from_file_location("markdown_report_audit", TOOL)
AUDIT = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(AUDIT)


def _fingerprint(name):
    return {"name": name, "sha256": "a" * 64, "size_bytes": 100}


def valid_report():
    suites = [
        {"name": "CommonMark", "total": 2, "scanned": 2, "passed_scanned": 2,
         "failed": 0, "skipped": 0, "failures": []},
        {"name": "GFM gfm-core.json", "total": 3, "scanned": 3, "passed_scanned": 2,
         "failed": 1, "skipped": 0, "failures": [{"section": "Tables", "markdown": "|a|",
                                    "diff": "expected\nactual"}]},
        {"name": "GFM gfm-extensions.json", "total": 1, "scanned": 1,
         "passed_scanned": 1, "failed": 0, "skipped": 0, "failures": []},
    ]
    return {
        "report_version": 2,
        "inputs": {
            "normalizer": _fingerprint("normalize.py"),
            "fixtures": [_fingerprint("commonmark.json") | {"suite": "CommonMark"},
                         _fingerprint("gfm-core.json") | {"suite": "GFM (gfm-core.json)"},
                         _fingerprint("gfm-extensions.json") | {"suite": "GFM (gfm-extensions.json)"}],
            "source_revisions": {"commonmark-spec": "1" * 40, "cmark-gfm": "2" * 40},
        },
        "total": 6, "scanned": 6, "passed_scanned": 5, "failed": 1, "skipped": 0,
        "suites": suites,
    }


def test_valid_report_provenance_and_totals_are_accepted():
    result = AUDIT.validate_report(valid_report())
    assert result["valid"] is True
    assert result["conformance"] == "failed_or_incomplete"
    assert result["totals"]["failed"] == 1


@pytest.mark.parametrize("mutate, message", [
    (lambda report: report.update(report_version=1), "report_version"),
    (lambda report: report["inputs"]["source_revisions"].pop("cmark-gfm"),
     "source revisions"),
    (lambda report: report["inputs"]["source_revisions"].update({"cmark-gfm": "short"}),
     "full hexadecimal"),
    (lambda report: report["inputs"]["fixtures"][0].update(sha256="not-a-digest"),
     "SHA-256"),
    (lambda report: report.update(failed=0), "top-level failed"),
    (lambda report: report["suites"][1].update(passed_scanned=3),
     "pass/fail totals"),
])
def test_invalid_report_is_rejected(mutate, message):
    report = copy.deepcopy(valid_report())
    mutate(report)
    with pytest.raises(AUDIT.ReportError, match=message):
        AUDIT.validate_report(report)


def test_incomplete_fixture_coverage_is_rejected():
    report = valid_report()
    report["inputs"]["fixtures"].pop()
    with pytest.raises(AUDIT.ReportError, match="fingerprints"):
        AUDIT.validate_report(report)


@pytest.mark.parametrize("mutate, message", [
    (lambda report: report.update(skipped=1), "top-level skipped"),
    (lambda report: report["inputs"]["fixtures"][2].update(
        suite="GFM (gfm-core.json)"
    ), "fixture suite names"),
    (lambda report: report["suites"][2].update(
        name="GFM gfm-core.json"
    ), "suite names"),
])
def test_report_rejects_unreconciled_skips_and_duplicate_suite_identity(
    mutate, message
):
    report = copy.deepcopy(valid_report())
    mutate(report)
    with pytest.raises(AUDIT.ReportError, match=message):
        AUDIT.validate_report(report)


def test_report_rejects_boolean_top_level_count():
    report = valid_report()
    report["total"] = True
    with pytest.raises(AUDIT.ReportError, match="top-level total must be a non-negative integer"):
        AUDIT.validate_report(report)
