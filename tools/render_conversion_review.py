#!/usr/bin/env python3
"""Render source PDF and native PDF → EPUB → PDF reflow for visual review."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tempfile

from einkxt_book_converter.conversion.dispatcher import convert_file


def render_pages(source: Path, folder: Path, prefix: str, limit: int) -> dict:
    try:
        import pypdfium2 as pdfium
    except ImportError as error:
        raise RuntimeError("Install the pdf-ocr extra to render PDF previews.") from error
    document = pdfium.PdfDocument(str(source))
    pages = []
    try:
        count = len(document)
        for index in range(min(count, limit)):
            page = document[index]
            try:
                width, height = page.get_size()
                if width <= 0 or height <= 0:
                    raise ValueError("Invalid PDF page dimensions")
                scale = min(1.5, 1200 / max(width, height))
                bitmap = page.render(scale=scale)
                try:
                    image = bitmap.to_pil()
                    name = f"{prefix}-{index + 1}.png"
                    image.save(folder / name)
                    pages.append(name)
                finally:
                    bitmap.close()
            finally:
                page.close()
    finally:
        document.close()
    return {"page_count": count, "images": pages}


def create_review(source: Path, destination: Path, limit: int = 6) -> dict:
    source = source.resolve(strict=True)
    if source.suffix.lower() != ".pdf":
        raise ValueError("The source must be a PDF.")
    if not 1 <= limit <= 20:
        raise ValueError("Page limit must be between 1 and 20.")
    # Refuse to overwrite an existing review directory.
    destination.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="einkxt-review-") as temporary:
        temporary = Path(temporary)
        epub, reflow = temporary / "book.epub", temporary / "reflow.pdf"
        convert_file(source, epub, clean=False)
        convert_file(epub, reflow, clean=False)
        report = {"source": source.name, "source_pdf": render_pages(source, destination, "source", limit),
                  "reflow_pdf": render_pages(reflow, destination, "reflow", limit)}
    (destination / "review.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sections = []
    for key, title in (("source_pdf", "Source PDF"), ("reflow_pdf", "Reflowed PDF")):
        result = report[key]
        images = "".join(f'<figure><img src="{name}" alt="Page {i}"><figcaption>Page {i}</figcaption></figure>'
                         for i, name in enumerate(result["images"], 1))
        sections.append(f"<section><h2>{title} ({result['page_count']} pages)</h2>{images}</section>")
    markup = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Conversion review</title>
<style>body{font:16px system-ui;margin:1rem}main{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}figure{margin:0 0 1rem}img{width:100%;border:1px solid #999}figcaption{color:#555}</style>
<h1>PDF reflow review</h1><p>Pages may differ after reflow. Inspect text order, tables, links and notes. Page images are a review aid.</p><main>""" + "".join(sections) + "</main></html>"
    (destination / "index.html").write_text(markup, encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="New directory for the review")
    parser.add_argument("--pages", type=int, default=6)
    args = parser.parse_args()
    create_review(args.source, args.output, args.pages)
    print(args.output / "index.html")


if __name__ == "__main__":
    main()
