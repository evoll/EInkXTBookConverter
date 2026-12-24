#!/usr/bin/env python3
"""Build a self-contained, secret-free VPS deployment archive from tracked sources."""
from __future__ import annotations

import argparse
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "EInkXTBookConverter-server"
SERVER_FILES = {
    "Dockerfile": "Dockerfile",
    "compose.yaml": "compose.yaml",
    "env.example": "env.example",
    "Caddyfile.example": "Caddyfile.example",
    "SERVER-README.RU.md": "SERVER-README.RU.md",
    "SERVER-README.EN.md": "SERVER-README.EN.md",
}


def package(output: Path) -> None:
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "src", "web", "pyproject.toml", "README.md", "LICENSE"],
        cwd=ROOT,
    ).decode().split("\0")
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(filter(None, tracked)):
            path = ROOT / name
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Unexpected source entry: {name}")
            archive.write(path, f"{PREFIX}/{name}")
        for source, target in SERVER_FILES.items():
            archive.write(ROOT / "packaging/api-server" / source, f"{PREFIX}/{target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    package(parser.parse_args().output)
