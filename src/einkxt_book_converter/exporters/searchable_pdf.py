"""Create searchable copies of scanned PDFs without replacing their page artwork."""
from __future__ import annotations

from io import BytesIO
from math import atan2, degrees, hypot
import os
import tempfile
from pathlib import Path

MAX_PAGES = 1000
MAX_PAGE_PIXELS = 10_000_000
MAX_TEXT_CHARS = 16 * 1024 * 1024


def _map_ocr_box(posconv, left: float, top: float, width: float, height: float):
    """Map an OCR rectangle into PDF user space, retaining page rotation."""
    baseline_start = posconv.to_page(left, top + height)
    baseline_end = posconv.to_page(left + width, top + height)
    top_start = posconv.to_page(left, top)
    dx = baseline_end[0] - baseline_start[0]
    dy = baseline_end[1] - baseline_start[1]
    return baseline_start, degrees(atan2(dy, dx)), hypot(dx, dy), hypot(top_start[0] - baseline_start[0], top_start[1] - baseline_start[1])


def add_searchable_text_layer(source: Path, destination: Path, *, language: str, dpi: int, mode: str) -> None:
    try:
        import pypdfium2 as pdfium
        import pytesseract
        from pytesseract import Output
        from pypdf import PdfReader, PdfWriter
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfgen import canvas
    except ImportError as exc:
        raise RuntimeError("Searchable PDF output requires the 'pdf-ocr' extra and Tesseract.") from exc

    if mode not in {"auto", "all"}:
        raise ValueError("Searchable PDF output requires OCR mode 'auto' or 'all'.")
    source = Path(source)
    destination = Path(destination)
    if source.resolve() == destination.resolve():
        raise ValueError("Searchable PDF output must use a different file from its source.")
    if source.stat().st_size > 256 * 1024 * 1024:
        raise ValueError("PDF file exceeds the 256 MiB input safety limit.")
    reader = PdfReader(str(source), strict=False)
    if len(reader.pages) > MAX_PAGES:
        raise ValueError("Searchable PDF exceeds the 1,000-page OCR limit.")
    renderer = pdfium.PdfDocument(str(source))
    font_path = next((Path(p) for p in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ) if Path(p).is_file()), None)
    if font_path is None:
        renderer.close()
        raise RuntimeError("Searchable PDF output requires a Unicode TrueType font.")
    font_name = "EInkXT-OCR-Searchable"
    if font_name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(font_name, str(font_path)))

    overlays = BytesIO()
    cv = canvas.Canvas(overlays, pageCompression=1)
    total_chars = 0
    ocr_pages = 0
    try:
        for index, original_page in enumerate(reader.pages):
            media_left = float(original_page.mediabox.left)
            media_bottom = float(original_page.mediabox.bottom)
            width_pt, height_pt = float(original_page.mediabox.width), float(original_page.mediabox.height)
            cv.setPageSize((width_pt, height_pt))
            page = renderer[index]
            bitmap = None
            rendered = None
            try:
                existing_text = original_page.extract_text() or ""
                if mode == "auto" and len("".join(existing_text.split())) >= 24:
                    cv.showPage()
                    ocr_pages += 1
                    continue
                page_width, page_height = page.get_size()
                scale = dpi / 72
                pixel_width, pixel_height = round(page_width * scale), round(page_height * scale)
                if pixel_width <= 0 or pixel_height <= 0 or pixel_width * pixel_height > MAX_PAGE_PIXELS:
                    raise ValueError(f"PDF page {index + 1} exceeds the 10-megapixel OCR rendering limit.")
                rendered = page.render(scale=scale, grayscale=True)
                bitmap = rendered.to_pil()
                posconv = rendered.get_posconv(page)
                data = pytesseract.image_to_data(bitmap, lang=language, output_type=Output.DICT, config="--psm 3", timeout=120)
                for word, left, top, width, height, confidence in zip(data.get("text", []), data.get("left", []), data.get("top", []), data.get("width", []), data.get("height", []), data.get("conf", [])):
                    word = str(word).strip()
                    try:
                        if float(confidence) < 0:
                            continue
                    except (TypeError, ValueError):
                        continue
                    if not word:
                        continue
                    total_chars += len(word)
                    if total_chars > MAX_TEXT_CHARS:
                        raise ValueError("Searchable PDF OCR text exceeds the 16 Mi-character limit.")
                    origin, angle, target_width, box_height = _map_ocr_box(
                        posconv, float(left), float(top), float(width), float(height)
                    )
                    if target_width <= 0 or box_height <= 0:
                        continue
                    font_size = max(3, box_height * 0.8)
                    natural_width = pdfmetrics.stringWidth(word, font_name, font_size)
                    if natural_width <= 0:
                        continue
                    cv.saveState()
                    cv.translate(origin[0] - media_left, origin[1] - media_bottom)
                    cv.rotate(angle)
                    cv.scale(target_width / natural_width, 1)
                    text = cv.beginText()
                    text.setTextOrigin(0, 0)
                    text.setFont(font_name, font_size)
                    text.setTextRenderMode(3)
                    text.textOut(word)
                    cv.drawText(text)
                    cv.restoreState()
                cv.showPage()
                ocr_pages += 1
            finally:
                if bitmap is not None:
                    bitmap.close()
                if rendered is not None:
                    rendered.close()
                page.close()
        cv.save()
    finally:
        renderer.close()

    overlays.seek(0)
    overlay_reader = PdfReader(overlays)
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    for index, overlay_page in enumerate(overlay_reader.pages):
        writer.pages[index].merge_page(overlay_page, over=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            prefix=f".{destination.name}.", suffix=".tmp", dir=destination.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            writer.write(stream)
        if ocr_pages != len(reader.pages) or temporary.stat().st_size == 0:
            raise RuntimeError("Searchable PDF export failed page validation.")
        os.replace(temporary, destination)
    except Exception:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        raise
    finally:
        overlays.close()
