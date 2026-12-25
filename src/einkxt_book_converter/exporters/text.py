"""Native plain-text and Markdown exporters (conservative, lossy text formats)."""
from __future__ import annotations
from pathlib import Path
from copy import deepcopy
from urllib.parse import unquote, urlsplit
import hashlib
import mimetypes
import posixpath
import re
from html import escape as _html_escape
from ..book_model import BookDocument, ContentNode

_MD_SPECIAL = re.compile(r'([\\`*_{}\[\]()#+.!|>~-])')

def _escape_md(value: str) -> str:
    return _MD_SPECIAL.sub(lambda m: '\\' + m.group(1), value)

def _markdown_destination(value: str) -> str:
    """Encode characters that are invalid or ambiguous in an angle destination."""
    from urllib.parse import quote
    return quote(value, safe=":/?#[]@!$&'()*+,;=%")


def _markdown_title(value: str) -> str:
    """Serialize a CommonMark link/image title on one line."""
    clean = re.sub(r'[\r\n\t]+', ' ', value)
    return clean.replace('\\', '\\\\').replace('"', '\\"')


def _markdown_heading_attributes(node: ContentNode) -> str:
    """Serialize supported explicit heading attributes deterministically."""
    attrs = node.attributes
    parts: list[str] = []
    identifier = attrs.get("id", "")
    if identifier and re.fullmatch(r"[A-Za-z0-9_:.-]+", identifier):
        parts.append("#" + identifier)
    classes = attrs.get("class", "").split()
    for value in classes:
        if re.fullmatch(r"[A-Za-z0-9_-]+", value):
            parts.append("." + value)
    for key in sorted(attrs):
        if key in {"id", "class", "data-einkxt-fb2-tag"}:
            continue
        if not re.fullmatch(r"[A-Za-z_:][A-Za-z0-9_.:-]*", key):
            continue
        if key.lower() in {"style", "onclick", "onload"}:
            continue
        value = attrs[key]
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        parts.append(f'{key}="{escaped}"')
    return " {" + " ".join(parts) + "}" if parts else ""


def _code_span(value: str) -> str:
    # Use a delimiter longer than any run of backticks in the payload.
    runs = [len(m.group(0)) for m in re.finditer(r'`+', value)]
    fence = '`' * (max(runs, default=0) + 1)
    pad = ' ' if value.startswith('`') or value.endswith('`') or (value.startswith(' ') and value.endswith(' ')) else ''
    return f'{fence}{pad}{value}{pad}{fence}'

_BLOCKS = {'body', 'section', 'div', 'p', 'blockquote', 'pre', 'ul', 'ol', 'li', 'table', 'thead', 'tbody', 'tr', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'}
_INTERNAL_TAGS = {'body', 'section', 'div', 'p', 'blockquote', 'pre', 'ul', 'ol', 'li', 'table', 'thead', 'tbody', 'tr', 'td', 'th', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'span', 'strong', 'b', 'em', 'i', 'emphasis', 'del', 's', 'strikethrough', 'code', 'a', 'img', 'br', 'hr', 'html', 'raw', 'input', 'sup', 'sub'}
_HTML_VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}


def _raw_html(node: ContentNode) -> str:
    """Serialize an unrecognized HTML element from Markdown without dropping its tag/attributes."""
    tag = node.tag.split('}')[-1].lower()
    if tag == 'span' and not node.attributes:
        return _html_escape(node.text or '', quote=False) + ''.join(
            _raw_html(child) + _html_escape(child.tail or '', quote=False)
            for child in node.children
        )
    attrs = ''.join(
        f' {name}="{_html_escape(str(value), quote=True)}"'
        for name, value in node.attributes.items()
    )
    opening = f'<{tag}{attrs}'
    if tag in _HTML_VOID:
        return opening + ' />'
    content = _html_escape(node.text or '', quote=False)
    content += ''.join(_raw_html(child) + _html_escape(child.tail or '', quote=False)
                      for child in node.children)
    return opening + '>' + content + f'</{tag}>'


