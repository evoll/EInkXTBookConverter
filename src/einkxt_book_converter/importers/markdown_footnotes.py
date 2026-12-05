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


def _parse_container_prefix(line: str, *, allow_indented: bool = False) -> dict:
    """Parse repeated CommonMark blockquote/list prefixes in their source order."""
    position = 0
    quote_depth = 0
    list_widths: list[int] = []
    parts: list[tuple[str, int]] = []
    first = True

    while position < len(line):
        start = position
        spaces = 0
        while position < len(line) and line[position] == " ":
            spaces += 1
            position += 1

        limit = None if first and allow_indented else 3
        if limit is not None and spaces > limit:
            position = start
            break

        if position < len(line) and line[position] == ">":
            position += 1
            if position < len(line) and line[position] in " \t":
                position += 1
            quote_depth += 1
            parts.append(("quote", spaces))
            first = False
            continue

        marker = re.match(r"(?:[-+*]|\d{1,9}[.)])[ \t]+", line[position:])
        if marker:
            width = spaces + len(marker.group(0).expandtabs(4))
            list_widths.append(width)
            parts.append(("list", width))
            position += marker.end()
            first = False
            continue

        position = start
        break

    continuation_prefix = "".join(
        (" " * value) if kind == "list" else (" " * value + "> ")
        for kind, value in parts
    )
    return {
        "prefix_len": position,
        "prefix": continuation_prefix,
        "remainder": line[position:],
        "quote_depth": quote_depth,
        "list_widths": list_widths,
        "parts": parts,
        "required_indent": max(0, 4 - sum(list_widths)),
    }


def _strip_footnote_continuation(line: str, container: dict) -> str | None:
    """Remove a definition's container path and its required continuation indent."""
    position = 0
    parts = container["parts"]
    required_indent = container["required_indent"]

    if not line.strip() and not parts:
        return ""

    for index, (kind, value) in enumerate(parts):
        if kind == "quote":
            if index > 0 and parts[index - 1][0] == "list" and required_indent:
                extra = 0
                while (position < len(line) and line[position] == " "
                       and extra < required_indent):
                    position += 1
                    extra += 1
            if position < len(line) and line[position] == " ":
                if value:
                    if line[position:position + value] != " " * value:
                        return None
                    position += value
            if position >= len(line) or line[position] != ">":
                return None
            position += 1
            if position < len(line) and line[position] in " \t":
                position += 1
        else:
            if line[position:position + value] != " " * value:
                return None
            position += value

    body = line[position:]
    if not body:
        return ""

    last_kind = parts[-1][0] if parts else None
    if last_kind == "quote" or last_kind is None:
        if body.startswith("    "):
            return body[4:]
        if body.startswith("\t"):
            return body[1:]
        return None

    if required_indent:
        if not body.startswith(" " * required_indent):
            return None
        return body[required_indent:]
    if body.startswith("    "):
        return body[4:]
    if body.startswith("\t"):
        return body[1:]
    return body


def _blockquote_depth(line: str) -> int:
    """Return blockquote depth across mixed list/blockquote container prefixes."""
    return _parse_container_prefix(line)["quote_depth"]


def _list_content_indent(line: str) -> int | None:
    """Return the cumulative content indentation of list markers on a line."""
    widths = _parse_container_prefix(line)["list_widths"]
    return sum(widths) if widths else None


def _container_line_indent(line: str) -> int:
    """Measure indentation after removing all explicit quote/list containers."""
    remainder = _parse_container_prefix(line)["remainder"]
    return len(remainder) - len(remainder.lstrip(" "))


def _strip_code_container_prefix(line: str) -> str:
    """Remove repeated blockquote/list prefixes for nested code-fence detection."""
    return _parse_container_prefix(line)["remainder"]


def _id(label: str) -> str:
    digest = hashlib.sha1(_normalize(label).encode("utf-8")).hexdigest()[:12]
    return "md-footnote-" + digest


def _extract(source: str, parser=None) -> FootnoteSource:
    """Extract GFM footnotes through arbitrarily nested list/blockquote paths.

    Parser source maps distinguish nested list items from indented code blocks.
    Continuation matching retains the complete container path so sibling items
    are never absorbed into a note.
    """
    if parser is None:
        from markdown_it import MarkdownIt
        parser = MarkdownIt("commonmark", {"html": True})

    tokens = parser.parse(source)
    list_item_starts: set[int] = set()
    code_lines: set[int] = set()
    for token in tokens:
        if token.type == "list_item_open" and token.map:
            list_item_starts.add(token.map[0])
        elif token.type == "code_block" and token.map:
            code_lines.update(range(token.map[0], token.map[1]))

    lines = source.splitlines()
    kept: list[str] = []
    definitions: dict[str, tuple[str, str]] = {}
    warnings: list[str] = []
    index = 0
    fence_char = ""
    fence_len = 0
    fence_quote_depth = 0
    fence_list_indent: int | None = None

    while index < len(lines):
        line = lines[index]
        container = _parse_container_prefix(
            line, allow_indented=index in list_item_starts
        )
        quote_depth = container["quote_depth"]
        container_indent = len(container["remainder"]) - len(
            container["remainder"].lstrip(" ")
        )

        # A fence is scoped to the quote/list path in which it was opened.
        # An unclosed fence must not hide content after its container ends.
        if fence_char and (
            quote_depth < fence_quote_depth
            or (
                fence_list_indent is not None
                and line.strip()
                and container_indent < fence_list_indent
            )
        ):
            fence_char, fence_len, fence_quote_depth, fence_list_indent = "", 0, 0, None

        if index in code_lines and not fence_char:
            kept.append(line)
            index += 1
            continue

        stripped = container["remainder"]
        fence = re.match(r"^ {0,3}(\x60{3,}|~{3,})", stripped)
        if fence_char:
            kept.append(line)
            close = re.match(
                r"^ {0,3}" + re.escape(fence_char) + r"{" + str(fence_len) + r",}[ \t]*$",
                stripped,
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
                fence_list_indent = container_indent
            kept.append(line)
            index += 1
            continue

        match = _DEFINITION.match(stripped)
        if not match:
            kept.append(line)
            index += 1
            continue

        label = " ".join(match.group(1).split())
        normalized = _normalize(label)
        content = [match.group(2)]
        index += 1

        while index < len(lines):
            continuation = _strip_footnote_continuation(lines[index], container)
            if continuation is None:
                break
            if continuation == "":
                if (index + 1 < len(lines)
                        and _strip_footnote_continuation(lines[index + 1], container) not in (None, "")):
                    content.append("")
                    index += 1
                    continue
                break
            content.append(continuation)
            index += 1

        if normalized in definitions:
            warnings.append(f"Duplicate Markdown footnote definition: {label}")
        else:
            definitions[normalized] = (label, "\n".join(content).rstrip())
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


def prepare_footnotes(source: str, parser=None) -> FootnoteSource:
    """Resolve footnote references in the document and inside note bodies.

    References nested in note definitions are promoted too. The dependency
    walk is cycle-safe: mutually-referencing notes are emitted once each and
    their reference anchors remain navigable without recursive expansion.
    """
    extracted = _extract(source, parser=parser)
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

