#!/usr/bin/env python3
"""Check Android beta assets and the VPS bundle, then optionally write checksums."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import tomllib
import zipfile

SERVER_ROOT = "EInkXTBookConverter-server"
SERVER_FILES = (
    "Dockerfile", "compose.yaml", "env.example", "Caddyfile.example",
    "SERVER-README.RU.md", "SERVER-README.EN.md", "pyproject.toml",
    "web/version.json", "web/vendor/pdfjs/build/pdf.mjs",
    "web/vendor/pdfjs/build/pdf.worker.mjs",
    "web/vendor/tessdata/eng.traineddata.gz", "web/vendor/tessdata/rus.traineddata.gz",
)


def audit_assets(directory: Path, version: str) -> dict[str, str]:
    import json
    import re
    if not re.fullmatch(r"0\.4\.\d+", version):
        raise ValueError("Invalid beta version")
    expected = {
        f"EInkXTBookConverter-{version}-android-arm64.apk": {"arm64-v8a"},
        f"EInkXTBookConverter-{version}-android-arm.apk": {"armeabi-v7a"},
        f"EInkXTBookConverter-{version}-android-universal.apk": {"arm64-v8a", "armeabi-v7a"},
    }
    names = [*expected, f"EInkXTBookConverter-{version}-server.zip"]
    hashes = {}
    for name in names:
        path = directory / name
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"Missing regular asset: {name}")
        with zipfile.ZipFile(path) as archive:
            members = set(archive.namelist())
            if name in expected:
                required = {"AndroidManifest.xml", "classes.dex"} | {
                    f"lib/{abi}/libapp.so" for abi in expected[name]
                }
                if not required <= members:
                    raise ValueError(f"{name}: missing APK entries {sorted(required - members)}")
                actual_abis = {n.split("/")[1] for n in members if n.startswith("lib/") and n.endswith("/libapp.so")}
                allowed_abis = expected[name] | ({"x86_64"} if name.endswith("-universal.apk") else set())
                if not expected[name] <= actual_abis or not actual_abis <= allowed_abis:
                    raise ValueError(f"{name}: unexpected architectures {sorted(actual_abis)}")
            else:
                required = {f"{SERVER_ROOT}/{entry}" for entry in SERVER_FILES}
                if not required <= members:
                    raise ValueError(f"{name}: missing server entries {sorted(required - members)}")
                manifest = json.loads(archive.read(f"{SERVER_ROOT}/web/version.json"))
                project = tomllib.loads(archive.read(f"{SERVER_ROOT}/pyproject.toml").decode())
                if manifest.get("version") != version or project["project"]["version"] != version:
                    raise ValueError(f"{name}: version mismatch")
        with path.open("rb") as stream:
            hashes[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return hashes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--write-checksums", action="store_true")
    args = parser.parse_args()
    hashes = audit_assets(args.directory, args.version)
    output = "".join(f"{digest}  {name}\n" for name, digest in sorted(hashes.items()))
    if args.write_checksums:
        (args.directory / "SHA256SUMS").write_text(output, encoding="utf-8")
    print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
