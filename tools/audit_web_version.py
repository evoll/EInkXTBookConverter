#!/usr/bin/env python3
"""Fail fast when website, API, package and release build version metadata drift."""
from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def stage_build_number(stage: str) -> str:
    """Map a stage to an Android version code, reserving 1000 codes per major."""
    if not isinstance(stage, str) or not re.fullmatch(r"[1-9]\d*\.(?:0|[1-9]\d{0,2})", stage):
        raise ValueError(f"invalid stage: {stage!r}")
    major, minor = map(int, stage.split("."))
    return str(major * 1000 + minor)


def audit_web_build(root: Path = ROOT) -> list[str]:
    errors: list[str] = []
    try:
        project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        package_version = project["project"]["version"]
        runtime = (root / "src" / "einkxt_book_converter" / "__init__.py").read_text(encoding="utf-8")
        runtime_match = re.search(r'^__version__ = "([^"]+)"$', runtime, re.MULTILINE)
        if not runtime_match:
            errors.append("runtime __version__ is missing")
        elif runtime_match.group(1) != package_version:
            errors.append(f"runtime version {runtime_match.group(1)} != package version {package_version}")

        manifest = json.loads((root / "web" / "version.json").read_text(encoding="utf-8"))
        if manifest.get("version") != package_version:
            errors.append(f"web manifest version {manifest.get('version')!r} != package version {package_version}")

        stage = manifest.get("stage")
        flutter_pubspec = (root / "mobile" / "flutter" / "pubspec.yaml").read_text(encoding="utf-8")
        flutter_version = re.search(
            r"^version:\s*([0-9]+\.[0-9]+\.[0-9]+)\+([0-9]+)$",
            flutter_pubspec,
            re.MULTILINE,
        )
        if not flutter_version:
            errors.append("Flutter pubspec version/build number is missing or malformed")
        else:
            if flutter_version.group(1) != package_version:
                errors.append(f"Flutter version {flutter_version.group(1)} != package version {package_version}")
            if flutter_version.group(2) != stage_build_number(stage):
                errors.append("Flutter build number does not match the current stage")
        flutter_gradle = (root / "mobile" / "flutter" / "android" / "app" / "build.gradle").read_text(encoding="utf-8")
        for field in ("versionCode", "versionName"):
            if not re.search(rf"^\s*{field}\s+flutter\.{field}\s*$", flutter_gradle, re.MULTILINE):
                errors.append(f"Flutter Android Gradle must derive {field} from Flutter metadata")
        stage = manifest.get("stage")
        if not isinstance(stage, str) or not re.fullmatch(r"[1-9]\d*\.(?:0|[1-9]\d{0,2})", stage):
            errors.append(f"web manifest stage is invalid: {stage!r}")
        elif package_version != f"0.{stage}":
            errors.append("package version must derive from Stage")

        readme = (root / "README.md").read_text(encoding="utf-8")
        status = re.search(
            r"Project status: active development, version ([0-9]+\.[0-9]+\.[0-9]+) "
            r"\(Stages [0-9]+\.[0-9]+[–-]([0-9]+\.[0-9]+)\)\.",
            readme,
        )
        if not status or status.group(1) != package_version or status.group(2) != stage:
            errors.append("README version/stage status does not match package and web manifest")
        build_label = re.search(r"Android build number (\d+) is derived from the stage", readme)
        if not build_label or build_label.group(1) != stage_build_number(stage):
            errors.append("README Android build number does not match Stage")

        html = (root / "web" / "index.html").read_text(encoding="utf-8")
        if f"Web v{package_version}" not in html or 'id="web-version"' not in html:
            errors.append("web footer badge does not match package version")

        expected_footer_title = f'title="EInkXT Book Converter {package_version} · Stage {stage}"'
        if expected_footer_title not in html:
            errors.append("web footer tooltip version/stage does not match package and manifest")

        if '<meta name="application-version" content="' + package_version + '" />' not in html:
            errors.append("web HTML application-version metadata does not match package version")
        if '<meta name="application-stage" content="' + stage + '" />' not in html:
            errors.append("web HTML application-stage metadata does not match web manifest")

        script = (root / "web" / "app.js").read_text(encoding="utf-8")
        if "loadWebVersion();" not in script or "compareWebAndServerVersion(health.version)" not in script:
            errors.append("web client does not load manifest and compare the API version")

        expected_cache_key = f"v={stage}.0"
        cache_key_files = ("index.html", "app.js", "local-converter.js", "mobi-browser.js", "kf8-browser.js")
        for relative_path in cache_key_files:
            asset_text = (root / "web" / relative_path).read_text(encoding="utf-8")
            cache_keys = re.findall(r"[?&]v=([0-9]+\.[0-9]+\.0)", asset_text)
            if not cache_keys:
                errors.append(f"web asset {relative_path} has no stage cache-busting key")
            elif any(f"v={cache_key}" != expected_cache_key for cache_key in cache_keys):
                errors.append(f"web asset {relative_path} cache-busting key does not match stage {stage}")

        data_files = project.get("tool", {}).get("setuptools", {}).get("data-files", {})
        web_assets = data_files.get("share/einkxt-book-converter/web", [])
        if "web/server-api.js" not in web_assets:
            errors.append("web/server-api.js is not included in installed web assets")
        if "web/version.json" not in web_assets:
            errors.append("web/version.json is not included in installed web assets")

        changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
        roadmap = (root / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
        if not changelog.startswith(f"## Stage {stage} — "):
            errors.append("web manifest stage does not match the latest CHANGELOG stage")
        if not roadmap.startswith(f"## Stage {stage} "):
            errors.append("web manifest stage does not match the latest ROADMAP stage")
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        errors.append(f"could not audit version metadata: {error}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="project root (defaults to repository root)")
    args = parser.parse_args()
    errors = audit_web_build(args.root.resolve())
    if errors:
        print("Web/build version audit failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    manifest = json.loads((args.root / "web" / "version.json").read_text(encoding="utf-8"))
    print(f"Web/build version audit passed: v{manifest['version']} · Stage {manifest['stage']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