def _inline(node: ContentNode, markdown: bool) -> str:
    tag = node.tag.split('}')[-1].lower()
    text = node.text or ''
    def prose(value: str) -> str:
        # XML indentation inside ordinary paragraphs is collapsible whitespace.
        return re.sub(r'[ \t]*\n[ \t]*', ' ', value) if markdown and tag not in {
            'code', 'pre', 'raw', 'html'
        } else value
    text = prose(text)
    if tag in {'img', 'image'}:
        alt = node.attributes.get('alt', '[image]')
        src = node.attributes.get('src', '')
        if markdown and src:
            destination = _markdown_destination(src)
            title = node.attributes.get('title', '')
            title_part = f' "{_markdown_title(title)}"' if title else ''
            value = f'![{_escape_md(alt)}](<{destination}>{title_part})'
        else:
            value = alt
    else:
        value = _escape_md(text) if markdown and tag not in {'code', 'pre'} else text
    for child in node.children:
        value += _inline(child, markdown)
        tail = prose(child.tail or '')
        value += _escape_md(tail) if markdown else tail
    if not markdown:
        return value
    # A Markdown-imported footnote reference is represented as a semantic
    # noteref anchor. Reconstruct the extension syntax instead of exporting
    # the incidental HTML anchor generated by the parser.
    if tag == 'a' and node.attributes.get('data-markdown-footnote-ref'):
        label = node.attributes['data-markdown-footnote-ref']
        return f'[^' + label.replace('\\', '\\\\').replace(']', '\\]') + ']'
    if markdown and tag == 'span' and node.attributes: return _raw_html(node)
    if markdown and tag in {'strong', 'b', 'em', 'i', 'emphasis', 'del', 's', 'strikethrough', 'code'} and node.attributes: return _raw_html(node)
    if markdown and tag == 'a' and set(node.attributes) - {'href', 'title'}: return _raw_html(node)
    if markdown and tag in {'img', 'image'} and set(node.attributes) - {'src', 'alt', 'title'}: return _raw_html(node)
    if tag in {'strong', 'b'}: return f'**{value}**'
    if tag in {'em', 'i', 'emphasis'}: return f'*{value}*'
    if tag in {'del', 's', 'strikethrough'}: return f'~~{value}~~'
    if tag == 'code': return _code_span(value)
    if tag in {'html', 'raw'} and node.text: return node.text
    if tag == 'a':
        href = node.attributes.get('href', '')
        if href:
            # Angle-bracket destinations permit URL delimiters such as parentheses;
            # whitespace, controls, backslashes and angle brackets are encoded.
            destination = _markdown_destination(href)
            title = node.attributes.get('title', '')
            title_part = f' "{_markdown_title(title)}"' if title else ''
            return f'[{value}](<{destination}>{title_part})'
        return value
    if tag == 'br':
        return '  \n' if markdown else '\n'
    # Superscript/subscript have no CommonMark syntax. Emit safe raw HTML
    # rather than silently flattening their typographic semantics to plain text.
    if markdown and tag in {'sup', 'sub'}:
        # Markdown footnote references are generated inside <sup> wrappers
        # by the parser; the extension syntax already carries superscript
        # presentation, so retain the reference marker rather than nesting
        # the generated HTML anchor in literal raw HTML.
        if any(child.attributes.get('data-markdown-footnote-ref') for child in node.children):
            return value
        return _raw_html(node)
    if markdown and tag not in _INTERNAL_TAGS:
        return _raw_html(node)
    return value


def _markdown_list(node: ContentNode, depth: int = 0) -> list[str]:
    """Render nested Markdown lists without flattening child lists into text."""
    tag = node.tag.split('}')[-1].lower()
    ordered = tag == 'ol'
    try:
        start = max(1, int(node.attributes.get('start', '1')))
    except (TypeError, ValueError):
        start = 1
    output: list[str] = []
    items = [child for child in node.children if child.tag.split('}')[-1].lower() == 'li']
    for index, item in enumerate(items):
        marker = f'{start + index}. ' if ordered else '- '
        task_state = item.attributes.get('data-task')
        if task_state:
            marker += '[x] ' if task_state == 'checked' else '[ ] '
        prefix = '  ' * depth + marker
        continuation = '  ' * (depth + 1)
        inline_parts: list[str] = []
        nested_parts: list[str] = []
        has_raw_blockquote = False
        for child in item.children:
            child_tag = child.tag.split('}')[-1].lower()
            # The imported disabled checkbox is presentation generated by the
            # Markdown renderer; task state is emitted from data-task above.
            if task_state and child_tag == 'input' and child.attributes.get('type') == 'checkbox':
                continue
            if child_tag in {'ul', 'ol'}:
                if inline_parts:
                    output.append(prefix + ''.join(inline_parts).strip())
                    inline_parts = []
                if has_raw_blockquote:
                    if nested_parts and nested_parts[-1] != '':
                        nested_parts.append('')
                    nested_parts.append(continuation + _raw_html(child))
                else:
                    nested_parts.extend(_markdown_list(child, depth + 1))
            elif child_tag == 'blockquote':
                if inline_parts:
                    output.append(prefix + ''.join(inline_parts).strip())
                    inline_parts = []
                # A blockquote nested inside a list item is emitted as a
                # compact raw-HTML block. This avoids ambiguous indentation
                # at the list/blockquote boundary while preserving the full
                # nested block tree for Markdown re-import.
                if nested_parts and nested_parts[-1] != '':
                    nested_parts.append('')
                nested_parts.append(continuation + _raw_html(child))
                has_raw_blockquote = True
            elif child_tag in {'p', 'div'}:
                value = _inline(child, True)
                if value.strip():
                    if inline_parts:
                        output.append(prefix + ''.join(inline_parts).strip())
                        inline_parts = []
                    output.append(prefix + value.strip())
                    prefix = continuation
            else:
                value = _inline(child, True)
                if value.strip():
                    inline_parts.append(value)
            if child.tail and child.tail.strip():
                inline_parts.append(_escape_md(child.tail))
        if inline_parts:
            output.append(prefix + ''.join(inline_parts).strip())
        output.extend(nested_parts)
    return output


