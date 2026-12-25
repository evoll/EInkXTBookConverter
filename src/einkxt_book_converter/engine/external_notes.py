"""Materialize explicitly linked EPUB notes stored outside the spine."""
from __future__ import annotations

from copy import deepcopy
import posixpath
from urllib.parse import unquote, urlsplit

from ..book_model import BookDocument, ContentNode
from .scoped_links import _paths, _walk as walk


def semantic_tokens(node: ContentNode) -> set[str]:
    return {token.lower() for key, value in node.attributes.items()
            if key.rsplit('}', 1)[-1].split(':')[-1] in {'role', 'rel', 'type'}
            for token in value.split()}


def materialize_external_epub_notes(book: BookDocument) -> None:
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
                            node.attributes['id']: node for node in walk(candidates)
                            if node.attributes.get('id') and semantic_tokens(node) &
                            {'footnote', 'endnote', 'doc-footnote', 'doc-endnote'}
                        }
                target_key = path, unquote(href.fragment)
                if target_key[1] not in cached[path]:
                    continue
                if target_key not in imported:
                    ident = fresh_id('einkxt-external-note')
                    note = deepcopy(cached[path][target_key[1]])
                    note.attributes['id'] = ident
                    # Match the importer's manifest-relative image paths.
                    for child in walk(note):
                        if child.tag.rsplit('}', 1)[-1].lower() != 'img':
                            continue
                        src = child.attributes.get('src', '')
                        try:
                            image = urlsplit(src)
                        except ValueError:
                            continue
                        if src and not image.scheme and not image.netloc and image.path:
                            child.attributes['src'] = posixpath.normpath(
                                posixpath.join(posixpath.dirname(path), unquote(image.path)))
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
                ref_id = ref.attributes.get('id') or fresh_id('einkxt-external-ref')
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
