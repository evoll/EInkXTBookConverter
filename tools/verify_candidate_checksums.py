#!/usr/bin/env python3
"""Verify the SHA256SUMS shipped with an EInkXT beta candidate."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re


def verify(directory: Path) -> int:
    manifest = directory / "SHA256SUMS"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("SHA256SUMS must be a regular file.")
    if manifest.stat().st_size > 64 * 1024:
        raise ValueError("SHA256SUMS exceeds the 64 KiB limit.")
    seen: set[str] = set()
    exact_names: set[str] = set()
    for line in manifest.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-fA-F]{64})  ([A-Za-z0-9][A-Za-z0-9._-]*)", line)
        if not match:
            raise ValueError("Invalid checksum entry.")
        digest, name = match.groups()
        if name.casefold() in seen or name.casefold() == "sha256sums":
            raise ValueError(f"Duplicate or reserved checksum name: {name}")
        seen.add(name.casefold())
        exact_names.add(name)
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing regular file: {name}")
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != digest.lower():
            raise ValueError(f"Checksum mismatch: {name}")
    if not seen:
        raise ValueError("Empty checksum manifest.")
    for path in directory.iterdir():
        if path.name != "SHA256SUMS" and path.name not in exact_names:
            raise ValueError(f"Unlisted candidate entry: {path.name}")
    return len(seen)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    try:
        count = verify(args.directory)
    except (OSError, UnicodeError, ValueError) as exc:
        parser.exit(1, f"Verification failed: {exc}\n")
    print(f"Verified {count} files.")


if __name__ == "__main__":
    main()
