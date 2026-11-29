#!/usr/bin/env python3
"""Run pinned upstream CommonMark/GFM JSON fixtures against the native parser.

Fixture JSON is extracted from the upstream repositories by CI; no network is
needed by this runner. The upstream normalize.py is used for fair HTML compare.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import hashlib
import platform
from importlib.metadata import PackageNotFoundError, version
from collections import Counter
from pathlib import Path
from difflib import unified_diff

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from einkxt_book_converter.importers.text import build_markdown_parser  # noqa: E402


def load_normalizer(path: Path):
    spec = importlib.util.spec_from_file_location("upstream_markdown_normalize", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load upstream normalizer: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    normalize = getattr(module, "normalize_html", None)
    if not callable(normalize):
        raise RuntimeError(f"No normalize_html() in {path}")
    return normalize


def load_cases(path: Path):
    """Load a complete fixture array; reject malformed records rather than skip them."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"Expected a JSON array of cases: {path}")
    if not data:
        raise ValueError(f"Fixture contains zero cases: {path}")
    for index, case in enumerate(data, 1):
        if not isinstance(case, dict):
            raise ValueError(f"Case {index} is not a JSON object in {path}")
        for field in ("markdown", "html"):
            if field not in case or not isinstance(case[field], str):
                raise ValueError(f"Case {index} must contain string field {field!r} in {path}")
        if "section" in case and not isinstance(case["section"], str):
            raise ValueError(f"Case {index} has a non-string section in {path}")
    return data