def _blocks(node: ContentNode, markdown: bool, depth: int = 0) -> list[str]:
    tag = node.tag.split('}')[-1].lower()
    if markdown and tag == 'aside' and node.attributes.get('data-markdown-footnote-label'):
        # Footnote definitions are emitted once, after the document body.
        return []
    # FB2 chapter titles are represented as <title><p>...</p></title>.
    # Treat that structural title as a Markdown heading instead of emitting
    # the FB2 XML element as raw HTML. Keep the title's inline semantics.
    if tag == 'title' and markdown:
        title_lines: list[str] = []
        if node.text and node.text.strip():
            title_lines.append(_escape_md(node.text.strip()))
        for child in node.children:
            child_tag = child.tag.split('}')[-1].lower()
            if child_tag == 'p':
                rendered = _inline(child, True).strip()
                if rendered:
                    title_lines.append(rendered)
            else:
                title_lines.extend(line for line in _blocks(child, True, depth) if line.strip())
        suffix = _markdown_heading_attributes(node)
        return ['## ' + line + suffix for line in title_lines]
    if tag in {'h1','h2','h3','h4','h5','h6'}:
        content = _inline(node, markdown)
        if markdown:
            return ['#' * int(tag[1]) + ' ' + content + _markdown_heading_attributes(node)]
        return [content]
    if tag == 'hr':
        return ['---'] if markdown else ['-' * 40]
    if tag == 'pre':
        code_node = next((c for c in node.children if c.tag.split('}')[-1].lower() == 'code'), None)
        code = (code_node.text or '') if code_node is not None else (node.text or '')
        if code_node is not None:
            # HTMLParser stores text nested in <code> in its text field; include
            # child text/tails too for code nodes produced by other importers.
            code += ''.join((child.text or '') + (child.tail or '') for child in code_node.children)
        if markdown:
            runs = [len(m.group(0)) for m in re.finditer(r'`+', code)]
            fence = '`' * max(3, max(runs, default=0) + 1)
            info = ''
            if code_node is not None:
                classes = code_node.attributes.get('class', '').split()
                language = next((c[len('language-'):] for c in classes if c.startswith('language-')), '')
                # Fence info strings cannot contain whitespace in the language
                # token; retain common language identifiers only.
                if re.fullmatch(r'[A-Za-z0-9_+.#-]+', language):
                    info = language
            return [f'{fence}{info}\n{code}\n{fence}']
        return [code]
    if tag in {'ul', 'ol'}:
        if markdown:
            lines = _markdown_list(node, depth)
            return ['\n'.join(lines)] if lines else []
        out = []
        for child in node.children:
            if child.tag.split('}')[-1].lower() == 'li':
                out.append(' '.join(_blocks(child, False, depth + 1)).strip())
        return out
    if tag == 'li':
        return [' '.join(_blocks(c, markdown, depth+1)).strip() for c in node.children]
    if tag == 'table':
        if markdown:
            # GFM pipe tables require exactly one header row and cannot encode
            # table layout attributes (rowspan/colspan, scope, IDs, etc.).
            # Keep those tables as raw HTML instead of silently rewriting
            # their structure or promoting a data row to a header.
            descendants = [node]
            for parent in list(_walk_node(node)):
                if parent is not node:
                    descendants.append(parent)
            head = next((child for child in node.children
                         if child.tag.split('}')[-1].lower() == 'thead'), None)
            head_rows = [child for child in head.children
                         if child.tag.split('}')[-1].lower() == 'tr'] if head else []
            if head:
                if (len(head_rows) != 1 or not head_rows[0].children
                        or any(cell.tag.split('}')[-1].lower() != 'th'
                               for cell in head_rows[0].children)):
                    return [_raw_html(node)]
            else:
                # Some source formats (notably FB2) express a header with
                # <th> cells but have no <thead> container. This is still a
                # representable single GFM header row.
                first_row = next((row for group in node.children
                                  for row in (group.children if group.tag.split('}')[-1].lower() in {'thead', 'tbody'} else [group])
                                  if row.tag.split('}')[-1].lower() == 'tr'), None)
                if (first_row is None or not first_row.children
                        or any(cell.tag.split('}')[-1].lower() != 'th' for cell in first_row.children)):
                    return [_raw_html(node)]
                head_rows = [first_row]
            for element in descendants:
                element_tag = element.tag.split('}')[-1].lower()
                if element_tag in {'table', 'thead', 'tbody', 'tr'} and element.attributes:
                    return [_raw_html(node)]
                if element_tag in {'td', 'th'}:
                    # GFM cells are inline-only. Flattening paragraph/list/
                    # preformatted content would silently alter structure;
                    # multiline cell text also cannot be represented as a
                    # single pipe-table row. Preserve such tables as HTML.
                    block_cell_tags = {'p', 'div', 'section', 'ul', 'ol',
                                       'pre', 'blockquote', 'table', 'hr'}
                    if any(child.tag.split('}')[-1].lower() in block_cell_tags
                           for child in _walk_node(element) if child is not element):
                        return [_raw_html(node)]
                    rendered_cell = _inline(element, True)
                    if '\n' in rendered_cell or '\r' in rendered_cell:
                        return [_raw_html(node)]
                    for key, value in element.attributes.items():
                        if key == 'align' and value.lower() in {'left', 'center', 'right'}:
                            continue
                        if key == 'style' and re.fullmatch(
                                r'\s*text-align\s*:\s*(left|center|right)\s*;?\s*',
                                value, re.IGNORECASE):
                            continue
                        return [_raw_html(node)]
                if element_tag == 'th' and element not in head_rows[0].children:
                    return [_raw_html(node)]
        rows=[]
        for row in (n for n in node.children for n in (n.children if n.tag.split('}')[-1].lower() in {'thead','tbody'} else [n])):
            if row.tag.split('}')[-1].lower() != 'tr': continue
            rows.append([_inline(cell, markdown) for cell in row.children])
        if markdown and rows:
            width=max(len(r) for r in rows)
            rows=[r+['']*(width-len(r)) for r in rows]
            cells = head_rows[0].children if head_rows else []
            alignments = []
            for cell in cells[:width]:
                style = cell.attributes.get('style', '').lower().replace(' ', '')
                align = cell.attributes.get('align', '').lower()
                if 'text-align:center' in style: align = 'center'
                elif 'text-align:right' in style: align = 'right'
                elif 'text-align:left' in style: align = 'left'
                alignments.append(align if align in {'left', 'center', 'right'} else '')
            alignments += [''] * (width - len(alignments))
            separators = [(':---:' if a == 'center' else ':---' if a == 'left' else '---:' if a == 'right' else '---') for a in alignments]
            return ['\n'.join(['| '+' | '.join(rows[0])+' |', '| '+' | '.join(separators)+' |'] + ['| '+' | '.join(r)+' |' for r in rows[1:]])]
        return ['\t'.join(r) for r in rows]
    if tag == 'blockquote':
        lines=[]
        # A blockquote establishes its own container indentation. Reset list
        # depth while rendering its children; the quote prefix itself supplies
        # the container marker. Carrying the enclosing list depth into nested
        # lists adds redundant spaces after ">" and can detach the quote from
        # its parent list item when Markdown is re-imported.
        for child in node.children: lines.extend(_blocks(child, markdown, 0))
        if markdown:
            alert = node.attributes.get('data-gfm-alert', '').upper()
            source_lines = [line for block in lines for line in block.splitlines()]
            if alert in {'NOTE', 'TIP', 'IMPORTANT', 'WARNING', 'CAUTION'}:
                source_lines.insert(0, f'[!{alert}]')
            quoted = ['> ' + line if line else '>' for line in source_lines]
            return ['\n'.join(quoted)] if quoted else []
        return lines
    if tag == 'img': return [_inline(node, markdown)]
    if tag == 'p': return [_inline(node, markdown)]
    if markdown and tag not in _INTERNAL_TAGS:
        return [_raw_html(node)]
    if markdown and tag in {'div', 'section'} and node.attributes:
        return [_raw_html(node)]
    if tag in _BLOCKS:
        parts=[]
        if node.text and node.text.strip(): parts.append(node.text.strip())
        for child in node.children:
            parts.extend(_blocks(child, markdown, depth))
            if child.tail and child.tail.strip(): parts.append(child.tail.strip())
        return parts
    return [_inline(node, markdown)]


