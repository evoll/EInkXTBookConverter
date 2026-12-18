"""Native importer for text-based PDF documents.

PDF is a fixed-layout format. This adapter extracts selectable text only;
it does not perform OCR or promise faithful reconstruction of page layout.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

from ..book_model import BookDocument, BookMetadata, ContentNode


class PdfImportError(ValueError):
    """Raised when a PDF cannot be safely read as a text document."""


MAX_PDF_FILE_SIZE = 256 * 1024 * 1024
MAX_PDF_PAGE_COUNT = 20_000
MAX_PDF_EXTRACTED_TEXT_CHARS = 16 * 1024 * 1024
MAX_PDF_OCR_PAGES = 1000
MAX_PDF_OCR_PAGE_PIXELS = 40_000_000
PDF_OCR_TIMEOUT_SECONDS = 120


def import_pdf(path: Path, options=None) -> BookDocument:
    path = Path(path)
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("PDF support requires the pypdf package.") from exc

    try:
        source = path.open("rb")
    except OSError as exc:
        raise PdfImportError("Unable to open PDF input.") from exc

    with source:
        try:
            file_size = os.fstat(source.fileno()).st_size
        except OSError as exc:
            raise PdfImportError("Unable to inspect PDF input.") from exc
        if file_size > MAX_PDF_FILE_SIZE:
            raise PdfImportError("PDF file exceeds the 256 MiB input safety limit.")

        try:
            reader = PdfReader(source, strict=False)
        except Exception as exc:
            raise PdfImportError("Cannot parse PDF input; the file may be invalid or malformed.") from exc
        try:
            page_count = len(reader.pages)
        except Exception as exc:
            raise PdfImportError("Cannot read PDF page directory.") from exc
        if page_count > MAX_PDF_PAGE_COUNT:
            raise PdfImportError("PDF exceeds the 20,000-page processing limit.")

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
        extracted_text_chars = 0
        ocr_mode = getattr(options, 'pdf_ocr_mode', 'auto')
        ocr_language = getattr(options, 'pdf_ocr_language', 'rus+eng')
        ocr_dpi = getattr(options, 'pdf_ocr_dpi', 300)
        ocr_document = None
        ocr_page_count = 0
        try:
            for page_number, page in enumerate(reader.pages, start=1):
                try:
                    extracted = page.extract_text() or ''
                except Exception as exc:
                    raise PdfImportError(f'Text extraction failed on PDF page {page_number}.') from exc

                should_ocr = ocr_mode == 'all' or (ocr_mode == 'auto' and not extracted.strip())
                if should_ocr:
                    if ocr_page_count >= MAX_PDF_OCR_PAGES:
                        raise PdfImportError('PDF exceeds the 1,000-page OCR processing limit.')
                    if ocr_document is None:
                        try:
                            import pymupdf
                            import pytesseract
                            from PIL import Image
                        except ImportError as exc:
                            raise PdfImportError("Scanned PDF OCR requires the 'pdf-ocr' extra and Tesseract with the selected language data.") from exc
                        try:
                            ocr_document = pymupdf.open(path)
                            if ocr_document.needs_pass and not ocr_document.authenticate(''):
                                raise PdfImportError('Encrypted PDF is not supported for OCR.')
                        except PdfImportError:
                            raise
                        except Exception as exc:
                            raise PdfImportError('Cannot open PDF for OCR.') from exc
                    image = None
                    pixmap = None
                    try:
                        ocr_page = ocr_document.load_page(page_number - 1)
                        width_px = int(float(ocr_page.rect.width) * ocr_dpi / 72 + 0.5)
                        height_px = int(float(ocr_page.rect.height) * ocr_dpi / 72 + 0.5)
                        if width_px <= 0 or height_px <= 0 or width_px * height_px > MAX_PDF_OCR_PAGE_PIXELS:
                            raise PdfImportError(f'PDF page {page_number} exceeds the 40-megapixel OCR rendering limit.')
                        pixmap = ocr_page.get_pixmap(dpi=ocr_dpi, colorspace=pymupdf.csGRAY, alpha=False)
                        image = Image.frombytes('L', (pixmap.width, pixmap.height), pixmap.samples)
                        extracted = pytesseract.image_to_string(image, lang=ocr_language, config='--psm 3', timeout=PDF_OCR_TIMEOUT_SECONDS)
                    except PdfImportError:
                        raise
                    except Exception as exc:
                        raise PdfImportError(f'OCR failed on PDF page {page_number}; check Tesseract and the selected language data.') from exc
                    finally:
                        if image is not None:
                            image.close()
                        del pixmap
                    ocr_page_count += 1

                extracted_text_chars += len(extracted)
                if extracted_text_chars > MAX_PDF_EXTRACTED_TEXT_CHARS:
                    raise PdfImportError('PDF extracted text exceeds the 16 Mi-character processing limit.')
                extracted = extracted.replace('\r\n', '\n').replace('\r', '\n')
                if not extracted.strip():
                    pages_without_text += 1
                    continue
                # Preserve blank-line paragraph boundaries. Single line breaks are
                # treated as PDF line wraps; this is conservative for prose but can
                # affect poetry and other intentionally line-oriented content.
                for chunk in re.split(r'\n[ \t]*\n+', extracted):
                    lines = [line.strip() for line in chunk.split('\n') if line.strip()]
                    if lines:
                        paragraphs.append(ContentNode('p', text=' '.join(lines)))
        finally:
            if ocr_document is not None:
                ocr_document.close()
        body = ContentNode("body", children=paragraphs)
        book = BookDocument(metadata=book_metadata, bodies=[body] if paragraphs else [], source_format="pdf")
        book.properties["pdf_page_count"] = page_count
        book.properties["pdf_ocr_pages"] = ocr_page_count
        book.properties["pdf_pages_without_extractable_text"] = pages_without_text
        book.diagnostics.append(
            "PDF import extracts selectable text only on text pages and can OCR scanned pages; page geometry, columns, fonts, "
            "tables and scanned text layout may not be preserved."
        )
        book.diagnostics.append(
            "PDF processing limits: 256 MiB input, 20,000 pages and 16 Mi characters of extracted text."
        )
        if ocr_page_count:
            book.diagnostics.append(f"OCR recognized {ocr_page_count} PDF page(s) using {ocr_language} at {ocr_dpi} DPI.")
        if pages_without_text:
            book.diagnostics.append(f"{pages_without_text} PDF page(s) contained no text after extraction and OCR.")
        return book
