#!/usr/bin/env python3
"""Summarize the four public corpus reports and fail on incomplete coverage."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WHITE_NIGHTS_DERIVED = {"epub2", "epub3", "kepub.epub", "fb2.zip", "fb3", "fb3.zip",
                       "mobi", "azw", "azw3", "azw8", "docx", "odt", "rtf"}


def expected_ids() -> dict[str, set[str]]:
    gutenberg = {e["id"] for e in json.loads((ROOT / "tests/corpus/public_domain.json").read_text())}
    extended = json.loads((ROOT / "tests/corpus/extended_sources.json").read_text())
    browser = {e["id"] for e in extended if e["id"].startswith("standard-") and e["filename"].endswith(".epub")}
    return {"corpus": gutenberg, "extended": {e["id"] for e in extended},
            "navigation": gutenberg | {"standard-castle-rackrent"}, "browser-navigation": browser}


def expected_routes(kind: str, ident: str) -> set[tuple[str, bool]]:
    if kind == "corpus":
        formats = ("fb2", "fb2.zip", "fb3", "fb3.zip", "epub")
    elif kind == "navigation":
        formats = ("fb2", "fb3.zip", "epub")
    elif kind == "extended":
        entries = json.loads((ROOT / "tests/corpus/extended_sources.json").read_text())
        formats = next(e["routes"] for e in entries if e["id"] == ident)
    else:
        return set()
    return {(fmt, clean) for fmt in formats for clean in (False, True)}


def summarize(kind: str, report: dict, expected: set[str]) -> dict:
    books = report.get("books")
    if not isinstance(books, list) or not books:
        raise ValueError(f"{kind}: missing or empty books list")
    seen, failures = set(), []
    checks = 0
    diagnostic_checks = 0
    diagnostic_failures = []
    for book in books:
        ident = book.get("id")
        if not isinstance(ident, str) or ident in seen:
            raise ValueError(f"{kind}: invalid or duplicate book ID")
        seen.add(ident)
        if book.get("error"):
            failures.append({"id": ident, "reason": "source error"})
        if kind == "browser-navigation":
            checks += 1
            if book.get("ok") is not True:
                failures.append({"id": ident, "reason": "browser navigation"})
            if set(book.get("fictionbook", {})) != {"fb2", "fb3zip"}:
                failures.append({"id": ident, "reason": "missing browser FictionBook diagnostics"})
        else:
            routes = book.get("routes")
            if not isinstance(routes, list) or not routes:
                failures.append({"id": ident, "reason": "no routes"})
                continue
            actual_routes = {(r.get("format"), r.get("cleanup")) for r in routes}
            if ident in expected and (actual_routes != expected_routes(kind, ident) or len(actual_routes) != len(routes)):
                failures.append({"id": ident, "reason": "incomplete or duplicate routes"})
            if kind == "extended" and ident == "white-nights":
                derived = {r.get("format") for r in book.get("derived", []) if not r.get("diagnostic")}
                if derived != WHITE_NIGHTS_DERIVED:
                    failures.append({"id": ident, "reason": "incomplete derived routes"})
            for route in [*routes, *book.get("derived", [])]:
                if route.get("diagnostic"):
                    diagnostic_checks += 1
                    if route.get("ok") is not True:
                        diagnostic_failures.append({"id": ident, "format": route.get("format"),
                                                    "error": route.get("error"), "check": route.get("check")})
                    continue
                checks += 1
                if route.get("ok") is not True:
                    failures.append({"id": ident, "reason": "route failed",
                                     "format": route.get("format"), "cleanup": route.get("cleanup")})
    missing, extra = sorted(expected - seen), sorted(seen - expected)
    return {"books": len(seen), "checks": checks, "missing": missing, "unexpected": extra,
            "failures": failures, "diagnostic_checks": diagnostic_checks,
            "diagnostic_failures": diagnostic_failures, "ok": not (missing or extra or failures)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("corpus", "extended", "navigation", "browser-navigation"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    expected = expected_ids()
    summary = {}
    for kind in expected:
        path = getattr(args, kind.replace("-", "_"))
        try:
            summary[kind] = summarize(kind, json.loads(path.read_text(encoding="utf-8")), expected[kind])
        except (OSError, ValueError, TypeError, KeyError) as exc:
            summary[kind] = {"ok": False, "error": str(exc)}
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v["ok"] for k, v in summary.items()}))
    return int(not all(item["ok"] for item in summary.values()))


if __name__ == "__main__":
    raise SystemExit(main())
