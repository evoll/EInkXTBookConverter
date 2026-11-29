"""Native plain-text and Markdown importers."""
from __future__ import annotations
from pathlib import Path
import re
from ..book_model import BookDocument, BookMetadata, ContentNode


_BOM_ENCODINGS = (
    (b"\x00\x00\xfe\xff", "utf-32"),
    (b"\xff\xfe\x00\x00", "utf-32"),
    (b"\xfe\xff", "utf-16"),
    (b"\xff\xfe", "utf-16"),
    (b"\xef\xbb\xbf", "utf-8-sig"),
)


def _select_text_encoding(data: bytes) -> tuple[str, str, str, int]:
    """Select the decoder using the same deterministic rules for import and analysis."""
    for bom, codec in _BOM_ENCODINGS:
        if data.startswith(bom):
            return codec, "BOM", "high", len(bom)
    try:
        data.decode("utf-8", errors="strict")
        return "utf-8", "strict UTF-8 validation", "high", 0
    except UnicodeDecodeError:
        pass
    # The fallback order is deterministic, not statistical charset detection.
    for codec in ("cp1251", "cp1252", "latin-1"):
        try:
            data.decode(codec, errors="strict")
            return codec, "legacy fallback order", "low", 0
        except UnicodeDecodeError:
            continue
    return "utf-8-replacement", "replacement fallback", "low", 0


def inspect_text_encoding(path: Path) -> dict[str, object]:
    """Return diagnostics for the exact decoder selected by the importer.

    Legacy fallback selection is deterministic and ambiguous without a BOM;
    this function reports that uncertainty rather than claiming charset
    detection is definitive.
    """
    data = Path(path).read_bytes()
    codec, method, confidence, bom_bytes = _select_text_encoding(data)
    warnings: list[str] = []
    result: dict[str, object] = {
        "encoding": codec, "method": method, "confidence": confidence,
        "bom_bytes": bom_bytes, "warnings": warnings,
    }
    if method == "legacy fallback order":
        decoded = data.decode(codec, errors="strict")
        controls = sum(1 for char in decoded
                      if ord(char) < 32 and char not in "\n\r\t\f")
        warnings.append("Legacy encoding selection is heuristic; verify the text visually.")
        if controls:
            warnings.append(f"Decoded text contains {controls} control character(s).")
        result["control_characters"] = controls
    elif method == "replacement fallback":
        warnings.append("Invalid byte sequences will be replaced.")
    return result


def _read(path: Path, encoding: str = "auto") -> tuple[str, str]:
    """Read text with BOM-aware detection or an explicitly selected encoding.

    Automatic detection is deterministic rather than heuristic: BOM, strict
    UTF-8, Windows-1251, Windows-1252, then ISO-8859-1 fallback.
    Callers that know the source encoding can pass it explicitly.
    """
    data = Path(path).read_bytes()
    requested = (encoding or "auto").strip().lower().replace("_", "-")
    if requested not in {"auto", "detect"}:
        try:
            return data.decode(encoding), encoding
        except LookupError as exc:
            raise ValueError(f"Unknown text encoding: {encoding}") from exc
    codec, _method, _confidence, _bom_bytes = _select_text_encoding(data)
    if codec == "utf-8-replacement":
        return data.decode("utf-8", errors="replace"), codec
    return data.decode(codec), codec


def _inline(text: str) -> list[ContentNode]:
    """Convert a conservative subset of Markdown inline syntax to semantic nodes."""
    pattern = re.compile(r'(`[^`]+`|\*\*.+?\*\*|__.+?__|\*[^*]+\*|_[^_]+_|~~.+?~~|\[[^]]+\]\([^ )]+(?:\s+"[^"]*")?\))')
    out: list[ContentNode] = []
    pos = 0
    for match in pattern.finditer(text):
        if match.start() > pos:
            out.append(ContentNode('span', text=text[pos:match.start()]))
        token = match.group(0)
        if token.startswith('`'):
            out.append(ContentNode('code', text=token[1:-1]))
        elif token.startswith(('**', '__')):
            out.append(ContentNode('strong', text=token[2:-2]))
        elif token.startswith('~~'):
            out.append(ContentNode('del', text=token[2:-2]))
        elif token.startswith(('*', '_')):
            out.append(ContentNode('em', text=token[1:-1]))
        else:
            m = re.match(r'\[([^]]+)\]\(([^ )]+)(?:\s+"([^"]*)")?\)', token)
            if m:
                attrs = {'href': m.group(2)}
                if m.group(3): attrs['title'] = m.group(3)
                out.append(ContentNode('a', text=m.group(1), attributes=attrs))
            else:
                out.append(ContentNode('span', text=token))
        pos = match.end()
    if pos < len(text):
        out.append(ContentNode('span', text=text[pos:]))
    return out


def import_txt(path: Path, *, encoding: str = "auto", line_mode: str = "paragraphs") -> BookDocument:
    """Import TXT with selectable decoding and line interpretation.

    ``paragraphs`` joins wrapped lines inside blank-line-separated paragraphs;
    ``lines`` treats each non-empty source line as a separate paragraph.
    """
    if line_mode not in {"paragraphs", "lines"}:
        raise ValueError("line_mode must be 'paragraphs' or 'lines'")
    text, used_encoding = _read(path, encoding)
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    if line_mode == "lines":
        paragraphs = [line.strip() for line in text.split("\n") if line.strip()]
    else:
        paragraphs = [p.strip().replace('\n', ' ') for p in re.split(r'\n\s*\n+', text) if p.strip()]
    book = BookDocument(metadata=BookMetadata(title=Path(path).stem), source_format='txt')
    # The filename is useful as ebook metadata, but it is not part of the
    # source text. Text exporters must not inject it into the document body.
    book.properties["title_inferred_from_filename"] = True
    book.properties["text_encoding"] = used_encoding
    book.properties["txt_line_mode"] = line_mode
    children = [ContentNode('p', text=p) for p in paragraphs]
    book.bodies = [ContentNode('body', children=children)] if children else []
    return book


