"""Read-only internal navigation audit and explicit, validated repair APIs."""
from __future__ import annotations

from dataclasses import dataclass, field
from difflib import get_close_matches
from urllib.parse import quote, unquote, urlsplit, urlunsplit

from .structure_audit import _local
from ..book_model import BookDocument, ContentNode


@dataclass(frozen=True)
class NavigationIssue:
    kind: str
    location: str
    target: str
    message: str
    severity: str = "warning"


@dataclass(frozen=True)
class NavigationRepairSuggestion:
    """Non-destructive repair proposal; apply only after user approval."""
    missing_fragment: str
    candidates: tuple[str, ...]
    reason: str


@dataclass
class NavigationAudit:
    ids: set[str] = field(default_factory=set)
    duplicate_ids: set[str] = field(default_factory=set)
    duplicate_id_locations: dict[str, list[str]] = field(default_factory=dict)
    internal_links: int = 0
    footnotes: int = 0
    backlinks: int = 0
    note_backlinks: int = 0
    orphan_footnotes: set[str] = field(default_factory=set)
    missing_backlinks: set[str] = field(default_factory=set)
    broken_backlinks: set[tuple[str, str]] = field(default_factory=set)
    missing_fragments: set[str] = field(default_factory=set)
    repair_suggestions: list[NavigationRepairSuggestion] = field(default_factory=list)
    issues: list[NavigationIssue] = field(default_factory=list)


def _attrs(node: ContentNode) -> dict[str, str]:
    return {k.rsplit('}', 1)[-1].split(':')[-1].lower(): v for k, v in node.attributes.items()}