def _markdown_footnote_definitions(book: BookDocument) -> list[str]:
    definitions = []
    for note in book.walk():
        label = note.attributes.get('data-markdown-footnote-label', '')
        if note.tag.split('}')[-1].lower() != 'aside' or not label:
            continue
        clone = deepcopy(note)
        # Backlinks are navigational in EPUB/FB2, but Markdown footnote syntax
        # regenerates them implicitly and should not show an extra arrow.
        def strip_backlinks(parent):
            kept = []
            for child in parent.children:
                if (child.tag.split('}')[-1].lower() == 'a' and
                        _markdown_semantics(child) & {'backlink', 'doc-backlink'}):
                    # XML tail text belongs to the surrounding prose.
                    if child.tail:
                        if kept:
                            kept[-1].tail = (kept[-1].tail or '') + child.tail
                        else:
                            parent.text = (parent.text or '') + child.tail
                    continue
                strip_backlinks(child)
                kept.append(child)
            parent.children = kept
        strip_backlinks(clone)
        rendered_blocks = []
        if clone.text and clone.text.strip():
            rendered_blocks.append(_escape_md(clone.text.strip()))
        for child in clone.children:
            rendered_blocks.extend(_blocks(child, True))
            if child.tail and child.tail.strip():
                rendered_blocks.append(_escape_md(child.tail.strip()))
        content = '\n\n'.join(part for part in rendered_blocks if part.strip()).strip()
        lines = content.splitlines() or ['']
        first = f'[^' + label.replace('\\', '\\\\').replace(']', '\\]') + ']: ' + lines[0]
        continuation = ['    ' + line if line else '    ' for line in lines[1:]]
        definitions.append('\n'.join([first, *continuation]))
    return definitions