def _gfm_autolink_literals(md):
    """Linkify GFM autolink literals, preserving punctuation and boundaries."""
    from markdown_it.token import Token
    import re
    pattern = re.compile(
        r'(?<![\w@])(?:'
        r'(?:https?|ftp)://[^\s<>]+|'
        r'www\.[^\s<>]+|'
        r'mailto:[\w.+-]+@[\w.-]+\.[A-Za-z]{1,}|'
        r'xmpp:[\w.+-]+@[\w.-]+\.[A-Za-z]{1,}(?:/[^\s<>]+)?|'
        r'[\w.+-]+@[\w.-]+\.[A-Za-z]{1,}(?![\w-])'
        r')(?!\w)',
        re.IGNORECASE,
    )
    trim_chars = ".,!?;:" + chr(34) + chr(39)

    def rule(state):
        for block in state.tokens:
            if block.type != 'inline' or not block.children:
                continue
            out = []
            in_link = False
            for token in block.children:
                if token.type == 'link_open':
                    in_link = True
                if token.type == 'link_close':
                    in_link = False
                if token.type != 'text' or in_link:
                    out.append(token)
                    continue
                text = token.content
                pos = 0
                for match in pattern.finditer(text):
                    raw = match.group(0)
                    entity = re.search(r'&[A-Za-z][A-Za-z0-9]+;$', raw)
                    if entity:
                        raw = raw[:entity.start()]
                    clean = raw.rstrip(trim_chars)
                    while clean.endswith(')') and clean.count(')') > clean.count('('):
                        clean = clean[:-1]
                    clean = clean.rstrip(trim_chars)
                    if not clean:
                        continue
                    left_angle = text.rfind('<', 0, match.start())
                    left_close = text.rfind('>', 0, match.start())
                    if left_angle > left_close and text.find('>', match.end()) >= 0:
                        continue
                    href = clean
                    if clean.lower().startswith('www.'):
                        host = clean[4:].split('/', 1)[0].split(':', 1)[0]
                        labels = host.split('.')
                        if any(label.startswith('_') for index, label in enumerate(labels) if index >= 1):
                            continue
                        href = 'http://' + clean
                    elif clean.lower().startswith(('mailto:', 'xmpp:')):
                        href = clean
                    elif '@' in clean and not clean.lower().startswith(('http://', 'https://', 'ftp://')):
                        domain = clean.rsplit('@', 1)[-1]
                        if domain.startswith('_') or re.search(r'\._', domain):
                            continue
                        href = 'mailto:' + clean
                    if match.start() > pos:
                        out.append(Token('text', '', 0, content=text[pos:match.start()]))
                    from urllib.parse import quote
                    href = quote(href, safe=":/?&=+;,#%()@!$*-._~")
                    opening = Token('link_open', 'a', 1)
                    opening.attrs = {'href': href}
                    opening.markup = 'autolink'
                    label = Token('text', '', 0, content=clean)
                    closing = Token('link_close', 'a', -1)
                    closing.markup = 'autolink'
                    out.extend([opening, label, closing])
                    pos = match.start() + len(clean)
                if pos < len(text):
                    out.append(Token('text', '', 0, content=text[pos:]))
            block.children = out
    return rule


def _gfm_renderer_compatibility():
    """Match cmark-gfm's HTML element names and table alignment attributes."""
    import re
    def rule(state):
        for token in state.tokens:
            candidates = token.children if token.type == 'inline' and token.children else [token]
            for item in candidates:
                if item.type in {'s_open','s_close'}: item.tag='del'
                elif item.type in {'th_open','td_open'}:
                    style=item.attrGet('style')
                    if style:
                        match=re.fullmatch(r'text-align:(left|center|right)',style)
                        if match:
                            item.attrSet('align',match.group(1))
                            if item.attrs: item.attrs.pop('style',None)
    return rule


def _gfm_task_lists(md):
    """Implement GFM task list item markers as disabled checkbox inputs."""
    from markdown_it.token import Token
    import re

    marker = re.compile(r'^\[([ xX])\](?:\s+|$)')

    def rule(state):
        tokens = state.tokens
        for i, token in enumerate(tokens):
            if token.type != 'list_item_open':
                continue
            # Only inspect the first paragraph's inline token within this list item.
            end = i + 1
            while end < len(tokens) and tokens[end].type != 'list_item_close':
                end += 1
            inline = next((t for t in tokens[i + 1:end] if t.type == 'inline'), None)
            if inline is None or not inline.children:
                continue
            first = next((t for t in inline.children if t.type not in {'softbreak', 'hardbreak'}), None)
            if first is None or first.type != 'text':
                continue
            match = marker.match(first.content)
            if not match:
                continue
            checked = match.group(1).lower() == 'x'
            first.content = first.content[match.end():]
            checkbox = Token('html_inline', '', 0, content='')
            input_open = Token('html_inline', '', 0, content='<input type="checkbox" disabled=""' + (' checked=""' if checked else '') + '> ')
            inline.children.insert(inline.children.index(first), input_open)
    return rule


def _gfm_tagfilter(md):
    """Escape GFM-disallowed raw HTML tags while leaving other raw HTML intact."""
    import re
    disallowed = re.compile(r'(?i)</?(?:title|textarea|style|xmp|iframe|noembed|noframes|script|plaintext)(?=[\s/>])')
    def rule(state):
        for token in state.tokens:
            if token.type not in {'html_block', 'inline'}:
                continue
            if token.type == 'html_block':
                token.content = disallowed.sub(lambda m: '&lt;' + m.group(0)[1:], token.content)
            elif token.children:
                for child in token.children:
                    if child.type == 'html_inline':
                        child.content = disallowed.sub(lambda m: '&lt;' + m.group(0)[1:], child.content)
    return rule


def build_markdown_parser(*, gfm: bool = True, autolink_literals: bool = True):
    """Build the project's Markdown renderer for conformance and import.

    The CommonMark preset is the parser baseline. When ``gfm`` is true, the
    project enables its supported GFM extensions: tables, strikethrough,
    task-list markers, autolink literals, and raw-HTML tagfilter.
    """
    from markdown_it import MarkdownIt

    parser = MarkdownIt('commonmark', {'html': True, 'linkify': False, 'strikethrough_single_tilde': True})

    def render_image(tokens, idx, options, env):
        # markdown-it-py's default image alt renderer drops escaped punctuation
        # tokens (text_special), e.g. the closing bracket in `![a \] b](x)`.
        # CommonMark alt text is plain text with inline markup stripped, but
        # literal escaped punctuation must remain in the resulting alt value.
        token = tokens[idx]
        def plain_text(children):
            value = []
            for child in children or []:
                if child.type in {'text', 'text_special', 'code_inline'}:
                    value.append(child.content)
                elif child.type == 'image':
                    value.append(plain_text(child.children))
                elif child.type == 'softbreak':
                    value.append('\n')
            return ''.join(value)
        token.attrSet('alt', plain_text(token.children))
        return parser.renderer.renderToken(tokens, idx, options, env)

    parser.renderer.rules['image'] = render_image
    if gfm:
        parser.enable(['table', 'strikethrough'])
        if autolink_literals:
            parser.core.ruler.after('inline', 'gfm_autolink_literals', _gfm_autolink_literals(parser))
            parser.core.ruler.after('gfm_autolink_literals', 'gfm_task_lists', _gfm_task_lists(parser))
        else:
            parser.core.ruler.after('inline', 'gfm_task_lists', _gfm_task_lists(parser))
        parser.core.ruler.after('gfm_task_lists', 'gfm_tagfilter', _gfm_tagfilter(parser))
        parser.core.ruler.after('gfm_tagfilter', 'gfm_renderer_compatibility', _gfm_renderer_compatibility())
    return parser


def _mask_markdown_code_for_diagnostics(source: str) -> str:
    """Mask CommonMark code blocks and spans without changing source offsets.

    Use markdown-it block source maps so code blocks nested in blockquotes and
    lists are handled by the parser rather than by a fragile prefix heuristic.
    Then mask inline code spans with matching backtick-run lengths, including
    spans that cross line breaks. Newlines are retained for multiline patterns.
    """
    from markdown_it import MarkdownIt

    lines = source.splitlines(keepends=True)
    chars = list(source)
    parser = MarkdownIt('commonmark', {'html': True})
    tokens = parser.parse(source)
    offset_by_line = [0]
    for line in lines:
        offset_by_line.append(offset_by_line[-1] + len(line))

    for token in tokens:
        if token.type not in {'code_block', 'fence'} or not token.map:
            continue
        start_line, end_line = token.map
        start = offset_by_line[start_line]
        end = offset_by_line[min(end_line, len(lines))]
        for pos in range(start, end):
            if chars[pos] not in '\r\n':
                chars[pos] = ' '

    masked = ''.join(chars)
    # A code span opens and closes with runs of the same number of backticks.
    # Negative run-boundaries prevent a longer delimiter from being treated as
    # several shorter delimiters. Preserve line breaks while masking content.
    pattern = re.compile(r'(?<!`) (`+)(?!`)([\s\S]*?)(?<!`)\1(?!`)', re.VERBOSE)
    for match in pattern.finditer(masked):
        start, end = match.span()
        # A backslash escapes a punctuation delimiter only when the run of
        # backslashes immediately before it has odd length.
        slash_count = 0
        pos = start - 1
        while pos >= 0 and source[pos] == '\\':
            slash_count += 1
            pos -= 1
        if slash_count % 2:
            continue
        for pos in range(start, end):
            if chars[pos] not in '\r\n':
                chars[pos] = ' '
    return ''.join(chars)


