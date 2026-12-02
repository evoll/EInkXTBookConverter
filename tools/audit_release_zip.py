#!/usr/bin/env python3
"""Audit a distributable EInkXT Book Converter ZIP before publishing it."""
from __future__ import annotations

import argparse
import json
import re
import stat
import sys
import unicodedata
import zipfile
from pathlib import PurePosixPath

ROOT = "EInkXTBookConverter"
REQUIRED_FILES = (
    "pyproject.toml",
    "README.md",
    "LICENSE",
    "src/einkxt_book_converter/__init__.py",
)
REQUIRED_DIRS = ("tests", "docs", "tools")
FORBIDDEN = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
MAX_MEMBERS = 10_000
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 256 * 1024 * 1024
WINDOWS_RESERVED = re.compile(r"^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:[.].*)?$", re.IGNORECASE)


def audit_archive(path: str, expected_version: str | None = None) -> dict:
    errors: list[str] = []
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if not members:
            errors.append("archive is empty")
        if len(members) > MAX_MEMBERS:
            errors.append(f"too many ZIP members: {len(members)}")
        names: set[str] = set()
        folded: set[str] = set()
        normalized_folded: set[str] = set()
        total = 0
        for info in members:
            name = info.filename
            if name in names:
                errors.append(f"duplicate ZIP member: {name}")
            names.add(name)
            if name.casefold() in folded:
                errors.append(f"case-insensitive path collision: {name}")
            folded.add(name.casefold())
            normalized_name = unicodedata.normalize("NFC", name)
            if normalized_name != name:
                errors.append(f"non-NFC Unicode path: {name}")
            normalized_key = normalized_name.casefold()
            if normalized_key in normalized_folded:
                errors.append(f"Unicode-normalized path collision: {name}")
            normalized_folded.add(normalized_key)
            if "\\" in name:
                errors.append(f"backslash in ZIP path: {name}")
            path_obj = PurePosixPath(name)
            raw_path = name[:-1] if name.endswith("/") else name
            if path_obj.is_absolute() or ".." in path_obj.parts:
                errors.append(f"unsafe ZIP path: {name}")
            if not raw_path or path_obj.as_posix() != raw_path:
                errors.append(f"non-canonical ZIP path: {name}")
            for part in path_obj.parts:
                if any(ord(char) < 32 or ord(char) == 127 for char in part):
                    errors.append(f"control character in ZIP path: {name}")
                if ":" in part:
                    errors.append(f"colon or alternate data stream in ZIP path: {name}")
                if part.endswith((" ", ".")):
                    errors.append(f"Windows-ambiguous ZIP path component: {name}")
                if WINDOWS_RESERVED.fullmatch(part.split(".", 1)[0]):
                    errors.append(f"Windows reserved device name in ZIP path: {name}")
            if not path_obj.parts or path_obj.parts[0] != ROOT:
                errors.append(f"unexpected archive root: {name}")
            if any(part in FORBIDDEN for part in path_obj.parts):
                errors.append(f"development cache included: {name}")
            if name.endswith(".pyc"):
                errors.append(f"compiled bytecode included: {name}")
            mode = info.external_attr >> 16
            kind = stat.S_IFMT(mode)
            if kind == stat.S_IFLNK:
                errors.append(f"symbolic link in ZIP: {name}")
            elif kind == stat.S_IFDIR and not name.endswith("/"):
                errors.append(f"directory entry missing trailing slash: {name}")
            elif info.is_dir() and kind not in (0, stat.S_IFDIR):
                errors.append(f"directory name has non-directory mode: {name}")
            elif kind not in (0, stat.S_IFREG, stat.S_IFDIR):
                errors.append(f"special file in ZIP: {name}")
            if info.is_dir() and info.file_size:
                errors.append(f"directory ZIP entry contains data: {name}")
            if info.flag_bits & 1:
                errors.append(f"encrypted ZIP member: {name}")
            if info.file_size > MAX_FILE_BYTES:
                errors.append(f"member exceeds size limit: {name}")
            total += info.file_size
        if total > MAX_TOTAL_BYTES:
            errors.append("archive exceeds total uncompressed size limit")

        file_names = {n.rstrip("/") for n in names if not n.endswith("/")}
        for required in REQUIRED_FILES:
            if f"{ROOT}/{required}" not in file_names:
                errors.append(f"required release file missing: {required}")
        for required in REQUIRED_DIRS:
            prefix = f"{ROOT}/{required}/"
            if not any(n.startswith(prefix) for n in file_names):
                errors.append(f"required release directory missing or empty: {required}")

        project_version = None
        metadata = f"{ROOT}/pyproject.toml"
        if metadata in names:
            try:
                raw = archive.read(metadata)
                if len(raw) > 1024 * 1024:
                    errors.append("pyproject.toml exceeds 1 MiB")
                else:
                    metadata_text = raw.decode("utf-8")
                    project_section = re.search(
                        r"(?ms)^\[project\]\s*$(.*?)(?=^\[|\Z)",
                        metadata_text,
                    )
                    version_match = re.search(
                        r"""(?m)^version\s*=\s*(['"])(.*?)\1\s*(?:#.*)?$""",
                        project_section.group(1) if project_section else "",
                    )
                    project_version = version_match.group(2) if version_match else None
                    if not isinstance(project_version, str) or not project_version:
                        errors.append("project.version missing from pyproject.toml")
                    elif expected_version and project_version != expected_version:
                        errors.append(
                            f"version mismatch: archive has {project_version}, expected {expected_version}"
                        )
            except (UnicodeDecodeError, ValueError, TypeError) as exc:
                errors.append(f"invalid pyproject.toml: {exc}")

        # Verify CRCs while bounding actual decompressed bytes.
        actual_total = 0
        for info in members:
            actual_file = 0
            try:
                with archive.open(info) as stream:
                    while chunk := stream.read(64 * 1024):
                        actual_file += len(chunk)
                        actual_total += len(chunk)
                        if actual_file > MAX_FILE_BYTES or actual_total > MAX_TOTAL_BYTES:
                            errors.append("actual decompressed data exceeds safety limit")
                            break
                if actual_file != info.file_size:
                    errors.append(f"size mismatch while reading ZIP member: {info.filename}")
            except (OSError, RuntimeError, NotImplementedError, zipfile.BadZipFile) as exc:
                errors.append(f"cannot read ZIP member {info.filename}: {exc}")
            if actual_file > MAX_FILE_BYTES or actual_total > MAX_TOTAL_BYTES:
                break

    return {"valid": not errors, "project_version": project_version, "errors": errors}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", help="release ZIP to audit")
    parser.add_argument("--expected-version", help="require this project version")
    parser.add_argument("--json", action="store_true", help="print JSON report")
    args = parser.parse_args(argv)
    try:
        report = audit_archive(args.archive, args.expected_version)
    except (OSError, zipfile.BadZipFile) as exc:
        report = {"valid": False, "project_version": None, "errors": [str(exc)]}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    elif report["valid"]:
        print(f"Release archive OK (version {report['project_version']})")
    else:
        for error in report["errors"]:
            print(f"ERROR: {error}", file=sys.stderr)
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
