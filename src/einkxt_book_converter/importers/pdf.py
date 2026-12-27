"""Native importer for PDF documents with optional OCR for scanned pages.

PDF is fixed-layout; text extraction and OCR do not promise faithful layout reconstruction.
"""
from __future__ import annotations

import os
import re
import unicodedata
from collections import Counter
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


def _visible_page_text(page) -> str:
    """Exclude text baselines outside an explicit PDF CropBox."""
    media, crop = page.mediabox, page.cropbox
    bounds = (float(crop.left), float(crop.bottom), float(crop.right), float(crop.top))
    media_bounds = (float(media.left), float(media.bottom), float(media.right), float(media.top))
    if bounds == media_bounds:
        return page.extract_text() or ""
    left, bottom, right, top = bounds
    fragments = []

    def visit(text, cm, tm, _font, _size):
        if not text:
            return
        x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
        y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
        if left <= x <= right and bottom <= y <= top:
            fragments.append(text)

    page.extract_text(visitor_text=visit)
    return "".join(fragments)


def _paragraph_spacing(text: str, rows: list[tuple[float, float, str, float]]) -> str:
    """Retain visual paragraph gaps when adjacent text lines are unambiguous.

    Never remove content or change its reading order here. Pages without a
    repeated baseline spacing, with ambiguous duplicate lines, or with complex
    visitor fragments retain their existing paragraph breaks.
    """
    lines = text.splitlines(keepends=True)
    locations: dict[str, list[int]] = {}
    for i, line in enumerate(lines):
        locations.setdefault(line.strip(), []).append(i)
    pairs = []
    leading: dict[float, Counter] = {}
    for (x1, y1, first, size1), (x2, y2, second, size2) in zip(rows, rows[1:]):
        a, b = locations.get(first, []), locations.get(second, [])
        if len(a) != 1 or len(b) != 1 or b[0] != a[0] + 1:
            continue
        if abs(x1 - x2) > 2 or abs(size1 - size2) > .1 or size1 <= 0:
            continue
        gap = y1 - y2
        if not size1 * .8 <= gap <= size1 * 4:
            continue
        size = round(size1, 1)
        leading.setdefault(size, Counter())[round(gap, 1)] += 1
        pairs.append((b[0], size, gap))
    typical = {size: counter.most_common(1)[0][0] for size, counter in leading.items()
               if counter.most_common(1)[0][1] >= 3}
    breaks = {index for index, size, gap in pairs
              if size in typical and typical[size] * 1.30 <= gap <= typical[size] * 3}
    return "".join(("\n" if i in breaks else "") + line for i, line in enumerate(lines))


def _ordered_page_text(page) -> str:
    """Recover clear two-column LTR pages; otherwise retain pypdf order."""
    original = _visible_page_text(page)
    if int(page.get("/Rotate", 0) or 0) % 360:
        return original
    lines = []
    unsupported = False
    def visit(text, cm, tm, _font, size):
        nonlocal unsupported
        if not text.strip():
            return
        parts = [part.strip() for part in text.splitlines() if part.strip()]
        a = tm[0] * cm[0] + tm[1] * cm[2]
        b = tm[0] * cm[1] + tm[1] * cm[3]
        if len(parts) != 1 or a <= 0 or abs(b) > abs(a) * 0.05 or any(
                unicodedata.bidirectional(c) in {"R", "AL"} for c in text):
            unsupported = True
            return
        x = tm[4] * cm[0] + tm[5] * cm[2] + cm[4]
        y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
        crop = page.cropbox
        if float(crop.left) <= x <= float(crop.right) and float(crop.bottom) <= y <= float(crop.top):
            lines.append((x, y, parts[0], float(size or 0)))
    page.extract_text(visitor_text=visit)
    if unsupported or len(lines) < 6:
        return original
    spaced_original = _paragraph_spacing(original, lines)
    width = float(page.cropbox.width)
    if width <= 0:
        return spaced_original
    midpoint = float(page.cropbox.left) + width / 2
    left = [line for line in lines if line[0] < midpoint - width * .10]
    right = [line for line in lines if line[0] > midpoint + width * .02]
    if len(left) < 3 or len(right) < 3 or len(left) + len(right) != len(lines):
        return spaced_original
    overlap = min(max(l[1] for l in left), max(l[1] for l in right)) - max(
        min(l[1] for l in left), min(l[1] for l in right))
    if overlap < float(page.cropbox.height) * .10:
        return spaced_original
    ordered_rows = [line for column in (left, right)
                    for line in sorted(column, key=lambda l: (-l[1], l[0]))]
    reordered = "\n".join(line[2] for line in ordered_rows)
    # PDF visitors can omit text emitted by nested forms or unusual operators.
    # Some pypdf versions concatenate adjacent visitor fragments without a
    # separator. Compare non-whitespace characters to tolerate that behavior.
    compact = lambda value: "".join(value.split())
    return (_paragraph_spacing(reordered, ordered_rows)
            if Counter(compact(reordered)) == Counter(compact(original)) else spaced_original)


