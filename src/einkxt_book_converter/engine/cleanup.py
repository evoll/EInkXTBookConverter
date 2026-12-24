"""Stage 3: conservative cleanup and structural diagnostics.

The cleaner intentionally does not infer or flatten chapters. It reports risky
or unresolved structures and only removes empty, attribute-free inline wrappers.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import asdict
from dataclasses import dataclass, field
from ..book_model import BookDocument, ContentNode
from .resource_audit import audit_epub_resources, analyze_resource_usage, suggest_resource_repairs


@dataclass
class CleanupReport:
    changes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    node_counts_before: dict[str, int] = field(default_factory=dict)
    node_counts_after: dict[str, int] = field(default_factory=dict)
    broken_resource_refs: list[str] = field(default_factory=list)


def _tag(node: ContentNode) -> str:
    return node.tag.rsplit('}', 1)[-1].lower()


def _counts(book: BookDocument) -> dict[str, int]:
    counts: Counter[str] = Counter(_tag(n) for n in book.walk())
    return dict(sorted(counts.items()))


def _check_resource_refs(book: BookDocument, report: CleanupReport) -> None:
    available = set(book.resources)
    for node in book.walk():
        for key in ('href', 'src', '{http://www.w3.org/1999/xlink}href'):
            value = node.attributes.get(key, '')
            if not value:
                continue
            if value.startswith('#') and value[1:] not in available:
                # Internal document anchors are not resource IDs. Only flag
                # image nodes, where FB2 uses #binary-id references.
                if _tag(node) == 'image':
                    report.broken_resource_refs.append(value)
            elif value.startswith(('data:', 'http:', 'https:', 'mailto:')):
                continue
            elif _tag(node) == 'image' and value not in available:
                report.broken_resource_refs.append(value)
    if report.broken_resource_refs:
        unique = sorted(set(report.broken_resource_refs))
        report.broken_resource_refs[:] = unique
        report.warnings.append(f"Unresolved image/resource references: {len(unique)} distinct target(s). No automatic rewrite performed.")


def clean_book(book: BookDocument) -> CleanupReport:
    report = CleanupReport()
    report.node_counts_before = _counts(book)
    safe_empty_inline = {'style', 'span'}

    def clean(parent: ContentNode) -> None:
        kept: list[ContentNode] = []
        for child in parent.children:
            clean(child)
            tag = _tag(child)
            if tag in safe_empty_inline and not (child.text or '').strip() and not child.children and not child.attributes:
                # XML tails belong to the parent flow and must survive removal.
                remainder = (child.text or '') + (child.tail or '')
                if kept:
                    kept[-1].tail = (kept[-1].tail or '') + remainder
                else:
                    parent.text = (parent.text or '') + remainder
                report.changes.append(f"Removed empty inline element: {tag}")
                continue
            kept.append(child)
        parent.children = kept

    for body in book.bodies:
        clean(body)
    _check_resource_refs(book, report)
    if book.source_format.lower() in {'epub', 'epub2', 'epub3', 'kepub'} or book.properties.get('epub_manifest'):
        audit = audit_epub_resources(book)
        usage = analyze_resource_usage(book)
        repair_suggestions = suggest_resource_repairs(book)
        book.properties['resource_repair_suggestions'] = [asdict(item) for item in repair_suggestions]
        book.properties['resource_usage'] = {
            'referenced_resources': usage.referenced_resources,
            'unreferenced_resources': usage.unreferenced_resources,
            'protected_resources': usage.protected_resources,
            'prune_candidates': usage.prune_candidates,
            'reference_graph': usage.reference_graph,
        }
        if usage.prune_candidates:
            report.warnings.append(
                f"Unused resource prune candidates: {len(usage.prune_candidates)}; no resources removed."
            )
        if audit.missing_css_references:
            report.warnings.append(f"Missing CSS resource references: {len(audit.missing_css_references)}")
            report.warnings.extend(f"CSS resource: {item}" for item in audit.missing_css_references)
        if audit.missing_content_references:
            report.warnings.append(f"Missing content resource references: {len(audit.missing_content_references)}")
            report.warnings.extend(f"Content resource: {item}" for item in audit.missing_content_references)
        if audit.missing_manifest_resources:
            report.warnings.append(f"Missing manifest resources: {len(audit.missing_manifest_resources)}")
            report.warnings.extend(f"Manifest resource: {item}" for item in audit.missing_manifest_resources)
        if audit.repairs:
            report.warnings.extend(f"CSS path can be normalized: {item}" for item in audit.repairs)
        book.properties['resource_audit'] = {
            'references_checked': audit.checked,
            'css_references_checked': audit.css_checked,
            'content_references_checked': audit.content_checked,
            'missing_css_references': audit.missing_css_references,
            'missing_content_references': audit.missing_content_references,
            'missing_manifest_resources': audit.missing_manifest_resources,
            'safe_path_normalization_candidates': audit.repairs,
        }
    report.node_counts_after = _counts(book)
    if not report.changes:
        report.warnings.append('No safe cleanup changes were necessary.')
    report.warnings.append('Chapter, section, title, paragraph, whitespace-only and unknown nodes are preserved; no speculative restructuring performed.')
    return report