def _markdown_semantics(node: ContentNode) -> set[str]:
    return {token.lower() for key, value in node.attributes.items()
            if key.rsplit('}', 1)[-1].split(':')[-1] in {'role', 'rel', 'type'}
            for token in value.split()}


def _prepare_semantic_markdown_notes(book: BookDocument) -> None:
    """Assign Markdown labels to explicitly linked semantic notes on an export copy."""
    from ..engine.scoped_links import _paths
    paths = _paths(book)
    # EPUB permits linked note documents outside the spine. Import only
    # explicitly referenced semantic notes from the already loaded resources.
    if book.source_format == 'epub' and book.resources:
        import xml.etree.ElementTree as ET
        from ..xml_nodes import from_element
        from ..importers.epub import _sanitize_active_markup
        resources = {posixpath.normpath(unquote(name)): value
                     for name, value in book.resources.items()
                     if value[0].lower() in {'application/xhtml+xml', 'text/html'}}
        cached: dict[str, dict[str, ContentNode]] = {}
        imported: dict[tuple[str, str], tuple[int, str]] = {}
        occupied = {node.attributes.get('id', '') for node in book.walk()}
        for index, body in enumerate(book.bodies):
            for ref in list(_walk_node(body)):
                if ref.tag.rsplit('}', 1)[-1].lower() != 'a' or not (
                    _markdown_semantics(ref) & {'noteref', 'doc-noteref'}
                ):
                    continue
                try:
                    href = urlsplit(ref.attributes.get('href', ''))
                except ValueError:
                    continue
                if href.scheme or href.netloc or not href.path or not href.fragment:
                    continue
                # The importer normalizes non-spine links to manifest paths.
                path = posixpath.normpath(unquote(href.path))
                if path not in resources:
                    path = posixpath.normpath(posixpath.join(posixpath.dirname(paths[index]), unquote(href.path)))
                if path not in resources:
                    continue
                if path not in cached:
                    try:
                        root = ET.fromstring(resources[path][1])
                    except ET.ParseError:
                        cached[path] = {}
                    else:
                        _sanitize_active_markup(root, book.diagnostics, path)
                        candidates = from_element(root)
                        cached[path] = {
                            node.attributes['id']: node for node in _walk_node(candidates)
                            if node.attributes.get('id') and _markdown_semantics(node) &
                            {'footnote', 'endnote', 'doc-footnote', 'doc-endnote'}
                        }
                target_key = path, unquote(href.fragment)
                if target_key[1] not in cached[path]:
                    continue
                if target_key not in imported:
                    number = len(imported) + 1
                    ident = f'einkxt-external-note-{number}'
                    while ident in occupied:
                        number += 1
                        ident = f'einkxt-external-note-{number}'
                    occupied.add(ident)
                    note = deepcopy(cached[path][target_key[1]])
                    note.attributes['id'] = ident
                    note.tail = None
                    body.children.append(note)
                    imported[target_key] = index, ident
                owner, ident = imported[target_key]
                relative = '' if owner == index else posixpath.relpath(paths[owner], posixpath.dirname(paths[index]) or '.')
                ref.attributes['href'] = relative + '#' + ident
    path_indices = {path: i for i, path in enumerate(paths) if path}
    targets: dict[tuple[int, str], ContentNode] = {}
    global_ids: dict[str, list[int]] = {}
    used = {n.attributes['data-markdown-footnote-label'].casefold() for n in book.walk()
            if n.attributes.get('data-markdown-footnote-label')}
    for index, body in enumerate(book.bodies):
        for node in _walk_node(body):
            ident = node.attributes.get('id', '')
            if ident and _markdown_semantics(node) & {'footnote', 'endnote', 'doc-footnote', 'doc-endnote'}:
                targets[index, ident] = node
                global_ids.setdefault(ident, []).append(index)
    references: list[tuple[ContentNode, tuple[int, str]]] = []
    for index, body in enumerate(book.bodies):
        for node in _walk_node(body):
            if node.tag.rsplit('}', 1)[-1].lower() != 'a' or not (
                _markdown_semantics(node) & {'noteref', 'doc-noteref'}
            ):
                continue
            try:
                href = urlsplit(node.attributes.get('href', ''))
            except ValueError:
                continue
            if href.scheme or href.netloc or not href.fragment:
                continue
            ident = unquote(href.fragment)
            target_index = index
            if href.path:
                target_index = path_indices.get(
                    posixpath.normpath(posixpath.join(posixpath.dirname(paths[index]), unquote(href.path))), -1)
            elif (index, ident) not in targets and not paths[index] and len(global_ids.get(ident, [])) == 1:
                target_index = global_ids[ident][0]
            key = target_index, ident
            if key in targets:
                references.append((node, key))
    labels: dict[tuple[int, str], str] = {}
    counters = {'footnote': 0, 'endnote': 0}
    for _, key in references:
        if key in labels:
            continue
        note = targets[key]
        label = note.attributes.get('data-markdown-footnote-label', '')
        if not label:
            kind = 'endnote' if _markdown_semantics(note) & {'endnote', 'doc-endnote'} else 'footnote'
            while True:
                counters[kind] += 1
                label = f'{kind}-{counters[kind]}'
                if label.casefold() not in used:
                    break
            used.add(label.casefold())
            note.tag = 'aside'
            note.attributes['data-markdown-footnote-label'] = label
            if note.text:
                note.children.insert(0, ContentNode('p', text=note.text))
                note.text = None
        labels[key] = label
    for ref, key in references:
        ref.attributes['data-markdown-footnote-ref'] = labels[key]


