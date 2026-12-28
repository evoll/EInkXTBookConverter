"""Format-neutral document model for EInkXT Book Converter.

The first iteration deliberately stores semantic XML/XHTML nodes losslessly.
Format adapters map source semantics into this model; transforms must be
conservative and report every structural change.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

@dataclass
class ContentNode:
    tag: str
    text: str | None = None
    tail: str | None = None
    attributes: dict[str, str] = field(default_factory=dict)
    children: list["ContentNode"] = field(default_factory=list)

@dataclass
class BookMetadata:
    title: str = ""
    authors: list[str] = field(default_factory=list)
    language: str = ""
    identifiers: list[str] = field(default_factory=list)
    subjects: list[str] = field(default_factory=list)
    description: str = ""
    publisher: str = ""
    date: str = ""
    series: str = ""
    series_index: str = ""
    rights: str = ""

@dataclass
class BookDocument:
    metadata: BookMetadata = field(default_factory=BookMetadata)
    bodies: list[ContentNode] = field(default_factory=list)
    cover_bytes: bytes | None = None
    cover_media_type: str | None = None
    resources: dict[str, tuple[str, bytes]] = field(default_factory=dict)
    source_format: str = ""
    source_metadata_tree: ContentNode | None = None
    diagnostics: list[str] = field(default_factory=list)
    properties: dict[str, Any] = field(default_factory=dict)

    def walk(self):
        def visit(node: ContentNode):
            yield node
            for child in node.children:
                yield from visit(child)
        for body in self.bodies:
            yield from visit(body)
