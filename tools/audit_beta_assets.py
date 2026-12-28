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


def audit_archive_members(archive: zipfile.ZipFile) -> set[str]:
    """Reject ambiguous, unsafe or damaged archives before distribution."""
    seen = set()
    members = set()
    for info in archive.infolist():
        name = info.filename
        parts = name.rstrip("/").split("/")
        if (not name or "\\" in name or name.startswith("/") or
                any(part in {"", ".", ".."} for part in parts) or
                (info.external_attr >> 16) & 0o170000 == 0o120000):
            raise ValueError(f"Unsafe archive member: {name!r}")
        normalized = name.rstrip("/").casefold()
        if normalized in seen:
            raise ValueError(f"Duplicate archive member: {name!r}")
        seen.add(normalized)
        if parts[-1].lower() == ".env" or parts[-1].lower().endswith((".p12", ".pfx", ".pem", ".key", ".jks", ".keystore")):
            raise ValueError(f"Credential file in archive: {name!r}")
        members.add(name)
    damaged = archive.testzip()
    if damaged:
        raise ValueError(f"Corrupt archive member: {damaged!r}")
    return members


def audit_assets(directory: Path, version: str, *, commit: str | None = None,
                 repository: str | None = None, run_id: str | None = None,
                 run_attempt: str | None = None) -> dict[str, str]:
    import json
    try:
        from .stage_version import version_stage
    except ImportError:
        from stage_version import version_stage
    version_stage(version)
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
            members = audit_archive_members(archive)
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
    try:
        from .create_candidate_manifest import candidate_manifest
    except ImportError:
        from create_candidate_manifest import candidate_manifest
    provenance = directory / "candidate-manifest.json"
    if provenance.is_symlink() or not provenance.is_file():
        raise ValueError("Missing regular asset: candidate-manifest.json")
    if provenance.stat().st_size > 64 * 1024:
        raise ValueError("Candidate manifest exceeds the 64 KiB limit")
    record = json.loads(provenance.read_text(encoding="utf-8"))
    try:
        expected_record = candidate_manifest(version, record["repository"], record["commit"],
                                             record["workflow_run_id"], record["workflow_run_attempt"])
    except (KeyError, TypeError) as exc:
        raise ValueError("Invalid candidate manifest") from exc
    if record != expected_record:
        raise ValueError("Candidate manifest does not match the candidate version or provenance schema")
    for key, expected in (("commit", commit), ("repository", repository),
                          ("workflow_run_id", run_id), ("workflow_run_attempt", run_attempt)):
        if expected is not None and record[key] != expected:
            raise ValueError(f"Candidate manifest {key} does not match the expected build")
    with provenance.open("rb") as stream:
        hashes[provenance.name] = hashlib.file_digest(stream, "sha256").hexdigest()
    verifier = directory / "verify-checksums.py"
    if verifier.is_symlink() or not verifier.is_file():
        raise ValueError("Missing regular asset: verify-checksums.py")
    with verifier.open("rb") as stream:
        hashes[verifier.name] = hashlib.file_digest(stream, "sha256").hexdigest()
    return hashes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--version", required=True)
    parser.add_argument("--write-checksums", action="store_true")
    parser.add_argument("--commit")
    parser.add_argument("--repository")
    parser.add_argument("--run-id")
    parser.add_argument("--run-attempt")
    args = parser.parse_args()
    hashes = audit_assets(args.directory, args.version, commit=args.commit, repository=args.repository,
                          run_id=args.run_id, run_attempt=args.run_attempt)
    output = "".join(f"{digest}  {name}\n" for name, digest in sorted(hashes.items()))
    if args.write_checksums:
        (args.directory / "SHA256SUMS").write_text(output, encoding="utf-8")
    print(output, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
