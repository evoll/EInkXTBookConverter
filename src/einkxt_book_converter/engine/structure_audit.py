"""Read-only structure analysis and chapter-split proposals."""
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
@dataclass
class StructureAudit:
    heading_count: int = 0
    section_count: int = 0
    issues: list[StructureIssue] = field(default_factory=list)
    split_proposals: list[ChapterSplitProposal] = field(default_factory=list)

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
                    result.split_proposals.append(ChapterSplitProposal(bi, i, txt[:100] or f"Раздел {i+1}",
                        "Рассмотреть разделение по существующим дочерним границам; автоматическое изменение не выполнено.", count))
    return result

def preview_structure(book: BookDocument) -> list[dict[str, object]]:
    """Create a read-only outline suitable for preview in UI/CLI."""
    return [{"type": "body", "body_index": bi, "title": _text(body)[:100],
             "children": [{"type": _local(n.tag), "title": _text(n)[:100], "word_count": _words(_text(n))}
                          for n in body.children]}
            for bi, body in enumerate(book.bodies)]
