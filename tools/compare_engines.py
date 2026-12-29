#!/usr/bin/env python3
"""Compare local ebook conversions without modifying inputs or requiring network access."""
from __future__ import annotations

import argparse
import dataclasses
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
from urllib.parse import unquote

from einkxt_book_converter.engine.native import (
    _semantic_text_signature, convert_native, import_native_book,
)
from einkxt_book_converter.xml_nodes import local_name


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def snapshot(book) -> dict:
    text = _semantic_text_signature(book)
    tokens = Counter(re.findall(r"\w+", text.casefold()))
    counts = Counter()
    targets = Counter()
    ids = set()
    fragments = []
    for node in book.walk():
        tag = local_name(node.tag).lower()
        counts[tag] += 1
        attrs = {local_name(k).split(":")[-1].lower(): v for k, v in node.attributes.items()}
        if attrs.get("id"):
            ids.add(attrs["id"])
        semantics = " ".join((attrs.get("type", ""), attrs.get("role", "")))
        if tag == "a":
            href = attrs.get("href", "")
            if href:
                counts["link:fragment" if "#" in href else "link:other"] += 1
                targets[href] += 1
                if href.startswith("#") and len(href) > 1:
                    fragments.append(unquote(href[1:]))
            if "noteref" in semantics or attrs.get("type") == "note":
                counts["note:reference"] += 1
        if tag in {"aside", "section", "note"} and any(
            x in semantics for x in ("footnote", "endnote")
        ):
            counts["note:body"] += 1
    images = {sha256(data) for media, data in book.resources.values()
              if media.lower().startswith("image/")}
    if book.cover_bytes:
        images.add(sha256(book.cover_bytes))
    return {
        "text_hash": sha256("".join(text.split()).encode()),
        "tokens": tokens,
        "counts": counts,
        "images": images,
        "link_targets": targets,
        "unresolved_local_fragments": sum(fragment not in ids for fragment in fragments),
        "metadata": dataclasses.asdict(book.metadata),
    }


def compare(expected: dict, actual: dict) -> dict:
    source_tokens, output_tokens = expected["tokens"], actual["tokens"]
    total = sum(source_tokens.values())
    retained = sum((source_tokens & output_tokens).values())
    keys = sorted(expected["counts"].keys() | actual["counts"].keys())
    lost_links = expected["link_targets"] - actual["link_targets"]
    added_links = actual["link_targets"] - expected["link_targets"]
    lost_images = expected["images"] - actual["images"]
    added_images = actual["images"] - expected["images"]
    return {
        "text_equal_ignoring_whitespace": expected["text_hash"] == actual["text_hash"],
        "tokens_retained": retained, "tokens_source": total,
        "images_source": len(expected["images"]),
        "images_identical": len(expected["images"] & actual["images"]),
        "images_output": len(actual["images"]),
        "images_missing_sha256": sorted(lost_images),
        "images_added_sha256": sorted(added_images),
        "metadata_equal": expected["metadata"] == actual["metadata"],
        "metadata_mismatches": sorted(key for key in expected["metadata"].keys() | actual["metadata"].keys()
                                      if expected["metadata"].get(key) != actual["metadata"].get(key)),
        "links": {
            "source": sum(expected["link_targets"].values()),
            "output": sum(actual["link_targets"].values()),
            "lost": sum(lost_links.values()),
            "added": sum(added_links.values()),
            "lost_examples": dict(sorted(lost_links.items())[:20]),
            "added_examples": dict(sorted(added_links.items())[:20]),
            "unresolved_local_fragments": [
                expected["unresolved_local_fragments"], actual["unresolved_local_fragments"],
            ],
        },
        "structure_counts": {key: [expected["counts"][key], actual["counts"][key]]
                             for key in keys if expected["counts"][key] != actual["counts"][key]},
    }


def external_command(engine: str, executable: str, source: Path, target: Path) -> list[str]:
    if engine == "calibre":
        return [executable, str(source), str(target)]
    if engine == "pandoc":
        # Explicit output format also handles the EPUB 3 writer.
        fmt = "epub3" if target.suffix == ".epub" else target.suffix.lstrip(".")
        return [executable, str(source), "-t", fmt, "-o", str(target)]
    raise ValueError(f"Unknown engine: {engine}")


def run_comparison(source: Path, formats: list[str], engines: list[str], timeout: int) -> dict:
    source = source.resolve(strict=True)
    expected = snapshot(import_native_book(source))
    with source.open("rb") as stream:
        source_hash = hashlib.file_digest(stream, "sha256").hexdigest()
    report = {"source": source.name, "sha256": source_hash, "routes": []}
    with tempfile.TemporaryDirectory(prefix="einkxt-compare-") as directory:
        for engine in engines:
            executable = shutil.which({"calibre": "ebook-convert", "pandoc": "pandoc"}[engine]) if engine != "native" else None
            version = None
            if executable:
                try:
                    flag = "--version"
                    version = subprocess.run([executable, flag], capture_output=True, text=True,
                                             timeout=15, check=True).stdout.splitlines()[0]
                except (OSError, subprocess.SubprocessError, IndexError):
                    version = "unavailable"
            for fmt in formats:
                route = {"engine": engine, "format": fmt, "engine_version": version}
                report["routes"].append(route)
                if engine != "native" and not executable:
                    route.update(status="unavailable")
                    continue
                target = Path(directory) / f"{engine}-{fmt}.{fmt}"
                start = time.monotonic()
                try:
                    if engine == "native":
                        convert_native(source, target, clean=False)
                    else:
                        completed = subprocess.run(external_command(engine, executable, source, target),
                                                   capture_output=True, text=True, timeout=timeout)
                        if completed.returncode:
                            raise RuntimeError(completed.stderr[-2000:] or f"exit {completed.returncode}")
                    if not target.is_file():
                        raise RuntimeError("Engine did not create an output file")
                    actual = snapshot(import_native_book(target))
                    route.update(status="measured", comparison=compare(expected, actual))
                except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                    route.update(status="error", error=str(error))
                finally:
                    route["seconds"] = round(time.monotonic() - start, 3)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path, nargs="+")
    parser.add_argument("--formats", nargs="+", choices=["epub", "fb2", "docx", "odt", "rtf"], default=["epub", "fb2", "docx"])
    parser.add_argument("--engines", nargs="+", choices=["native", "calibre", "pandoc"], default=["native", "calibre", "pandoc"])
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    if args.timeout < 1:
        parser.error("--timeout must be positive")
    if any(args.report.resolve() == source.resolve() for source in args.sources):
        parser.error("--report must not overwrite an input")
    books = []
    for source in args.sources:
        try:
            books.append(run_comparison(source, args.formats, args.engines, args.timeout))
        except (OSError, ValueError, RuntimeError) as error:
            books.append({"source": source.name, "error": str(error), "routes": []})
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps({"schema": 1, "books": books}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Missing optional engines are visible in the report; conversion errors fail the run.
    return int(any("error" in book or any(r["status"] == "error" for r in book["routes"]) for book in books))


if __name__ == "__main__":
    raise SystemExit(main())
