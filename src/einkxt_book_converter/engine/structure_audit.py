"""Read-only structure analysis and heading-boundary split proposals."""
from __future__ import annotations
from dataclasses import dataclass, field
import re
from ..book_model import BookDocument, ContentNode

_HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6", "title"}
def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1].lower()
def _text(node: ContentNode) -> str:
    out = node.text or ""
    for child in node.children:
        out += _text(child) + (child.tail or "")
    return re.sub(r"\s+", " ", out).strip()
def _words(text: str) -> int:
    return len(re.findall(r"\b[\wА-Яа-яЁё]+\b", text))

@dataclass(frozen=True)
class StructureIssue:
    kind: str
    location: str
    message: str
    severity: str = "info"
@dataclass(frozen=True)
class ChapterSplitProposal:
    body_index: int
    node_index: int
    title: str
    reason: str
    estimated_words: int
    boundary_indices: tuple[int, ...] = ()
    boundary_titles: tuple[str, ...] = ()
    segment_word_counts: tuple[int, ...] = ()
@dataclass
class StructureAudit:
    heading_count: int = 0
    section_count: int = 0
    issues: list[StructureIssue] = field(default_factory=list)
    split_proposals: list[ChapterSplitProposal] = field(default_factory=list)

def _heading_boundaries(node: ContentNode, target_words: int, total_words: int
                        ) -> tuple[tuple[int, ...], tuple[str, ...], tuple[int, ...]]:
    """Choose safe direct-child heading boundaries using word counts at child starts."""
    candidates: list[tuple[int, str, int]] = []
    running = _words(node.text or "")
    for index, child in enumerate(node.children):
        title = _text(child)
        if _local(child.tag) in _HEADINGS and title and 0 < running < total_words:
            # A split before this heading must not count the heading's words
            # in the preceding segment.
            candidates.append((index, title[:100], running))
        running += _words(title) + _words(child.tail or "")
    selected: list[tuple[int, str, int]] = []
    start_words = 0
    min_segment = max(1, target_words // 3)
    while total_words - start_words > target_words * 1.5:
        eligible = [item for item in candidates
                    if item[2] >= start_words + min_segment
                    and item[2] <= total_words - min_segment
                    and all(item[0] != chosen[0] for chosen in selected)]
        if not eligible:
            break
        chosen = min(eligible, key=lambda item: (abs(item[2] - (start_words + target_words)), item[0]))
        selected.append(chosen)
        start_words = chosen[2]
    selected.sort(key=lambda item: item[0])
    boundaries = tuple(item[0] for item in selected)
    titles = tuple(item[1] for item in selected)
    counts: list[int] = []
    previous_words = 0
    for item in selected:
        counts.append(max(0, item[2] - previous_words))
        previous_words = item[2]
    counts.append(max(0, total_words - previous_words))
    return boundaries, titles, tuple(counts)

def analyze_book_structure(book: BookDocument, *, long_section_words: int = 5000,
                          split_target_words: int = 3500) -> StructureAudit:
    """Inspect structure and propose review points; never modifies book."""
    if long_section_words < 1 or split_target_words < 1:
        raise ValueError("word thresholds must be positive")
    result = StructureAudit()
    for bi, body in enumerate(book.bodies):
        children = body.children if _local(body.tag) in {"body", "section", "div"} else [body]
        headings = [n for n in children if _local(n.tag) in _HEADINGS and _text(n)]
        result.heading_count += len(headings)
        result.section_count += len(children)
        if children and not headings:
            result.issues.append(StructureIssue("missing-heading", f"body[{bi}]",
                "Не найден явный заголовок верхнего уровня.", "warning"))
        for i, node in enumerate(children):
            txt = _text(node); count = _words(txt)
            if _local(node.tag) not in _HEADINGS and not any(_local(c.tag) in _HEADINGS and _text(c) for c in node.children):
                result.issues.append(StructureIssue("heading-check", f"body[{bi}]/node[{i}]",
                    "У узла нет явного заголовка; проверьте, является ли он отдельной главой."))
            if count >= long_section_words:
                result.issues.append(StructureIssue("long-section", f"body[{bi}]/node[{i}]",
                    f"Длинный узел: примерно {count} слов.", "warning"))
                if count >= split_target_words * 2:
                    boundaries, titles, segments = _heading_boundaries(node, split_target_words, count)
                    if boundaries:
                        reason = "Предложены существующие дочерние заголовки; автоматическое изменение не выполнено."
                    else:
                        reason = "Безопасных дочерних заголовков для разделения не найдено; требуется ручная проверка."
                    result.split_proposals.append(ChapterSplitProposal(
                        bi, i, txt[:100] or f"Раздел {i+1}", reason, count,
                        boundaries, titles, segments))
    return result

def preview_structure(book: BookDocument) -> list[dict[str, object]]:
    """Create a read-only outline suitable for preview in UI/CLI."""
    return [{"type": "body", "body_index": bi, "title": _text(body)[:100],
             "children": [{"type": _local(n.tag), "title": _text(n)[:100], "word_count": _words(_text(n))}
                          for n in body.children]}
            for bi, body in enumerate(book.bodies)]
