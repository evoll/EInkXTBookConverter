"""Opt-in, hash-pinned public-source conversion checks. No books are committed."""
from __future__ import annotations

import argparse
import hashlib
from functools import lru_cache
import html
import json
from pathlib import Path
import re
import tempfile
import urllib.parse
import urllib.error
import zipfile

if __package__:
    from .corpus_smoke import fingerprint, passed, compare
    from .corpus_download import download_bytes
else:
    from corpus_smoke import fingerprint, passed, compare
    from corpus_download import download_bytes
from einkxt_book_converter.engine.native import convert_native, import_native_book

MANIFEST = Path(__file__).resolve().parents[1] / "tests/corpus/extended_sources.json"
MAX_BYTES = 64 * 1024 * 1024
HOSTS = {"raw.githubusercontent.com", "github.com", "standardebooks.org"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@lru_cache(maxsize=2)
def fetch(url: str) -> bytes:
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in HOSTS:
        raise ValueError("Source must be an approved HTTPS host")
    for _ in range(3):
        try:
            data = download_bytes(url, MAX_BYTES, "EInkXT-Book-Converter-corpus/1")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
            # A second CDN can serve the same immutable Git revision.
            if isinstance(error, urllib.error.HTTPError) and error.code not in {408, 429, 500, 502, 503, 504}:
                raise
            parts = urllib.parse.urlsplit(url)
            segments = parts.path.lstrip("/").split("/", 3)
            if (parts.hostname != "raw.githubusercontent.com" or len(segments) != 4
                    or not re.fullmatch(r"[0-9a-f]{40}", segments[2])):
                raise
            owner, repo, revision, path = segments
            mirror = f"https://cdn.jsdelivr.net/gh/{owner}/{repo}@{revision}/{path}"
            data = download_bytes(mirror, MAX_BYTES, "EInkXT-Book-Converter-corpus/1")
        # Standard Ebooks may serve an HTML page containing a download refresh.
        if parsed.hostname == "standardebooks.org" and b"<!doctype html" in data[:200].lower():
            match = re.search(rb'<meta http-equiv="refresh" content="0; url=([^"]+)"', data)
            if not match:
                raise ValueError("Standard Ebooks download refresh missing")
            url = urllib.parse.urljoin(url, html.unescape(match[1].decode("utf-8")))
            target = urllib.parse.urlsplit(url)
            if target.scheme != "https" or target.hostname != parsed.hostname or not target.path.startswith("/ebooks/"):
                raise ValueError("Unexpected download refresh")
            continue
        return data
    raise ValueError("Too many download refreshes")


def prepare(entry: dict, cache: Path, download: bool) -> Path:
    name = entry["filename"]
    ident = entry["id"]
    if not re.fullmatch(r"[a-z0-9-]+", ident) or Path(name).name != name or name in (".", ".."):
        raise ValueError("Invalid corpus filename or ID")
    path = cache / ident / name
    if path.exists() and sha(path.read_bytes()) == entry["sha256"]:
        return path
    if not download:
        raise ValueError("Missing or changed cached source; use --download")
    data = fetch(entry["source"])
    if "member" in entry:
        if sha(data) != entry["archive_sha256"]:
            raise ValueError("Archive SHA-256 mismatch")
        import io
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            member = archive.getinfo(entry["member"])
            if member.file_size > MAX_BYTES:
                raise ValueError("Archive member exceeds corpus limit")
            data = archive.read(member)
    if sha(data) != entry["sha256"]:
        raise ValueError("Source SHA-256 mismatch")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp = Path(tmp.name)
        tmp.write(data)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path



def verify_kindle_unpack(path: Path) -> None:
    """Check that an independent reader can extract the generated Kindle book."""
    import mobi
    import shutil
    import xml.etree.ElementTree as ET
    root, output = mobi.extract(str(path))
    try:
        if path.suffix.lower() == ".azw3":
            with zipfile.ZipFile(output) as archive:
                ncx = ET.fromstring(archive.read("OEBPS/toc.ncx"))
                assert any(node.tag.endswith("}content") for node in ncx.iter()), "Missing KF8 navigation"
                documents = [ET.fromstring(archive.read(name)) for name in archive.namelist()
                             if name.startswith("OEBPS/Text/") and name.endswith(".xhtml")]
                assert any("".join(doc.itertext()).strip() for doc in documents), "Empty KF8 text"
        else:
            assert Path(output).read_text(encoding="utf-8").strip(), "Empty MOBI6 text"
    finally:
        shutil.rmtree(root)

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/einkxt-extended-corpus")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--kindleunpack", action="store_true", help="Verify generated Kindle routes with mobi 0.4.1")
    parser.add_argument("--diagnostics", action="store_true", help="Also measure lossy or optional derived formats")
    parser.add_argument("--id", action="append", default=[], help="Run only this corpus ID; repeatable")
    args = parser.parse_args()
    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    unknown = set(args.id) - {entry["id"] for entry in entries}
    if unknown:
        parser.error("Unknown corpus IDs: " + ", ".join(sorted(unknown)))
    books = []
    with tempfile.TemporaryDirectory(prefix="einkxt-extended-") as directory:
        for entry in entries:
            if args.id and entry["id"] not in args.id:
                continue
            result = {"id": entry["id"], "routes": []}
            books.append(result)
            try:
                source = prepare(entry, args.cache, args.download)
                book = import_native_book(source)
                tags = {node.tag.lower() for node in book.walk()}
                missing = set(entry.get("required_tags", [])) - tags
                if missing:
                    raise ValueError("Source is missing expected structures: " + ", ".join(sorted(missing)))
                from einkxt_book_converter.engine.native import _normalized_text_signature
                if len(_normalized_text_signature(book)) < entry.get("min_text_characters", 0):
                    raise ValueError("Source text is shorter than expected")
                expected = fingerprint(book)
                result["source_sha256"] = entry["sha256"]
                del book
            except Exception as exc:
                result["error"] = str(exc)
                continue
            for clean in (False, True):
                for extension in entry["routes"]:
                    route = {"format": extension, "cleanup": clean}
                    result["routes"].append(route)
                    target = Path(directory) / f'{entry["id"]}-{int(clean)}.{extension}'
                    try:
                        convert_native(source, target, clean=clean)
                        check = compare(expected, target, check_metadata=extension == "md",
                                        check_rights=extension in {"md", "epub", "epub2", "epub3", "kepub.epub", "fb2", "fb2.zip", "fb3", "fb3.zip", "docx", "odt"})
                        check["authors_checked"] = bool(expected["authors"])
                        # Some input formats have no title or author metadata.
                        if not expected["authors"]:
                            check["authors_equal"] = True
                        if args.kindleunpack and extension in {"mobi", "azw3"}:
                            verify_kindle_unpack(target)
                            check["kindleunpack_verified"] = True
                        route.update(check=check, ok=passed(check))
                    except Exception as exc:
                        route.update(ok=False, error=str(exc))
            if entry["id"] == "white-nights":
                # These files are generated from the public text, not independent editions.
                derived = ["epub2", "epub3", "kepub.epub", "fb2.zip", "fb3", "fb3.zip",
                           "mobi", "azw", "azw3", "azw8", "docx", "odt", "rtf"]
                diagnostics = ["pdf", "kfx", "md"] if args.diagnostics else []
                result["derived"] = []
                for extension in derived + diagnostics:
                    route = {"format": extension, "diagnostic": extension in diagnostics}
                    result["derived"].append(route)
                    target = Path(directory) / ("derived." + extension)
                    try:
                        convert_native(source, target, clean=False)
                        check = compare(expected, target, check_metadata=extension == "md",
                                        check_rights=extension in {"md", "epub", "epub2", "epub3", "kepub.epub", "fb2", "fb2.zip", "fb3", "fb3.zip", "docx", "odt"})
                        if not expected["authors"]:
                            check["authors_equal"] = True
                        route.update(check=check, ok=passed(check))
                    except Exception as exc:
                        route.update(ok=False, error=str(exc))
    report = json.dumps({"books": books}, ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report + "\n", encoding="utf-8")
    print(report)
    return int(any("error" in b or any(not r["ok"] for r in b["routes"])
                   or any(not r["ok"] and not r["diagnostic"] for r in b.get("derived", []))
                   for b in books))


if __name__ == "__main__":
    raise SystemExit(main())
