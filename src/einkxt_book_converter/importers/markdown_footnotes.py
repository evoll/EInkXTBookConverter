"""Conservative native support for GitHub-style Markdown footnotes.

This adapter converts the extension to explicit HTML anchors/notes before the
CommonMark renderer runs, then the importer promotes those structures to the
book model's existing noteref/footnote semantics.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import html
import re


_DEFINITION = re.compile(r"^ {0,3}\[\^([^\]]+)\]:[ \t]*(.*)$")
_REFERENCE = re.compile(r"(?<!\\)\[\^([^\]\n]+)\]")


@dataclass
class FootnoteSource:
    body: str
    definitions: list[tuple[str, str]]
    warnings: list[str]


def _normalize(label: str) -> str:
    return " ".join(label.split()).casefold()


def _blockquote_depth(line: str) -> int:
    """Return the blockquote nesting depth represented by a source line."""
    match = re.match(r"^ {0,3}(?P<quotes>(?:> ?)+)", line)
    return match.group("quotes").count(">") if match else 0


def _list_content_indent(line: str) -> int | None:
    """Return the indentation of content after a list marker, if present."""
    line = re.sub(r"^ {0,3}(?:> ?)+", "", line)
    marker = re.match(r"^(?: {0,3})(?:[-+*]|\d{1,9}[.)])[ \t]+", line)
    return len(marker.group(0).expandtabs(4)) if marker else None


def _container_line_indent(line: str) -> int:
    """Measure indentation after removing blockquote prefixes."""
    line = re.sub(r"^ {0,3}(?:> ?)+", "", line)
    return len(line) - len(line.lstrip(" "))


def _strip_code_container_prefix(line: str) -> str:
    """Remove blockquote/list prefixes for recognizing nested code fences."""
    line = re.sub(r"^ {0,3}(?:> ?)+", "", line)
    list_marker = re.match(r"^ {0,3}(?:[-+*]|\d{1,9}[.)])[ \t]+", line)
    if list_marker:
        line = line[list_marker.end():]
    return line


def _id(label: str) -> str:
    digest = hashlib.sha1(_normalize(label).encode("utf-8")).hexdigest()[:12]
    return "md-footnote-" + digest


def _extract(source: str) -> FootnoteSource:
    """Extract GFM footnote definitions at document and common container levels.

    Definitions may be prefixed by blockquote markers or a list-item marker.
    Container prefixes are stripped from continuation lines before the note
    body is parsed, while the definition itself is removed from the source
    flow. Fenced and indented code remain opaque.
    """
    lines = source.splitlines()
    kept: list[str] = []
    definitions: dict[str, tuple[str, str]] = {}
    warnings: list[str] = []
    index = 0
    fence_char = ""
    fence_len = 0
    fence_quote_depth = 0
    fence_list_indent: int | None = None

    # quote prefix, optional list marker, label, initial note text
    definition_pattern = re.compile(
        r"^(?P<indent> {0,3})(?P<quote>(?:>\s*)*)"
        r"(?:(?P<list>(?:[-+*]|\d{1,9}[.)])\s+)?)"
        r"\[\^([^\]]+)\]:[ \t]*(.*)$"
    )

    while index < len(lines):
        line = lines[index]
        # A fenced block belongs to the blockquote container in which it was
        # opened. Once that container ends, an unclosed fence must not swallow
        # following top-level definitions or references.
        quote_depth = _blockquote_depth(line)
        if fence_char and (
            quote_depth < fence_quote_depth
            or (fence_list_indent is not None and line.strip()
                and _container_line_indent(line) < fence_list_indent)
        ):
            fence_char, fence_len, fence_quote_depth, fence_list_indent = "", 0, 0, None
        stripped = _strip_code_container_prefix(line)
        fence = re.match(r"^ {0,3}(`{3,}|~{3,})", stripped)
        if fence_char:
            kept.append(line)
            closing_text = _strip_code_container_prefix(line)
            close = re.match(
                r"^ {0,3}" + re.escape(fence_char) + r"{" + str(fence_len) + r",}[ \t]*$",
                closing_text,
            )
            if close and quote_depth == fence_quote_depth:
                fence_char, fence_len, fence_quote_depth, fence_list_indent = "", 0, 0, None
            index += 1
            continue
        if fence:
            marker = fence.group(1)
            fence_char, fence_len, fence_quote_depth = marker[0], len(marker), quote_depth
            fence_list_indent = _list_content_indent(line)
            if fence_list_indent is None:
                # A fence may be indented within an already-open list item;
                # in that case its own content indentation marks the boundary.
                fence_list_indent = _container_line_indent(line)
            kept.append(line)
            index += 1
            continue
        if line.startswith("    ") or line.startswith("\t"):
            kept.append(line)
            index += 1
            continue

        match = definition_pattern.match(line)
        if not match:
            kept.append(line)
            index += 1
            continue

        label = " ".join(match.group(4).split())
        normalized = _normalize(label)
        quote_prefix = match.group("quote") or ""
        list_marker = match.group("list") or ""
        content = [match.group(5)]
        index += 1
        while index < len(lines):
            continuation = lines[index]
            if not continuation.strip():
                # Blank line belongs to a note only when a following indented
                # or same-container continuation makes that explicit.
                if index + 1 < len(lines):
                    next_line = lines[index + 1]
                    # Four-space/tab indentation is relative footnote content.
                    # Check it before stripping up to three spaces as a quote
                    # prefix; otherwise a four-space continuation is mistaken
                    # for top-level code and the note is terminated.
                    if next_line.startswith("    ") or next_line.startswith("\t"):
                        content.append("")
                        index += 1
                        continue
                    quote_next = re.match(r"^ {0,3}(?:>\s*)*", next_line).group(0)
                    remainder_next = next_line[len(quote_next):]
                    if (remainder_next.startswith("    ") or remainder_next.startswith("\t")
                            or (quote_prefix and quote_next.startswith(quote_prefix) and remainder_next.startswith("    "))):
                        content.append("")
                        index += 1
                        continue
                break

            # Require the same blockquote container, if any.
            if quote_prefix:
                quote_match = re.match(r"^ {0,3}(?:>\s*)*", continuation)
                actual_quote = quote_match.group(0) if quote_match else ""
                if not actual_quote.startswith(quote_prefix):
                    break
                continuation_body = continuation[len(quote_prefix):]
            else:
                continuation_body = continuation

            if continuation_body.startswith("    ") or continuation_body.startswith("\t"):
                content.append(continuation_body[4:] if continuation_body.startswith("    ") else continuation_body[1:])
                index += 1
                continue
            # A list definition's continuation is indented relative to the
            # marker; account for the marker's width plus its indentation.
            if list_marker and continuation_body.startswith(" " * len(list_marker)):
                content.append(continuation_body[len(list_marker):])
                index += 1
                continue
            break

        if normalized in definitions:
            warnings.append(f"Duplicate Markdown footnote definition: {label}")
        else:
            definitions[normalized] = (label, "\n".join(content).rstrip())
        # Keep a blank line to avoid joining surrounding Markdown blocks.
        kept.append("")

    return FootnoteSource("\n".join(kept), list(definitions.values()), warnings)


def _mask_code(source: str) -> tuple[str, dict[str, str]]:
    """Mask fenced, indented and inline code while preserving source offsets."""
    chars = list(source)
    protected: dict[str, str] = {}
    lines = source.splitlines(keepends=True)
    offset = 0
    fence_char = ""
    fence_len = 0
    fence_quote_depth = 0
    fence_list_indent: int | None = None
    for line in lines:
        bare = line.rstrip("\r\n")
        quote_depth = _blockquote_depth(bare)
        # A fence is scoped to its blockquote and list-item container.
        if fence_char and (
            quote_depth < fence_quote_depth
            or (fence_list_indent is not None and bare.strip()
                and _container_line_indent(bare) < fence_list_indent)
        ):
            fence_char, fence_len, fence_quote_depth, fence_list_indent = "", 0, 0, None
        # CommonMark permits fenced and indented code inside blockquotes.
        # Strip the quote container prefix for code-boundary detection;
        # masking still uses the original source offsets.
        container_bare = _strip_code_container_prefix(bare)
        fence = re.match(r"^ {0,3}(`{3,}|~{3,})", container_bare)
        if fence_char:
            for pos in range(offset, offset + len(line)):
                if chars[pos] not in "\r\n": chars[pos] = " "
            closing = re.match(r"^ {0,3}" + re.escape(fence_char) + r"{" + str(fence_len) + r",}[ \t]*$", container_bare)
            if closing and quote_depth == fence_quote_depth:
                fence_char, fence_len, fence_quote_depth, fence_list_indent = "", 0, 0, None
        elif fence:
            marker = fence.group(1)
            fence_char, fence_len, fence_quote_depth = marker[0], len(marker), quote_depth
            fence_list_indent = _list_content_indent(bare)
            if fence_list_indent is None:
                fence_list_indent = _container_line_indent(bare)
            for pos in range(offset, offset + len(line)):
                if chars[pos] not in "\r\n": chars[pos] = " "
        elif re.match(r"^(?: {4}|\t)", container_bare):
            for pos in range(offset, offset + len(line)):
                if chars[pos] not in "\r\n": chars[pos] = " "
        offset += len(line)
    masked = "".join(chars)
    # Replace inline code spans with same-length spaces. Backtick runs must
    # match exactly, as required by CommonMark code-span delimiters.
    for match in list(re.finditer(r"(`+)(?!`)([\s\S]*?)(?<!`)\1(?!`)", masked)):
        start, end = match.span()
        for pos in range(start, end):
            if chars[pos] not in "\r\n": chars[pos] = " "
    return "".join(chars), protected


def prepare_footnotes(source: str) -> FootnoteSource:
    """Resolve footnote references in the document and inside note bodies.

    References nested in note definitions are promoted too. The dependency
    walk is cycle-safe: mutually-referencing notes are emitted once each and
    their reference anchors remain navigable without recursive expansion.
    """
    extracted = _extract(source)
    masked, _ = _mask_code(extracted.body)
    known = {_normalize(label): (label, content)
             for label, content in extracted.definitions}
    references: dict[str, int] = {}
    used: set[str] = set()
    processed: dict[str, str] = {}
    queue: list[str] = []

    def rewrite_refs(text: str, *, origin: str) -> str:
        masked_text, _ = _mask_code(text)
        replacements = []
        for match in _REFERENCE.finditer(masked_text):
            definition = known.get(_normalize(match.group(1)))
            if not definition:
                extracted.warnings.append(
                    f"Undefined Markdown footnote reference: {match.group(1)}"
                )
                continue
            label = definition[0]
            key = _id(label)
            number = references.get(key, 0) + 1
            references[key] = number
            used.add(_normalize(label))
            if _normalize(label) not in processed and _normalize(label) not in queue:
                queue.append(_normalize(label))
            ref_id = f"{key}-ref-{number}"
            replacement = (f'<sup><a href="#{key}" id="{ref_id}" '
                          f'data-markdown-footnote-ref="{html.escape(label, quote=True)}" '
                          f'epub:type="noteref" role="doc-noteref">{number}</a></sup>')
            replacements.append((match.start(), match.end(), replacement))
        result = text
        for start, end, replacement in reversed(replacements):
            result = result[:start] + replacement + result[end:]
        return result

    body = rewrite_refs(extracted.body, origin="document")
    # Process each reachable definition once. A note may refer to itself or
    # participate in a cycle; the queue/processed sets prevent recursion.
    while queue:
        normalized = queue.pop(0)
        if normalized in processed:
            continue
        definition = known.get(normalized)
        if not definition:
            continue
        label, content = definition
        processed[normalized] = rewrite_refs(content, origin=label)

    selected = [(label, processed[_normalize(label)])
                for label, _content in extracted.definitions
                if _normalize(label) in used and _normalize(label) in processed]
    return FootnoteSource(body, selected, extracted.warnings)


def append_footnote_html(rendered: str, definitions: list[tuple[str, str]], parser) -> str:
    if not definitions:
        return rendered
    # Count generated semantic reference IDs. The source has already been
    # rewritten, so matching the original [^label] spelling would miss them.
    counts: dict[str, int] = {}
    searchable = rendered + "\n" + "\n".join(content for _label, content in definitions)
    for label, _content in definitions:
        key = _id(label)
        ids = re.findall(re.escape(key) + r"-ref-(\d+)", searchable)
        counts[_normalize(label)] = len(set(ids))
    entries = []
    for label, content in definitions:
        key = _id(label)
        note_html = parser.render(content)
        backlinks = []
        for number in range(1, counts.get(_normalize(label), 0) + 1):
            backlinks.append(f'<a href="#{key}-ref-{number}" data-footnote-backref="" '
                            f'rel="backlink" aria-label="Back to reference">↩</a>')
        back_html = '<p>' + ' '.join(backlinks) + '</p>' if backlinks else ''
        entries.append(
            f'<li id="{key}" data-markdown-footnote-label="{html.escape(label, quote=True)}">'
            f'{note_html}{back_html}</li>'
        )
    section = ('<section class="footnotes" data-footnotes><ol>' + "".join(entries) + '</ol></section>')
    return rendered + "\n" + section

