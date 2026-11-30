"""Native importer for text-based PDF documents.

PDF is a fixed-layout format. This adapter extracts selectable text only;
it does not perform OCR or promise faithful reconstruction of page layout.
"""
from __future__ import annotations

from pathlib import Path

from ..book_model import BookDocument, BookMetadata, ContentNode


class PdfImportError(ValueError):
    """Raised when a PDF cannot be safely read as a text document."""


def import_pdf(path: Path) -> BookDocument:
    path = Path(path)
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("PDF support requires the pypdf package.") from exc

    try:
        reader = PdfReader(str(path), strict=False)
    except Exception as exc:
        raise PdfImportError(f"Cannot parse PDF: {exc}") from exc
    if reader.is_encrypted:
        try:
            unlocked = reader.decrypt("")
        except Exception:
            unlocked = 0
        if not unlocked:
            raise PdfImportError("Encrypted PDF is not supported; remove the password first.")

    metadata = reader.metadata
    title = str(getattr(metadata, "title", "") or "").strip() if metadata else ""
    author = str(getattr(metadata, "author", "") or "").strip() if metadata else ""
    book_metadata = BookMetadata(title=title or path.stem)
    if author:
        book_metadata.authors = [author]

    paragraphs: list[ContentNode] = []
    pages_without_text = 0
    for page_number, page in enumerate(reader.pages, start=1):
        try:
            extracted = page.extract_text() or ""
        except Exception as exc:
            raise PdfImportError(f"Text extraction failed on PDF page {page_number}: {exc}") from exc
        extracted = extracted.replace("\r\n", "\n").replace("\r", "\n")
        if not extracted.strip():
            pages_without_text += 1
            continue
        # Preserve blank-line paragraph boundaries. Single line breaks are
        # treated as PDF line wraps; this is conservative for prose but can
        # affect poetry and other intentionally line-oriented content.
        for chunk in __import__("re").split(r"\n[ \t]*\n+", extracted):
            lines = [line.strip() for line in chunk.split("\n") if line.strip()]
            if lines:
                paragraphs.append(ContentNode("p", text=" ".join(lines)))

    body = ContentNode("body", children=paragraphs)
    book = BookDocument(metadata=book_metadata, bodies=[body] if paragraphs else [], source_format="pdf")
    book.properties["pdf_page_count"] = len(reader.pages)
    book.properties["pdf_pages_without_extractable_text"] = pages_without_text
    book.diagnostics.append(
        "PDF import extracted selectable text only; page geometry, columns, fonts, "
        "tables and scanned text may not be preserved."
    )
    if pages_without_text:
        book.diagnostics.append(f"{pages_without_text} PDF page(s) contained no extractable text; OCR was not performed.")
    return book
