"""Create searchable copies of scanned PDFs without replacing their page artwork."""
from __future__ import annotations

from io import BytesIO
from pathlib import Path

MAX_PAGES = 1000
MAX_PAGE_PIXELS = 10_000_000
MAX_TEXT_CHARS = 16 * 1024 * 1024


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
            width_pt, height_pt = float(original_page.mediabox.width), float(original_page.mediabox.height)
            cv.setPageSize((width_pt, height_pt))
            page = renderer[index]
            bitmap = None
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
                bitmap = page.render(scale=scale, grayscale=True).to_pil()
                data = pytesseract.image_to_data(bitmap, lang=language, output_type=Output.DICT, config="--psm 3", timeout=120)
                text = cv.beginText()
                text.setFont(font_name, 8)
                text.setTextRenderMode(3)
                for word, left, top, height, confidence in zip(data.get("text", []), data.get("left", []), data.get("top", []), data.get("height", []), data.get("conf", [])):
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
                    x = float(left) / scale
                    y = height_pt - (float(top) + float(height)) / scale
                    text.setTextOrigin(x, y)
                    text.setFont(font_name, max(3, float(height) / scale * 0.8))
                    text.textOut(word + " ")
                cv.drawText(text)
                cv.showPage()
                ocr_pages += 1
            finally:
                if bitmap is not None:
                    bitmap.close()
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
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as stream:
        writer.write(stream)
    overlays.close()
    if ocr_pages != len(reader.pages) or not destination.is_file() or destination.stat().st_size == 0:
        destination.unlink(missing_ok=True)
        raise RuntimeError("Searchable PDF export failed page validation.")