def _mask_code_spans(source: str) -> str:
    """Mask CommonMark inline code spans, including spans across newlines."""
    chars = list(source)
    length = len(source)
    index = 0
    while index < length:
        if source[index] == "\\":
            index += 2
            continue
        if source[index] != "`":
            index += 1
            continue
        opening_end = index
        while opening_end < length and source[opening_end] == "`":
            opening_end += 1
        delimiter_length = opening_end - index
        search = opening_end
        closing_start = -1
        while search < length:
            if source[search] != "`":
                search += 1
                continue
            run_end = search
            while run_end < length and source[run_end] == "`":
                run_end += 1
            if run_end - search == delimiter_length:
                closing_start = search
                break
            search = run_end
        if closing_start < 0:
            index = opening_end
            continue
        closing_end = closing_start + delimiter_length
        for position in range(index, closing_end):
            if chars[position] not in "\r\n":
                chars[position] = " " 
        index = closing_end
    return "".join(chars)


def _markdown_extension_diagnostics(source: str) -> list[str]:
    """Warn about common extensions not represented in the native book model.

    Block-code ranges come from markdown-it's CommonMark token source maps, so
    quoted/list-contained fences and indented code are masked using parser
    structure rather than line-prefix heuristics. Inline code spans are then
    masked with exact backtick-run matching across line breaks.
    """
    parser = build_markdown_parser(gfm=True)
    tokens = parser.parse(source)
    lines = source.splitlines(keepends=True)
    masked_lines = list(lines)
    for token in tokens:
        if token.type not in {"fence", "code_block"} or not token.map:
            continue
        start, stop = token.map
        for line_index in range(max(0, start), min(len(masked_lines), stop)):
            line = masked_lines[line_index]
            masked_lines[line_index] = "".join("\n" if char == "\n" else "\r" if char == "\r" else " " for char in line)
    visible = _mask_code_spans("".join(masked_lines))
    found: dict[str, int] = {}
    checks = [
        ("math notation", re.compile(r"(?m)^ {0,3}\$\$|(?<!\\)(?<!\$)\$(?!\$)[^$\n]+\$")),
        ("wiki links", re.compile(r"(?<!\!)\[\[[^\]\n]+\]\]")),
        ("MDX/custom components", re.compile(r"(?m)^ {0,3}<[A-Z][A-Za-z0-9_.-]*(?:\s|/|>)")),
    ]
    for name, pattern in checks:
        count = len(pattern.findall(visible))
        if count:
            found[name] = count
    return [
        f"Markdown feature not natively modeled: {name} ({count} occurrence(s)); review before converting to another format."
        for name, count in found.items()
    ]


def _extract_heading_attributes(source: str) -> tuple[str, dict[str, dict[str, str]]]:
    """Extract explicit attribute lists from ATX headings.

    Supported syntax is the common heading-attribute form ``{#id .class
    key="value"}``. It is intentionally limited to ATX headings and only
    transforms a fully valid attribute list. Fenced and indented code remain
    untouched. Attribute order follows the source, with classes accumulated.
    """
    import shlex

    lines = source.splitlines(keepends=True)
    output: list[str] = []
    heading_attributes: dict[str, dict[str, str]] = {}
    marker_index = 0
    in_fence = False
    fence_char = ""
    fence_len = 0
    # Capture any blockquote prefix as part of group 1, so ATX headings
    # inside quoted blocks are transformed without removing their container.
    pattern = re.compile(r"^((?: {0,3}>[ \t]?)* {0,3})(#{1,6})[ \t]+(.*?)[ \t]+\{([^{}]*)\}[ \t]*(\r?\n)?$")
    id_pattern = re.compile(r"^[A-Za-z0-9_:.-]+$")
    class_pattern = re.compile(r"^[A-Za-z0-9_-]+$")
    key_pattern = re.compile(r"^[A-Za-z_:][A-Za-z0-9_.:-]*$")

    for line in lines:
        bare = line.rstrip("\r\n")
        # CommonMark permits blockquote markers on each line of a fenced
        # block. Strip only those container markers for fence-state detection.
        container_content = re.sub(r"^(?: {0,3}>[ \t]?)+", "", bare)
        fence = re.match(r"^ {0,3}(`{3,}|~{3,})", container_content)
        if in_fence:
            output.append(line)
            close = re.match(r"^ {0,3}" + re.escape(fence_char) + r"{" + str(fence_len) + r",}[ \t]*$", container_content)
            if close:
                in_fence, fence_char, fence_len = False, "", 0
            continue
        if fence:
            marker = fence.group(1)
            in_fence, fence_char, fence_len = True, marker[0], len(marker)
            output.append(line)
            continue
        if container_content.startswith("    ") or container_content.startswith("\t"):
            output.append(line)
            continue

        match = pattern.match(bare + ("\n" if line.endswith("\n") and not bare.endswith("\n") else ""))
        if not match:
            output.append(line)
            continue
        raw_attrs = match.group(4)
        try:
            tokens = shlex.split(raw_attrs, posix=True)
        except ValueError:
            output.append(line)
            continue
        attrs: dict[str, str] = {}
        classes: list[str] = []
        valid = bool(tokens)
        for token in tokens:
            if token.startswith("#") and len(token) > 1 and id_pattern.fullmatch(token[1:]):
                if "id" in attrs:
                    valid = False
                    break
                attrs["id"] = token[1:]
            elif token.startswith(".") and len(token) > 1 and class_pattern.fullmatch(token[1:]):
                if token[1:] not in classes:
                    classes.append(token[1:])
            elif "=" in token:
                key, value = token.split("=", 1)
                lowered_key = key.lower()
                if (not key_pattern.fullmatch(key) or lowered_key == "style"
                        or lowered_key.startswith("on") or key in attrs):
                    valid = False
                    break
                attrs[key] = value
            else:
                valid = False
                break
        if not valid:
            output.append(line)
            continue
        if classes:
            existing = attrs.get("class", "").split()
            attrs["class"] = " ".join(dict.fromkeys(existing + classes))
        # Positional restoration is fragile when headings are nested in
        # blockquotes/lists or when raw HTML changes the rendered heading
        # sequence. A temporary text marker ties attributes to their source.
        marker = f"EINKXTATTRMARKER{marker_index}QXZ"
        while marker in source:
            marker_index += 1
            marker = f"EINKXTATTRMARKER{marker_index}QXZ"
        marker_index += 1
        heading_attributes[marker] = attrs
        output.append(match.group(1) + match.group(2) + " " + match.group(3).rstrip() + " " + marker + ("\n" if line.endswith("\n") else ""))
    return "".join(output), heading_attributes


