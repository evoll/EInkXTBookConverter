"""Opt-in real-book smoke tests. Downloads are hash-pinned and never committed."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import time
import urllib.request

from einkxt_book_converter.engine.native import convert_native, import_native_book, _normalized_text_signature

MANIFEST = Path(__file__).resolve().parents[1] / "tests/corpus/public_domain.json"
MAX_BYTES = 32 * 1024 * 1024
FORMATS = ("fb2", "fb2.zip", "fb3", "fb3.zip", "epub")


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(book) -> dict:
    images = {hashlib.sha256(data).hexdigest() for media, data in book.resources.values()
              if media.lower().startswith("image/")}
    if book.cover_bytes:
        images.add(hashlib.sha256(book.cover_bytes).hexdigest())
    # XML formats can move whitespace between text and tail nodes.
    text = "".join(_normalized_text_signature(book).split()).encode("utf-8")
    return {"text": hashlib.sha256(text).hexdigest(), "images": images,
            "title": book.metadata.title, "authors": tuple(book.metadata.authors)}


def compare(expected: dict, path: Path) -> dict:
    actual = fingerprint(import_native_book(path))
    return {"text_equal": actual["text"] == expected["text"],
            "title_equal": actual["title"] == expected["title"],
            "authors_equal": actual["authors"] == expected["authors"],
            "images_expected": len(expected["images"]),
            "images_retained": len(expected["images"] & actual["images"])}


def passed(check: dict) -> bool:
    return (check["text_equal"] and check["title_equal"] and check["authors_equal"]
            and check["images_expected"] == check["images_retained"])


def prepare(entry: dict, cache: Path, download: bool) -> Path:
    book_id = entry["id"]
    if not book_id.isdecimal():
        raise ValueError("Invalid Gutenberg ID")
    path = cache / f"{book_id}.epub"
    if path.exists() and digest(path) == entry["sha256"]:
        return path
    if not download:
        raise ValueError("Missing or changed cached book; use --download to fetch it")
    cache.mkdir(parents=True, exist_ok=True)
    url = f"https://www.gutenberg.org/ebooks/{book_id}.epub3.images"
    request = urllib.request.Request(url, headers={"User-Agent": "EInkXT-Book-Converter-corpus-test/1"})
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as tmp:
        temp = Path(tmp.name)
    try:
        with temp.open("wb") as tmp:
            with urllib.request.urlopen(request, timeout=60) as response:
                total = 0
                while chunk := response.read(64 * 1024):
                    total += len(chunk)
                    if total > MAX_BYTES:
                        raise ValueError("Download exceeds corpus size limit")
                    tmp.write(chunk)
        if digest(temp) != entry["sha256"]:
            raise ValueError("Downloaded edition differs from pinned SHA-256")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/einkxt-corpus")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    results = []
    with tempfile.TemporaryDirectory(prefix="einkxt-corpus-") as directory:
        out = Path(directory)
        for entry in json.loads(MANIFEST.read_text(encoding="utf-8")):
            record = {"id": entry["id"], "title": entry["title"], "routes": []}
            results.append(record)
            try:
                source = prepare(entry, args.cache, args.download)
                book = import_native_book(source)
                record.update(bodies=len(book.bodies), resources=len(book.resources),
                              text_characters=len(_normalized_text_signature(book)))
                expected = fingerprint(book)
                del book
            except Exception as exc:
                record["error"] = str(exc)
                continue
            for clean in (False, True):
                for extension in FORMATS:
                    route = {"format": extension, "cleanup": clean}
                    record["routes"].append(route)
                    target = out / f'{entry["id"]}-{int(clean)}.{extension}'
                    started = time.monotonic()
                    try:
                        convert_native(source, target, clean=clean)
                        route["output"] = compare(expected, target)
                        if extension != "epub":
                            returned = out / f'{entry["id"]}-{int(clean)}-{extension}.epub'
                            convert_native(target, returned, clean=False)
                            route["roundtrip"] = compare(expected, returned)
                        route["ok"] = passed(route["output"]) and passed(route.get("roundtrip", route["output"]))
                    except Exception as exc:
                        route.update(ok=False, error=str(exc))
                    route["seconds"] = round(time.monotonic() - started, 3)
    report = {"books": results}
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return int(any("error" in book or any(not r["ok"] for r in book["routes"]) for book in results))


if __name__ == "__main__":
    raise SystemExit(main())
