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

def inspect_footnotes(book: BookDocument) -> FootnoteReport:
    """Report recognized note/noteref nodes and backlink coverage; never mutates."""
    report = FootnoteReport()
    ids: dict[str, ContentNode] = {}
    refs: list[tuple[str, str]] = []
    note_refs: dict[str, set[str]] = {}
    for node in book.walk():
        attrs = _attrs(node)
        ident = attrs.get('id', '')
        if ident:
            ids[ident] = node
        role = ' '.join((attrs.get('type', ''), attrs.get('role', ''), attrs.get('epub:type', ''), attrs.get('rel', ''))).lower()
        if ident and any(x in role for x in ('footnote', 'endnote', 'doc-footnote', 'doc-endnote')):
            report.note_ids.add(ident)
        if ident and ('noteref' in role or 'doc-noteref' in role):
            report.noteref_ids.add(ident)
        href = attrs.get('href', '')
        if href.startswith('#') and ('noteref' in role or 'doc-noteref' in role):
            refs.append((ident, href[1:]))
        if href.startswith('#') and 'backlink' in role:
            note_refs.setdefault(href[1:], set()).add(ident)
    for ref_id, target in refs:
        if target not in report.note_ids:
            report.noterefs_without_targets.add(ref_id or target)
    for note_id in report.note_ids:
        linked_refs = set(note_refs.get(note_id, set()))
        note_node = ids.get(note_id)
        if note_node:
            for subnode in _walk(note_node):
                subattrs = _attrs(subnode)
                if 'backlink' in subattrs.get('rel', '').lower().split():
                    target = subattrs.get('href', '')
                    if target.startswith('#'):
                        linked_refs.add(target[1:])
        report.backlinks_by_note[note_id] = linked_refs
        if not linked_refs:
            report.notes_without_backlinks.add(note_id)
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
