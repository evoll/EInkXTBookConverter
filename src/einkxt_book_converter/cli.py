from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .conversion.calibre import BackendUnavailable, find_ebook_convert
from .conversion.dispatcher import convert_file
from .conversion_options import ConversionOptions


def main() -> int:
    parser = argparse.ArgumentParser(prog="einkxt-book-converter")
    parser.add_argument("source", nargs="?", type=Path, help="Input ebook")
    parser.add_argument("destination", nargs="?", type=Path, help="Output ebook")
    parser.add_argument("--no-clean", action="store_true", help="Disable cleanup/normalization options")
    parser.add_argument("--backend", choices=("native", "calibre", "auto"), default="native", help="Conversion engine (native is the default; Calibre is optional)")
    parser.add_argument("--check-backend", action="store_true", help="Check Calibre CLI")
    parser.add_argument("--preset", choices=ConversionOptions.preset_names(), default="balanced", help="Named conversion settings preset")
    parser.add_argument("--options-json", type=Path, help="Load conversion settings from a JSON file (overrides preset values)")
    parser.add_argument("--txt-encoding", choices=("auto", "utf-8", "utf-8-sig", "cp1251", "cp1252", "latin-1", "utf-16", "utf-16-le", "utf-16-be", "utf-32", "utf-32-le", "utf-32-be"), default=None, help="TXT/Markdown input encoding (default: auto)")
    parser.add_argument("--txt-line-mode", choices=("paragraphs", "lines"), default=None, help="TXT line interpretation: join wrapped lines into paragraphs or keep each line separately")
    parser.add_argument("--paragraph-detection", choices=("auto", "blank-lines", "single-line", "none"), default=None, help="TXT paragraph detection strategy")
    parser.add_argument("--pdf-page-size", choices=("A4", "A5", "A6", "LETTER", "LEGAL"), default=None, help="PDF output page size")
    parser.add_argument("--long-section-threshold-words", type=int, default=8000, help="Flag sections at or above this word count during --analyze")
    parser.add_argument("--no-chapter-split-suggestions", action="store_true", help="Hide advisory chapter split proposals during --analyze")
    parser.add_argument("--analyze", action="store_true", help="Analyze source structure without converting")
    parser.add_argument("--report", type=Path, help="Write cleanup/structure report as JSON (used with --analyze)")
    args = parser.parse_args()

    if args.check_backend:
        executable = find_ebook_convert()
        if executable:
            print(f"Calibre backend found: {executable}")
            return 0
        print("Calibre backend not found. Install Calibre and add ebook-convert to PATH.")
        return 2

    if args.analyze:
        if not args.source:
            parser.error("source is required with --analyze")
        try:
            from .importers.fb2 import import_fb2
            from .importers.fb2_archive import import_fb2_zip
            from .importers.fb3 import import_fb3
            from .importers.epub import import_epub
            from .importers.mobi import import_mobi
            from .importers.kf8 import import_kf8
            from .importers.pdf import import_pdf
            from .importers.text import import_txt, import_markdown, inspect_text_encoding
            from .engine.cleanup import clean_book
            ext = args.source.suffix.lower()
            source_name = args.source.name.lower()
            text_report = None
            if ext == ".txt":
                text_report = inspect_text_encoding(args.source)
                book = import_txt(args.source, encoding="auto")
            elif ext in {".md", ".markdown"}:
                text_report = inspect_text_encoding(args.source)
                book = import_markdown(args.source, encoding="auto")
            elif ext == ".pdf":
                book = import_pdf(args.source)
            elif source_name.endswith((".fb2.zip", ".fbz")):
                book = import_fb2_zip(args.source)
            elif source_name.endswith(".fb3.zip") or ext == ".fb3":
                book = import_fb3(args.source)
            elif ext == ".fb2":
                book = import_fb2(args.source)
            elif ext == ".mobi":
                book = import_mobi(args.source)
            elif ext in {".azw3", ".azw8"}:
                book = import_kf8(args.source)
            else:
                book = import_epub(args.source)
            report = clean_book(book)
            from .engine.structure_audit import analyze_book_structure
            structure = analyze_book_structure(book, long_section_words=args.long_section_threshold_words)
            payload = {
                "source": str(args.source), "format": book.source_format,
                "metadata": {"title": book.metadata.title, "authors": book.metadata.authors, "language": book.metadata.language},
                "resource_count": len(book.resources), "changes": report.changes,
                "warnings": report.warnings, "broken_resource_refs": report.broken_resource_refs,
                "node_counts_before": report.node_counts_before,
                "node_counts_after": report.node_counts_after,
                "resource_audit": book.properties.get("resource_audit", {}),
                "resource_usage": book.properties.get("resource_usage", {}),
                "resource_repair_suggestions": book.properties.get("resource_repair_suggestions", []),
                "text_encoding": text_report,
                "text_paragraphs": len(book.bodies[0].children) if text_report and book.bodies else 0,
                "structure": {
                    "heading_count": structure.heading_count,
                    "section_count": structure.section_count,
                    "issues": [issue.__dict__ for issue in structure.issues],
                    "split_proposals": [] if args.no_chapter_split_suggestions else [proposal.__dict__ for proposal in structure.split_proposals],
                },
            }
            encoded = json.dumps(payload, ensure_ascii=False, indent=2)
            if args.report:
                args.report.write_text(encoded + "\n", encoding="utf-8")
            print(encoded)
            return 0
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"Error: {exc}")
            return 1

    if not args.source or not args.destination:
        parser.error("source and destination are required unless --check-backend or --analyze is used")
    try:
        options = ConversionOptions.preset(args.preset)
        if args.options_json:
            data = json.loads(args.options_json.read_text(encoding="utf-8"))
            options = ConversionOptions.from_dict({**options.to_dict(), **data})
        if args.txt_encoding is not None:
            options.txt_encoding = args.txt_encoding
        if args.txt_line_mode is not None:
            options.txt_line_mode = args.txt_line_mode
        if args.paragraph_detection is not None:
            options.paragraph_detection = args.paragraph_detection
        if args.pdf_page_size is not None:
            options.pdf_page_size = args.pdf_page_size
        options.backend = args.backend
        options.validate()
        convert_file(args.source, args.destination, clean=(not args.no_clean and options.cleanup), backend=args.backend, options=options)
    except (BackendUnavailable, OSError, RuntimeError, ValueError, NotImplementedError) as exc:
        print(f"Error: {exc}")
        return 1
    print(f"Converted: {args.destination}")
    return 0
