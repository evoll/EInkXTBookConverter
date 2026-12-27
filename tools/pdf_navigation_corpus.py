"""Render pinned public EPUB editions and verify native PDF link destinations."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from pypdf import PdfReader

if __package__:
    from .corpus_smoke import MANIFEST as GUTENBERG, prepare as prepare_gutenberg
    from .extended_corpus_smoke import MANIFEST as EXTENDED, prepare as prepare_extended
else:
    from corpus_smoke import MANIFEST as GUTENBERG, prepare as prepare_gutenberg
    from extended_corpus_smoke import MANIFEST as EXTENDED, prepare as prepare_extended

from einkxt_book_converter.engine.native import import_native_book
from einkxt_book_converter.engine.scoped_links import audit_scoped_links
from einkxt_book_converter.exporters.pdf import export_pdf

# Independent pinned editions with visible, resolvable internal links.
MINIMUM_RESOLVED = {"11": 12, "21": 671, "1342": 164, "2600": 382, "standard-castle-rackrent": 101}


def inspect_pdf(path: Path) -> dict:
    reader = PdfReader(path)
    page_ids = {page.indirect_reference.idnum for page in reader.pages}
    count = invalid = 0
    for page in reader.pages:
        for reference in page.get("/Annots", []):
            annotation = reference.get_object()
            if "/Dest" not in annotation:
                continue
            count += 1
            dest = annotation["/Dest"]
            if not isinstance(dest, list) or not dest or getattr(dest[0], "idnum", None) not in page_ids:
                invalid += 1
    return {"pages": len(reader.pages), "pdf_internal_annotations": count,
            "invalid_page_destinations": invalid}


def check(source: Path, output: Path, minimum: int) -> dict:
    book = import_native_book(source)
    baseline = audit_scoped_links(book)
    export_pdf(book, output)
    result = inspect_pdf(output)
    result.update(source_internal=baseline.internal, source_resolved=baseline.resolved)
    # A wrapped or nested link can create multiple annotations. This is a
    # coverage floor and destination-integrity check, not exact visual parity.
    result["ok"] = (baseline.resolved >= minimum
                    and result["pdf_internal_annotations"] >= baseline.resolved
                    and result["invalid_page_destinations"] == 0)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gutenberg-cache", type=Path, required=True)
    parser.add_argument("--extended-cache", type=Path, required=True)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    books = {entry["id"]: (entry, args.gutenberg_cache, prepare_gutenberg)
             for entry in json.loads(GUTENBERG.read_text(encoding="utf-8"))}
    books.update({entry["id"]: (entry, args.extended_cache, prepare_extended)
                  for entry in json.loads(EXTENDED.read_text(encoding="utf-8"))})
    records = []
    with tempfile.TemporaryDirectory(prefix="einkxt-pdf-navigation-") as directory:
        for identity, minimum in MINIMUM_RESOLVED.items():
            record = {"id": identity}
            records.append(record)
            try:
                entry, cache, prepare = books[identity]
                source = prepare(entry, cache, args.download)
                record.update(check(source, Path(directory) / f"{identity}.pdf", minimum))
            except Exception as error:
                record.update(ok=False, error=str(error))
    report = json.dumps({"books": records}, ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report + "\n", encoding="utf-8")
    print(report)
    return int(not all(record["ok"] for record in records))


if __name__ == "__main__":
    raise SystemExit(main())
