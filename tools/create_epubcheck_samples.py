#!/usr/bin/env python3
"""Create small EPUB packages for the official conformance check."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.epub import export_epub


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    book = BookDocument(
        metadata=BookMetadata(
            title="EPUBCheck CI sample",
            authors=["EInkXT Book Converter"],
            language="en",
        ),
        bodies=[
            ContentNode(
                "body",
                children=[
                    ContentNode("h1", text="A short chapter"),
                    ContentNode(
                        "p",
                        children=[
                            ContentNode("span", text="Plain text with "),
                            ContentNode("em", text="inline emphasis"),
                            ContentNode("span", text="."),
                        ],
                    ),
                ],
            ),
        ],
    )

    epub2 = args.output_dir / "sample-epub2.epub2"
    epub3 = args.output_dir / "sample-epub3.epub"
    kepub = args.output_dir / "sample-kepub.kepub.epub"
    export_epub(book, epub2, version="2.0")
    export_epub(book, epub3, version="3.0")
    export_epub(book, kepub)
    for path in (epub2, epub3, kepub):
        if not path.is_file() or path.stat().st_size == 0:
            raise SystemExit(f"EPUB exporter did not create a non-empty package: {path}")
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