def _walk_content_nodes(node: ContentNode):
    yield node
    for child in node.children:
        yield from _walk_content_nodes(child)


def import_markdown(path: Path, *, encoding: str = "auto") -> BookDocument:
    """Import CommonMark plus the project's implemented GFM extensions."""
    from html.parser import HTMLParser

    text, used_encoding = _read(path, encoding)
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text, heading_attribute_markers = _extract_heading_attributes(text)
    from .markdown_footnotes import prepare_footnotes, append_footnote_html
    from .markdown_security import is_unsafe_link_target
    footnotes = prepare_footnotes(text)
    parser = build_markdown_parser(gfm=True)
    rejected_link_targets: set[str] = set()
    original_validate_link = parser.validateLink
    original_normalize_link = parser.normalizeLink
    def normalize_markdown_link(target: str) -> str:
        # markdown-it normalizes nested schemes such as blob:https://... to
        # https://... before validation. Preserve a rejected scheme until the
        # validator sees it, otherwise an unsafe destination could become an
        # apparently safe but semantically different external URL.
        if is_unsafe_link_target(target):
            rejected_link_targets.add(target)
            return target
        return original_normalize_link(target)
    def validate_markdown_link(target: str) -> bool:
        if is_unsafe_link_target(target):
            rejected_link_targets.add(target)
            return False
        return original_validate_link(target)
    parser.normalizeLink = normalize_markdown_link
    parser.validateLink = validate_markdown_link
    rendered = parser.render(footnotes.body)
    rendered = append_footnote_html(rendered, footnotes.definitions, parser)

    class TreeBuilder(HTMLParser):
        VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
                'link', 'meta', 'param', 'source', 'track', 'wbr'}

        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.root = ContentNode('body')
            self.stack = [self.root]

        def _add_text(self, value):
            if not value:
                return
            parent = self.stack[-1]
            if parent.tag == 'code' and value.endswith('\n'):
                value = value[:-1]
            if parent.tag not in {'pre', 'code'}:
                value = value.replace('\n', ' ')
            if parent.tag in {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'th', 'td'}:
                if parent.children and parent.children[-1].tag == 'span' and not parent.children[-1].children:
                    parent.children[-1].text = (parent.children[-1].text or '') + value
                else:
                    parent.children.append(ContentNode('span', text=value))
            elif not parent.children:
                parent.text = (parent.text or '') + value
            else:
                last = parent.children[-1]
                last.tail = (last.tail or '') + value

        def handle_starttag(self, tag, attrs):
            # markdown-it renders GFM task markers as disabled checkbox inputs.
            # Convert that presentation back to the model's task-state
            # attribute instead of retaining an incidental HTML input node.
            if tag == 'input' and self.stack[-1].tag == 'li':
                attr_names = {key.lower() for key, _value in attrs}
                if 'type' in dict(attrs) and dict(attrs).get('type', '').lower() == 'checkbox':
                    self.stack[-1].attributes['data-task'] = (
                        'checked' if 'checked' in attr_names else 'unchecked'
                    )
            node_attrs = {k: v for k, v in attrs if v is not None}
            if tag in {'th', 'td'} and node_attrs.get('align') in {'left', 'center', 'right'}:
                node_attrs.setdefault('style', 'text-align:' + node_attrs['align'])
            node = ContentNode(tag, attributes=node_attrs)
            self.stack[-1].children.append(node)
            if tag not in self.VOID:
                self.stack.append(node)

        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)
            if tag not in self.VOID:
                self.handle_endtag(tag)

        def handle_endtag(self, tag):
            for idx in range(len(self.stack) - 1, 0, -1):
                if self.stack[idx].tag == tag:
                    del self.stack[idx:]
                    break

        def handle_data(self, data):
            self._add_text(data)

    builder = TreeBuilder()
    builder.feed(rendered)
    builder.close()

    # markdown-it may split nested schemes (for example ``blob:https://...``)
    # into literal prefix text plus a linkified safe-looking suffix. Remove
    # that accidental suffix link so the original rejected target cannot be
    # transformed into a different active destination.
    normalized_rejected_suffixes: set[str] = set()
    for rejected in rejected_link_targets:
        _scheme_name, separator, suffix = rejected.partition(":")
        if separator and suffix and not is_unsafe_link_target(suffix):
            try:
                normalized_rejected_suffixes.add(original_normalize_link(suffix))
            except Exception:
                pass
    if normalized_rejected_suffixes:
        for candidate in _walk_content_nodes(builder.root):
            if candidate.tag.lower().split("}")[-1] != "a":
                continue
            href = candidate.attributes.get("href", "")
            visible = (candidate.text or "").strip()
            if href in normalized_rejected_suffixes and visible == href:
                candidate.attributes.pop("href", None)

    # Restore heading attributes by matching temporary markers in parsed
    # heading text, not by source/rendered heading position.
    heading_tags = {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}
    matched_markers: set[str] = set()
    heading_attribute_warnings: list[str] = []

    def remove_marker(node: ContentNode, marker: str) -> bool:
        found = False
        if node.text and marker in node.text:
            node.text = re.sub(r" ?" + re.escape(marker), "", node.text)
            found = True
        for child in node.children:
            if remove_marker(child, marker):
                found = True
            if child.tail and marker in child.tail:
                child.tail = re.sub(r" ?" + re.escape(marker), "", child.tail)
                found = True
        return found

    for node in _walk_content_nodes(builder.root):
        if node.tag.lower().split('}')[-1] not in heading_tags:
            continue
        for marker, attributes in heading_attribute_markers.items():
            if not remove_marker(node, marker):
                continue
            matched_markers.add(marker)
            for key, value in attributes.items():
                if key == 'class' and node.attributes.get('class'):
                    node.attributes['class'] = ' '.join(dict.fromkeys(
                        node.attributes['class'].split() + value.split()))
                else:
                    node.attributes[key] = value

    unmatched_markers = heading_attribute_markers.keys() - matched_markers
    if unmatched_markers:
        heading_attribute_warnings.append(
            f"Could not associate explicit attributes with {len(unmatched_markers)} Markdown heading(s)."
        )
        # Never leak the temporary matching text into visible document content
        # if a parser edge case prevents association.
        for marker in unmatched_markers:
            remove_marker(builder.root, marker)

    # GFM alert blocks are blockquotes with a leading [!TYPE] marker. Promote
    # that marker to a semantic model attribute so Markdown export can restore
    # the extension without retaining a duplicate visible marker.
    alert_pattern = re.compile(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\](?:\s+|$)", re.IGNORECASE)
    def promote_alerts(node):
        if node.tag.lower().split('}')[-1] == 'blockquote' and node.children:
            first = node.children[0]
            if first.tag.lower().split('}')[-1] == 'p':
                spans = [child for child in first.children if child.tag.lower().split('}')[-1] == 'span']
                if spans:
                    match = alert_pattern.match(spans[0].text or '')
                    if match:
                        node.attributes['data-gfm-alert'] = match.group(1).lower()
                        spans[0].text = (spans[0].text or '')[match.end():]
                        if spans[0].text == '':
                            spans[0].text = None
        for child in node.children:
            promote_alerts(child)
    promote_alerts(builder.root)

    # Promote generated GFM footnote list items into the model's existing
    # noteref/footnote semantics and flatten the presentation-only wrapper.
    footnote_nodes = []
    for child in list(builder.root.children):
        if child.tag.lower().split('}')[-1] != 'section' or not ('data-footnotes' in child.attributes or 'footnotes' in child.attributes.get('class', '').split()):
            continue
        for ordered in child.children:
            if ordered.tag.lower().split('}')[-1] != 'ol':
                continue
            for item in ordered.children:
                if item.tag.lower().split('}')[-1] != 'li':
                    continue
                label = item.attributes.get('data-markdown-footnote-label', '')
                if not label:
                    continue
                item.tag = 'aside'
                item.attributes['data-markdown-footnote-label'] = label
                item.attributes['epub:type'] = 'footnote'
                item.attributes['role'] = 'doc-footnote'
                for descendant in item.children:
                    for node in [descendant, *descendant.children]:
                        if node.tag.lower().split('}')[-1] == 'a' and 'data-footnote-backref' in node.attributes:
                            node.attributes['rel'] = 'backlink'
                footnote_nodes.append(item)
        builder.root.children.remove(child)
    builder.root.children.extend(footnote_nodes)

    source_path = Path(path).resolve()
    book = BookDocument(metadata=BookMetadata(title=source_path.stem), source_format='md')
    book.properties["text_encoding"] = used_encoding
    book.bodies = [builder.root] if builder.root.children or builder.root.text else []
    # Keep ordinary raw HTML, but remove executable attributes and dangerous
    # URL schemes before EPUB/FB2 exporters serialize the semantic tree.
    from .markdown_security import sanitize_markdown_tree
    sanitize_markdown_tree(book)
    if rejected_link_targets:
        book.diagnostics.append(
            f"Markdown rejected {len(rejected_link_targets)} link/image target(s) with unsafe URL schemes."
        )
    book.diagnostics.extend(_markdown_extension_diagnostics(text))
    book.diagnostics.extend(heading_attribute_warnings)
    book.diagnostics.extend(footnotes.warnings)

    # Markdown image URLs are relative to the Markdown file. Embed referenced
    # local assets into the document model so a later EPUB/FB2 export is
    # self-contained instead of leaving a dangling filesystem-relative src.
    from urllib.parse import unquote, urlsplit
    from mimetypes import guess_type
    for node in book.walk():
        tag = node.tag.lower().split('}')[-1]
        if tag not in {'img', 'a'}:
            continue
        attribute = 'src' if tag == 'img' else 'href'
        src = node.attributes.get(attribute, '')
        if not src or src.startswith('#'):
            continue
        parsed = urlsplit(src)
        if parsed.scheme or parsed.netloc or not parsed.path or parsed.path.startswith('/'):
            continue  # remote/data/absolute references are preserved as-is
        decoded_path = unquote(parsed.path)
        # Do not package linked web pages or Markdown files as opaque assets;
        # these are document links, not binary resources.
        if tag == 'a' and Path(decoded_path).suffix.lower() in {'.html', '.htm', '.xhtml', '.md', '.markdown'}:
            continue
        asset_path = (source_path.parent / decoded_path).resolve()
        try:
            # Treat the Markdown document's directory as the resource boundary.
            # A converter must not silently package arbitrary files referenced
            # through ../ traversal or symlinks in an untrusted Markdown file.
            try:
                asset_path.relative_to(source_path.parent)
            except ValueError:
                book.diagnostics.append(
                    f"Markdown {('image' if tag == 'img' else 'linked')} resource is outside the source directory: {decoded_path}"
                )
                continue
            if not asset_path.is_file():
                book.diagnostics.append(f"Markdown {('image' if tag == 'img' else 'linked')} resource not found: {decoded_path}")
                continue
            resource_key = Path(decoded_path).as_posix()
            if resource_key.startswith('./'):
                resource_key = resource_key[2:]
            media_type = guess_type(asset_path.name)[0] or 'application/octet-stream'
            if resource_key not in book.resources:
                book.resources[resource_key] = (media_type, asset_path.read_bytes())
            rewritten = resource_key
            if parsed.query:
                rewritten += '?' + parsed.query
            if parsed.fragment:
                rewritten += '#' + parsed.fragment
            node.attributes[attribute] = rewritten
        except OSError as exc:
            book.diagnostics.append(f"Could not read Markdown {('image' if tag == 'img' else 'linked')} resource {decoded_path}: {exc}")
    return book
