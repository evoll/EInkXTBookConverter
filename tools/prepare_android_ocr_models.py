#!/usr/bin/env python3
"""Download the pinned Tesseract models required by offline Android PDF OCR."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPSTREAM_REVISION = "87416418657359cb625c412a48b6e1d6d41c29bd"
MODELS = {
    # Git blob object IDs and byte lengths from the pinned upstream tree.
    "eng": ("bbef4675053b5b468cdb477053e28b1c698ba08e", 4_113_088),
    "rus": ("b146cb2263acbc6383f8e92ea0ce759537687bb8", 3_861_738),
}


def git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def download_model(language: str, expected_sha: str, expected_size: int) -> bytes:
    url = (
        "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/"
        f"{UPSTREAM_REVISION}/{language}.traineddata"
    )
    blob_url = f"https://api.github.com/repos/tesseract-ocr/tessdata_fast/git/blobs/{expected_sha}"
    error: Exception | None = None
    for attempt, endpoint in enumerate((url, blob_url, url, blob_url, url, blob_url), 1):
        try:
            request = urllib.request.Request(endpoint, headers={
                "User-Agent": "EInkXT-Book-Converter/OCR-model-fetch",
                "Accept": "application/vnd.github+json" if endpoint == blob_url else "application/octet-stream",
            })
            with urllib.request.urlopen(request, timeout=90) as response:
                if endpoint == blob_url:
                    payload = response.read(expected_size * 2 + 4097)
                    if len(payload) > expected_size * 2 + 4096:
                        raise RuntimeError("GitHub blob response exceeds the size limit.")
                    document = json.loads(payload)
                    if not isinstance(document, dict) or document.get("encoding") != "base64" or not isinstance(document.get("content"), str):
                        raise RuntimeError("Unexpected GitHub blob encoding.")
                    data = base64.b64decode("".join(document["content"].split()), validate=True)
                else:
                    data = response.read(expected_size + 1)
            if len(data) != expected_size:
                raise RuntimeError(
                    f"{language}.traineddata size mismatch: expected {expected_size}, got {len(data)}"
                )
            actual_sha = git_blob_sha1(data)
            if actual_sha != expected_sha:
                raise RuntimeError(
                    f"{language}.traineddata integrity check failed: expected {expected_sha}, got {actual_sha}"
                )
            return data
        except (OSError, urllib.error.URLError, RuntimeError, ValueError, KeyError) as caught:
            error = caught
            if attempt < 6:
                time.sleep(min(attempt * 2, 10))
    raise RuntimeError(f"Could not download verified {language} OCR model: {error}") from error


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "mobile/flutter/android/app/src/main/assets/tessdata",
        help="destination for model assets",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for language, (expected_sha, expected_size) in MODELS.items():
        target = args.output_dir / f"{language}.traineddata"
        if target.is_file() and target.stat().st_size == expected_size:
            cached = target.read_bytes()
            if len(cached) == expected_size and git_blob_sha1(cached) == expected_sha:
                print(f"Using verified cached {language} OCR model ({len(cached)} bytes).")
                continue
        data = download_model(language, expected_sha, expected_size)
        temporary = target.with_name(target.name + ".tmp")
        try:
            with temporary.open("wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
        print(f"Prepared verified {language} OCR model ({len(data)} bytes).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