def _pdf_heading_nodes(page, extracted: str) -> list[ContentNode] | None:
    """Recover clearly larger bold headings only when they occur in extracted order."""
    sizes: Counter[float] = Counter()
    candidates = []
    def visit(text, _cm, _tm, font, size):
        label = " ".join((text or "").split())
        if not label or not isinstance(size, (int, float)) or not 0 < size < 200:
            return
        sizes[round(size, 1)] += len(label)
        font_name = str((font or {}).get("/BaseFont", "")).lower()
        if ("bold" in font_name or "black" in font_name) and len(label) <= 120 and "\n" not in text.strip():
            candidates.append((label, size))
    page.extract_text(visitor_text=visit)
    if not sizes or not candidates or len(candidates) > 200:
        return None
    body_size = sizes.most_common(1)[0][0]
    headings = [(label, size) for label, size in candidates if size >= body_size * 1.1]
    if not headings:
        return None
    # Match in extraction order, preserving existing paragraph boundaries.
    position = 0
    nodes = []
    def add_paragraphs(fragment):
        for chunk in re.split(r"\n[ \t]*\n+", fragment):
            lines = [line.strip() for line in chunk.splitlines() if line.strip()]
            if lines:
                nodes.append(ContentNode("p", text=" ".join(lines)))
    for label, size in headings:
        pattern = r"\s+".join(re.escape(word) for word in label.split())
        match = re.search(r"(?m)^[ \t]*" + pattern + r"[ \t]*$", extracted[position:])
        if not match:
            continue
        start, end = position + match.start(), position + match.end()
        add_paragraphs(extracted[position:start])
        nodes.append(ContentNode("h1" if size >= body_size * 1.4 else "h2", text=label))
        position = end
    if not nodes:
        return None
    add_paragraphs(extracted[position:])
    return nodes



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
        ocr_unavailable = False
        ocr_warnings: list[str] = []
        try:
            for page_number, page in enumerate(reader.pages, start=1):
                try:
                    extracted = _ordered_page_text(page)
                except Exception as exc:
                    raise PdfImportError(f'Text extraction failed on PDF page {page_number}.') from exc

                should_ocr = ocr_mode == 'all' or (ocr_mode == 'auto' and len(''.join(extracted.split())) < 24)
                if should_ocr:
                    can_fallback = ocr_mode == 'auto' and bool(extracted.strip())
                    if ocr_unavailable:
                        if can_fallback:
                            ocr_warnings.append(f'PDF page {page_number} retained selectable text because OCR was unavailable.')
                            should_ocr = False
                        else:
                            raise PdfImportError("Scanned PDF OCR is unavailable; install the 'pdf-ocr' extra and Tesseract with the selected language data.")
                    if should_ocr and ocr_page_count >= MAX_PDF_OCR_PAGES:
                        raise PdfImportError('PDF exceeds the 1,000-page OCR processing limit.')
                    if should_ocr and ocr_document is None:
                        try:
                            import pypdfium2 as pdfium
                            import pytesseract
                            from PIL import Image
                        except ImportError as exc:
                            if can_fallback:
                                ocr_unavailable = True
                                ocr_warnings.append(f'PDF page {page_number} retained selectable text because OCR dependencies are unavailable.')
                                should_ocr = False
                            else:
                                raise PdfImportError("Scanned PDF OCR requires the 'pdf-ocr' extra and Tesseract with the selected language data.") from exc
                        if should_ocr:
                            try:
                                ocr_document = pdfium.PdfDocument(str(path))
                            except Exception as exc:
                                if can_fallback:
                                    ocr_unavailable = True
                                    ocr_warnings.append(f'PDF page {page_number} retained selectable text because OCR could not open the page renderer.')
                                    should_ocr = False
                                else:
                                    raise PdfImportError('Cannot open PDF for OCR.') from exc
                    if should_ocr:
                        image = None
                        ocr_page = None
                        try:
                            ocr_page = ocr_document[page_number - 1]
                            page_width, page_height = ocr_page.get_size()
                            width_px = int(float(page_width) * ocr_dpi / 72 + 0.5)
                            height_px = int(float(page_height) * ocr_dpi / 72 + 0.5)
                            if width_px <= 0 or height_px <= 0 or width_px * height_px > MAX_PDF_OCR_PAGE_PIXELS:
                                raise PdfImportError(f'PDF page {page_number} exceeds the 40-megapixel OCR rendering limit.')
                            image = ocr_page.render(scale=ocr_dpi / 72, grayscale=True).to_pil()
                            recognized = pytesseract.image_to_string(image, lang=ocr_language, config='--psm 3', timeout=PDF_OCR_TIMEOUT_SECONDS)
                            extracted = recognized or ''
                            ocr_page_count += 1
                        except Exception as exc:
                            if can_fallback:
                                ocr_unavailable = True
                                extracted = extracted or ''
                                ocr_warnings.append(f'PDF page {page_number} retained selectable text because OCR failed.')
                            elif isinstance(exc, PdfImportError):
                                raise
                            else:
                                raise PdfImportError(f'OCR failed on PDF page {page_number}; check Tesseract and the selected language data.') from exc
                        finally:
                            if image is not None:
                                image.close()
                            if ocr_page is not None:
                                ocr_page.close()

                extracted_text_chars += len(extracted)
                if extracted_text_chars > MAX_PDF_EXTRACTED_TEXT_CHARS:
                    raise PdfImportError('PDF extracted text exceeds the 16 Mi-character processing limit.')
                extracted = extracted.replace('\r\n', '\n').replace('\r', '\n')
                if not extracted.strip():
                    pages_without_text += 1
                    continue
                if not should_ocr:
                    structured = _pdf_heading_nodes(page, extracted)
                    if structured:
                        paragraphs.extend(structured)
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
        if not title:
            book.properties["title_inferred_from_filename"] = True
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
        book.diagnostics.extend(ocr_warnings)
        if pages_without_text:
            book.diagnostics.append(f"{pages_without_text} PDF page(s) contained no text after extraction and OCR.")
        return book