*-._~")
                    opening = Token('link_open', 'a', 1)
                    opening.attrs = {'href': href}
                    opening.markup = 'autolink'
                    label = Token('text', '', 0, content=clean)
                    closing = Token('link_close', 'a', -1)
                    closing.markup = 'autolink'
                    out.extend([opening, label, closing])
                    pos = match.start() + len(clean)
                if pos < len(text):
                    out.append(Token('text', '', 0, content=text[pos:]))
            block.children = out
    return rule


def _gfm_renderer_compatibility():
    """Match cmark-gfm's HTML element names and table alignment attributes."""
    import re
    def rule(state):
        for token in state.tokens:
            candidates = token.children if token.type == 'inline' and token.children else [token]
            for item in candidates:
                if item.type in {'s_open','s_close'}: item.tag='del'
                elif item.type in {'th_open','td_open'}:
                    style=item.attrGet('style')
                    if style:
                        match=re.fullmatch(r'text-align:(left|center|right)',style)
                        if match:
                            item.attrSet('align',match.group(1))
                            if item.attrs: item.attrs.pop('style',None)
    return rule


def _gfm_task_lists(md):
    """Implement GFM task list item markers as disabled checkbox inputs."""
    from markdown_it.token import Token
    import re

    marker = re.compile(r'^\[([ xX])\](?:\s+|$)')

    def rule(state):
        tokens = state.tokens
        for i, token in enumerate(tokens):
            if token.type != 'list_item_open':
                continue
            # Only inspect the first paragraph's inline token within this list item.
            end = i + 1
            while end < len(tokens) and tokens[end].type != 'list_item_close':
                end += 1
            inline = next((t for t in tokens[i + 1:end] if t.type == 'inline'), None)
            if inline is None or not inline.children:
                continue
            first = next((t for t in inline.children if t.type not in {'softbreak', 'hardbreak'}), None)
            if first is None or first.type != 'text':
                continue
            match = marker.match(first.content)
            if not match:
                continue
            checked = match.group(1).lower() == 'x'
            first.content = first.content[match.end():]
            checkbox = Token('html_inline', '', 0, content='')
            input_open = Token('html_inline', '', 0, content='<input type="checkbox" disabled=""' + (' checked=""' if checked else '') + '> ')
            inline.children.insert(inline.children.index(first), input_open)
    return rule


def _gfm_tagfilter(md):
    """Escape GFM-disallowed raw HTML tags while leaving other raw HTML intact."""
    import re
    disallowed = re.compile(r'(?i)</?(?:title|textarea|style|xmp|iframe|noembed|noframes|script|plaintext)(?=[\s/>])')
    def rule(state):
        for token in state.tokens:
            if token.type not in {'html_block', 'inline'}:
                continue
            if token.type == 'html_block':
                token.content = disallowed.sub(lambda m: '&lt;' + m.group(0)[1:], token.content)
            elif token.children:
                for child in token.children:
                    if child.type == 'html_inline':
                        child.content = disallowed.sub(lambda m: '&lt;' + m.group(0)[1:], child.content)
    return rule


