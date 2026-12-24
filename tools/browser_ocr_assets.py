#!/usr/bin/env python3
"""Materialize the pinned browser OCR runtime for Pages and VPS bundles."""
from __future__ import annotations

import argparse
import hashlib
import io
import tarfile
import time
import urllib.error
import urllib.request
from pathlib import Path

# Archive filename, registry path, SHA-256, exact source-to-destination mapping.
PACKAGES = (
    ("tesseract.js-tesseract.js-7.0.0.tgz", "tesseract.js/-/tesseract.js-7.0.0.tgz",
     "9a93bf51c3387f945d10a24bf8b3a4bf2e45c7c7161b8242aafbaf9d3c4b606a", {
         "dist/tesseract.min.js": "tesseract/tesseract.min.js",
         "dist/worker.min.js": "tesseract/worker.min.js",
         "dist/tesseract.min.js.LICENSE.txt": "tesseract/tesseract.min.js.LICENSE.txt",
         "dist/worker.min.js.LICENSE.txt": "tesseract/worker.min.js.LICENSE.txt",
         "LICENSE.md": "tesseract/LICENSE.md",
     }),
    ("tesseract.js-core-tesseract.js-core-7.0.0.tgz", "tesseract.js-core/-/tesseract.js-core-7.0.0.tgz",
     "ba584355515eaff877552022853c0e71f2cb70466e759d1d6940484929718ee0", {
         name: "tesseract-core/" + name for name in (
             "tesseract-core.js", "tesseract-core.wasm.js", "tesseract-core-relaxedsimd.wasm.js",
             "tesseract-core-relaxedsimd-lstm.wasm.js", "tesseract-core-simd.wasm.js",
             "tesseract-core-lstm.wasm.js", "tesseract-core-simd-lstm.wasm.js", "LICENSE")
     }),
    ("eng-eng-1.0.0.tgz", "@tesseract.js-data/eng/-/eng-1.0.0.tgz",
     "c9bddf2e2f0a214ac7918f3f4a3caf45e09ce8674fe26662ae7787ac8927f7bb",
     {"4.0.0/eng.traineddata.gz": "tessdata/eng.traineddata.gz"}),
    ("rus-rus-1.0.0.tgz", "@tesseract.js-data/rus/-/rus-1.0.0.tgz",
     "57b66bc5becf6ecfeb337c4eecf3d9770e17e3ea9f2c9c28e308c5cd04ce1be2",
     {"4.0.0/rus.traineddata.gz": "tessdata/rus.traineddata.gz"}),
)
MAX_ARCHIVE = 32 * 1024 * 1024
MAX_FILES = 64 * 1024 * 1024


def read_archive(filename: str, registry_path: str, directory: Path | None) -> bytes:
    if directory is not None:
        with (directory / filename).open("rb") as stream:
            return stream.read(MAX_ARCHIVE + 1)
    for attempt in range(3):
        try:
            with urllib.request.urlopen("https://registry.npmjs.org/" + registry_path, timeout=60) as stream:
                return stream.read(MAX_ARCHIVE + 1)
        except (urllib.error.URLError, TimeoutError) as error:
            if isinstance(error, urllib.error.HTTPError) and error.code not in {429, 500, 502, 503, 504}:
                raise
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("Unreachable")


def browser_ocr_assets(directory: Path | None = None) -> dict[str, bytes]:
    assets: dict[str, bytes] = {}
    total = 0
    for filename, registry_path, digest, mapping in PACKAGES:
        data = read_archive(filename, registry_path, directory)
        if len(data) > MAX_ARCHIVE or hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"OCR archive size or SHA-256 mismatch: {filename}")
        found = set()
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            for member in archive:
                if not member.name.startswith("package/"):
                    continue
                source = member.name[len("package/"):]
                if source not in mapping:
                    continue
                target = mapping[source]
                if not member.isfile() or source in found or target in assets or member.size < 0:
                    raise ValueError(f"Unexpected OCR archive entry: {source}")
                total += member.size
                if total > MAX_FILES:
                    raise ValueError("OCR runtime exceeds size limit")
                stream = archive.extractfile(member)
                if stream is None:
                    raise ValueError(f"Unreadable OCR archive entry: {source}")
                assets[target] = stream.read()
                found.add(source)
        if found != mapping.keys():
            raise ValueError(f"Incomplete OCR archive: {filename}")
    return assets


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--archive-dir", type=Path)
    args = parser.parse_args()
    for name, content in browser_ocr_assets(args.archive_dir).items():
        target = args.output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