def render_text(book: BookDocument, markdown: bool = False) -> str:
    if markdown and any(
        _markdown_semantics(node) & {'footnote', 'endnote', 'doc-footnote', 'doc-endnote'}
        and not node.attributes.get('data-markdown-footnote-label')
        or (book.source_format == 'epub' and _markdown_semantics(node) & {'noteref', 'doc-noteref'})
        for node in book.walk()
    ):
        book = deepcopy(book)
        _prepare_semantic_markdown_notes(book)
    sections=[]
    inferred_title = bool(book.properties.get("title_inferred_from_filename"))
    if book.metadata.title and book.source_format not in {'md', 'markdown'} and not inferred_title:
        if markdown: sections.append('# ' + _escape_md(book.metadata.title))
        else: sections.append(book.metadata.title)
    if book.metadata.authors:
        sections.append(', '.join(book.metadata.authors))
    for body in book.bodies:
        sections.extend(_blocks(body, markdown))
    if markdown:
        sections.extend(_markdown_footnote_definitions(book))
    # Blocks already define their separators. Global newline normalization
    # would also alter literal blank lines inside fenced code and pre text.
    return '\n\n'.join(s for s in sections if s.strip()).strip() + '\n'


def _write(book: BookDocument, path: Path, markdown: bool) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_text(book, markdown), encoding='utf-8', newline='\n')


