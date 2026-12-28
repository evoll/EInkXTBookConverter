#!/usr/bin/env python3
"""Verify the deployed GitHub Pages version and HTML against the checked-out stage."""
from __future__ import annotations

import argparse
import json
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MAX_RESPONSE = 2 * 1024 * 1024


class PageMetadata(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.meta: dict[str, str] = {}
        self.badge = False
        self.scripts: list[str] = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "meta" and values.get("name"):
            self.meta[values["name"]] = values.get("content", "")
        if values.get("id") == "web-version":
            self.badge = True
        if tag == "script" and values.get("src"):
            self.scripts.append(values["src"])


def fetch(url: str) -> str:
    request = Request(url, headers={"Cache-Control": "no-cache", "User-Agent": "EInkXT-Deployment-Check"})
    with urlopen(request, timeout=20) as response:
        data = response.read(MAX_RESPONSE + 1)
    if len(data) > MAX_RESPONSE:
        raise ValueError("response exceeds size limit")
    return data.decode("utf-8-sig")


def verify(base_url: str, expected: dict, fetch_text=fetch, nonce: str = "", commit: str | None = None) -> None:
    base = base_url.rstrip("/") + "/"
    query = "?" + urlencode({"deployment_check": nonce}) if nonce else ""
    manifest = json.loads(fetch_text(urljoin(base, "version.json") + query))
    if any(manifest.get(key) != expected[key] for key in ("version", "stage")):
        raise ValueError(f"published manifest is {manifest.get('version')} / {manifest.get('stage')}")
    if commit is not None:
        build = json.loads(fetch_text(urljoin(base, "build-info.json") + query))
        if (build.get("commit") != commit
                or any(build.get(key) != expected[key] for key in ("version", "stage"))):
            raise ValueError(f"published build identity does not match commit {commit}")
    page = PageMetadata()
    html = fetch_text(base + query)
    page.feed(html)
    if (page.meta.get("application-version") != expected["version"]
            or page.meta.get("application-stage") != expected["stage"] or not page.badge):
        raise ValueError("published HTML version or badge does not match")
    if f"Web v{expected['version']}" not in html:
        raise ValueError("published version badge text does not match")
    if f"app.js?v={expected['stage']}.0" not in page.scripts:
        raise ValueError("published application cache key does not match")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--commit", help="expected full Git commit SHA")
    parser.add_argument("--attempts", type=int, default=12)
    parser.add_argument("--delay", type=float, default=10)
    args = parser.parse_args()
    parsed = urlsplit(args.url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.query or parsed.fragment:
        parser.error("provide an HTTPS base URL without query or fragment")
    if args.commit:
        import re
        if not re.fullmatch(r"[0-9a-f]{40}", args.commit):
            parser.error("--commit must be a full lowercase Git SHA")
    if args.attempts < 1 or args.delay < 0:
        parser.error("attempts must be positive and delay nonnegative")
    expected = json.loads((ROOT / "web/version.json").read_text(encoding="utf-8"))
    for attempt in range(args.attempts):
        try:
            verify(args.url, expected, nonce=str(time.time_ns()), commit=args.commit)
            print(f"Published website verified: v{expected['version']} · Stage {expected['stage']}")
            return 0
        except (OSError, URLError, ValueError, UnicodeError) as error:
            print(f"Attempt {attempt + 1}: {error}", file=sys.stderr)
            if attempt + 1 < args.attempts:
                time.sleep(args.delay)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
