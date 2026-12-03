"""Native Rich Text Format exporter with Unicode and semantic inline formatting."""
from __future__ import annotations

from pathlib import Path
import re
from urllib.parse import quote, urlsplit

from ..book_model import BookDocument, ContentNode


def _rtf_escape(value: str | None) -> str:
    """Escape text as ASCII RTF, using signed UTF-16 code units for Unicode."""
    if not value:
        return ""
    output: list[str] = []
    for char in value:
        code = ord(char)
        if char == "\\":
            output.append(r"\\")
        elif char == "{":
            output.append(r"\{")
        elif char == "}":
            output.append(r"\}")
        elif char == "\n":
            output.append(r"\line ")
        elif char == "\r":
            continue
        elif char == "\t":
            output.append(r"\tab ")
        elif code < 32 or code == 127:
            continue
        elif code < 128:
            output.append(char)
        else:
            encoded = char.encode("utf-16-be", errors="surrogatepass")
            for offset in range(0, len(encoded), 2):
                unit = int.from_bytes(encoded[offset:offset + 2], "big")
                signed = unit if unit < 0x8000 else unit - 0x10000
                output.append(f"\\u{signed}?")
    return "".join(output)


def _field_target(href: str) -> str:
    """Build a conservative ASCII RTF HYPERLINK instruction."""
    value = str(href or "").strip()
    if not value or re.search(r"[\\x00-\\x1f\\x7f\\\\]", value):
        return ""
    if re.search(r"%(?![0-9a-fA-F]{2})", value):
        return ""
    if value.startswith("#"):
        if len(value) == 1:
            return ""
        target = quote(value[1:], safe="-._~!$&'()*+,;=:@/?%")
        return r'HYPERLINK \\l "' + target + '"'
    try:
        parsed = urlsplit(value)
        if parsed.scheme.lower() in {"http", "https"}:
            if not re.match(r"^https?://", value, re.IGNORECASE):
                return ""
            if not parsed.hostname or parsed.username or parsed.password:
                return ""
            _ = parsed.port
        elif parsed.scheme.lower() == "mailto":
            if not parsed.path or "@" not in parsed.path or re.search(r"[\\s<>]", parsed.path):
                return ""
        else:
            return ""
    except ValueError:
        return ""
    target = quote(value, safe=":/?#[]@!$&'()*+,;=%")
    return 'HYPERLINK "' + target.replace('"', r'\\"') + '"'


def _children(node: ContentNode, diagnostics: list[str]) -> str:
    parts = [_rtf_escape(node.text)]
    for child in node.children:
        parts.append(_render_node(child, diagnostics))
        parts.append(_rtf_escape(child.tail))
    return "".join(parts)


def _render_node(node: ContentNode, diagnostics: list[str]) -> str:
    tag = node.tag.rsplit("}", 1)[-1].lower()
    if tag in {"ul", "ol"}:
        ordered = tag == "ol"
        try:
            first_number = max(1, int(node.attributes.get("start", "1")))
        except (TypeError, ValueError):
            first_number = 1
        parts: list[str] = []
        item_number = first_number
        for child in node.children:
            if child.tag.rsplit("}", 1)[-1].lower() == "li":
                marker = f"{item_number}.\\tab " if ordered else r"\u8226?\tab "
                parts.append(r"{\pard\fi-360\li720 " + marker + _children(child, diagnostics) + r"\par}")
                item_number += 1
            else:
                parts.append(_render_node(child, diagnostics))
            parts.append(_rtf_escape(child.tail))
        return "".join(parts)

    content = _children(node, diagnostics)
    if tag in {"body", "section", "div", "html", "article"}:
        return content
    if tag in {"p", "title", "subtitle", "blockquote"}:
        if tag == "blockquote":
            return r"{\pard\li720\ri360 " + content + r"\par}"
        return r"{\pard\sa120 " + content + r"\par}"
    if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
        level = int(tag[1])
        size = max(24, 40 - (level - 1) * 3)
        return rf"{{\pard\sb240\sa120\b\fs{size} " + content + rf"\b0\fs24\par}}"
    if tag in {"strong", "b"}:
        return r"{\b " + content + r"}"
    if tag in {"em", "i", "emphasis"}:
        return r"{\i " + content + r"}"
    if tag in {"del", "s", "strikethrough"}:
        return r"{\strike " + content + r"}"
    if tag == "sup":
        return r"{\super " + content + r"}"
    if tag == "sub":
        return r"{\sub " + content + r"}"
    if tag in {"code", "pre"}:
        return r"{\f1 " + content + r"}"
    if tag == "br":
        return r"\line "
    if tag == "hr":
        return r"\par\brdrb\brdrs\brdrw10\par "
    if tag == "a":
        href = node.attributes.get("href", "")
        if href:
            instruction = _field_target(href)
            return r"{\field{\*\fldinst " + instruction + r"}{\fldrslt " + content + r"}}"
        return content
    if tag == "li":
        return r"{\pard\fi-360\li720 \u8226?\tab " + content + r"\par}"
    if tag in {"table", "thead", "tbody"}:
        return content
    if tag == "tr":
        cells = [_render_node(child, diagnostics) for child in node.children]
        return r"{\pard " + r"\tab ".join(cells) + r"\par}"
    if tag in {"td", "th"}:
        return content
    if tag in {"img", "image"}:
        alt = node.attributes.get("alt", "").strip()
        diagnostics.append("RTF export replaced an embedded image with an alt-text placeholder.")
        return _rtf_escape(f"[Image: {alt}]" if alt else "[Image]")
    if tag in {"aside", "footnote"}:
        return r"{\pard\li360\fs20\i " + content + r"\i0\fs24\par}"
    if tag == "input" and node.attributes.get("type", "").lower() == "checkbox":
        checked = node.attributes.get("checked", "").lower() in {"1", "true", "checked"}
        return _rtf_escape("[x] " if checked else "[ ] ")
    return content

def export_rtf(book: BookDocument, path: Path) -> None:
    """Write a Unicode-capable RTF document and preserve supported inline semantics."""
    title = _rtf_escape(book.metadata.title or Path(path).stem)
    author = _rtf_escape("; ".join(book.metadata.authors))
    keywords = _rtf_escape("; ".join(book.metadata.subjects))
    description = _rtf_escape(book.metadata.description)
    info = (
        r"{\info"
        + (r"{\title " + title + "}" if title else "")
        + (r"{\author " + author + "}" if author else "")
        + (r"{\keywords " + keywords + "}" if keywords else "")
        + (r"{\comment " + description + "}" if description else "")
        + "}"
    )
    diagnostics: list[str] = []
    body = "".join(_render_node(node, diagnostics) for node in book.bodies)
    if not body:
        body = r"{\pard\par}"
    document = (
        r"{\rtf1\ansi\ansicpg1252\deff0\uc1"
        r"{\fonttbl{\f0\fnil\fcharset0 Arial;}{\f1\fmodern\fcharset0 Courier New;}}"
        + info
        + r"\viewkind4\pard\f0\fs24 "
        + body
        + "}"
    )
    Path(path).write_text(document, encoding="ascii", newline="")
    book.diagnostics.extend(diagnostics)