def export_txt(book: BookDocument, path: Path) -> None:
    _write(book, path, False)



def _prepare_epub_markdown_navigation(book: BookDocument) -> None:
    """Consolidate EPUB spine links and fragment IDs into one Markdown file.

    EPUB chapters are rendered in spine order into a single Markdown document.
    Internal XHTML destinations are therefore rewritten to generated chapter
    anchors or namespaced fragment anchors. Namespacing avoids duplicate IDs
    when different XHTML files use the same fragment name.
    """
    spine_files = book.properties.get("epub_spine_files")
    if book.source_format != "epub" or not isinstance(spine_files, list) or not spine_files:
        return

    def norm(path: str) -> str:
        normalized = posixpath.normpath(unquote(path).replace("\\", "/"))
        return normalized[2:] if normalized.startswith("./") else normalized

    normalized_files = [norm(str(value)) for value in spine_files]
    target_indexes: dict[str, int] = {}
    for index, filename in enumerate(normalized_files):
        target_indexes.setdefault(filename, index)

    # Stable generated IDs and a per-spine map of source fragment IDs.
    chapter_ids = [f"epub-chapter-{index + 1}" for index in range(len(book.bodies))]
    fragment_maps: list[dict[str, str]] = []
    for index, body in enumerate(book.bodies):
        mapping: dict[str, str] = {}
        prefix = chapter_ids[index] + "--"
        for node in list(_walk_node(body)):
            tag = node.tag.split("}")[-1].lower()
            source_id = node.attributes.get("id") or (node.attributes.get("name") if tag == "a" else "")
            if not source_id:
                continue
            mapping.setdefault(source_id, prefix + source_id)
        fragment_maps.append(mapping)

    # Insert raw HTML anchor elements. Preserve leading node text as an inline
    # span so the anchor precedes it in source order and is not Markdown-escaped.
    for index, body in enumerate(book.bodies):
        mapping = fragment_maps[index]
        for node in list(_walk_node(body)):
            tag = node.tag.split("}")[-1].lower()
            source_id = node.attributes.pop("id", "") or (node.attributes.pop("name", "") if tag == "a" else "")
            if not source_id:
                continue
            emitted_id = mapping.get(source_id)
            if not emitted_id:
                continue
            anchor = ContentNode("raw", text=f'<a id="{_html_escape(emitted_id, quote=True)}"></a>')
            leading = node.text
            node.text = None
            node.children.insert(0, anchor)
            if leading:
                node.children.insert(1, ContentNode("span", text=leading))
        # A file-level anchor supports links to a chapter without a fragment.
        body.children.insert(0, ContentNode("raw", text=f'<a id="{chapter_ids[index]}"></a>'))

    # Rewrite EPUB-relative XHTML links before resource export. Unmatched paths
    # are left alone (they may refer to a non-spine resource or an external
    # document not represented by this consolidated Markdown export).
    for source_index, body in enumerate(book.bodies):
        source_file = normalized_files[source_index] if source_index < len(normalized_files) else ""
        source_dir = posixpath.dirname(source_file)
        for node in _walk_node(body):
            if node.tag.split("}")[-1].lower() != "a":
                continue
            href = node.attributes.get("href", "")
            if not href:
                continue
            try:
                parsed = urlsplit(href)
            except ValueError:
                continue
            if parsed.scheme or parsed.netloc or href.startswith("//"):
                continue
            if not parsed.path:
                # Fragment-only links refer to the current spine document.
                if parsed.fragment:
                    target_id = fragment_maps[source_index].get(unquote(parsed.fragment))
                    if target_id:
                        node.attributes["href"] = "#" + target_id
                continue
            target_path = norm(posixpath.join(source_dir, parsed.path))
            target_index = target_indexes.get(target_path)
            if target_index is None:
                continue
            if parsed.fragment:
                fragment = unquote(parsed.fragment)
                mapped = fragment_maps[target_index].get(fragment)
                node.attributes["href"] = "#" + (mapped or fragment)
            else:
                node.attributes["href"] = "#" + chapter_ids[target_index]