def build_markdown_parser(*, gfm: bool = True, autolink_literals: bool = True):
    """Build the project's Markdown renderer for conformance and import.

    The CommonMark preset is the parser baseline. When ``gfm`` is true, the
    project enables its supported GFM extensions: tables, strikethrough,
    task-list markers, autolink literals, and raw-HTML tagfilter.
    """
    from markdown_it import MarkdownIt

    parser = MarkdownIt('commonmark', {'html': True, 'linkify': False, 'strikethrough_single_tilde': True})

    def render_image(tokens, idx, options, env):
        # markdown-it-py's default image alt renderer drops escaped punctuation
        # tokens (text_special), e.g. the closing bracket in `![a \] b](x)`.
        # CommonMark alt text is plain text with inline markup stripped, but
        # literal escaped punctuation must remain in the resulting alt value.
        token = tokens[idx]
        def plain_text(children):
            value = []
            for child in children or []:
                if child.type in {'text', 'text_special', 'code_inline'}:
                    value.append(child.content)
                elif child.type == 'image':
                    value.append(plain_text(child.children))
                elif child.type == 'softbreak':
                    value.append('\n')
            return ''.join(value)
        token.attrSet('alt', plain_text(token.children))
        return parser.renderer.renderToken(tokens, idx, options, env)

    parser.renderer.rules['image'] = render_image
    if gfm:
        parser.enable(['table', 'strikethrough'])
        if autolink_literals:
            parser.core.ruler.after('inline', 'gfm_autolink_literals', _gfm_autolink_literals(parser))
            parser.core.ruler.after('gfm_autolink_literals', 'gfm_task_lists', _gfm_task_lists(parser))
        else:
            parser.core.ruler.after('inline', 'gfm_task_lists', _gfm_task_lists(parser))
        parser.core.ruler.after('gfm_task_lists', 'gfm_tagfilter', _gfm_tagfilter(parser))
        parser.core.ruler.after('gfm_tagfilter', 'gfm_renderer_compatibility', _gfm_renderer_compatibility())
    return parser


def _mask_markdown_code_for_diagnostics(source: str) -> str:
    """Mask CommonMark code blocks and spans without changing source offsets.

    Use markdown-it block source maps so code blocks nested in blockquotes and
    lists are handled by the parser rather than by a fragile prefix heuristic.
    Then mask inline code spans with matching backtick-run lengths, including
    spans that cross line breaks. Newlines are retained for multiline patterns.
    """
    from markdown_it import MarkdownIt

    lines = source.splitlines(keepends=True)
    chars = list(source)
    parser = MarkdownIt('commonmark', {'html': True})
    tokens = parser.parse(source)
    offset_by_line = [0]
    for line in lines:
        offset_by_line.append(offset_by_line[-1] + len(line))

    for token in tokens:
        if token.type not in {'code_block', 'fence'} or not token.map:
            continue
        start_line, end_line = token.map
        start = offset_by_line[start_line]
        end = offset_by_line[min(end_line, len(lines))]
        for pos in range(start, end):
            if chars[pos] not in '\r\n':
                chars[pos] = ' '

    masked = ''.join(chars)
    # A code span opens and closes with runs of the same number of backticks.
    # Negative run-boundaries prevent a longer delimiter from being treated as
    # several shorter delimiters. Preserve line breaks while masking content.
    pattern = re.compile(r'(?<!`) (`+)(?!`)([\s\S]*?)(?<!`)\1(?!`)', re.VERBOSE)
    for match in pattern.finditer(masked):
        start, end = match.span()
        # A backslash escapes a punctuation delimiter only when the run of
        # backslashes immediately before it has odd length.
        slash_count = 0
        pos = start - 1
        while pos >= 0 and source[pos] == '\\':
            slash_count += 1
            pos -= 1
        if slash_count % 2:
            continue
        for pos in range(start, end):
            if chars[pos] not in '\r\n':
                chars[pos] = ' '
    return ''.join(chars)


def _mask_code_spans(source: str) -> str:
    """Mask CommonMark inline code spans, including spans across newlines."""
    chars = list(source)
    length = len(source)
    index = 0
    while index < length:
        if source[index] == "\\":
            index += 2
            continue
        if source[index] != "`":
            index += 1
            continue
        opening_end = index
        while opening_end < length and source[opening_end] == "`":
            opening_end += 1
        delimiter_length = opening_end - index
        search = opening_end
        closing_start = -1
        while search < length:
            if source[search] != "`":
                search += 1
                continue
            run_end = search
            while run_end < length and source[run_end] == "`":
                run_end += 1
            if run_end - search == delimiter_length:
                closing_start = search
                break
            search = run_end
        if closing_start < 0:
            index = opening_end
            continue
        closing_end = closing_start + delimiter_length
        for position in range(index, closing_end):
            if chars[position] not in "\r\n":
                chars[position] = " " 
        index = closing_end
    return "".join(chars)


def _markdown_extension_diagnostics(source: str) -> list[str]:
    """Warn about common extensions not represented in the native book model.

    Block-code ranges come from markdown-it's CommonMark token source maps, so
    quoted/list-contained fences and indented code are masked using parser
    structure rather than line-prefix heuristics. Inline code spans are then
    masked with exact backtick-run matching across line breaks.
    """
    parser = build_markdown_parser(gfm=True)
    tokens = parser.parse(source)
    lines = source.splitlines(keepends=True)
    masked_lines = list(lines)
    for token in tokens:
        if token.type not in {"fence", "code_block"} or not token.map:
            continue
        start, stop = token.map
        for line_index in range(max(0, start), min(len(masked_lines), stop)):
            line = masked_lines[line_index]
            masked_lines[line_index] = "".join("\n" if char == "\n" else "\r" if char == "\r" else " " for char in line)
    visible = _mask_code_spans("".join(masked_lines))
    found: dict[str, int] = {}
    checks = [
        ("math notation", re.compile(r"(?m)^ {0,3}\$\$|(?<!\\)(?<!\$)\$(?!\$)[^$\n]+\$")),
        ("wiki links", re.compile(r"(?<!\!)\[\[[^\]\n]+\]\]")),
        ("MDX/custom components", re.compile(r"(?m)^ {0,3}<[A-Z][A-Za-z0-9_.-]*(?:\s|/|>)")),
    ]
    for name, pattern in checks:
        count = len(pattern.findall(visible))
        if count:
            found[name] = count
    return [
        f"Markdown feature not natively modeled: {name} ({count} occurrence(s)); review before converting to another format."
        for name, count in found.items()
    ]