def audit_navigation(book: BookDocument) -> NavigationAudit:
    """Audit IDs, fragment links and note relationships without modifying book."""
    result = NavigationAudit()
    id_locations: dict[str, list[str]] = {}
    links: list[tuple[str, str, dict[str, str], str | None]] = []
    notes: set[str] = set()
    noteref_targets: dict[str, set[str]] = {}
    backlinks_by_note: dict[str, set[str]] = {}

    for bi, body in enumerate(book.bodies):
        stack = [(body, f"body[{bi}]", None)]
        while stack:
            node, loc, parent_note = stack.pop()
            attrs = _attrs(node)
            ident = attrs.get('id')
            if ident:
                id_locations.setdefault(ident, []).append(loc)
                result.ids.add(ident)
            rel = attrs.get('rel', '').lower().split()
            epub_type = attrs.get('type', '').lower().split()
            is_note = bool({'footnote', 'endnote'} & (set(rel) | set(epub_type)))
            is_noteref = 'noteref' in rel or 'noteref' in epub_type
            is_backlink = 'backlink' in rel or 'backlink' in epub_type
            note_context = ident if is_note and ident else parent_note
            if is_note:
                result.footnotes += 1
                if ident:
                    notes.add(ident)
            href = attrs.get('href') or attrs.get('src')
            if href:
                try:
                    parsed = urlsplit(href)
                except ValueError:
                    result.issues.append(NavigationIssue('malformed-url', loc, href,
                        'Некорректный URL ссылки.'))
                    continue
                # Only a fragment-only URL is a document-local fragment here.
                if parsed.fragment and not parsed.scheme and not parsed.netloc and not parsed.path:
                    result.internal_links += 1
                    target = unquote(parsed.fragment)
                    links.append((loc, target, attrs, note_context))
                    if is_noteref:
                        noteref_targets.setdefault(target, set()).add(ident or '')
                    if is_backlink:
                        if note_context:
                            backlinks_by_note.setdefault(note_context, set()).add(target)
                            result.note_backlinks += 1
                        else:
                            result.broken_backlinks.add(('', target))
                            result.issues.append(NavigationIssue(
                                'broken-backlink', loc, target,
                                f"Обратная ссылка на сноску находится вне её контейнера: #{target}"))
                elif href.strip() == '#':
                    result.issues.append(NavigationIssue('empty-fragment', loc, href,
                        'Ссылка содержит пустой fragment.', 'warning'))
            for i, child in reversed(list(enumerate(node.children))):
                stack.append((child, f"{loc}/{_local(child.tag)}[{i}]", note_context))

    result.duplicate_id_locations = {k: v for k, v in id_locations.items() if len(v) > 1}
    result.duplicate_ids = set(result.duplicate_id_locations)
    for ident, locations in sorted(result.duplicate_id_locations.items()):
        result.issues.append(NavigationIssue('duplicate-id', ', '.join(locations), ident,
            f"Повторяющийся id: {ident} ({len(locations)} экземпляра)."))

    for loc, target, attrs, note_context in links:
        if target not in result.ids:
            result.missing_fragments.add(target)
            result.issues.append(NavigationIssue('missing-fragment', loc, target,
                f"Внутренняя ссылка не найдена: #{target}"))
        elif target in result.duplicate_ids:
            result.issues.append(NavigationIssue('ambiguous-fragment', loc, target,
                f"Внутренняя ссылка ведёт к неоднозначному ID: #{target}"))
        if target in notes:
            result.backlinks += 1
        rel = attrs.get('rel', '').lower().split()
        epub_type = attrs.get('type', '').lower().split()
        if ('noteref' in rel or 'noteref' in epub_type) and target not in notes:
            result.issues.append(NavigationIssue('noteref-target', loc, target,
                f"Ссылка-примечание ведёт не к распознанной сноске: #{target}"))

    # Validate both directions of the note/noteref relationship. A note may
    # have multiple references, so each noteref ID must have a matching
    # backlink from within that note's subtree.
    referenced_notes = set(noteref_targets)
    result.orphan_footnotes = notes - referenced_notes
    for note_id in sorted(result.orphan_footnotes):
        result.issues.append(NavigationIssue(
            'orphan-footnote', ', '.join(id_locations.get(note_id, [])), note_id,
            f"Сноска не имеет входящей ссылки noteref: #{note_id}"))
    for note_id in sorted(notes & referenced_notes):
        expected = noteref_targets[note_id] - {''}
        actual = backlinks_by_note.get(note_id, set())
        missing = expected - actual
        broken = actual - expected
        if missing:
            result.missing_backlinks.add(note_id)
            result.issues.append(NavigationIssue(
                'missing-backlink', ', '.join(id_locations.get(note_id, [])), note_id,
                f"Для сноски #{note_id} отсутствуют обратные ссылки к noteref ID: {', '.join(sorted(missing))}"))
        for target in sorted(broken):
            result.broken_backlinks.add((note_id, target))
            result.issues.append(NavigationIssue(
                'broken-backlink', ', '.join(id_locations.get(note_id, [])), target,
                f"Обратная ссылка сноски #{note_id} ведёт не к её noteref: #{target}"))

    # Suggestions are deliberately advisory. Nothing is changed by audit.
    known = sorted(result.ids - result.duplicate_ids)
    for missing in sorted(result.missing_fragments):
        exact_case = [ident for ident in known if ident.casefold() == missing.casefold()]
        if exact_case:
            candidates = tuple(exact_case[:3])
            reason = 'Совпадение отличается только регистром; проверьте перед исправлением.'
        else:
            candidates = tuple(get_close_matches(missing, known, n=3, cutoff=0.55))
            reason = 'Похожие ID найдены по строковому сходству; соответствие не подтверждено.'
        if candidates:
            result.repair_suggestions.append(NavigationRepairSuggestion(missing, candidates, reason))
    return result


def apply_fragment_repairs(book: BookDocument, approved: dict[str, str]) -> int:
    """Apply approved missing-fragment -> existing-id replacements to local links."""
    if not approved:
        return 0
    audit = audit_navigation(book)
    if any(source not in audit.missing_fragments for source in approved):
        raise ValueError("Every replacement source must be a currently missing fragment")
    existing = audit.ids
    if any(new not in existing for new in approved.values()):
        raise ValueError("Every replacement target must be an existing id")
    if any(new in audit.duplicate_ids for new in approved.values()):
        raise ValueError("Every replacement target must have a unique id")
    changed = 0
    for node in book.walk():
        for key in list(node.attributes):
            if key.rsplit('}', 1)[-1].split(':')[-1].lower() != 'href':
                continue
            value = node.attributes[key]
            try:
                parsed = urlsplit(value)
            except ValueError:
                continue
            # Never rewrite fragments on external or cross-document URLs.
            if parsed.scheme or parsed.netloc or parsed.path or not parsed.fragment:
                continue
            fragment = unquote(parsed.fragment)
            replacement = approved.get(fragment)
            if replacement and replacement != fragment:
                encoded_fragment = quote(replacement, safe="-._~")
                node.attributes[key] = urlunsplit((parsed.scheme, parsed.netloc, parsed.path,
                                                  parsed.query, encoded_fragment))
                changed += 1
    return changed
