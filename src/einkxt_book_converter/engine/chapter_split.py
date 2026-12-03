"""Preview and apply conservative EPUB chapter splitting at existing boundaries."""
from __future__ import annotations
from dataclasses import dataclass
import re
from ..book_model import BookDocument, ContentNode

_HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6", "title"}


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1].lower()


def _text(node: ContentNode) -> str:
    result = node.text or ""
    for child in node.children:
        result += _text(child) + (child.tail or "")
    return re.sub(r"\s+", " ", result).strip()


def _has_heading(node: ContentNode) -> bool:
    return any(_local(n.tag) in _HEADING_TAGS and _text(n) for n in _walk(node))


def _walk(node: ContentNode):
    yield node
    for child in node.children:
        yield from _walk(child)


def _size(node: ContentNode) -> int:
    """Approximate serialized text size; resources are intentionally excluded."""
    return len(_text(node).encode("utf-8"))


def _title(node: ContentNode, fallback: str) -> str:
    for item in _walk(node):
        if _local(item.tag) in _HEADING_TAGS:
            text = _text(item)
            if text:
                return text[:160]
    return fallback


@dataclass(frozen=True)
class ChapterSplitEntry:
    source_body_index: int
    first_node_index: int
    last_node_index: int
    title: str
    estimated_text_bytes: int
    exceeds_target: bool = False


def preview_chapter_splits(book: BookDocument, *, target_kb: int = 30) -> list[ChapterSplitEntry]:
    """Return a read-only split preview, using only existing top-level node boundaries.

    Nodes containing a heading are chapter candidates. Non-heading front matter is
    retained with the first candidate. Adjacent small candidates are grouped toward
    target_kb; an individual oversized node is never cut internally.
    """
    if not 1 <= int(target_kb) <= 5000:
        raise ValueError("target_kb must be between 1 and 5000")
    target = int(target_kb) * 1024  # retained in the preview API for future size-aware boundary selection
    plan: list[ChapterSplitEntry] = []
    for body_index, body in enumerate(book.bodies):
        nodes = body.children
        if not nodes:
            size = _size(body)
            plan.append(ChapterSplitEntry(body_index, 0, 0, f"Chapter {len(plan)+1}", size, size > target))
            continue
        candidates = [i for i, node in enumerate(nodes) if _has_heading(node)]
        if len(candidates) < 2:
            size = sum(_size(n) for n in nodes)
            plan.append(ChapterSplitEntry(body_index, 0, max(0, len(nodes)-1),
                                         _title(body, f"Chapter {len(plan)+1}"), size, size > target))
            continue
        # A heading starts a new unit. Any leading material stays attached to the
        # first unit rather than being discarded or made into an empty chapter.
        # Keep any leading front matter with the first chapter. Subsequent
        # heading-bearing top-level nodes start additional chapters.
        starts = [0] + candidates[1:]
        starts = sorted(set(starts))
        units = []
        for idx, start in enumerate(starts):
            end = (starts[idx + 1] - 1) if idx + 1 < len(starts) else len(nodes) - 1
            chunk = nodes[start:end + 1]
            chapter_title = next((_title(n, "") for n in chunk if _has_heading(n)), f"Chapter {idx+1}")
            units.append((start, end, chapter_title, sum(_size(n) for n in chunk)))
        # Existing heading boundaries are authoritative: do not merge distinct
        # chapters merely because their text is smaller than the target size.
        for start, end, title, size in units:
            plan.append(ChapterSplitEntry(body_index, start, end, title, size, size > target))
    return plan


def apply_chapter_splits(book: BookDocument, *, target_kb: int = 30) -> BookDocument:
    """Return a document with bodies segmented according to the preview plan."""
    from copy import copy
    plan = preview_chapter_splits(book, target_kb=target_kb)
    result = copy(book)
    result.bodies = []
    for body_index, body in enumerate(book.bodies):
        entries = [e for e in plan if e.source_body_index == body_index]
        if not entries:
            result.bodies.append(body)
            continue
        for entry in entries:
            new_body = ContentNode(tag=body.tag, text=body.text if entry.first_node_index == 0 else None,
                                  attributes=dict(body.attributes),
                                  children=list(body.children[entry.first_node_index:entry.last_node_index + 1]))
            result.bodies.append(new_body)
    result.properties = dict(book.properties)
    result.properties["chapter_split_applied"] = True
    result.properties["chapter_split_target_kb"] = int(target_kb)
    result.properties["chapter_split_preview"] = [
        {"source_body_index": e.source_body_index, "title": e.title,
         "estimated_text_bytes": e.estimated_text_bytes,
         "exceeds_target": e.exceeds_target} for e in plan
    ]
    result.diagnostics = list(book.diagnostics)
    result.diagnostics.append(f"Chapter splitting applied at existing heading boundaries: {len(result.bodies)} output bodies.")
    return result