def _walk_node(node: ContentNode):
    yield node
    for child in node.children:
        yield from _walk_node(child)


def export_markdown(book: BookDocument, path: Path) -> None:
    """Export Markdown and referenced embedded images into a sibling resources folder.

    Remote/data/absolute references are kept as-is. Embedded resources are
    copied to ``<markdown-stem>_resources`` and image src values are rewritten
    to relative paths. Existing files are never overwritten.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Rewriting image src values is export-specific. Work on a copy so repeated
    # exports to different locations remain independent and the caller's model
    # retains its original resource identifiers.
    export_book = deepcopy(book)
    _prepare_semantic_markdown_notes(export_book)
    _prepare_epub_markdown_navigation(export_book)
    resource_dir = path.parent / f"{path.stem}_resources"
    if resource_dir.is_symlink():
        raise ValueError(f"Markdown resource directory must not be a symlink: {resource_dir}")
    if resource_dir.exists() and not resource_dir.is_dir():
        raise ValueError(f"Markdown resource path is not a directory: {resource_dir}")
    resource_lookup = {key.replace('\\', '/'): (key, value) for key, value in export_book.resources.items()}
    planned: dict[str, str] = {}
    reserved: set[str] = set()

    for node in export_book.walk():
        tag = node.tag.split('}')[-1].lower()
        if tag in {'img', 'image'}:
            attribute = 'src' if node.attributes.get('src') else 'href'
            # FB2's <image href="#binary-id"> is normalized to Markdown's
            # image syntax on this export-only copy.
            if tag == 'image':
                node.tag = 'img'
                node.attributes['src'] = node.attributes.pop('href', node.attributes.get('src', ''))
                attribute = 'src'
        elif tag == 'a':
            attribute = 'href'
        else:
            continue
        src = node.attributes.get(attribute, '')
        try:
            parsed = urlsplit(src)
        except ValueError:
            continue
        # Only relative resource paths are eligible. Pure fragment links are
        # document anchors, not resource filenames.
        binary_fragment_candidate = tag in {'img', 'image'} and not parsed.path and parsed.fragment in resource_lookup
        if parsed.scheme or parsed.netloc or src.startswith('/') or (not parsed.path and not binary_fragment_candidate):
            continue
        ref = unquote(parsed.path).replace('\\', '/')
        while ref.startswith('./'):
            ref = ref[2:]
        resource = resource_lookup.get(ref)
        # FB2 embedded binaries are addressed by an XML ID in a fragment.
        # Resolve that form only for image nodes, never ordinary anchors.
        binary_id_reference = tag in {'img', 'image'} and not parsed.path and parsed.fragment in resource_lookup
        if resource is None and binary_id_reference:
            resource = resource_lookup[parsed.fragment]
        if resource is None:
            continue
        key, (media_type, payload) = resource
        media_type_clean = media_type.split(';', 1)[0].strip().lower()
        # Linked HTML/XHTML files represent internal book documents. The
        # current exporter creates one consolidated Markdown document, so
        # copying them as opaque downloads would leave misleading links.
        if tag == 'a' and media_type_clean in {'text/html', 'application/xhtml+xml'}:
            continue
        if key not in planned:
            name = Path(key).name or 'resource'
            if '.' not in name:
                ext = mimetypes.guess_extension(media_type_clean) or '.bin'
                name += ext
            name = re.sub(r'[^A-Za-z0-9._-]+', '_', name).strip('._') or 'resource.bin'
            base, suffix = Path(name).stem, Path(name).suffix
            candidate = name
            digest = hashlib.sha256(payload).hexdigest()[:8]
            index = 1
            while candidate.casefold() in reserved or (resource_dir / candidate).exists():
                candidate = f"{base}_{digest}_{index}{suffix}"
                index += 1
            reserved.add(candidate.casefold())
            planned[key] = candidate
            resource_dir.mkdir(parents=True, exist_ok=True)
            (resource_dir / candidate).write_bytes(payload)
        rewritten = f"{resource_dir.name}/{planned[key]}"
        if parsed.query:
            rewritten += f"?{parsed.query}"
        if parsed.fragment and not binary_id_reference:
            rewritten += f"#{parsed.fragment}"
        node.attributes[attribute] = rewritten

    _write(export_book, path, True)
