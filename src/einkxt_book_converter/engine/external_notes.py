"""Materialize explicitly linked EPUB notes stored outside the spine."""
from __future__ import annotations

from collections import Counter
import posixpath
from urllib.parse import unquote, urlsplit

from ..book_model import BookDocument, ContentNode
from .scoped_links import _paths, _walk as walk


def semantic_tokens(node: ContentNode) -> set[str]:
    return {token.lower() for key, value in node.attributes.items()
            if key.rsplit('}', 1)[-1].split(':')[-1] in {'role', 'rel', 'type'}
            for token in value.split()}


def clone_content(root: ContentNode) -> ContentNode:
    """Copy a validated content tree without deepcopy recursion overhead."""
    def shallow(node):
        return ContentNode(node.tag, node.text, node.tail, dict(node.attributes))
    result = shallow(root)
    pending = [(root, result)]
    while pending:
        source, target = pending.pop()
        target.children = [shallow(child) for child in source.children]
        pending.extend(zip(source.children, target.children))
    return result


def materialize_external_epub_notes(book: BookDocument) -> None:
    paths = _paths(book)
    # EPUB permits linked note documents outside the spine. Import only
    # explicitly referenced semantic notes from the already loaded resources.
    if book.source_format == 'epub' and book.resources:
        import xml.etree.ElementTree as ET
        from ..xml_nodes import from_element
        from ..importers.epub import EPUBImportError, MAX_MEMBER, _parse_xml, _sanitize_active_markup
        resources = {}
        ambiguous_paths = set()
        for name, value in book.resources.items():
            if value[0].lower() not in {'application/xhtml+xml', 'text/html'}:
                continue
            normalized = posixpath.normpath(unquote(name))
            if normalized in resources:
                ambiguous_paths.add(normalized)
            resources[normalized] = value
        spine_counts = Counter(path for path in paths if path)
        for normalized in ambiguous_paths | set(spine_counts):
            resources.pop(normalized, None)
        reference_counts = [Counter(node.attributes.get('id') for node in walk(body)
                                    if node.attributes.get('id')) for body in book.bodies]
        cached: dict[str, dict[str, ContentNode]] = {}
        imported: dict[tuple[str, str], tuple[int, str]] = {}
        references: dict[tuple[str, str], list[tuple[int, str]]] = {}
        materialized: dict[tuple[str, str], ContentNode] = {}
        occupied = {node.attributes.get('id', '') for node in book.walk()}
        counters: dict[str, int] = {}

        def fresh_id(prefix: str) -> str:
            number = counters.get(prefix, 0) + 1
            while f'{prefix}-{number}' in occupied:
                number += 1
            counters[prefix] = number
            ident = f'{prefix}-{number}'
            occupied.add(ident)
            return ident
        for index, body in enumerate(book.bodies):
            for ref in list(walk(body)):
                if ref.tag.rsplit('}', 1)[-1].lower() != 'a' or not (
                    semantic_tokens(ref) & {'noteref', 'doc-noteref'}
                ):
                    continue
                raw_href = ref.attributes.get('href', '')
                if any(ord(char) < 32 or char == '\\' for char in unquote(raw_href)):
                    continue
                try:
                    href = urlsplit(raw_href)
                except ValueError:
                    continue
                if href.scheme or href.netloc or href.query or not href.path or not href.fragment:
                    continue
                # The importer normalizes non-spine links to manifest paths.
                path = posixpath.normpath(unquote(href.path))
                if path in ambiguous_paths or path in spine_counts:
                    continue
                if path not in resources:
                    path = posixpath.normpath(posixpath.join(posixpath.dirname(paths[index]), unquote(href.path)))
                if path not in resources:
                    continue
                if path not in cached:
                    try:
                        payload = resources[path][1]
                        if len(payload) > MAX_MEMBER:
                            raise EPUBImportError("External note resource exceeds the EPUB member limit.")
                        root = _parse_xml(payload)
                    except (ET.ParseError, EPUBImportError):
                        cached[path] = {}
                        book.diagnostics.append("Skipped malformed or oversized external EPUB note document.")
                    else:
                        _sanitize_active_markup(root, book.diagnostics, path)
                        candidates = from_element(root)
                        counts = Counter(node.attributes.get('id') for node in walk(candidates)
                                         if node.attributes.get('id'))
                        if any(count > 1 for count in counts.values()):
                            book.diagnostics.append("Skipped ambiguous duplicate targets in external EPUB note document.")
                        cached[path] = {
                            node.attributes['id']: node for node in walk(candidates)
                            if node.attributes.get('id') and counts[node.attributes['id']] == 1
                            and semantic_tokens(node) & {'footnote', 'endnote', 'doc-footnote', 'doc-endnote'}
                        }
                target_key = path, unquote(href.fragment)
                if target_key[1] not in cached[path]:
                    continue
                if target_key not in imported:
                    ident = fresh_id('einkxt-external-note')
                    note = clone_content(cached[path][target_key[1]])
                    # Scope note-descendant IDs before moving the note into a
                    # spine body. Never let a local note link resolve to an
                    # unrelated ID which happens to exist in the owner chapter.
                    note_ids = Counter(child.attributes.get('id') for child in walk(note)
                                       if child.attributes.get('id'))
                    mapped_ids = {}
                    for child in walk(note):
                        old_id = child.attributes.get('id')
                        if old_id:
                            new_id = ident if child is note else fresh_id('einkxt-external-anchor')
                            child.attributes['id'] = new_id
                            if note_ids[old_id] == 1:
                                mapped_ids[old_id] = new_id
                    # Match the importer's manifest-relative image paths and
                    # rebase only confirmed links into the same note or spine.
                    for child in walk(note):
                        tag = child.tag.rsplit('}', 1)[-1].lower()
                        if tag == 'img':
                            src = child.attributes.get('src', '')
                            try:
                                image = urlsplit(src)
                            except ValueError:
                                continue
                            if src and not image.scheme and not image.netloc and image.path:
                                child.attributes['src'] = posixpath.normpath(
                                    posixpath.join(posixpath.dirname(path), unquote(image.path)))
                        elif tag == 'a' and child.attributes.get('href'):
                            raw_link = child.attributes['href']
                            if any(ord(char) < 32 or char == '\\' for char in unquote(raw_link)):
                                child.attributes.pop('href', None)
                                continue
                            try:
                                link = urlsplit(raw_link)
                            except ValueError:
                                child.attributes.pop('href', None)
                                continue
                            if link.scheme or link.netloc:
                                continue
                            target_path = posixpath.normpath(posixpath.join(
                                posixpath.dirname(path), unquote(link.path))) if link.path else path
                            fragment = unquote(link.fragment)
                            if not link.query and target_path == path and fragment in mapped_ids:
                                child.attributes['href'] = '#' + mapped_ids[fragment]
                            elif not link.query and spine_counts[target_path] == 1:
                                relative = posixpath.relpath(target_path, posixpath.dirname(paths[index]) or '.')
                                child.attributes['href'] = relative + ('#' + link.fragment if link.fragment else '')
                            else:
                                child.attributes.pop('href', None)
                    note.tag = 'aside'
                    kinds = semantic_tokens(note)
                    note.attributes['{http://www.idpf.org/2007/ops}type'] = (
                        'endnote' if kinds & {'endnote', 'doc-endnote'} else 'footnote')
                    note.tail = None
                    body.children.append(note)
                    imported[target_key] = index, ident
                    materialized[target_key] = note
                owner, ident = imported[target_key]
                relative = '' if owner == index else posixpath.relpath(paths[owner], posixpath.dirname(paths[index]) or '.')
                ref.attributes['href'] = relative + '#' + ident
                ref.attributes['{http://www.idpf.org/2007/ops}type'] = 'noteref'
                ref_id = ref.attributes.get('id')
                if not ref_id or reference_counts[index][ref_id] != 1:
                    ref_id = fresh_id('einkxt-external-ref')
                ref.attributes['id'] = ref_id
                references.setdefault(target_key, []).append((index, ref_id))

        # Source backlinks point into the original EPUB documents. Replace
        # them with links to the materialized references in the export copy.
        def remove_backlinks(node: ContentNode) -> None:
            kept = []
            for child in node.children:
                if child.tag.rsplit('}', 1)[-1].lower() == 'a' and semantic_tokens(child) & {'backlink', 'doc-backlink'}:
                    if child.tail:
                        if kept:
                            kept[-1].tail = (kept[-1].tail or '') + child.tail
                        else:
                            node.text = (node.text or '') + child.tail
                else:
                    remove_backlinks(child)
                    kept.append(child)
            node.children = kept

        for key, (owner, ident) in imported.items():
            note = materialized[key]
            remove_backlinks(note)
            for index, ref_id in references[key]:
                relative = '' if owner == index else posixpath.relpath(paths[index], posixpath.dirname(paths[owner]) or '.')
                note.children.append(ContentNode('a', text='↩', attributes={
                    'href': relative + '#' + ref_id, 'role': 'doc-backlink',
                    '{http://www.idpf.org/2007/ops}type': 'backlink'}))