def _extract_heading_attributes(source: str) -> tuple[str, dict[str, dict[str, str]]]:
    """Extract explicit attribute lists from ATX headings.

    Supported syntax is the common heading-attribute form ``{#id .class
    key="value"}``. It is intentionally limited to ATX headings and only
    transforms a fully valid attribute list. Fenced and indented code remain
    untouched. Attribute order follows the source, with classes accumulated.
    """
    import shlex

    lines = source.splitlines(keepends=True)
    output: list[str] = []
    heading_attributes: dict[str, dict[str, str]] = {}
    marker_index = 0
    in_fence = False
    fence_char = ""
    fence_len = 0
    # Capture any blockquote prefix as part of group 1, so ATX headings
    # inside quoted blocks are transformed without removing their container.
    pattern = re.compile(r"^((?: {0,3}>[ \t]?)* {0,3})(#{1,6})[ \t]+(.*?)[ \t]+\{([^{}]*)\}[ \t]*(\r?\n)?$")
    id_pattern = re.compile(r"^[A-Za-z0-9_:.-]+$")
    class_pattern = re.compile(r"^[A-Za-z0-9_-]+$")
    key_pattern = re.compile(r"^[A-Za-z_:][A-Za-z0-9_.:-]*$")

    for line in lines:
        bare = line.rstrip("\r\n")
        # CommonMark permits blockquote markers on each line of a fenced
        # block. Strip only those container markers for fence-state detection.
        container_content = re.sub(r"^(?: {0,3}>[ \t]?)+", "", bare)
        fence = re.match(r"^ {0,3}(`{3,}|~{3,})", container_content)
        if in_fence:
            output.append(line)
            close = re.match(r"^ {0,3}" + re.escape(fence_char) + r"{" + str(fence_len) + r",}[ \t]*$", container_content)
            if close:
                in_fence, fence_char, fence_len = False, "", 0
            continue
        if fence:
            marker = fence.group(1)
            in_fence, fence_char, fence_len = True, marker[0], len(marker)
            output.append(line)
            continue
        if container_content.startswith("    ") or container_content.startswith("\t"):
            output.append(line)
            continue

        match = pattern.match(bare + ("\n" if line.endswith("\n") and not bare.endswith("\n") else ""))
        if not match:
            output.append(line)
            continue
        raw_attrs = match.group(4)
        try:
            tokens = shlex.split(raw_attrs, posix=True)
        except ValueError:
            output.append(line)
            continue
        attrs: dict[str, str] = {}
        classes: list[str] = []
        valid = bool(tokens)
        for token in tokens:
            if token.startswith("#") and len(token) > 1 and id_pattern.fullmatch(token[1:]):
                if "id" in attrs:
                    valid = False
                    break
                attrs["id"] = token[1:]
            elif token.startswith(".") and len(token) > 1 and class_pattern.fullmatch(token[1:]):
                if token[1:] not in classes:
                    classes.append(token[1:])
            elif "=" in token:
                key, value = token.split("=", 1)
                lowered_key = key.lower()
                if (not key_pattern.fullmatch(key) or lowered_key == "style"
                        or lowered_key.startswith("on") or key in attrs):
                    valid = False
                    break
                attrs[key] = value
            else:
                valid = False
                break
        if not valid:
            output.append(line)
            continue
        if classes:
            existing = attrs.get("class", "").split()
            attrs["class"] = " ".join(dict.fromkeys(existing + classes))
        # Positional restoration is fragile when headings are nested in
        # blockquotes/lists or when raw HTML changes the rendered heading
        # sequence. A temporary text marker ties attributes to their source.
        marker = f"EINKXTATTRMARKER{marker_index}QXZ"
        while marker in source:
            marker_index += 1
            marker = f"EINKXTATTRMARKER{marker_index}QXZ"
        marker_index += 1
        heading_attributes[marker] = attrs
        output.append(match.group(1) + match.group(2) + " " + match.group(3).rstrip() + " " + marker + ("\n" if line.endswith("\n") else ""))
    return "".join(output), heading_attributes


def _walk_content_nodes(node: ContentNode):
    yield node
    for child in node.children:
        yield from _walk_content_nodes(child)


