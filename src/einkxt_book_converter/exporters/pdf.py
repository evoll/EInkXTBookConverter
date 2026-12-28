"""Native PDF exporter for normalized book text.

This writer creates a readable, reflowed PDF with selectable text and
embedded raster illustrations. It does not reproduce source page geometry
or embed the original EPUB/FB2 styling.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from io import BytesIO
from pathlib import Path
import posixpath
import re
import unicodedata
from urllib.parse import quote, unquote, urlsplit
from xml.sax.saxutils import escape

from ..book_model import BookDocument, ContentNode


def _tag(node: ContentNode) -> str:
    return node.tag.rsplit("}", 1)[-1].lower()


def _external_link(value: str) -> str:
    """Only passive, absolute external destinations are eligible for PDF links."""
    if not value or len(value) > 4096 or re.search(r"[\x00-\x20\x7f\\]|%(?![0-9A-Fa-f]{2})", value):
        return ""
    if any(c.isspace() or unicodedata.category(c) in {"Cc", "Cf", "Cs"} for c in value) or re.search(r"%(?:0[0-9a-f]|1[0-9a-f]|7f)", value, re.I):
        return ""
    try:
        parts = urlsplit(value)
        if parts.scheme.lower() in {"http", "https"}:
            if not parts.hostname or parts.username is not None or parts.password is not None:
                return ""
            _ = parts.port
        elif parts.scheme.lower() == "mailto":
            if parts.netloc or "@" not in parts.path or re.search(r"[<>]", parts.path):
                return ""
        else:
            return ""
    except ValueError:
        return ""
    return quote(value, safe=":/?#[]@!$&'()*+,;=%")


def _link_value(node: ContentNode) -> str:
    return node.attributes.get("href") or node.attributes.get("{http://www.w3.org/1999/xlink}href") or ""


def _internal_parts(value: str):
    """Parse passive local references without fetching or opening any path."""
    if not value or len(value) > 4096 or re.search(r"[\x00-\x20\x7f\\]|%(?![0-9A-Fa-f]{2})", value):
        return None
    try:
        parts = urlsplit(value)
        if parts.scheme or parts.netloc or parts.query or value.startswith(("/", "//")):
            return None
        path, fragment = unquote(parts.path, errors="strict"), unquote(parts.fragment, errors="strict")
    except (ValueError, UnicodeError):
        return None
    if path.startswith("/") or "\\" in path or any(unicodedata.category(c) in {"Cc", "Cf", "Cs"} for c in path + fragment):
        return None
    return (path, fragment) if path or fragment else None


@dataclass
class _PdfNavigation:
    anchors: dict[int, str] = field(default_factory=dict)
    links: dict[int, str] = field(default_factory=dict)

    def anchor_markup(self, node: ContentNode) -> str:
        name = self.anchors.get(id(node))
        return f'<a name="{name}"/>' if name else ""

    def destination(self, node: ContentNode) -> str:
        return self.links.get(id(node), "") or _external_link(_link_value(node))


def _plan_navigation(book: BookDocument) -> _PdfNavigation:
    """Map unique rendered destinations in source-document scope.

    Table targets are deliberately excluded: repeated header rows and the
    linear fallback cannot guarantee a single cell coordinate. Links in
    cells can still refer to rendered destinations outside the table.
    """
    navigation = _PdfNavigation()
    raw_paths = book.properties.get("epub_spine_files", [])
    scoped = isinstance(raw_paths, list) and len(raw_paths) == len(book.bodies) and bool(raw_paths)
    paths = []
    for value in raw_paths if scoped else [""] * len(book.bodies):
        parsed = _internal_parts(value) if isinstance(value, str) else None
        paths.append(posixpath.normpath(parsed[0]) if parsed and parsed[0] and not parsed[1] else "")
    path_indices: dict[str, int | None] = {}
    for index, path in enumerate(paths):
        if path:
            path_indices[path] = None if path in path_indices else index

    local_ids: list[dict[str, int | None]] = []
    global_ids: dict[str, int | None] = {}
    eligible: set[int] = set()
    references: list[tuple[int, int, str, str]] = []
    # Explicit stack also keeps input traversal independent of Python's recursion limit.
    for index, body in enumerate(book.bodies):
        names: dict[str, int | None] = {}
        local_ids.append(names)
        pending = [(body, True)]
        while pending:
            node, allowed = pending.pop()
            node_id = id(node)
            tag = _tag(node)
            allowed = allowed and tag not in {"table", "tr"}
            identifiers = {node.attributes.get("id"), node.attributes.get("{http://www.w3.org/XML/1998/namespace}id")}
            if tag == "a":
                identifiers.add(node.attributes.get("name"))
                if parsed := _internal_parts(_link_value(node)):
                    references.append((index, node_id, *parsed))
            identifiers.difference_update({None, ""})
            if allowed and (identifiers or node is body):
                eligible.add(node_id)
            for ident in identifiers:
                names[ident] = None if ident in names else node_id
                global_ids[ident] = None if ident in global_ids else node_id
            descend = allowed and tag not in {"img", "image", "br", "hr"}
            pending.extend((child, descend) for child in reversed(node.children))

    unresolved = 0
    for index, source, path, fragment in references:
        target = None
        target_index = index
        if path:
            if scoped and paths[index]:
                normalized = posixpath.normpath(posixpath.join(posixpath.dirname(paths[index]), path))
                target_index = path_indices.get(normalized)
            else:
                target_index = None
        if target_index is not None:
            if fragment:
                names = local_ids[target_index]
                if fragment in names:
                    target = names[fragment]
                elif not path and not scoped:
                    target = global_ids.get(fragment)
            elif path:
                target = id(book.bodies[target_index])
        if target is None or target not in eligible:
            unresolved += 1
            continue
        name = navigation.anchors.setdefault(target, f"einkxt-pdf-{len(navigation.anchors) + 1}")
        navigation.links[source] = "#" + name
    if unresolved:
        book.diagnostics.append(f"PDF export retained {unresolved} unresolved, ambiguous or unsupported internal links as text.")
    return navigation


_INLINE_FORMAT = {
    "b": "b", "strong": "b", "i": "i", "em": "i", "emphasis": "i",
    "u": "u", "s": "strike", "strike": "strike", "strikethrough": "strike", "del": "strike",
    "sup": "super", "sub": "sub", "code": "code", "tt": "code",
}
_INLINE_TAGS = {"span", "a", "code", "small", "br", "cite", "mark", *_INLINE_FORMAT}


def _inline_text(text: str, markup: bool, href: str = "", formats: tuple[str, ...] = (), preserve_space: bool = False) -> str:
    if not markup:
        return text
    if not preserve_space:
        text = re.sub(r"[ \t\r\n\f]+", " ", text)
        if not text.strip():
            return text
    safe = escape(text.expandtabs(4) if preserve_space else text)
    if preserve_space:
        # Keep indentation and repeated spaces, but allow a normal break at
        # the end of each run (long tokens can still split in Paragraph).
        safe = re.sub(r" +", lambda match: "&#160;" * (len(match[0]) - 1) + " "
                      if len(match[0]) > 1 else " ", safe)
        safe = re.sub(r"(?m)^ ", "&#160;", safe)
    safe = safe.replace("\n", "<br/>")
    # Emit only writer-owned balanced markup around each run. Image breaks,
    # anchors and paragraph splitting never leave a formatting tag open.
    for name in reversed(formats):
        if name == "code":
            from reportlab.pdfbase import pdfmetrics
            font = ("EInkXT-Mono" if "EInkXT-Mono" in pdfmetrics.getRegisteredFontNames()
                    else "EInkXT-Unicode")
            safe = f'<font name="{font}">{safe}</font>'
        else:
            safe = f"<{name}>{safe}</{name}>"
    if href and text.strip():
        target = escape(href, {'"': '&quot;'})
        safe = f'<link href="{target}">{safe if "u" in formats else f"<u>{safe}</u>"}</link>'
    return safe


def _inline_parts(node: ContentNode, *, markup: bool = False, href: str = "", navigation: _PdfNavigation | None = None, formats: tuple[str, ...] = (), preserve_space: bool = False):
    """Keep embedded images and safe links at their source position."""
    tag = _tag(node)
    if markup and navigation and (anchor := navigation.anchor_markup(node)):
        yield anchor
    if tag in {"img", "image"}:
        yield node
        return
    if tag == "br":
        yield "<br/>" if markup else "\n"
        return
    if tag == "a" and markup:
        href = navigation.destination(node) if navigation else _external_link(_link_value(node))
    if markup and (format_tag := _INLINE_FORMAT.get(tag)) and format_tag not in formats:
        # A conflicting nested sub/sup uses the innermost vertical position.
        formats = tuple(name for name in formats if not (
            format_tag in {"sub", "super"} and name in {"sub", "super"})) + (format_tag,)
    if node.text:
        yield _inline_text(node.text, markup, href, formats, preserve_space)
    for child in node.children:
        yield from _inline_parts(child, markup=markup, href=href, navigation=navigation, formats=formats, preserve_space=preserve_space)
        if child.tail:
            yield _inline_text(child.tail, markup, href, formats, preserve_space)


def _list_number(raw: str, fallback: int) -> int:
    # Bound hostile integers before parsing and rendering markers.
    try:
        return int(raw) if len(raw) <= 9 else fallback
    except (TypeError, ValueError):
        return fallback


def _list_marker(node: ContentNode, item: ContentNode, number: int) -> str:
    if re.search(r'(?:^|;)\s*list-style-type\s*:\s*none\s*(?:;|$)',
                 item.attributes.get('style', ''), re.I):
        marker = ''
    elif _tag(node) == 'ol':
        numbering = node.attributes.get('type', '1')
        label = str(number)
        if numbering in {'a', 'A'} and number > 0:
            current, letters = number, []
            while current:
                current, remainder = divmod(current - 1, 26)
                letters.append(chr(ord('A') + remainder))
            label = ''.join(reversed(letters))
        elif numbering in {'i', 'I'} and 1 <= number <= 3999:
            current, letters = number, []
            for value, roman in ((1000, 'M'), (900, 'CM'), (500, 'D'), (400, 'CD'),
                                 (100, 'C'), (90, 'XC'), (50, 'L'), (40, 'XL'),
                                 (10, 'X'), (9, 'IX'), (5, 'V'), (4, 'IV'), (1, 'I')):
                count, current = divmod(current, value)
                letters.append(roman * count)
            label = ''.join(letters)
        if numbering in {'a', 'i'}:
            label = label.lower()
        marker = f'{label}. '
    else:
        marker = '• '
    task = item.attributes.get('data-task')
    if task in {'checked', 'unchecked'}:
        marker += '[x] ' if task == 'checked' else '[ ] '
    return marker


def _paragraphs(node: ContentNode, *, structured_tables: bool = True, markup: bool = False, navigation: _PdfNavigation | None = None, list_depth: int = 0):
    """Yield text blocks and embedded image nodes in source order."""
    tag = _tag(node)
    # The EPUB writer stores these FictionBook semantics on their XHTML
    # equivalents. Only recognize an expected tag/semantic combination.
    original = node.attributes.get("data-einkxt-fb2-tag")
    if (tag, original) in {("p", "v"), ("div", "stanza"), ("blockquote", "poem"), ("p", "empty-line")}:
        tag = original
    if tag == "empty-line" and ((node.text or "").strip() or node.children):
        tag = "p"  # preserve unexpected visible content in malformed source
    if tag == "empty-line":
        if markup and navigation and (anchor := navigation.anchor_markup(node)):
            yield ("p", anchor)
        yield ("p", "")
        return
    if tag in {"ol", "ul"}:
        # Keep item boundaries and nested-list order. Use bounded indentation
        # rather than unbreakable compound flowables for very long items.
        depth = min(list_depth + 1, 5)
        list_style = f"list-{depth}"
        anchor = navigation.anchor_markup(node) if markup and navigation else ""
        if anchor or (node.text or "").strip():
            yield ("p", anchor + _inline_text(node.text or "", markup))
        items = [child for child in node.children if _tag(child) == "li"]
        reversed_order = "reversed" in node.attributes
        step = -1 if reversed_order else 1
        number = _list_number(node.attributes.get("start", ""), len(items) if reversed_order else 1)
        for child in node.children:
            if _tag(child) != "li":
                yield from _paragraphs(child, structured_tables=structured_tables, markup=markup,
                                       navigation=navigation, list_depth=depth)
            else:
                number = _list_number(child.attributes.get("value", ""), number)
                marker = _inline_text(_list_marker(node, child, number), markup)
                first = True
                carried = ""
                for kind, content in _paragraphs(child, structured_tables=structured_tables,
                                                  markup=markup, navigation=navigation, list_depth=depth):
                    if kind in {"image", "table"} or kind.startswith("list-"):
                        if first and (marker or carried):
                            yield (list_style, carried + marker)
                        first = False
                        yield (kind, content)
                    elif content:
                        if first and markup and re.fullmatch(r'(?:<a name="einkxt-pdf-\d+"/>\s*)+', content):
                            carried += content
                            continue
                        if first:
                            content = carried + marker + content
                            first = False
                        yield (list_style, content)
                if first and (marker or carried):
                    yield (list_style, carried + marker)
                number += step
            if (child.tail or "").strip():
                yield (list_style, _inline_text(child.tail, markup))
        return
    if tag == "table" and structured_tables:
        yield ("table", node)
        return
    if tag == "tr":
        cells, images = [], []
        for child in node.children:
            if _tag(child) in {"td", "th"}:
                parts = list(_paragraphs(child, structured_tables=False, markup=markup, navigation=navigation))
                cells.append(" ".join(text for kind, text in parts if kind != "image" and text))
                images.extend(image for kind, image in parts if kind == "image")
        if cells:
            yield ("p", " | ".join(cells))
            # Tables remain linearized; render their images below each row.
            for image in images:
                yield ("image", image)
            return
    if tag in {"title", "subtitle"} and any(_tag(child) in {"p", "div"} for child in node.children):
        # FictionBook titles can contain several paragraphs. Preserve their
        # boundaries when turning the title into a single outline heading.
        parts = [navigation.anchor_markup(node) if markup and navigation else "",
                 _inline_text(node.text or "", markup)]
        for child in node.children:
            if _tag(child) in {"p", "div"}:
                for kind, content in _paragraphs(child, structured_tables=False, markup=markup,
                                                 navigation=navigation):
                    if kind != "image" and content:
                        parts.append(" " + content + " ")
                    elif kind == "image":
                        yield ("image", content)
            else:
                for part in _inline_parts(child, markup=markup, navigation=navigation):
                    if isinstance(part, str):
                        parts.append(part)
                    else:
                        yield ("image", part)
            parts.append(_inline_text(child.tail or "", markup))
        yield (tag, "".join(parts).strip())
        return
    if tag in {"p", "h1", "h2", "h3", "h4", "h5", "h6", "title", "subtitle", "pre", "v"}:
        pending = []
        for part in _inline_parts(node, markup=markup, navigation=navigation, preserve_space=tag in {"pre", "v"}):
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
        if markup and navigation and (anchor := navigation.anchor_markup(node)):
            yield ("p", anchor)
        yield ("image", node)
        return
    if tag in {"br", "hr"}:
        if markup and navigation and (anchor := navigation.anchor_markup(node)):
            yield ("p", anchor)
        yield ("p", "")
        return
    # Generic containers (including table cells) may contain text directly
    # or mixed inline content. Keep it together until a block is encountered.
    block_kind = "quote" if tag in {"blockquote", "cite", "epigraph"} else "p"
    pending = [navigation.anchor_markup(node) if markup and navigation else "", _inline_text(node.text or "", markup)]
    for child in node.children:
        if (_tag(child) in _INLINE_TAGS and not
                (_tag(child) == "cite" and any(_tag(part) not in _INLINE_TAGS for part in child.children))):
            for part in _inline_parts(child, markup=markup, navigation=navigation):
                if isinstance(part, ContentNode):
                    text = "".join(pending).strip()
                    if text:
                        yield (block_kind, text)
                    pending.clear()
                    yield ("image", part)
                else:
                    pending.append(part)
        else:
            text = "".join(pending).strip()
            if text:
                yield (block_kind, text)
            pending.clear()
            for kind, content in _paragraphs(child, structured_tables=structured_tables, markup=markup,
                                              navigation=navigation, list_depth=list_depth):
                yield (block_kind if kind == "p" and content else kind, content)
        pending.append(_inline_text(child.tail or "", markup))
    text = "".join(pending).strip()
    if text:
        yield (block_kind, text)

    if tag == "stanza":
        yield ("p", "")



def _simple_table_flowable(node: ContentNode, styles, max_width: float, max_height: float, navigation: _PdfNavigation | None = None):
    """Return a bounded grid for ordinary rectangular text tables with spans.

    Invalid spans, multi-page vertical merges, nested tables, image cells, captions, and oversized rows
    fall back to the existing linearized representation rather than risking
    missing text or a failed page layout.
    """
    from reportlab.lib import colors
    from reportlab.platypus import LongTable, Paragraph, TableStyle

    rows = []
    if (node.text or "").strip():
        return None
    for child in node.children:
        if (child.tail or "").strip():
            return None
        if _tag(child) == "tr":
            rows.append(child)
        elif _tag(child) in {"thead", "tbody", "tfoot"} and not (child.text or "").strip():
            if any(_tag(row) != "tr" or (row.tail or "").strip() for row in child.children):
                return None
            rows.extend(child.children)
        else:
            return None
    if not 1 <= len(rows) <= 300:
        return None
    # Resolve each cell into a bounded logical grid before allocating flowables.
    # Holes, intersecting spans and overflows retain the lossless linear fallback.
    occupied = [set() for _ in rows]
    placements = []
    columns = 0
    for r, row in enumerate(rows):
        if (row.text or "").strip():
            return None
        c = 0
        for cell in row.children:
            if _tag(cell) not in {"td", "th"} or (cell.tail or "").strip():
                return None
            spans = [cell.attributes.get(key, "1") for key in ("rowspan", "colspan")]
            if any(not value or len(value) > 3 or not value.isascii() or not value.isdecimal() for value in spans):
                return None
            rs, cs = map(int, spans)
            while c in occupied[r]:
                c += 1
            if not (1 <= rs <= len(rows) - r and 1 <= cs <= 6 - c):
                return None
            slots = set(range(c, c + cs))
            if any(slots & occupied[y] for y in range(r, r + rs)):
                return None
            for y in range(r, r + rs):
                occupied[y].update(slots)
            placements.append((r, c, rs, cs, cell))
            columns = max(columns, c + cs)
            c += cs
    if not 2 <= columns <= 6 or max_width / columns < 48:
        return None
    if any(row != set(range(columns)) for row in occupied):
        return None
    width = max_width / columns
    grid = [["" for _ in range(columns)] for _ in rows]
    row_heights = [8.0 for _ in rows]
    spans = []
    vertical = []
    header = bool(rows[0].children) and all(_tag(cell) == "th" for cell in rows[0].children)
    permitted = {"td", "th", "p", *_INLINE_TAGS}
    for r, c, rs, cs, cell in placements:
        pending = [cell]
        while pending:
            current = pending.pop()
            if _tag(current) not in permitted:
                return None
            pending.extend(current.children)
        fragments = [text for kind, text in _paragraphs(cell, structured_tables=False) if text]
        if sum(len(text) for text in fragments) > 500:
            return None
        contents = "<br/>".join(text for kind, text in _paragraphs(cell, structured_tables=False, markup=True, navigation=navigation) if text)
        style = styles["BookTableHeader"] if _tag(cell) == "th" else styles["BookTableCell"]
        paragraph = Paragraph(contents, style)
        height = paragraph.wrap(width * cs - 10, max_height)[1] + 8
        if height > max_height - 16:
            return None
        grid[r][c] = paragraph
        if rs == 1:
            row_heights[r] = max(row_heights[r], height)
        else:
            vertical.append((r, rs, height))
        if rs > 1 or cs > 1:
            spans.append(("SPAN", (c, r), (c + cs - 1, r + rs - 1)))
    # Vertical spans are kept on one page. This avoids ReportLab splitting
    # through a merged cell and preserves a deterministic reading order.
    for r, count, height in vertical:
        deficit = max(0.0, height - sum(row_heights[r:r + count]))
        for y in range(r, r + count):
            row_heights[y] += deficit / count
    if vertical and sum(row_heights) > max_height - 2:
        return None
    table = LongTable(grid, colWidths=[width] * columns, rowHeights=row_heights,
                      repeatRows=int(header and not vertical), splitByRow=int(not vertical), hAlign="LEFT")
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), .5, colors.HexColor("#a0a0a0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ] + spans + ([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8e8e8"))] if header else [])))
    # Header + next row must fit together on a fresh page.
    if header and not vertical and len(grid) > 1 and row_heights[0] + max(row_heights[1:]) > max_height:
        return None
    return table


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


def _font_family(reportlab_module: object) -> tuple[Path, Path, Path, Path]:
    """Select a Unicode font family without mixing different font metrics."""
    candidates = (
        ("/usr/share/fonts/truetype/dejavu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf",
         "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf"),
        ("/usr/share/fonts/truetype/liberation2", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf",
         "LiberationSans-Italic.ttf", "LiberationSans-BoldItalic.ttf"),
        ("/usr/share/fonts/truetype/liberation", "LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf",
         "LiberationSans-Italic.ttf", "LiberationSans-BoldItalic.ttf"),
        ("C:/Windows/Fonts", "arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"),
        ("C:/Windows/Fonts", "calibri.ttf", "calibrib.ttf", "calibrii.ttf", "calibriz.ttf"),
        ("/System/Library/Fonts/Supplemental", "Arial.ttf", "Arial Bold.ttf",
         "Arial Italic.ttf", "Arial Bold Italic.ttf"),
        ("/Library/Fonts", "Arial.ttf", "Arial Bold.ttf", "Arial Italic.ttf", "Arial Bold Italic.ttf"),
    )
    for directory, *names in candidates:
        regular, bold, italic, bold_italic = (Path(directory) / name for name in names)
        if regular.is_file() and bold.is_file():
            # A minimal font installation can lack italic variants; retain
            # Unicode coverage instead of mixing in a Latin-only fallback.
            return regular, bold, italic if italic.is_file() else regular, (
                bold_italic if bold_italic.is_file() else bold)
    bundled = Path(reportlab_module.__file__).parent / "fonts"
    return tuple(bundled / filename for filename in ("Vera.ttf", "VeraBd.ttf", "VeraIt.ttf", "VeraBI.ttf"))


def _monospace_font() -> Path | None:
    for name in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
                 "/usr/share/fonts/truetype/liberation2/LiberationMono-Regular.ttf",
                 "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
                 "C:/Windows/Fonts/consola.ttf",
                 "/System/Library/Fonts/Supplemental/Courier New.ttf"):
        path = Path(name)
        if path.is_file():
            return path
    return None


def _title_already_present(book: BookDocument) -> bool:
    """Suppress only an exact title matching the first visible text block.

    A cover illustration, table or unrelated opening block stops the check.
    Never remove content from the source or deduplicate subsequent headings.
    """
    def normalize(value: str) -> str:
        return unicodedata.normalize("NFC", " ".join(value.split()))

    title = normalize(book.metadata.title)
    if not title:
        return False
    for body in book.bodies:
        for kind, value in _paragraphs(body):
            if kind in {"image", "table"}:
                return False
            if value and normalize(value):
                return kind in {"p", "h1", "h2", "h3", "h4", "h5", "h6", "title", "subtitle"} and normalize(value) == title
    return False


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

    # EPUB may keep explicitly referenced notes in XHTML resources outside
    # the spine. Work on a private tree so the export does not modify input.
    if book.source_format == "epub" and book.resources:
        from ..engine.external_notes import clone_content, materialize_external_epub_notes, semantic_tokens
        if (any(media.lower() in {"application/xhtml+xml", "text/html"} for media, _ in book.resources.values())
                and any(_tag(node) == "a" and semantic_tokens(node) & {"noteref", "doc-noteref"}
                        for node in book.walk())):
            book = replace(book, bodies=[clone_content(body) for body in book.bodies])
            materialize_external_epub_notes(book)

    regular_name, bold_name = "EInkXT-Unicode", "EInkXT-Unicode-Bold"
    italic_name, bold_italic_name = "EInkXT-Unicode-Italic", "EInkXT-Unicode-BoldItalic"
    if regular_name not in pdfmetrics.getRegisteredFontNames():
        for name, font_path in zip((regular_name, bold_name, italic_name, bold_italic_name),
                                   _font_family(reportlab)):
            pdfmetrics.registerFont(TTFont(name, str(font_path)))
        pdfmetrics.registerFontFamily(regular_name, normal=regular_name, bold=bold_name,
                                     italic=italic_name, boldItalic=bold_italic_name)

    mono_name = regular_name
    if mono_path := _monospace_font():
        mono_name = "EInkXT-Mono"
        if mono_name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(mono_name, str(mono_path)))
            pdfmetrics.registerFontFamily(mono_name, normal=mono_name, bold=mono_name,
                                         italic=mono_name, boldItalic=mono_name)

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
    styles.add(ParagraphStyle(name="BookPre", parent=styles["BookBody"], fontName=mono_name,
                              fontSize=9, leading=12, leftIndent=8, splitLongWords=True))
    styles.add(ParagraphStyle(name="BookQuote", parent=styles["BookBody"], leftIndent=16, rightIndent=8))
    styles.add(ParagraphStyle(name="BookVerse", parent=styles["BookBody"], leftIndent=16, leading=14, spaceAfter=0))
    for depth in range(1, 6):
        styles.add(ParagraphStyle(name=f"BookList{depth}", parent=styles["BookBody"],
                                  leftIndent=depth * 10, spaceAfter=4))
    styles.add(ParagraphStyle(name="BookAnchor", parent=styles["BookBody"], fontSize=1, leading=0,
                              spaceBefore=0, spaceAfter=0, keepWithNext=True))
    styles.add(ParagraphStyle(name="BookTableCell", parent=styles["BookBody"], fontSize=9, leading=12, spaceAfter=0))
    styles.add(ParagraphStyle(name="BookTableHeader", parent=styles["BookTableCell"], fontName=bold_name))
    page_sizes = {"A4": pagesizes.A4, "A5": pagesizes.A5, "A6": pagesizes.A6,
                  "LETTER": pagesizes.LETTER, "LEGAL": pagesizes.LEGAL}
    if page_size not in page_sizes:
        raise ValueError(f"Unsupported PDF page size: {page_size}")
    # Fixed A4 margins leave an excessively narrow column on small readers.
    # Preserve the larger-format layout; use proportionate A5/A6 margins.
    horizontal, vertical = {"A5": (15, 15), "A6": (10, 10)}.get(page_size, (22, 20))
    class OutlineParagraph(Paragraph):
        def drawOn(self, canvas, x, y, _sW=0):
            if entry := getattr(self, "_book_outline", None):
                left, top = canvas.absolutePosition(x, y + self.height)
                canvas.bookmarkHorizontalAbsolute(entry[0], top, left=left)
            return super().drawOn(canvas, x, y, _sW)

        def split(self, availWidth, availHeight):
            parts = super().split(availWidth, availHeight)
            if parts and (entry := getattr(self, "_book_outline", None)):
                parts[0]._book_outline = entry
            return parts

    class BookPdfDocument(SimpleDocTemplate):
        def afterFlowable(self, flowable):
            entry = getattr(flowable, "_book_outline", None)
            if entry:
                key, title, level = entry
                self.canv.addOutlineEntry(title, key, level=level, closed=False)

    document = BookPdfDocument(
        str(path), pagesize=page_sizes[page_size],
        rightMargin=horizontal * mm, leftMargin=horizontal * mm,
        topMargin=vertical * mm, bottomMargin=vertical * mm,
        title=book.metadata.title or "EInkXT Book",
        author=", ".join(book.metadata.authors),
    )
    story = []
    navigation = _plan_navigation(book)
    raster_budget = [MAX_PDF_RASTER_OUTPUT_BYTES]
    has_readable_text = bool(book.metadata.authors or (book.metadata.title and not book.properties.get("title_inferred_from_filename")) or any((n.text or "").strip() or (n.tail or "").strip() for n in book.walk()))
    # A filename-derived title is useful PDF metadata, but was not part of
    # the source text and must not be inserted into the reading order.
    explicit_title = bool(book.metadata.title and not book.properties.get("title_inferred_from_filename"))
    title_in_body = explicit_title and _title_already_present(book)
    if explicit_title and not title_in_body:
        story.append(Paragraph(escape(book.metadata.title), styles["BookTitle"]))
    author_pending = bool(book.metadata.authors)
    def append_author():
        nonlocal author_pending
        if author_pending:
            story.append(Paragraph(escape(", ".join(book.metadata.authors)), styles["BookAuthor"]))
            story.append(Spacer(1, 8))
            author_pending = False
    if not title_in_body:
        append_author()
    heading_tags = {"h1", "h2", "h3", "h4", "h5", "h6", "title", "subtitle"}
    outline_levels = []
    outline_count = 0

    def append_blocks(blocks):
        nonlocal outline_count
        for kind, text in blocks:
            if kind == "table":
                table = _simple_table_flowable(text, styles, document.width - 12, document.height - 12, navigation)
                if table is None:
                    append_blocks(_paragraphs(text, structured_tables=False, markup=True, navigation=navigation))
                else:
                    story.append(table)
                    story.append(Spacer(1, 8))
                continue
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
            safe = text  # escaped by _paragraphs(markup=True)
            if re.fullmatch(r'(?:<a name="einkxt-pdf-\d+"/>\s*)+', safe):
                style = styles["BookAnchor"]
            elif kind.startswith("list-"):
                style = styles["BookList" + kind.split("-", 1)[1]]
            elif kind in {"pre", "quote", "v"}:
                style = styles[{"pre": "BookPre", "quote": "BookQuote", "v": "BookVerse"}[kind]]
            else:
                style = styles["BookHeading"] if kind in heading_tags else styles["BookBody"]
            paragraph = (OutlineParagraph if kind in heading_tags else Paragraph)(safe, style)
            if kind in heading_tags and not re.fullmatch(r'(?:<a name="einkxt-pdf-\d+"/>\s*)+', safe):
                title = " ".join(paragraph.getPlainText().split())
                if title:
                    requested = int(kind[1]) if re.fullmatch(r"h[1-6]", kind) else 1
                    while outline_levels and outline_levels[-1] >= requested:
                        outline_levels.pop()
                    level = len(outline_levels)
                    outline_levels.append(requested)
                    outline_count += 1
                    paragraph._book_outline = (f"einkxt-outline-{outline_count}", title[:256], level)
            story.append(paragraph)
            if title_in_body and style.name != "BookAnchor":
                append_author()
    for body_index, body in enumerate(book.bodies):
        if body_index:
            story.append(PageBreak())
        append_blocks(_paragraphs(body, markup=True, navigation=navigation))
    if not story:
        story.append(Paragraph("No extractable text content.", styles["BookBody"]))
    document.build(story)
    if not path.exists() or path.stat().st_size == 0:
        raise RuntimeError("PDF exporter did not create a non-empty output file.")
