"""Native PDF exporter for normalized book text.

This writer creates a readable, reflowed PDF with selectable text and
embedded raster illustrations. It does not reproduce source page geometry
or embed the original EPUB/FB2 styling.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path
from urllib.parse import unquote
from xml.sax.saxutils import escape

from ..book_model import BookDocument, ContentNode


def _tag(node: ContentNode) -> str:
    return node.tag.rsplit("}", 1)[-1].lower()


def _inline_parts(node: ContentNode):
    """Keep embedded images at their position among text and tail nodes."""
    if _tag(node) in {"img", "image"}:
        yield node
        return
    if node.text:
        yield node.text
    for child in node.children:
        yield from _inline_parts(child)
        if child.tail:
            yield child.tail


def _paragraphs(node: ContentNode):
    """Yield text blocks and embedded image nodes in source order."""
    tag = _tag(node)
    if tag == "tr":
        cells, images = [], []
        for child in node.children:
            if _tag(child) in {"td", "th"}:
                parts = list(_paragraphs(child))
                cells.append(" ".join(text for kind, text in parts if kind != "image" and text))
                images.extend(image for kind, image in parts if kind == "image")
        if cells:
            yield ("p", " | ".join(cells))
            # Tables remain linearized; render their images below each row.
            for image in images:
                yield ("image", image)
            return
    if tag in {"p", "h1", "h2", "h3", "h4", "h5", "h6", "title", "subtitle", "blockquote", "li", "pre"}:
        pending = []
        for part in _inline_parts(node):
            if isinstance(part, ContentNode):
                text = "".join(pending).strip()
                if text:
                    yield (tag, text)
                pending.clear()
                yield ("image", part)
            else:
                pending.append(part)
        text = "".join(pending).strip()
        if text:
            yield (tag, text)
        return
    if tag in {"img", "image"}:
        yield ("image", node)
        return
    if tag in {"br", "hr"}:
        yield ("p", "")
        return
    # Generic containers (including table cells) may contain text directly
    # or mixed inline content. Keep it together until a block is encountered.
    inline = {"span", "a", "em", "strong", "b", "i", "u", "sup", "sub", "code", "small"}
    pending = [node.text or ""]
    for child in node.children:
        if _tag(child) in inline:
            for part in _inline_parts(child):
                if isinstance(part, ContentNode):
                    text = "".join(pending).strip()
                    if text:
                        yield ("p", text)
                    pending.clear()
                    yield ("image", part)
                else:
                    pending.append(part)
        else:
            text = "".join(pending).strip()
            if text:
                yield ("p", text)
            pending.clear()
            yield from _paragraphs(child)
        pending.append(child.tail or "")
    text = "".join(pending).strip()
    if text:
        yield ("p", text)


MAX_PDF_RASTER_PIXELS = 40_000_000
MAX_PDF_RASTER_BYTES = 32 * 1024 * 1024
MAX_PDF_RASTER_OUTPUT_BYTES = 128 * 1024 * 1024


def _raster_flowable(book: BookDocument, node: ContentNode, max_width: float, max_height: float, budget: list[int]):
    """Render only embedded raster data; never open a path or network URL."""
    from PIL import Image, ImageOps
    from reportlab.platypus import Image as PdfImage

    source = node.attributes.get("src") or node.attributes.get("href") or node.attributes.get("{http://www.w3.org/1999/xlink}href") or ""
    normalized = unquote(source).lstrip("#")
    resource = book.resources.get(source) or book.resources.get(normalized)
    if not resource:
        return None
    media, payload = resource
    if media.lower().split(";", 1)[0].strip() not in {"image/png", "image/jpeg", "image/gif", "image/webp", "image/bmp", "image/tiff"} or len(payload) > MAX_PDF_RASTER_BYTES:
        return None
    try:
        with Image.open(BytesIO(payload), formats=["PNG", "JPEG", "GIF", "WEBP", "BMP", "TIFF"]) as image:
            width, height = image.size
            if width <= 0 or height <= 0 or width * height > MAX_PDF_RASTER_PIXELS:
                return None
            image.load()
            image = ImageOps.exif_transpose(image)
            image.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
            width, height = image.size
            # Normalize raster formats and preserve transparency where present.
            alpha = "A" in image.getbands() or "transparency" in image.info
            buffer = BytesIO()
            if media.lower().split(";", 1)[0].strip() == "image/jpeg" and not alpha:
                image.convert("RGB").save(buffer, format="JPEG", quality=90)
            else:
                image.convert("RGBA" if alpha else "RGB").save(buffer, format="PNG")
            size = buffer.tell()
            if size > budget[0]:
                return None
            budget[0] -= size
            buffer.seek(0)
        scale = min(1.0, max_width / width, max_height / height)
        return PdfImage(buffer, width=width * scale, height=height * scale, hAlign="CENTER")
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return None


def _font_pair(reportlab_module: object) -> tuple[Path, Path]:
    """Locate a system Unicode TTF pair; fail rather than emit broken glyphs."""
    candidates = (
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
        ("C:/Windows/Fonts/calibri.ttf", "C:/Windows/Fonts/calibrib.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf",
         "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
        ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
    )
    for regular, bold in candidates:
        regular_path, bold_path = Path(regular), Path(bold)
        if regular_path.is_file() and bold_path.is_file():
            return regular_path, bold_path
    # ReportLab's bundled font is a last-resort Latin font. It is not
    # assumed to cover Cyrillic; the Unicode regression test requires a
    # suitable system font to be present in supported desktop environments.
    bundled = Path(reportlab_module.__file__).parent / "fonts"
    return bundled / "Vera.ttf", bundled / "VeraBd.ttf"


def export_pdf(book: BookDocument, path: Path, *, page_size: str = "A4") -> None:
    try:
        import reportlab
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.lib import pagesizes
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.enums import TA_CENTER
        from reportlab.lib.units import mm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    except ImportError as exc:
        raise RuntimeError("PDF export requires the reportlab package.") from exc

    regular_path, bold_path = _font_pair(reportlab)
    regular_name, bold_name = "EInkXT-Unicode", "EInkXT-Unicode-Bold"
    if regular_name not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(regular_name, str(regular_path)))
        pdfmetrics.registerFont(TTFont(bold_name, str(bold_path)))
        pdfmetrics.registerFontFamily(regular_name, normal=regular_name, bold=bold_name,
                                     italic=regular_name, boldItalic=bold_name)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="BookTitle", parent=styles["Title"], fontName=regular_name,
                              alignment=TA_CENTER, spaceAfter=12))
    styles.add(ParagraphStyle(name="BookAuthor", parent=styles["BodyText"], fontName=regular_name,
                              alignment=TA_CENTER, spaceAfter=8))
    styles.add(ParagraphStyle(name="BookHeading", parent=styles["Heading2"], fontName=bold_name,
                              keepWithNext=True, spaceBefore=10, spaceAfter=6))
    styles.add(ParagraphStyle(name="BookBody", parent=styles["BodyText"], fontName=regular_name,
                              leading=15, spaceAfter=8))
    page_sizes = {"A4": pagesizes.A4, "A5": pagesizes.A5, "A6": pagesizes.A6,
                  "LETTER": pagesizes.LETTER, "LEGAL": pagesizes.LEGAL}
    if page_size not in page_sizes:
        raise ValueError(f"Unsupported PDF page size: {page_size}")
    document = SimpleDocTemplate(
        str(path), pagesize=page_sizes[page_size],
        rightMargin=22 * mm, leftMargin=22 * mm,
        topMargin=20 * mm, bottomMargin=20 * mm,
        title=book.metadata.title or "EInkXT Book",
        author=", ".join(book.metadata.authors),
    )
    story = []
    raster_budget = [MAX_PDF_RASTER_OUTPUT_BYTES]
    has_readable_text = bool(book.metadata.authors or (book.metadata.title and not book.properties.get("title_inferred_from_filename")) or any((n.text or "").strip() or (n.tail or "").strip() for n in book.walk()))
    # A filename-derived title is useful PDF metadata, but was not part of
    # the source text and must not be inserted into the reading order.
    if book.metadata.title and not book.properties.get("title_inferred_from_filename"):
        story.append(Paragraph(escape(book.metadata.title), styles["BookTitle"]))
    if book.metadata.authors:
        story.append(Paragraph(escape(", ".join(book.metadata.authors)), styles["BookAuthor"]))
        story.append(Spacer(1, 8))
    heading_tags = {"h1", "h2", "h3", "h4", "h5", "h6", "title", "subtitle"}
    for body_index, body in enumerate(book.bodies):
        if body_index:
            story.append(PageBreak())
        for kind, text in _paragraphs(body):
            if kind == "image":
                image = _raster_flowable(book, text, document.width - 12, document.height - 24, raster_budget)
                alt = text.attributes.get("alt", "").strip()
                if image is not None:
                    story.append(image)
                    story.append(Spacer(1, 6))
                    if alt or not has_readable_text:
                        story.append(Paragraph(escape(alt or "[Image]"), styles["BookBody"]))
                else:
                    story.append(Paragraph(escape(f"[Image: {alt}]" if alt else "[Image]"), styles["BookBody"]))
                    book.diagnostics.append("PDF export could not render an embedded image; retained an image placeholder.")
                continue
            if not text:
                story.append(Spacer(1, 6))
                continue
            safe = escape(text).replace("\n", "<br/>")
            style = styles["BookHeading"] if kind in heading_tags else styles["BookBody"]
            story.append(Paragraph(safe, style))
    if not story:
        story.append(Paragraph("No extractable text content.", styles["BookBody"]))
    document.build(story)
    if not path.exists() or path.stat().st_size == 0:
        raise RuntimeError("PDF exporter did not create a non-empty output file.")
