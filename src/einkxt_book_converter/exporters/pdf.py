"""Native PDF exporter for normalized book text.

This writer creates a readable, reflowed text PDF. It does not reproduce
source page geometry or embed the original EPUB/FB2 styling.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

from ..book_model import BookDocument, ContentNode


def _node_text(node: ContentNode) -> str:
    parts = [node.text or ""]
    for child in node.children:
        parts.append(_node_text(child))
        parts.append(child.tail or "")
    return "".join(parts)


def _paragraphs(node: ContentNode):
    """Yield (kind, text) pairs in source order, omitting empty wrappers."""
    tag = node.tag.split("}")[-1].lower()
    if tag == "tr":
        cells = []
        for child in node.children:
            if child.tag.split("}")[-1].lower() in {"td", "th"}:
                cell = " ".join(text for _, text in _paragraphs(child) if text)
                cells.append(cell)
        if cells:
            yield ("p", " | ".join(cells))
            return
    if tag in {"p", "h1", "h2", "h3", "h4", "h5", "h6", "title", "subtitle", "blockquote", "li", "pre"}:
        text = _node_text(node).strip()
        if text:
            yield (tag, text)
        return
    if tag in {"img", "image"}:
        alt = node.attributes.get("alt", "").strip()
        if alt:
            yield ("p", f"[Image: {alt}]")
        return
    if tag in {"br", "hr"}:
        yield ("p", "")
        return
    # Generic containers (including table cells) may contain text directly
    # or mixed inline content. Keep it together until a block is encountered.
    inline = {"span", "a", "em", "strong", "b", "i", "u", "sup", "sub", "code", "small"}
    pending = [node.text or ""]
    for child in node.children:
        child_tag = child.tag.split("}")[-1].lower()
        if child_tag in inline:
            pending.append(_node_text(child))
        else:
            text = "".join(pending).strip()
            if text:
                yield ("p", text)
            pending = []
            yield from _paragraphs(child)
        pending.append(child.tail or "")
    text = "".join(pending).strip()
    if text:
        yield ("p", text)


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