def import_markdown(path: Path, *, encoding: str = "auto") -> BookDocument:
    """Import CommonMark plus the project's implemented GFM extensions."""
    from html.parser import HTMLParser

    text, used_encoding = _read(path, encoding)
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text, heading_attribute_markers = _extract_heading_attributes(text)
    from .markdown_footnotes import prepare_footnotes, append_footnote_html
    from .markdown_security import is_unsafe_link_target
    footnotes = prepare_footnotes(text)
    parser = build_markdown_parser(gfm=True)
    rejected_link_targets: set[str] = set()
    original_validate_link = parser.validateLink
    original_normalize_link = parser.normalizeLink
    def normalize_markdown_link(target: str) -> str:
        # markdown-it normalizes nested schemes such as blob:https://... to
        # https://... before validation. Preserve a rejected scheme until the
        # validator sees it, otherwise an unsafe destination could become an
        # apparently safe but semantically different external URL.
        if is_unsafe_link_target(target):
            rejected_link_targets.add(target)
            return target
        return original_normalize_link(target)
    def validate_markdown_link(target: str) -> bool:
        if is_unsafe_link_target(target):
            rejected_link_targets.add(target)
            return False
        return original_validate_link(target)
    parser.normalizeLink = normalize_markdown_link
    parser.validateLink = validate_markdown_link
    rendered = parser.render(footnotes.body)
    rendered = append_footnote_html(rendered, footnotes.definitions, parser)

    class TreeBuilder(HTMLParser):
        VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input',
                'link', 'meta', 'param', 'source', 'track', 'wbr'}

        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.root = ContentNode('body')
            self.stack = [self.root]

        def _add_text(self, value):
            if not value:
                return
            parent = self.stack[-1]
            if parent.tag == 'code' and value.endswith('\n'):
                value = value[:-1]
            if parent.tag not in {'pre', 'code'}:
                value = value.replace('\n', ' ')
            if parent.tag in {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'th', 'td'}:
                if parent.children and parent.children[-1].tag == 'span' and not parent.children[-1].children:
                    parent.children[-1].text = (parent.children[-1].text or '') + value
                else:
                    parent.children.append(ContentNode('span', text=value))
            elif not parent.children:
                parent.text = (parent.text or '') + value
            else:
                last = parent.children[-1]
                last.tail = (last.tail or '') + value

        def handle_starttag(self, tag, attrs):
            # markdown-it renders GFM task markers as disabled checkbox inputs.
            # Convert that presentation back to the model's task-state
            # attribute instead of retaining an incidental HTML input node.
            if tag == 'input' and self.stack[-1].tag == 'li':
                attr_names = {key.lower() for key, _value in attrs}
                if 'type' in dict(attrs) and dict(attrs).get('type', '').lower() == 'checkbox':
                    self.stack[-1].attributes['data-task'] = (
                        'checked' if 'checked' in attr_names else 'unchecked'
                    )
            node_attrs = {k: v for k, v in attrs if v is not None}
            if tag in {'th', 'td'} and node_attrs.get('align') in {'left', 'center', 'right'}:
                node_attrs.setdefault('style', 'text-align:' + node_attrs['align'])
            node = ContentNode(tag, attributes=node_attrs)
            self.stack[-1].children.append(node)
            if tag not in self.VOID:
                self.stack.append(node)

        def handle_startendtag(self, tag, attrs):
            self.handle_starttag(tag, attrs)
            if tag not in self.VOID:
                self.handle_endtag(tag)

        def handle_endtag(self, tag):
            for idx in range(len(self.stack) - 1, 0, -1):
                if self.stack[idx].tag == tag:
                    del self.stack[idx:]
                    break

        def handle_data(self, data):
            self._add_text(data)

    builder = TreeBuilder()
    builder.feed(rendered)
    builder.close()

    # markdown-it may split nested schemes (for example ``blob:https://...``)
    # into literal prefix text plus a linkified safe-looking suffix. Remove
    # that accidental suffix link so the original rejected target cannot be
    # transformed into a different active destination.
    normalized_rejected_suffixes: set[str] = set()
    for rejected in rejected_link_targets:
        _scheme_name, separator, suffix = rejected.partition(":")
        if separator and suffix and not is_unsafe_link_target(suffix):
            try:
                normalized_rejected_suffixes.add(original_normalize_link(suffix))
            except Exception:
                pass
    if normalized_rejected_suffixes:
        for candidate in _walk_content_nodes(builder.root):
            if candidate.tag.lower().split("}")[-1] != "a":
                continue
            href = candidate.attributes.get("href", "")
            visible = (candidate.text or "").strip()
            if href in normalized_rejected_suffixes and visible == href:
                candidate.attributes.pop("href", None)

    # Restore heading attributes by matching temporary markers in parsed
    # heading text, not by source/rendered heading position.
    heading_tags = {'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}
    matched_markers: set[str] = set()
    heading_attribute_warnings: list[str] = []

    def remove_marker(node: ContentNode, marker: str) -> bool:
        found = False
        if node.text and marker in node.text:
            node.text = re.sub(r" ?" + re.escape(marker), "", node.text)
            found = True
        for child in node.children:
            if remove_marker(child, marker):
                found = True
            if child.tail and marker in child.tail:
                child.tail = re.sub(r" ?" + re.escape(marker), "", child.tail)
                found = True
        return found

    for node in _walk_content_nodes(builder.root):
        if node.tag.lower().split('}')[-1] not in heading_tags:
            continue
        for marker, attributes in heading_attribute_markers.items():
            if not remove_marker(node, marker):
                continue
            matched_markers.add(marker)
            for key, value in attributes.items():
                if key == 'class' and node.attributes.get('class'):
                    node.attributes['class'] = ' '.join(dict.fromkeys(
                        node.attributes['class'].split() + value.split()))
                else:
                    node.attributes[key] = value

    unmatched_markers = heading_attribute_markers.keys() - matched_markers
    if unmatched_markers:
        heading_attribute_warnings.append(
            f"Could not associate explicit attributes with {len(unmatched_markers)} Markdown heading(s)."
        )
        # Never leak the temporary matching text into visible document content
        # if a parser edge case prevents association.
        for marker in unmatched_markers:
            remove_marker(builder.root, marker)

    # GFM alert blocks are blockquotes with a leading [!TYPE] marker. Promote
    # that marker to a semantic model attribute so Markdown export can restore
    # the extension without retaining a duplicate visible marker.
    alert_pattern = re.compile(r"^\[!(NOTE|TIP|IMPORTANT|WARNING|CAUTION)\](?:\s+|$)", re.IGNORECASE)
    def promote_alerts(node):
        if node.tag.lower().split('}')[-1] == 'blockquote' and node.children:
            first = node.children[0]
            if first.tag.lower().split('}')[-1] == 'p':
                spans = [child for child in first.children if child.tag.lower().split('}')[-1] == 'span']
                if spans:
                    match = alert_pattern.match(spans[0].text or '')
                    if match:
                        node.attributes['data-gfm-alert'] = match.group(1).lower()
                        spans[0].text = (spans[0].text or '')[match.end():]
                        if spans[0].text == '':
                            spans[0].text = None
        for child in node.children:
            promote_alerts(child)
    promote_alerts(builder.root)

    # Promote generated GFM footnote list items into the model's existing
    # noteref/footnote semantics and flatten the presentation-only wrapper.
    footnote_nodes = []
    for child in list(builder.root.children):
        if child.tag.lower().split('}')[-1] != 'section' or not ('data-footnotes' in child.attributes or 'footnotes' in child.attributes.get('class', '').split()):
            continue
        for ordered in child.children:
            if ordered.tag.lower().split('}')[-1] != 'ol':
                continue
            for item in ordered.children:
                if item.tag.lower().split('}')[-1] != 'li':
                    continue
                label = item.attributes.get('data-markdown-footnote-label', '')
                if not label:
                    continue
                item.tag = 'aside'
                item.attributes['data-markdown-footnote-label'] = label
                item.attributes['epub:type'] = 'footnote'
                item.attributes['role'] = 'doc-footnote'
                for descendant in item.children:
                    for node in [descendant, *descendant.children]:
                        if node.tag.lower().split('}')[-1] == 'a' and 'data-footnote-backref' in node.attributes:
                            node.attributes['rel'] = 'backlink'
                footnote_nodes.append(item)
        builder.root.children.remove(child)
    builder.root.children.extend(footnote_nodes)

    source_path = Path(path).resolve()
    book = BookDocument(metadata=BookMetadata(title=source_path.stem), source_format='md')
    book.properties["text_encoding"] = used_encoding
    book.bodies = [builder.root] if builder.root.children or builder.root.text else []
    # Keep ordinary raw HTML, but remove executable attributes and dangerous
    # URL schemes before EPUB/FB2 exporters serialize the semantic tree.
    from .markdown_security import sanitize_markdown_tree
    sanitize_markdown_tree(book)
    if rejected_link_targets:
        book.diagnostics.append(
            f"Markdown rejected {len(rejected_link_targets)} link/image target(s) with unsafe URL schemes."
        )
    book.diagnostics.extend(_markdown_extension_diagnostics(text))
    book.diagnostics.extend(heading_attribute_warnings)
    book.diagnostics.extend(footnotes.warnings)

    # Markdown image URLs are relative to the Markdown file. Embed referenced
    # local assets into the document model so a later EPUB/FB2 export is
    # self-contained instead of leaving a dangling filesystem-relative src.
    from urllib.parse import unquote, urlsplit
    from mimetypes import guess_type
    for node in book.walk():
        tag = node.tag.lower().split('}')[-1]
        if tag not in {'img', 'a'}:
            continue
        attribute = 'src' if tag == 'img' else 'href'
        src = node.attributes.get(attribute, '')
        if not src or src.startswith('#'):
            continue
        parsed = urlsplit(src)
        if parsed.scheme or parsed.netloc or not parsed.path or parsed.path.startswith('/'):
            continue  # remote/data/absolute references are preserved as-is
        decoded_path = unquote(parsed.path)
        # Do not package linked web pages or Markdown files as opaque assets;
        # these are document links, not binary resources.
        if tag == 'a' and Path(decoded_path).suffix.lower() in {'.html', '.htm', '.xhtml', '.md', '.markdown'}:
            continue
        asset_path = (source_path.parent / decoded_path).resolve()
        try:
            # Treat the Markdown document's directory as the resource boundary.
            # A converter must not silently package arbitrary files referenced
            # through ../ traversal or symlinks in an untrusted Markdown file.
            try:
                asset_path.relative_to(source_path.parent)
            except ValueError:
                book.diagnostics.append(
                    f"Markdown {('image' if tag == 'img' else 'linked')} resource is outside the source directory: {decoded_path}"
                )
                continue
            if not asset_path.is_file():
                book.diagnostics.append(f"Markdown {('image' if tag == 'img' else 'linked')} resource not found: {decoded_path}")
                continue
            resource_key = Path(decoded_path).as_posix()
            if resource_key.startswith('./'):
                resource_key = resource_key[2:]
            media_type = guess_type(asset_path.name)[0] or 'application/octet-stream'
            if resource_key not in book.resources:
                book.resources[resource_key] = (media_type, asset_path.read_bytes())
            rewritten = resource_key
            if parsed.query:
                rewritten += '?' + parsed.query
            if parsed.fragment:
                rewritten += '#' + parsed.fragment
            node.attributes[attribute] = rewritten
        except OSError as exc:
            book.diagnostics.append(f"Could not read Markdown {('image' if tag == 'img' else 'linked')} resource {decoded_path}: {exc}")
    return book
