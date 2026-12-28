#!/usr/bin/env python3
"""Synchronize stage metadata without rewriting historical release notes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re

try:
    from .stage_version import stage_build_number, version_stage
except ImportError:
    from stage_version import stage_build_number, version_stage


def update_stage(root: Path, stage: str, summary: str) -> list[Path]:
    build = stage_build_number(stage)
    if int(build) > 2_100_000_000:
        raise ValueError("Android version code exceeds the supported limit")
    if not summary.strip() or "\n" in summary:
        raise ValueError("A single-line stage summary is required")
    manifest = json.loads((root / "web/version.json").read_text(encoding="utf-8"))
    old = version_stage(manifest["version"])
    if old != manifest["stage"] or int(build) <= int(stage_build_number(old)):
        raise ValueError("The new stage must follow the current synchronized stage")
    old_version, version = f"0.{old}", f"0.{stage}"
    changes: dict[Path, str] = {}

    def read(path: str) -> str:
        return (root / path).read_text(encoding="utf-8")

    def record(path: str, text: str) -> None:
        changes[root / path] = text

    for path in ("pyproject.toml", "src/einkxt_book_converter/__init__.py"):
        text = read(path)
        if old_version not in text:
            raise ValueError(f"{path} lacks the current version")
        record(path, text.replace(old_version, version))
    path = "mobile/flutter/pubspec.yaml"
    text, count = re.subn(r"^version: " + re.escape(old_version + "+" + stage_build_number(old)) + r"$",
                           f"version: {version}+{build}", read(path), flags=re.M)
    if count != 1:
        raise ValueError("Flutter version does not match the current stage")
    record(path, text)
    manifest.update(version=version, stage=stage)
    record("web/version.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    for path in [root / "web/index.html", *(root / "web").glob("*.js")]:
        text = path.read_text(encoding="utf-8")
        text = text.replace(f"v={old}.0", f"v={stage}.0")
        if path.name == "index.html":
            text = text.replace(old_version, version).replace(f"Stage {old}", f"Stage {stage}")
            text = text.replace(f'content="{old}"', f'content="{stage}"')
        changes[path] = text
    text = read("README.md")
    pattern = (r"Project status: active development, version " + re.escape(old_version)
               + r" \(Stages ([0-9.]+)[–-]" + re.escape(old) + r"\)\.")
    text, count = re.subn(pattern, lambda m: f"Project status: active development, version {version} (Stages {m.group(1)}–{stage}).", text, count=1)
    if count != 1:
        raise ValueError("README status does not match the current stage")
    text = text.replace(f"synchronized to {old_version}; Android build number {stage_build_number(old)}",
                        f"synchronized to {version}; Android build number {build}", 1)
    record("README.md", text)
    for path in ("CHANGELOG.md", "docs/ROADMAP.md"):
        heading = (f"## Stage {stage} — {summary.strip()}\n\n"
                   f"- Synchronize version {version} and Android build {build}.\n\n")
        record(path, heading + read(path))
    # All inputs are read and validated before the first write.
    for path, text in changes.items():
        path.write_text(text, encoding="utf-8")
    return list(changes)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage")
    parser.add_argument("--summary", required=True)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        update_stage(args.root, args.stage, args.summary)
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(1, f"Stage update failed: {exc}\n")


if __name__ == "__main__":
    main()