def file_fingerprint(path: Path) -> dict[str, object]:
    """Describe an input file for reproducible conformance reports."""
    path = Path(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return {"name": path.name, "sha256": digest, "size_bytes": path.stat().st_size}


def package_version(name: str) -> str | None:
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def run_suite(label: str, cases: list[dict], parser, normalize, max_failures: int = 20):
    failures = []
    failure_count = 0
    scanned = 0
    skipped = 0
    sections = Counter()
    for index, case in enumerate(cases, 1):
        is_upstream_ignore = "<ignore>" in str(case.get("html", ""))
        # cmark-gfm marks extension case 20 as a crash-only sentinel; its
        # expected output is the harness marker rather than rendered HTML.
        is_gfm_crash_sentinel = (
            label == "GFM (gfm-extensions.json)"
            and case.get("example") == 20
            and case.get("section") == "Autolinks"
        )
        if is_upstream_ignore or is_gfm_crash_sentinel:
            skipped += 1
            continue
        scanned += 1
        sections[str(case.get("section", "unknown section"))] += 1
        source = case["markdown"]
        expected = normalize(case["html"]) + "\n"
        case_parser = parser
        # GFM core's CommonMark Autolinks section must not enable GFM literal autolinks.
        if label == "GFM (gfm-core.json)" and case.get("section") == "Autolinks":
            case_parser = build_markdown_parser(gfm=True, autolink_literals=False)
        actual = normalize(case_parser.render(source)) + "\n"
        if actual != expected:
            header = f"{label} case {case.get('example', index)} — {case.get('section', 'unknown section')}"
            diff = "".join(unified_diff(expected.splitlines(True), actual.splitlines(True),
                                       fromfile="expected", tofile="actual"))
            failure_count += 1
            if max_failures == 0 or len(failures) < max_failures:
                failures.append((header, source, diff, case.get("example", index),
                                str(case.get("section", "unknown section"))))
    return {"total": len(cases), "scanned": scanned,
            "passed_scanned": scanned - failure_count,
            "failure_count": failure_count, "skipped": skipped,
            "failures": failures, "sections": dict(sections),
            "truncated": len(failures) < failure_count}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--commonmark-json", type=Path)
    ap.add_argument("--gfm-json", type=Path, action="append", default=[])
    ap.add_argument("--normalizer", type=Path, required=True,
                    help="path to upstream commonmark/cmark-gfm test/normalize.py")
    ap.add_argument("--max-failures", type=int, default=0,
                    help="retain up to this many detailed failure examples per suite; 0 (default) retains all")
    ap.add_argument("--source-revision", action="append", default=[], metavar="NAME=REV",
                    help="record an upstream source revision in the report; repeatable")
    ap.add_argument("--json-report", type=Path,
                    help="write machine-readable summary and failure details")
    args = ap.parse_args()
    if args.max_failures < 0:
        ap.error("--max-failures must be >= 0")
    source_revisions = {}
    for value in args.source_revision:
        name, separator, revision = value.partition("=")
        if not separator or not name.strip() or not revision.strip():
            ap.error("--source-revision must use NAME=REV with both values non-empty")
        if name in source_revisions:
            ap.error(f"duplicate --source-revision name: {name}")
        source_revisions[name] = revision

    normalize = load_normalizer(args.normalizer)
    suites = []
    inputs = {"normalizer": file_fingerprint(args.normalizer), "fixtures": [],
              "source_revisions": source_revisions}
    if args.commonmark_json:
        cases = load_cases(args.commonmark_json)
        inputs["fixtures"].append({"suite": "CommonMark", **file_fingerprint(args.commonmark_json)})
        result = run_suite("CommonMark", cases, build_markdown_parser(gfm=False),
                          normalize, args.max_failures)
        suites.append({"name": "CommonMark", **result})
    for fixture in args.gfm_json:
        cases = load_cases(fixture)
        inputs["fixtures"].append({"suite": f"GFM ({fixture.name})", **file_fingerprint(fixture)})
        result = run_suite(f"GFM ({fixture.name})", cases,
                          build_markdown_parser(gfm=True), normalize,
                          args.max_failures)
        suites.append({"name": f"GFM {fixture.name}", **result})
    if not suites:
        ap.error("No fixture suite supplied")

    total = sum(suite["total"] for suite in suites)
    scanned = sum(suite["scanned"] for suite in suites)
    passed = sum(suite["passed_scanned"] for suite in suites)
    failed = sum(suite["failure_count"] for suite in suites)
    skipped = sum(suite["skipped"] for suite in suites)
    details_truncated = any(suite["truncated"] for suite in suites)
    for suite in suites:
        status = (f"; showing {len(suite['failures'])} failure details"
                  if suite["truncated"] else "")
        print(f"{suite['name']}: {suite['passed_scanned']}/{suite['scanned']} passed; "
              f"{suite['failure_count']} failed; {suite['skipped']} ignored; {suite['total']} total{status}")
        for title, source, diff, _example, _section in suite["failures"]:
            print(f"\n--- {title} ---\n{source}\n{diff}")
    print(f"TOTAL: {passed}/{scanned} scanned passed; {failed} failed; {skipped} ignored; "
          f"{total} cases in fixture(s)" + ("; failure details capped" if details_truncated else ""))
    if args.json_report:
        args.json_report.parent.mkdir(parents=True, exist_ok=True)
        report_suites = []
        for suite in suites:
            report_suites.append({
                "name": suite["name"], "total": suite["total"],
                "scanned": suite["scanned"], "passed_scanned": suite["passed_scanned"],
                "failed": suite["failure_count"], "skipped": suite["skipped"],
                "failure_details_truncated": suite["truncated"],
                "sections": suite["sections"],
                "failures": [{"title": f[0], "markdown": f[1], "diff": f[2],
                              "example": f[3], "section": f[4]}
                             for f in suite["failures"]],
            })
        args.json_report.write_text(json.dumps({
            "report_version": 2,
            "environment": {"python": platform.python_version(),
                           "platform": platform.platform(),
                           "markdown_it_py": package_version("markdown-it-py")},
            "inputs": inputs,
            "total": total, "scanned": scanned, "passed_scanned": passed,
            "failed": failed, "skipped": skipped,
            "failure_details_truncated": details_truncated,
            "suites": report_suites,
        }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
