"""Render pinned public EPUB editions and verify native PDF link destinations."""
from __future__ import annotations

import argparse
import json
import math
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


def _point_in_page(page, x, y) -> bool:
    try:
        x, y = float(x), float(y)
        box = page.mediabox
        return (math.isfinite(x) and math.isfinite(y)
                and float(box.left) - 0.1 <= x <= float(box.right) + 0.1
                and float(box.bottom) - 0.1 <= y <= float(box.top) + 0.1)
    except (TypeError, ValueError, OverflowError):
        return False


def inspect_pdf(path: Path) -> dict:
    reader = PdfReader(path)
    pages = {page.indirect_reference.idnum: page for page in reader.pages}
    count = invalid = invalid_rect = invalid_coords = 0
    for page in reader.pages:
        for reference in page.get("/Annots", []):
            annotation = reference.get_object()
            if "/Dest" not in annotation:
                continue
            count += 1
            rect = annotation.get("/Rect")
            if not (isinstance(rect, list) and len(rect) == 4
                    and _point_in_page(page, rect[0], rect[1])
                    and _point_in_page(page, rect[2], rect[3])
                    and float(rect[0]) < float(rect[2]) and float(rect[1]) < float(rect[3])):
                invalid_rect += 1
            dest = annotation["/Dest"]
            if not isinstance(dest, list) or not dest or getattr(dest[0], "idnum", None) not in pages:
                invalid += 1
            elif not (len(dest) == 5 and dest[1] == "/XYZ"
                      and _point_in_page(pages[dest[0].idnum], dest[2], dest[3])):
                # The native writer emits precise /XYZ anchor destinations.
                invalid_coords += 1
    return {"pages": len(reader.pages), "pdf_internal_annotations": count,
            "invalid_page_destinations": invalid, "invalid_annotation_rectangles": invalid_rect,
            "invalid_destination_coordinates": invalid_coords}


def check(source: Path, output: Path, minimum: int, page_size: str = "A4") -> dict:
    book = import_native_book(source)
    baseline = audit_scoped_links(book)
    export_pdf(book, output, page_size=page_size)
    result = inspect_pdf(output)
    def outline_entries(items):
        for item in items:
            if isinstance(item, list):
                yield from outline_entries(item)
            else:
                yield item

    reader = PdfReader(output)
    outline = list(outline_entries(reader.outline))
    invalid_outline = 0
    for item in outline:
        index = reader.get_destination_page_number(item)
        if index not in range(len(reader.pages)):
            invalid_outline += 1
        elif (item.get("/Type") != "/XYZ" or not _point_in_page(
                reader.pages[index], item.get("/Left"), item.get("/Top"))):
            invalid_outline += 1
    result.update(source_internal=baseline.internal, source_resolved=baseline.resolved,
                  outline_entries=len(outline), invalid_outline_destinations=invalid_outline)
    # A wrapped or nested link can create multiple annotations. This is a
    # coverage floor and destination-integrity check, not exact visual parity.
    result["ok"] = (baseline.resolved >= minimum
                    and result["pdf_internal_annotations"] >= baseline.resolved
                    and result["invalid_page_destinations"] == 0
                    and result["invalid_annotation_rectangles"] == 0
                    and result["invalid_destination_coordinates"] == 0
                    and result["invalid_outline_destinations"] == 0)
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
        cases = [(identity, minimum, "A4") for identity, minimum in MINIMUM_RESOLVED.items()]
        cases.append(("standard-castle-rackrent", MINIMUM_RESOLVED["standard-castle-rackrent"], "A6"))
        for identity, minimum, page_size in cases:
            record = {"id": identity, "page_size": page_size}
            records.append(record)
            try:
                entry, cache, prepare = books[identity]
                source = prepare(entry, cache, args.download)
                record.update(check(source, Path(directory) / f"{identity}-{page_size}.pdf", minimum, page_size))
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
