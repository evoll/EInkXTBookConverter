"""Check internal links and explicit notes through native FictionBook/EPUB round trips."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

if __package__:
    from .corpus_smoke import prepare as prepare_gutenberg
    from .extended_corpus_smoke import MANIFEST as EXTENDED_MANIFEST, prepare as prepare_extended
else:
    from corpus_smoke import prepare as prepare_gutenberg
    from extended_corpus_smoke import MANIFEST as EXTENDED_MANIFEST, prepare as prepare_extended
from einkxt_book_converter.engine.native import convert_native, import_native_book
from einkxt_book_converter.engine.scoped_links import audit_scoped_links
from einkxt_book_converter.engine.footnote_semantics import inspect_footnotes

ROOT = Path(__file__).resolve().parents[1]


def snapshot(path):
    book = import_native_book(path)
    links = audit_scoped_links(book)
    notes = inspect_footnotes(book)
    return links, notes


def summary(links, notes):
    return {"internal": links.internal, "resolved": links.resolved,
            "missing": len(links.missing), "ambiguous": len(links.ambiguous),
            "notes": len(notes.note_ids), "noterefs": len(notes.noteref_ids),
            "notes_without_backlinks": len(notes.notes_without_backlinks),
            "noterefs_without_targets": len(notes.noterefs_without_targets)}


def matches(before, after):
    a, n = before
    b, m = after
    return (b.internal == a.internal and b.resolved >= a.resolved
            and len(b.missing) <= len(a.missing) and len(b.ambiguous) <= len(a.ambiguous)
            and n.note_ids == m.note_ids and n.noteref_ids == m.noteref_ids
            and n.backlinks_by_note == m.backlinks_by_note
            and len(m.notes_without_backlinks) <= len(n.notes_without_backlinks)
            and len(m.noterefs_without_targets) <= len(n.noterefs_without_targets))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/einkxt-navigation")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    gutenberg = json.loads((ROOT / "tests/corpus/public_domain.json").read_text())
    extended = json.loads(EXTENDED_MANIFEST.read_text())
    castle = next(e for e in extended if e["id"] == "standard-castle-rackrent")
    sources = []
    results = []
    for entry in gutenberg:
        try:
            sources.append((entry["id"], prepare_gutenberg(entry, args.cache / "gutenberg", args.download)))
        except Exception as exc:
            results.append({"id": entry["id"], "error": str(exc)})
    try:
        sources.append((castle["id"], prepare_extended(castle, args.cache / "extended", args.download)))
    except Exception as exc:
        results.append({"id": castle["id"], "error": str(exc)})
    with tempfile.TemporaryDirectory(prefix="einkxt-navigation-") as directory:
        for ident, source in sources:
            record = {"id": ident, "routes": []}
            results.append(record)
            try:
                baseline = snapshot(source)
                record["source"] = summary(*baseline)
            except Exception as exc:
                record["error"] = str(exc)
                continue
            for fmt in ("fb2", "fb3.zip", "epub"):
                for clean in (False, True):
                    route = {"format": fmt, "cleanup": clean}
                    record["routes"].append(route)
                    target = Path(directory) / f"{ident}-{int(clean)}.{fmt}"
                    back = Path(directory) / f"{ident}-{int(clean)}-{fmt}-back.epub"
                    try:
                        convert_native(source, target, clean=clean)
                        intermediate = snapshot(target)
                        convert_native(target, back, clean=False)
                        returned = snapshot(back)
                        route["output"] = summary(*intermediate)
                        route["roundtrip"] = summary(*returned)
                        route["ok"] = matches(baseline, intermediate) and matches(baseline, returned)
                    except Exception as exc:
                        route.update(ok=False, error=str(exc))
    payload = json.dumps({"books": results}, ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return int(any("error" in b or any(not r["ok"] for r in b["routes"]) for b in results))


if __name__ == "__main__":
    raise SystemExit(main())
