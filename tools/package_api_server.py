#!/usr/bin/env python3
"""Build a self-contained, secret-free VPS deployment archive from tracked sources."""
from __future__ import annotations

import argparse
import hashlib
import io
import tarfile
import time
import urllib.error
import urllib.request
import subprocess
import zipfile
from pathlib import Path

if __package__:
    from .browser_ocr_assets import browser_ocr_assets
else:
    from browser_ocr_assets import browser_ocr_assets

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


PDFJS_VERSION = "6.5.438"
PDFJS_URL = f"https://registry.npmjs.org/pdfjs-dist/-/pdfjs-dist-{PDFJS_VERSION}.tgz"
PDFJS_SHA256 = "7461aefcd27c4ef0dd76f9ca5760f09466eb6b3f934432670c12132e7b3d6faa"
PDFJS_MAX_ARCHIVE = 16 * 1024 * 1024
PDFJS_MAX_FILES = 32 * 1024 * 1024


def pdfjs_assets(tarball: Path | None = None) -> dict[str, bytes]:
    """Read only the pinned PDF.js runtime files, checking the npm archive hash."""
    if tarball:
        with tarball.open("rb") as stream:
            data = stream.read(PDFJS_MAX_ARCHIVE + 1)
    else:
        for attempt in range(3):
            try:
                with urllib.request.urlopen(PDFJS_URL, timeout=60) as stream:
                    data = stream.read(PDFJS_MAX_ARCHIVE + 1)
                break
            except (urllib.error.URLError, TimeoutError) as error:
                if isinstance(error, urllib.error.HTTPError) and error.code not in {429, 500, 502, 503, 504}:
                    raise
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
    if len(data) > PDFJS_MAX_ARCHIVE or hashlib.sha256(data).hexdigest() != PDFJS_SHA256:
        raise ValueError("PDF.js archive size or SHA-256 does not match the pinned release")
    assets = {}
    total = 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for member in archive:
            if not member.name.startswith("package/"):
                continue
            name = member.name[len("package/"):]
            allowed = name in {"build/pdf.mjs", "build/pdf.worker.mjs", "LICENSE"} or name.startswith(
                ("cmaps/", "standard_fonts/", "wasm/")
            )
            if not allowed or member.isdir():
                continue
            if (not member.isfile() or any(part in {"", ".", ".."} for part in name.split("/"))
                    or name in assets or member.size < 0):
                raise ValueError("Unexpected PDF.js archive entry")
            total += member.size
            if total > PDFJS_MAX_FILES:
                raise ValueError("PDF.js runtime exceeds the size limit")
            stream = archive.extractfile(member)
            if stream is None:
                raise ValueError("Unreadable PDF.js archive entry")
            assets[name] = stream.read()
    if not {"build/pdf.mjs", "build/pdf.worker.mjs", "LICENSE"} <= assets.keys():
        raise ValueError("PDF.js runtime is incomplete")
    return assets


def package(output: Path, pdfjs_tarball: Path | None = None, ocr_archive_dir: Path | None = None) -> None:
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "--", "src", "web", "pyproject.toml", "README.md", "LICENSE"],
        cwd=ROOT,
    ).decode().split("\0")
    assets = {"pdfjs/" + name: data for name, data in pdfjs_assets(pdfjs_tarball).items()}
    assets.update(browser_ocr_assets(ocr_archive_dir))
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(filter(None, tracked)):
            if name.startswith(("web/vendor/pdfjs/", "web/vendor/tesseract/", "web/vendor/tesseract-core/", "web/vendor/tessdata/")):
                continue
            path = ROOT / name
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Unexpected source entry: {name}")
            archive.write(path, f"{PREFIX}/{name}")
        for name, data in sorted(assets.items()):
            info = zipfile.ZipInfo(f"{PREFIX}/web/vendor/{name}")
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
        for source, target in SERVER_FILES.items():
            archive.write(ROOT / "packaging/api-server" / source, f"{PREFIX}/{target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pdfjs-tarball", type=Path, help="Use a local copy of the pinned npm archive")
    parser.add_argument("--ocr-archive-dir", type=Path, help="Directory containing the pinned OCR npm archives")
    args = parser.parse_args()
    package(args.output, args.pdfjs_tarball, args.ocr_archive_dir)
