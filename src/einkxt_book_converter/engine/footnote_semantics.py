"""Explicit, non-destructive footnote/backlink normalization helpers."""
from __future__ import annotations
from dataclasses import dataclass, field
from ..book_model import BookDocument, ContentNode
from .navigation_audit import _attrs

EPUB_TYPE = '{http://www.idpf.org/2007/ops}type'

@dataclass
class FootnoteReport:
    note_ids: set[str] = field(default_factory=set)
    noteref_ids: set[str] = field(default_factory=set)
    notes_without_backlinks: set[str] = field(default_factory=set)
    noterefs_without_targets: set[str] = field(default_factory=set)
    backlinks_by_note: dict[str, set[str]] = field(default_factory=dict)


def _walk(node: ContentNode):
    yield node
    for child in node.children:
        yield from _walk(child)

def _semantics(node: ContentNode) -> set[str]:
    names = {"role", "rel", "type", "epub:type", EPUB_TYPE}
    return {token.lower() for key, value in node.attributes.items() if key in names
            for token in value.split()}


def inspect_footnotes(book: BookDocument) -> FootnoteReport:
    """Inspect explicit note roles and links, resolving EPUB paths per spine document."""
    from collections import Counter
    import posixpath
    from urllib.parse import unquote, urlsplit
    from .scoped_links import _paths

    report = FootnoteReport()
    paths = _paths(book)
    path_indices = {path: i for i, path in enumerate(paths) if path}
    ids = [Counter(n.attributes["id"] for n in _walk(body) if n.attributes.get("id"))
           for body in book.bodies]
    global_ids = Counter()
    for counts in ids:
        global_ids.update(counts)
    note_roles = {"footnote", "endnote", "doc-footnote", "doc-endnote"}
    ref_roles = {"noteref", "doc-noteref"}
    back_roles = {"backlink", "doc-backlink"}
    refs = []
    backlinks = []

    def resolve(index, href):
        try:
            parsed = urlsplit(href)
        except ValueError:
            return None
        if parsed.scheme or parsed.netloc or not parsed.fragment:
            return None
        fragment = unquote(parsed.fragment)
        if parsed.path:
            path = posixpath.normpath(posixpath.join(posixpath.dirname(paths[index]), unquote(parsed.path)))
            target = path_indices.get(path)
            return (target, fragment) if target is not None and ids[target][fragment] == 1 else None
        if ids[index][fragment] == 1:
            return index, fragment
        if not paths[index] and global_ids[fragment] == 1:
            return next((i, fragment) for i, counts in enumerate(ids) if counts[fragment])
        return None

    for index, body in enumerate(book.bodies):
        stack = [(body, None)]
        while stack:
            node, parent_note = stack.pop()
            roles = _semantics(node)
            ident = node.attributes.get("id", "")
            context = (index, ident) if ident and roles & note_roles else parent_note
            if ident and roles & note_roles:
                report.note_ids.add(ident)
            if ident and roles & ref_roles:
                report.noteref_ids.add(ident)
            href = node.attributes.get("href", node.attributes.get("{http://www.w3.org/1999/xlink}href", ""))
            if href and roles & ref_roles:
                refs.append(((index, ident), resolve(index, href)))
            if href and roles & back_roles and context:
                backlinks.append((context, resolve(index, href)))
            stack.extend((child, context) for child in reversed(node.children))
    notes = {(i, n.attributes["id"]) for i, body in enumerate(book.bodies) for n in _walk(body)
             if n.attributes.get("id") and _semantics(n) & note_roles}
    linked = {}
    ref_targets = {ref: target for ref, target in refs if ref[1] and target in notes}
    for context, target in backlinks:
        if target and ref_targets.get(target) == context:
            linked.setdefault(context, set()).add(target[1])
    for ref, target in refs:
        if target not in notes:
            report.noterefs_without_targets.add(ref[1] or "(unnamed reference)")
    for note in notes:
        report.backlinks_by_note.setdefault(note[1], set()).update(linked.get(note, set()))
        if not linked.get(note):
            report.notes_without_backlinks.add(note[1])
    return report


def apply_backlink_repairs(book: BookDocument, approved: dict[str, list[str] | tuple[str, ...]]) -> int:
    """Add explicit backlink anchors to notes. Keys are note IDs, values are source ref IDs.

    This is opt-in: no backlink is guessed. Each source reference and note must exist.
    Existing backlinks to a source are not duplicated.
    """
    if not approved:
        return 0
    nodes = {n.attributes.get('id'): n for n in book.walk() if n.attributes.get('id')}
    report = inspect_footnotes(book)
    for note_id, ref_ids in approved.items():
        if note_id not in report.note_ids:
            raise ValueError(f'Not a recognized footnote/endnote: {note_id}')
        if not ref_ids or any(ref_id not in nodes for ref_id in ref_ids):
            raise ValueError(f'Every backlink source must be an existing id for note {note_id}')
    added = 0
    for note_id, ref_ids in approved.items():
        note = nodes[note_id]
        existing = {n.attributes.get('href') for n in _walk(note) if 'backlink' in _attrs(n).get('rel', '').lower().split()}
        for ref_id in ref_ids:
            href = '#' + ref_id
            if href in existing:
                continue
            anchor = ContentNode('a', text='↩', attributes={'href': href, 'rel': 'backlink', 'title': 'Back to reference'})
            if note.children:
                # Append to the last paragraph where possible, otherwise add a paragraph.
                last = note.children[-1]
                if last.tag.rsplit('}', 1)[-1].lower() in {'p', 'div'}:
                    last.children.append(anchor)
                else:
                    note.children.append(ContentNode('p', children=[anchor]))
            else:
                note.children.append(ContentNode('p', children=[anchor]))
            existing.add(href)
            added += 1
    return added
