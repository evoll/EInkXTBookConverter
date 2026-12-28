"""Native importers for common office text document formats."""
from __future__ import annotations

from contextlib import contextmanager, ExitStack
import mimetypes
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET
from urllib.parse import unquote, urlsplit
from pathlib import Path

from ..archive_io import ArchiveSizeError, open_bounded_zip
from ..book_model import BookDocument, BookMetadata, ContentNode
from ..xml_nodes import validate_xml_depth


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"

MAX_OFFICE_ARCHIVE_SIZE = 512 * 1024 * 1024
MAX_OFFICE_MEMBER_SIZE = 128 * 1024 * 1024
MAX_OFFICE_TOTAL_SIZE = 512 * 1024 * 1024
MAX_OFFICE_MEMBERS = 100_000
MAX_OFFICE_EXPANSION_RATIO = 1000
MAX_RTF_FILE_SIZE = 128 * 1024 * 1024


def _parse_office_xml(data: bytes) -> ET.Element:
    """Bound nesting before recursive DOCX/ODT structure processing."""
    root = ET.fromstring(data)
    validate_xml_depth(root)
    return root


@contextmanager
def _open_office_package(source: Path, kind: str):
    """Keep the opened source and its size bound alive for the entire import."""
    with ExitStack() as stack:
        try:
            archive = stack.enter_context(open_bounded_zip(source, MAX_OFFICE_ARCHIVE_SIZE))
        except ArchiveSizeError as exc:
            raise ValueError("Office package exceeds the 512 MiB archive-size limit.") from exc
        except (OSError, zipfile.BadZipFile) as exc:
            raise ValueError(f"Invalid {kind} package: {exc}") from exc
        yield archive


def _validate_office_archive(archive: zipfile.ZipFile) -> None:
    """Reject unsafe ZIP metadata before parsing DOCX/ODT members."""
    infos = archive.infolist()
    if len(infos) > MAX_OFFICE_MEMBERS:
        raise ValueError("Office package exceeds the 100,000-member limit.")
    total = 0
    seen: set[str] = set()
    for info in infos:
        name = info.filename
        if not name or chr(92) in name or chr(0) in name or name.startswith("/") or re.match(r"^[a-z]:", name, re.I):
            raise ValueError(f"Unsafe Office package member path: {name!r}.")
        parts = name.rstrip("/").split("/")
        if any(part in {"", ".", ".."} for part in parts) or posixpath.normpath(name) != name.rstrip("/") or name.rstrip("/") in {"", "."}:
            raise ValueError(f"Unsafe Office package member path: {name!r}.")
        normalized = name.rstrip("/")
        if normalized in seen:
            raise ValueError(f"Duplicate Office package member: {normalized!r}.")
        seen.add(normalized)
        if info.flag_bits & 0x1:
            raise ValueError(f"Encrypted Office package member is not supported: {name!r}.")
        if info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
            raise ValueError(f"Unsupported Office package compression method: {name!r}.")
        if (info.external_attr >> 16) & 0o170000 == 0o120000:
            raise ValueError(f"Symbolic links are not allowed in Office packages: {name!r}.")
        if info.file_size > MAX_OFFICE_MEMBER_SIZE:
            raise ValueError(f"Office package member exceeds the 128 MiB limit: {name!r}.")
        total += info.file_size
        if total > MAX_OFFICE_TOTAL_SIZE:
            raise ValueError("Office package exceeds the 512 MiB expanded-size limit.")
        if info.file_size and (not info.compress_size or info.file_size / info.compress_size > MAX_OFFICE_EXPANSION_RATIO):
            raise ValueError(f"Office package member exceeds the 1000:1 expansion-ratio limit: {name!r}.")


def _read_office_member(archive: zipfile.ZipFile, name: str) -> bytes:
    """Read package members with actual-output limits, not only ZIP header limits."""
    chunks: list[bytes] = []
    member_total = 0
    archive_total = getattr(archive, "_einkxt_actual_expanded", 0)
    with archive.open(name, "r") as stream:
        while chunk := stream.read(1024 * 1024):
            member_total += len(chunk)
            archive_total += len(chunk)
            if member_total > MAX_OFFICE_MEMBER_SIZE:
                raise ValueError(f"Office package member exceeds the 128 MiB actual expansion limit: {name!r}.")
            if archive_total > MAX_OFFICE_TOTAL_SIZE:
                raise ValueError("Office package exceeds the 512 MiB actual expanded-size limit.")
            chunks.append(chunk)
    archive._einkxt_actual_expanded = archive_total
    return b"".join(chunks)


def _safe_package_resource(base: str, target: str) -> str:
    """Resolve an internal relationship without allowing package-root escape."""
    target = unquote(target)
    parsed = urlsplit(target)
    if not target or chr(92) in target or chr(0) in target or parsed.scheme or parsed.netloc:
        raise ValueError(f"Unsafe Office package resource target: {target!r}.")
    path = target.split("#", 1)[0].split("?", 1)[0]
    if path.startswith("/"):
        resolved = posixpath.normpath(path.lstrip("/"))
    else:
        resolved = posixpath.normpath(posixpath.join(base, path))
    if resolved in {"", ".", ".."} or resolved.startswith("../") or resolved.startswith("/"):
        raise ValueError(f"Office package resource escapes its root: {target!r}.")
    return resolved


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _xml_text(root: ET.Element, local: str) -> str:
    for node in root.iter():
        if _local(node.tag) == local:
            return " ".join("".join(node.itertext()).split())
    return ""


def _docx_core_metadata(archive: zipfile.ZipFile, fallback: str) -> BookMetadata:
    metadata = BookMetadata(title=fallback)
    try:
        root = _parse_office_xml(_read_office_member(archive, "docProps/core.xml"))
    except (KeyError, ET.ParseError):
        return metadata
    metadata.title = _xml_text(root, "title") or fallback
    creator = _xml_text(root, "creator")
    subject = _xml_text(root, "subject")
    identifier = _xml_text(root, "identifier")
    metadata.authors = [part.strip() for part in creator.split(";") if part.strip()] if creator else []
    metadata.subjects = [part.strip() for part in subject.split(";") if part.strip()] if subject else []
    metadata.description = _xml_text(root, "description")
    metadata.publisher = _xml_text(root, "keywords")
    metadata.language = _xml_text(root, "language")
    metadata.identifiers = [part.strip() for part in identifier.split(";") if part.strip()] if identifier else []
    metadata.date = _xml_text(root, "created") or _xml_text(root, "modified")
    try:
        custom = _parse_office_xml(_read_office_member(archive, "docProps/custom.xml"))
    except (KeyError, ET.ParseError):
        custom = None
    if custom is not None:
        for prop in custom:
            name = prop.attrib.get("name", "")
            value = next((child.text or "" for child in prop if child.text), "")
            if name == "EInkXT.Publisher":
                metadata.publisher = value
            elif name == "EInkXT.Rights":
                metadata.rights = value
            elif name == "EInkXT.Series":
                metadata.series = value
            elif name == "EInkXT.SeriesIndex":
                metadata.series_index = value
    return metadata


def _docx_relationships(archive: zipfile.ZipFile) -> dict[str, tuple[str, str]]:
    try:
        root = _parse_office_xml(_read_office_member(archive, "word/_rels/document.xml.rels"))
    except (KeyError, ET.ParseError):
        return {}
    result: dict[str, tuple[str, str]] = {}
    for relation in root.findall(f"{_REL}Relationship"):
        rid = relation.attrib.get("Id", "")
        target = relation.attrib.get("Target", "")
        target_type = relation.attrib.get("Type", "").rsplit("/", 1)[-1]
        external = relation.attrib.get("TargetMode") == "External"
        if rid and target:
            result[rid] = (target, "external" if external else target_type)
    return result


def _docx_numbering(archive: zipfile.ZipFile) -> dict[str, dict[int, tuple[str, int, str, bool]]]:
    """Resolve each numbering instance, including level and start overrides."""
    try:
        root = _parse_office_xml(_read_office_member(archive, "word/numbering.xml"))
    except (KeyError, ET.ParseError):
        return {}

    def level_value(level: ET.Element, name: str, default: str) -> str:
        element = level.find(f"{_W}{name}")
        return element.get(f"{_W}val", default) if element is not None else default

    def parse_level(level: ET.Element) -> tuple[str, int, str, bool]:
        fmt = level_value(level, "numFmt", "decimal")
        try:
            start = int(level_value(level, "start", "1"))
        except ValueError:
            start = 1
        legal = level.find(f"{_W}isLgl")
        is_legal = legal is not None and legal.get(f"{_W}val", "true").lower() not in {"0", "false", "off"}
        return fmt, start, level_value(level, "lvlText", "")[:256], is_legal

    abstracts: dict[str, dict[int, tuple[str, int, str, bool]]] = {}
    for abstract in root.findall(f"{_W}abstractNum"):
        levels = {}
        for level in abstract.findall(f"{_W}lvl"):
            try:
                index = int(level.get(f"{_W}ilvl", "0"))
            except ValueError:
                continue
            if 0 <= index <= 8:
                levels[index] = parse_level(level)
        abstracts[abstract.get(f"{_W}abstractNumId", "")] = levels
    result = {}
    for num in root.findall(f"{_W}num"):
        num_id = num.get(f"{_W}numId", "")
        abstract = num.find(f"{_W}abstractNumId")
        if not num_id or abstract is None:
            continue
        levels = dict(abstracts.get(abstract.get(f"{_W}val", ""), {}))
        for override in num.findall(f"{_W}lvlOverride"):
            try:
                index = int(override.get(f"{_W}ilvl", "0"))
            except ValueError:
                continue
            if not 0 <= index <= 8:
                continue
            replacement = override.find(f"{_W}lvl")
            if replacement is not None:
                levels[index] = parse_level(replacement)
            start = override.find(f"{_W}startOverride")
            if start is not None:
                fmt, _, marker, legal = levels.get(index, ("decimal", 1, "", False))
                try:
                    levels[index] = (fmt, int(start.get(f"{_W}val", "1")), marker, legal)
                except ValueError:
                    pass
        result[num_id] = levels
    return result


def _format_docx_counter(value: int, fmt: str) -> str:
    if fmt in {"lowerLetter", "upperLetter"} and 0 < value < 1000000:
        letters = ""
        while value:
            value, digit = divmod(value - 1, 26)
            letters = chr(65 + digit) + letters
        return letters.lower() if fmt == "lowerLetter" else letters
    if fmt in {"lowerRoman", "upperRoman"} and 0 < value < 4000:
        roman = ""
        for amount, symbol in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"),
                               (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"),
                               (5, "V"), (4, "IV"), (1, "I")):
            count, value = divmod(value, amount)
            roman += symbol * count
        return roman.lower() if fmt == "lowerRoman" else roman
    return f"{value:02d}" if fmt == "decimalZero" else str(value)


def _docx_custom_marker(levels: dict[int, tuple[str, int, str, bool]], counters: dict[int, int], level: int) -> str:
    fmt, _, marker, legal = levels.get(level, ("bullet", 1, "", False))
    if fmt in {"bullet", "none"} or not marker:
        return ""
    # Native HTML list styles already represent the common single-level marker.
    if marker == f"%{level + 1}." and (fmt != "decimalZero" or legal):
        return ""
    def substitute(match: re.Match[str]) -> str:
        index = int(match.group(1)) - 1
        other_fmt, start, _, _ = levels.get(index, ("decimal", 1, "", False))
        return _format_docx_counter(counters.get(index, start), "decimal" if legal else other_fmt)
    return re.sub(r"%([1-9])", substitute, marker)


def _docx_run_styles(archive: zipfile.ZipFile) -> tuple[dict[str, dict[str, object]], str]:
    """Resolve Word run-property style toggles without recursively walking styles."""
    cached = getattr(archive, "_einkxt_run_styles", None)
    if cached is not None:
        return cached
    try:
        root = _parse_office_xml(_read_office_member(archive, "word/styles.xml"))
    except (KeyError, ET.ParseError):
        root = None
    definitions = {}
    default_paragraph = ""
    if root is not None:
        for style in root.findall(f"{_W}style"):
            kind = style.get(f"{_W}type", "")
            name = style.get(f"{_W}styleId", "")
            if kind not in {"paragraph", "character"} or not name:
                continue
            parent = style.find(f"{_W}basedOn")
            definitions[name] = (kind, parent.get(f"{_W}val", "") if parent is not None else "",
                                 style.find(f"{_W}rPr"))
            if kind == "paragraph" and style.get(f"{_W}default", "").lower() in {"1", "true", "on"}:
                default_paragraph = name
    resolved: dict[str, dict[str, object]] = {}
    for name in definitions:
        chain = []
        seen = set()
        current = name
        kind = definitions[name][0]
        while current in definitions and current not in seen and definitions[current][0] == kind:
            if current in resolved:
                break
            seen.add(current)
            chain.append(current)
            current = definitions[current][1]
        values = dict(resolved.get(current, {})) if current in definitions and definitions[current][0] == kind else {}
        for entry in reversed(chain):
            props = definitions[entry][2]
            if props is not None:
                for key in ("b", "i", "strike", "dstrike"):
                    element = props.find(f"{_W}{key}")
                    if element is not None and element.get(f"{_W}val", "true").lower() not in {"0", "false", "off"}:
                        values[key] = not values.get(key, False)
                align = props.find(f"{_W}vertAlign")
                if align is not None:
                    values["vertAlign"] = align.get(f"{_W}val", "baseline")
            resolved[entry] = dict(values)
    result = resolved, default_paragraph
    archive._einkxt_run_styles = result
    return result


def _docx_inline(node: ET.Element, archive: zipfile.ZipFile, relationships: dict[str, tuple[str, str]],
                 resources: dict[str, tuple[str, bytes]],
                 note_refs: dict[tuple[str, str], list[int]] | None = None,
                 run_style: dict[str, object] | None = None) -> list[ContentNode]:
    output: list[ContentNode] = []
    for item in node:
        local = _local(item.tag)
        if local == "rPr" or local in {"proofErr", "bookmarkEnd"}:
            continue
        if local == "bookmarkStart":
            name = item.attrib.get(f"{_W}name", "")
            if name:
                output.append(ContentNode("span", attributes={"id": name}))
            continue
        if local == "r":
            children: list[ContentNode] = []
            props = item.find(f"{_W}rPr")
            for child in item:
                part = _local(child.tag)
                if part in {"rPr", "lastRenderedPageBreak"}:
                    continue
                if part == "t":
                    if child.text:
                        children.append(ContentNode("span", text=child.text))
                elif part == "tab":
                    children.append(ContentNode("span", text="\t"))
                elif part in {"br", "cr"}:
                    children.append(ContentNode("br"))
                elif part in {"footnoteReference", "endnoteReference"}:
                    note_kind = "footnote" if part == "footnoteReference" else "endnote"
                    note_id = child.attrib.get(f"{_W}id", "")
                    reference = (note_kind, note_id)
                    labels = (note_refs or {}).get(reference)
                    if labels:
                        occurrence = len(labels)
                        labels.append(occurrence)
                        target = f"docx-{note_kind}-{note_id}"
                        ref_id = f"docx-{note_kind}-ref-{note_id}-{occurrence}"
                        children.append(ContentNode("sup", children=[ContentNode(
                            "a", text=str(labels[0]), attributes={
                                "id": ref_id, "href": "#" + target,
                                "epub:type": "noteref", "role": "doc-noteref",
                            },
                        )]))
                    elif labels is not None:
                        children.append(ContentNode("span", text=f"[{note_kind} unavailable]"))
                elif part == "drawing":
                    for blip in child.iter():
                        if _local(blip.tag) != "blip":
                            continue
                        rid = blip.attrib.get(f"{_R}embed", "")
                        target_data = relationships.get(rid)
                        if not target_data or target_data[1] != "image":
                            continue
                        target, _kind = target_data
                        try:
                            member = _safe_package_resource("word", target)
                            data = _read_office_member(archive, member)
                        except (KeyError, ValueError):
                            continue
                        media = mimetypes.guess_type(member)[0] or "application/octet-stream"
                        resources[member] = (media, data)
                        alt = next(
                            (element.attrib.get("descr", "") for element in child.iter()
                             if _local(element.tag) in {"docPr", "cNvPr"} and element.attrib.get("descr")),
                            "",
                        )
                        children.append(ContentNode("img", attributes={"src": member, "alt": alt}))
                elif part == "pict":
                    # Legacy VML images use the same relationship part as DrawingML.
                    for image in child.iter():
                        if _local(image.tag) != "imagedata":
                            continue
                        rid = image.attrib.get(f"{_R}id", "")
                        target_data = relationships.get(rid)
                        if not target_data or target_data[1] != "image":
                            continue
                        target = target_data[0]
                        try:
                            member = _safe_package_resource("word", target)
                            data = _read_office_member(archive, member)
                        except (KeyError, ValueError):
                            continue
                        media = mimetypes.guess_type(member)[0] or "application/octet-stream"
                        resources[member] = (media, data)
                        children.append(ContentNode("img", attributes={"src": member, "alt": ""}))
            if not children:
                continue
            values = dict(run_style or {})
            if props is not None:
                style = props.find(f"{_W}rStyle")
                if style is not None:
                    styles, _default = _docx_run_styles(archive)
                    for key, value in styles.get(style.get(f"{_W}val", ""), {}).items():
                        if key == "vertAlign":
                            values[key] = value
                        elif value:
                            values[key] = not values.get(key, False)
                for key in ("b", "i", "strike", "dstrike"):
                    element = props.find(f"{_W}{key}")
                    if element is not None:
                        values[key] = element.get(f"{_W}val", "true").lower() not in {"0", "false", "off"}
                align = props.find(f"{_W}vertAlign")
                if align is not None:
                    values["vertAlign"] = align.get(f"{_W}val", "baseline")
            for enabled, tag in ((values.get("b"), "strong"), (values.get("i"), "em"),
                                 (values.get("strike") or values.get("dstrike"), "del"),
                                 (values.get("vertAlign") == "superscript", "sup"),
                                 (values.get("vertAlign") == "subscript", "sub")):
                if enabled:
                    children = [ContentNode(tag, children=children)]
            output.extend(children)
        elif local == "hyperlink":
            rid = item.attrib.get(f"{_R}id", "")
            target = relationships.get(rid, ("", ""))[0]
            children = _docx_inline(item, archive, relationships, resources, note_refs, run_style)
            anchor = item.attrib.get(f"{_W}anchor", "")
            if anchor:
                output.append(ContentNode("a", attributes={"href": "#" + anchor}, children=children))
            elif target.startswith(("http://", "https://", "mailto:")):
                output.append(ContentNode("a", attributes={"href": target}, children=children))
            else:
                output.extend(children)
        elif local in {"smartTag", "sdt", "customXml", "ins", "del"}:
            output.extend(_docx_inline(item, archive, relationships, resources, note_refs, run_style))
    return output


def _docx_outline_styles(archive: zipfile.ZipFile) -> dict[str, int | None]:
    """Resolve paragraph outline levels through Word's style inheritance."""
    cached = getattr(archive, "_einkxt_outline_styles", None)
    if cached is not None:
        return cached
    try:
        root = _parse_office_xml(_read_office_member(archive, "word/styles.xml"))
    except (KeyError, ET.ParseError):
        root = None

    def outline(props: ET.Element | None) -> int | None:
        element = props.find(f"{_W}outlineLvl") if props is not None else None
        if element is None:
            return None
        try:
            value = int(element.get(f"{_W}val", ""))
        except ValueError:
            return None
        return value if 0 <= value <= 9 else None

    definitions: dict[str, tuple[str, int | None]] = {}
    if root is not None:
        for style in root.findall(f"{_W}style"):
            if style.get(f"{_W}type") != "paragraph":
                continue
            name = style.get(f"{_W}styleId", "")
            parent = style.find(f"{_W}basedOn")
            if name:
                definitions[name] = (
                    parent.get(f"{_W}val", "") if parent is not None else "",
                    outline(style.find(f"{_W}pPr")),
                )
    resolved: dict[str, int | None] = {}
    for name in definitions:
        chain: set[str] = set()
        current = name
        value = None
        while current in definitions and current not in chain:
            if current in resolved:
                value = resolved[current]
                break
            chain.add(current)
            parent, level = definitions[current]
            if level is not None:
                value = level
                break
            current = parent
        # Every style traversed before the first explicit level inherits it.
        for visited in chain:
            resolved[visited] = value
    archive._einkxt_outline_styles = resolved
    return resolved


def _docx_paragraph(node: ET.Element, archive: zipfile.ZipFile,
                    relationships: dict[str, tuple[str, str]],
                    resources: dict[str, tuple[str, bytes]],
                    note_refs: dict[tuple[str, str], list[int]] | None = None) -> tuple[ContentNode, str | None, int]:
    props = node.find(f"{_W}pPr")
    style = ""
    num_id: str | None = None
    level = 0
    if props is not None:
        style_node = props.find(f"{_W}pStyle")
        if style_node is not None:
            style = style_node.attrib.get(f"{_W}val", "")
        num_props = props.find(f"{_W}numPr")
        if num_props is not None:
            num_node = num_props.find(f"{_W}numId")
            level_node = num_props.find(f"{_W}ilvl")
            if num_node is not None:
                num_id = num_node.attrib.get(f"{_W}val")
            if level_node is not None:
                try:
                    level = int(level_node.attrib.get(f"{_W}val", "0"))
                except ValueError:
                    level = 0
    heading = re.search(r"(?:heading|заголовок)[ _-]*([1-6])", style, re.IGNORECASE)
    outline = _docx_outline_styles(archive).get(style)
    direct = props.find(f"{_W}outlineLvl") if props is not None else None
    if direct is not None:
        try:
            value = int(direct.get(f"{_W}val", ""))
            if 0 <= value <= 9:
                outline = value
        except ValueError:
            pass
    if outline is not None:
        tag = f"h{min(outline + 1, 6)}" if outline < 9 else "p"
    else:
        tag = f"h{heading.group(1)}" if heading else ("h1" if style.casefold() == "title" else "p")
    styles, default_style = _docx_run_styles(archive)
    content = _docx_inline(node, archive, relationships, resources, note_refs,
                           styles.get(style or default_style, {}))
    paragraph = ContentNode(tag, children=content)
    return paragraph, num_id, level


def _docx_table(node: ET.Element, archive: zipfile.ZipFile,
                relationships: dict[str, tuple[str, str]],
                resources: dict[str, tuple[str, bytes]],
                note_refs: dict[tuple[str, str], list[int]] | None = None,
                depth: int = 0) -> ContentNode:
    if depth > 64:
        raise ValueError("DOCX table nesting exceeds the supported depth of 64.")
    table = ContentNode("table")
    # Word represents vertical merges with a restart cell followed by
    # continuation cells at the same grid positions in subsequent rows.
    active: dict[int, ContentNode] = {}
    for row in node.findall(f"{_W}tr"):
        row_node = ContentNode("tr")
        before = row.find(f"{_W}trPr/{_W}gridBefore")
        try:
            column = max(0, min(4096, int(before.get(f"{_W}val", "0")))) if before is not None else 0
        except ValueError:
            column = 0
        next_active: dict[int, ContentNode] = {}
        extended: set[int] = set()
        for cell in row.findall(f"{_W}tc"):
            span_node = cell.find(f"{_W}tcPr/{_W}gridSpan")
            merge = cell.find(f"{_W}tcPr/{_W}vMerge")
            try:
                span = max(1, min(4096, int(span_node.get(f"{_W}val", "1")))) if span_node is not None else 1
            except ValueError:
                span = 1
            if column + span > 4096:
                raise ValueError("DOCX table exceeds the supported width of 4096 grid columns.")
            origin = active.get(column) if merge is not None and merge.get(f"{_W}val", "continue") != "restart" else None
            if origin is not None and all(active.get(i) is origin for i in range(column, column + span)):
                if id(origin) not in extended:
                    origin.attributes["rowspan"] = str(int(origin.attributes.get("rowspan", "1")) + 1)
                    extended.add(id(origin))
                # Although Word normally emits an empty continuation cell,
                # retain content from producers that place blocks here.
                for block in cell:
                    if block.tag == f"{_W}p":
                        parsed, _num, _level = _docx_paragraph(block, archive, relationships, resources, note_refs)
                        if parsed.children or parsed.text:
                            origin.children.append(parsed)
                    elif block.tag == f"{_W}tbl":
                        origin.children.append(_docx_table(block, archive, relationships, resources, note_refs, depth + 1))
                for i in range(column, column + span):
                    next_active[i] = origin
                column += span
                continue
            cell_node = ContentNode("td")
            if span > 1:
                cell_node.attributes["colspan"] = str(span)
            for block in cell:
                if block.tag == f"{_W}p":
                    parsed, _num, _level = _docx_paragraph(block, archive, relationships, resources, note_refs)
                    cell_node.children.append(parsed)
                elif block.tag == f"{_W}tbl":
                    cell_node.children.append(_docx_table(block, archive, relationships, resources, note_refs, depth + 1))
            row_node.children.append(cell_node)
            if merge is not None and merge.get(f"{_W}val", "continue") == "restart":
                for i in range(column, column + span):
                    next_active[i] = cell_node
            column += span
        active = next_active
        table.children.append(row_node)
    return table


def _docx_note_parts(archive: zipfile.ZipFile,
                     relationships: dict[str, tuple[str, str]],
                     resources: dict[str, tuple[str, bytes]]) -> tuple[list[ContentNode], dict[tuple[str, str], list[int]]]:
    """Read Word footnotes/endnotes into semantic note nodes and reference labels."""
    notes: list[ContentNode] = []
    refs: dict[tuple[str, str], list[int]] = {}
    for kind, filename, reference_tag in (
        ("footnote", "word/footnotes.xml", "footnoteReference"),
        ("endnote", "word/endnotes.xml", "endnoteReference"),
    ):
        relationship = next((target for target, relation_kind in relationships.values()
                             if relation_kind == kind), None)
        member = _safe_package_resource("word", relationship) if relationship else filename
        try:
            root = _parse_office_xml(_read_office_member(archive, member))
        except KeyError:
            continue
        except ET.ParseError as exc:
            raise ValueError(f"DOCX {kind} part is invalid: {exc}") from exc

        entries = []
        labels: dict[str, int] = {}
        for item in root.findall(f"{_W}{kind}"):
            raw_id = item.attrib.get(f"{_W}id", "")
            note_type = item.attrib.get(f"{_W}type", "")
            if not raw_id or note_type in {"separator", "continuationSeparator", "continuationNotice"}:
                continue
            labels[raw_id] = len(labels) + 1
            entries.append((raw_id, item))
            refs[(kind, raw_id)] = [labels[raw_id]]

        for raw_id, item in entries:
            blocks: list[ContentNode] = []
            for block in item:
                local = _local(block.tag)
                if local == "p":
                    paragraph, _num, _level = _docx_paragraph(block, archive, relationships, resources, refs)
                    blocks.append(paragraph)
                elif local == "tbl":
                    blocks.append(_docx_table(block, archive, relationships, resources, refs))
            notes.append(ContentNode("aside", attributes={
                "id": f"docx-{kind}-{raw_id}", "epub:type": kind,
                "role": f"doc-{kind}",
            }, children=blocks))

        # References can appear inside either the main body or another note.
        # Their visible label is the package order, not the source's arbitrary ID.
        for paragraph in root.iter(f"{_W}p"):
            for reference in paragraph.iter(f"{_W}{reference_tag}"):
                raw_id = reference.attrib.get(f"{_W}id", "")
                if raw_id and (kind, raw_id) not in refs:
                    refs[(kind, raw_id)] = []
    return notes, refs



def _extract_docx_cover(node: ContentNode, resources: dict[str, tuple[str, bytes]]) -> tuple[bytes, str] | None:
    """Restore the explicitly labelled cover drawing to BookDocument cover fields."""
    cover: tuple[bytes, str] | None = None

    def visit(parent: ContentNode) -> None:
        nonlocal cover
        index = 0
        while index < len(parent.children):
            child = parent.children[index]
            if child.tag == "img" and child.attributes.get("alt", "").strip().casefold() == "cover":
                source = child.attributes.get("src", "")
                resource = resources.get(source)
                if cover is None and resource is not None:
                    media_type, payload = resource
                    cover = (payload, media_type)
                tail = child.tail or ""
                parent.children.pop(index)
                if tail:
                    if index:
                        previous = parent.children[index - 1]
                        previous.tail = (previous.tail or "") + tail
                    else:
                        parent.text = (parent.text or "") + tail
                continue
            visit(child)
            index += 1

    visit(node)
    return cover


def import_docx(path: Path) -> BookDocument:
    """Import DOCX text, supported structure/resources, and semantic notes."""
    source = Path(path)
    with _open_office_package(source, "DOCX") as archive:
        _validate_office_archive(archive)
        try:
            document = _parse_office_xml(_read_office_member(archive, "word/document.xml"))
        except (KeyError, ET.ParseError) as exc:
            raise ValueError(f"DOCX document.xml is missing or invalid: {exc}") from exc
        relationships = _docx_relationships(archive)
        numbering = _docx_numbering(archive)
        resources: dict[str, tuple[str, bytes]] = {}
        note_nodes, note_refs = _docx_note_parts(archive, relationships, resources)
        for kind, reference_tag in (("footnote", "footnoteReference"), ("endnote", "endnoteReference")):
            for reference in document.iter(f"{_W}{reference_tag}"):
                note_id = reference.attrib.get(f"{_W}id", "")
                if note_id:
                    note_refs.setdefault((kind, note_id), [])
        body = document.find(f".//{_W}body")
        if body is None:
            raise ValueError("DOCX document has no main body.")
        blocks: list[ContentNode] = []
        active_list: ContentNode | None = None
        list_stack: list[ContentNode] = []
        list_num_ids: list[str] = []
        base_level = 0
        number_counters: dict[str, dict[int, int]] = {}
        for item in body:
            local = _local(item.tag)
            if local == "p":
                paragraph, num_id, level = _docx_paragraph(item, archive, relationships, resources, note_refs)
                if num_id and num_id != "0":
                    level = max(0, min(8, level))
                    levels = numbering.get(num_id, {})
                    fmt, start, _marker, _legal = levels.get(level, ("bullet", 1, "", False))
                    list_tag = "ul" if fmt in {"bullet", "none"} else "ol"
                    types = {"lowerLetter": "a", "upperLetter": "A", "lowerRoman": "i", "upperRoman": "I"}
                    def make_list(tag: str, number_format: str, first: int) -> ContentNode:
                        attributes = {}
                        if tag == "ol":
                            if number_format in types and not _legal:
                                attributes["type"] = types[number_format]
                            if first != 1:
                                attributes["start"] = str(first)
                        return ContentNode(tag, attributes=attributes)
                    if active_list is None or level < base_level:
                        active_list = make_list(list_tag, fmt, start)
                        blocks.append(active_list)
                        list_stack = [active_list]
                        list_num_ids = [num_id]
                        base_level = level
                    depth = min(max(0, level - base_level), len(list_stack))
                    if depth == 0 and list_num_ids[0] != num_id:
                        active_list = make_list(list_tag, fmt, start)
                        blocks.append(active_list)
                        list_stack = [active_list]
                        list_num_ids = [num_id]
                        base_level = level
                    elif depth > 0 and (depth == len(list_stack) or list_num_ids[depth] != num_id):
                        parent = list_stack[depth - 1]
                        if parent.children:
                            nested = make_list(list_tag, fmt, start)
                            parent.children[-1].children.append(nested)
                            list_stack[depth:] = [nested]
                            list_num_ids[depth:] = [num_id]
                        else:
                            depth -= 1
                    del list_stack[depth + 1:]
                    del list_num_ids[depth + 1:]
                    current_list = list_stack[depth]
                    if current_list.tag != list_tag:
                        replacement = make_list(list_tag, fmt, start)
                        if depth == 0:
                            blocks.append(replacement)
                            active_list = replacement
                        else:
                            list_stack[depth - 1].children[-1].children.append(replacement)
                        list_stack[depth] = current_list = replacement
                    paragraph.tag = "li"
                    counters = number_counters.setdefault(num_id, {})
                    for deeper in [index for index in counters if index > level]:
                        del counters[deeper]
                    counters[level] = counters.get(level, start - 1) + 1
                    marker = _docx_custom_marker(levels, counters, level)
                    if marker:
                        paragraph.attributes["style"] = "list-style-type: none"
                        paragraph.children.insert(0, ContentNode("span", text=marker + " "))
                    current_list.children.append(paragraph)
                else:
                    props = item.find(f"{_W}pPr")
                    indent = props.find(f"{_W}ind") if props is not None else None
                    raw_left = (indent.get(f"{_W}start") or indent.get(f"{_W}left") or "") if indent is not None else ""
                    try:
                        left = int(raw_left)
                    except ValueError:
                        left = -1
                    target = next((index for index in range(len(list_stack) - 1, -1, -1)
                                   if left == 720 * (base_level + index + 1)), None)
                    if (paragraph.tag == "p" and target is not None and list_stack[target].children
                            and indent is not None and f"{_W}hanging" not in indent.attrib
                            and f"{_W}firstLine" not in indent.attrib):
                        list_stack[target].children[-1].children.append(paragraph)
                        del list_stack[target + 1:]
                        del list_num_ids[target + 1:]
                    else:
                        active_list = None
                        list_stack = []
                        list_num_ids = []
                        blocks.append(paragraph)
            elif local == "tbl":
                active_list = None
                list_stack = []
                list_num_ids = []
                blocks.append(_docx_table(item, archive, relationships, resources, note_refs))
        blocks.extend(note_nodes)
        metadata = _docx_core_metadata(archive, "")
        inferred_title = not metadata.title
        if inferred_title:
            metadata.title = source.stem
    body_node = ContentNode("body", children=blocks) if blocks else None
    cover = _extract_docx_cover(body_node, resources) if body_node is not None else None
    book = BookDocument(
        metadata=metadata,
        bodies=[body_node] if body_node is not None and body_node.children else [],
        cover_bytes=cover[0] if cover else None,
        cover_media_type=cover[1] if cover else None,
        resources=resources,
        source_format="docx",
    )
    if inferred_title:
        book.properties["title_inferred_from_filename"] = True
    return book


def _odt_metadata(archive: zipfile.ZipFile, fallback: str) -> BookMetadata:
    metadata = BookMetadata(title=fallback)
    try:
        root = _parse_office_xml(_read_office_member(archive, "meta.xml"))
    except (KeyError, ET.ParseError):
        return metadata
    metadata.title = _xml_text(root, "title") or fallback
    metadata.authors = [
        value for node in root.iter() if _local(node.tag) == "creator"
        if (value := "".join(node.itertext()).strip())
    ]
    metadata.subjects = [
        value for node in root.iter() if _local(node.tag) == "subject"
        if (value := "".join(node.itertext()).strip())
    ]
    metadata.description = _xml_text(root, "description")
    metadata.publisher = _xml_text(root, "publisher")
    metadata.language = _xml_text(root, "language")
    metadata.date = _xml_text(root, "date")
    metadata.rights = _xml_text(root, "rights")
    metadata.identifiers = [
        value for node in root.iter() if _local(node.tag) == "identifier"
        if (value := "".join(node.itertext()).strip())
    ]
    meta_name = "{urn:oasis:names:tc:opendocument:xmlns:meta:1.0}name"
    for node in root.iter():
        if _local(node.tag) != "user-defined":
            continue
        name = node.attrib.get(meta_name, "")
        value = "".join(node.itertext()).strip()
        if name == "rights":
            metadata.rights = value
        elif name == "series":
            metadata.series = value
        elif name == "series-index":
            metadata.series_index = value
    return metadata


def _odt_text_style_semantics(roots: list[ET.Element]) -> dict[str, tuple[str, ...]]:
    """Resolve named ODF text styles to the semantic inline tags they express."""
    style_ns = "urn:oasis:names:tc:opendocument:xmlns:style:1.0"
    fo_ns = "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
    definitions: dict[str, tuple[str, dict[str, str]]] = {}
    for root in roots:
        for style in root.iter():
            if _local(style.tag) != "style" or style.attrib.get(f"{{{style_ns}}}family") != "text":
                continue
            name = style.attrib.get(f"{{{style_ns}}}name", "")
            if not name:
                continue
            parent = style.attrib.get(f"{{{style_ns}}}parent-style-name", "")
            properties = next((child for child in style if _local(child.tag) == "text-properties"), None)
            definitions[name] = (parent, dict(properties.attrib) if properties is not None else {})

    resolved: dict[str, tuple[str, ...]] = {}
    visiting: set[str] = set()

    def resolve(name: str) -> tuple[str, ...]:
        if name in resolved:
            return resolved[name]
        if name in visiting or name not in definitions:
            return ()
        visiting.add(name)
        parent, properties = definitions[name]
        semantics = list(resolve(parent)) if parent else []
        weight = properties.get(f"{{{fo_ns}}}font-weight", "").lower()
        font_style = properties.get(f"{{{fo_ns}}}font-style", "").lower()
        strike = properties.get(f"{{{style_ns}}}text-line-through-style", "").lower()
        position = properties.get(f"{{{style_ns}}}text-position", "").lower()
        if weight in {"bold", "700", "800", "900"} and "strong" not in semantics:
            semantics.append("strong")
        if font_style in {"italic", "oblique"} and "em" not in semantics:
            semantics.append("em")
        if strike not in {"", "none"} and "del" not in semantics:
            semantics.append("del")
        if position.startswith("super") and "sup" not in semantics:
            semantics.append("sup")
        elif position.startswith("sub") and "sub" not in semantics:
            semantics.append("sub")
        visiting.remove(name)
        resolved[name] = tuple(semantics)
        return resolved[name]

    for style_name in definitions:
        resolve(style_name)
    return resolved


def _odt_list_styles(roots: list[ET.Element]) -> dict[str, dict[int, tuple[str, str]]]:
    text = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
    style = "{urn:oasis:names:tc:opendocument:xmlns:style:1.0}"
    result: dict[str, dict[int, tuple[str, str]]] = {}
    for root in reversed(roots):
        for definition in root.iter(text + "list-style"):
            name = definition.get(style + "name", "")
            if not name:
                continue
            levels = result.setdefault(name, {})
            for level in definition:
                try:
                    depth = int(level.get(text + "level", "0"))
                except ValueError:
                    continue
                if not 1 <= depth <= 10:
                    continue
                if level.tag == text + "list-level-style-number":
                    fmt = level.get(style + "num-format", "1")
                    levels[depth] = (fmt if fmt in {"1", "a", "A", "i", "I"} else "1",
                                     level.get(text + "start-value", ""))
                elif level.tag in {text + "list-level-style-bullet", text + "list-level-style-image"}:
                    levels[depth] = ("bullet", "")
    return result


def _odt_positive_list_value(value: str) -> int | None:
    return int(value) if value.isascii() and value.isdecimal() and len(value) < 10 and int(value) > 0 else None


def _odt_node(element: ET.Element, archive: zipfile.ZipFile,
              resources: dict[str, tuple[str, bytes]],
              text_styles: dict[str, tuple[str, ...]] | None = None,
              note_state: dict | None = None,
              list_styles: dict[str, dict[int, tuple[str, str]]] | None = None,
              list_depth: int = 0, inherited_list_style: str = "",
              list_state: dict | None = None) -> ContentNode | None:
    local = _local(element.tag)
    text_ns = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
    if local in {"note", "note-ref"} and note_state is not None:
        raw_id = element.get(text_ns + ("id" if local == "note" else "ref-name"), "")
        if not raw_id:
            note_state["serial"] += 1
            raw_id = f"generated-{note_state['serial']}"
        target = "odt-note-" + raw_id
        refs = note_state["references"].setdefault(target, [])
        ref_id = f"odt-ref-{note_state['ref_serial'] + 1}"
        note_state["ref_serial"] += 1
        refs.append(ref_id)
        if local == "note":
            kind = element.get(text_ns + "note-class", "footnote")
            if kind not in {"footnote", "endnote"}:
                kind = "footnote"
            citation = next((child for child in element if _local(child.tag) == "note-citation"), None)
            label = "".join(citation.itertext()) if citation is not None else str(len(note_state["notes"]) + 1)
            body = next((child for child in element if _local(child.tag) == "note-body"), None)
            note = ContentNode("aside", attributes={"id": target, "epub:type": kind,
                "role": "doc-" + kind, "data-odt-note-label": label})
            custom_label = citation.get(text_ns + "label", "") if citation is not None else ""
            if custom_label:
                note.attributes["data-odt-custom-label"] = custom_label
            if body is not None:
                note_list_state = {"last": {}, "ids": {}}
                for child in body:
                    converted = _odt_node(child, archive, resources, text_styles, note_state, list_styles,
                                          list_state=note_list_state)
                    if converted is not None:
                        note.children.append(converted)
            note_state["notes"].append(note)
        else:
            label = "".join(element.itertext()) or "1"
        return ContentNode("a", text=label, attributes={"id": ref_id, "href": "#" + target,
                           "epub:type": "noteref", "role": "doc-noteref"})
    mapping = {
        "p": "p", "h": "h1", "list": "ul", "list-item": "li", "list-header": "li",
        "table": "table", "table-row": "tr", "table-cell": "td",
        "span": "span", "a": "a", "section": "section",
        "line-break": "br", "tab": "span", "s": "span",
        "note": "aside", "note-body": "div", "bookmark": "span", "bookmark-start": "span",
        "frame": "div",
    }
    if local in {"document-content", "body", "text"}:
        tag = "body" if local == "text" else "div"
    elif local == "tab":
        # ODF represents tabs with an empty element rather than text content.
        return ContentNode("span", text="\t")
    elif local == "image":
        target = element.attrib.get("{http://www.w3.org/1999/xlink}href", "")
        if target and not target.startswith(("http:", "https:", "data:")):
            try:
                member = _safe_package_resource("", target)
                data = _read_office_member(archive, member)
                media = mimetypes.guess_type(member)[0] or "application/octet-stream"
                resources[member] = (media, data)
                return ContentNode("img", attributes={"src": member, "alt": ""})
            except (KeyError, ValueError):
                return None
        return None
    else:
        tag = mapping.get(local)
        if tag is None:
            return None

    attributes: dict[str, str] = {}
    list_style = inherited_list_style
    if local == "list":
        list_style = element.get(text_ns + "style-name", "") or inherited_list_style
        levels = (list_styles or {}).get(list_style, {})
        fmt, start = levels.get(list_depth + 1, levels.get(1, ("", "")))
        if fmt in {"1", "a", "A", "i", "I"} or (not fmt and (
                "number" in list_style.lower() or list_style.lower().startswith("ordered"))):
            tag = "ol"
            if fmt and fmt != "1":
                attributes["type"] = fmt
            first = next((child for child in element if _local(child.tag) == "list-item"), None)
            explicit = _odt_positive_list_value(first.get(text_ns + "start-value", "")) if first is not None else None
            style_start = _odt_positive_list_value(start)
            continuation = element.get(text_ns + "continue-list", "")
            previous = (list_state or {}).get("last", {}).get(list_depth)
            continued = (list_state or {}).get("ids", {}).get(continuation) if continuation else None
            if not continuation and element.get(text_ns + "continue-numbering", "").lower() in {"true", "1"}:
                if previous and previous[0] == list_style:
                    continued = previous[1]
            initial = explicit or (continued + 1 if continued is not None else None) or style_start or 1
            if explicit or continued is not None or style_start:
                attributes["start"] = str(initial)
            if list_state is not None:
                current = initial - 1
                for item in element:
                    if _local(item.tag) == "list-item":
                        current = _odt_positive_list_value(item.get(text_ns + "start-value", "")) or current + 1
                list_state["last"][list_depth] = (list_style, current)
                ident = element.get("{http://www.w3.org/XML/1998/namespace}id", "")
                if ident:
                    list_state["ids"][ident] = current
        elif list_state is not None:
            list_state["last"][list_depth] = (list_style, None)
    elif local == "list-header":
        attributes["data-odt-list-header"] = "true"
        attributes["style"] = "list-style-type: none"
    elif local == "list-item":
        override = element.get(text_ns + "style-override", "")
        if override:
            levels = (list_styles or {}).get(override, {})
            fmt, _ = levels.get(list_depth, levels.get(1, ("", "")))
            if fmt in {"1", "a", "A", "i", "I", "bullet"}:
                attributes["data-odt-list-format"] = fmt
                if fmt != "bullet":
                    attributes["type"] = fmt
                else:
                    attributes["style"] = "list-style-type: disc"
        value = element.get(text_ns + "start-value", "")
        if value.isdecimal() and len(value) < 10 and int(value) > 0:
            attributes["value"] = value
    if local == "h":
        level = element.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:text:1.0}outline-level", "1")
        try:
            tag = f"h{max(1, min(6, int(level)))}"
        except ValueError:
            tag = "h1"
    elif local == "a":
        href = element.attrib.get("{http://www.w3.org/1999/xlink}href", "")
        if href:
            attributes["href"] = href
    elif local == "s":
        count = element.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:text:1.0}c", "1")
        try:
            attributes_text = " " * max(1, min(1000, int(count)))
        except ValueError:
            attributes_text = " "
        return ContentNode("span", text=attributes_text)
    elif local in {"bookmark", "bookmark-start"}:
        name = element.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:text:1.0}name")
        if name:
            attributes["id"] = name
    node = ContentNode(tag, text=element.text, attributes=attributes)
    for child in element:
        converted = _odt_node(child, archive, resources, text_styles, note_state, list_styles,
                              list_depth + (1 if local == "list" else 0), list_style, list_state)
        if converted is not None:
            converted.tail = child.tail
            node.children.append(converted)
        elif child.tail:
            if node.children:
                node.children[-1].tail = (node.children[-1].tail or "") + child.tail
            else:
                node.text = (node.text or "") + child.tail
    if local == "span" and text_styles:
        style_name = element.attrib.get("{urn:oasis:names:tc:opendocument:xmlns:text:1.0}style-name", "")
        for semantic_tag in reversed(text_styles.get(style_name, ())):
            node = ContentNode(semantic_tag, children=[node])
    return node


def import_odt(path: Path) -> BookDocument:
    """Import ODT body blocks, headings, lists, tables, links and Pictures resources."""
    source = Path(path)
    with _open_office_package(source, "ODT") as archive:
        _validate_office_archive(archive)
        try:
            root = _parse_office_xml(_read_office_member(archive, "content.xml"))
        except (KeyError, ET.ParseError) as exc:
            raise ValueError(f"ODT content.xml is missing or invalid: {exc}") from exc
        metadata = _odt_metadata(archive, "")
        inferred_title = not metadata.title
        if inferred_title:
            metadata.title = source.stem
        style_roots = [root]
        try:
            style_roots.append(_parse_office_xml(_read_office_member(archive, "styles.xml")))
        except (KeyError, ET.ParseError):
            pass
        text_styles = _odt_text_style_semantics(style_roots)
        list_styles = _odt_list_styles(style_roots)
        resources: dict[str, tuple[str, bytes]] = {}
        text_body = next((node for node in root.iter() if _local(node.tag) == "text"), None)
        if text_body is None:
            raise ValueError("ODT document has no office:text body.")
        body = ContentNode("body")
        note_state = {"notes": [], "references": {}, "serial": 0, "ref_serial": 0}
        list_state = {"last": {}, "ids": {}}
        for child in text_body:
            parsed = _odt_node(child, archive, resources, text_styles, note_state, list_styles,
                               list_state=list_state)
            if parsed is not None:
                body.children.append(parsed)
        for note in note_state["notes"]:
            for ref_id in note_state["references"].get(note.attributes["id"], []):
                note.children.append(ContentNode("a", text="↩", attributes={
                    "href": "#" + ref_id, "epub:type": "backlink", "role": "doc-backlink"}))
            body.children.append(note)
        book = BookDocument(metadata=metadata, bodies=[body] if body.children else [],
                            resources=resources, source_format="odt")
        if inferred_title:
            book.properties["title_inferred_from_filename"] = True
    return book


def import_rtf(path: Path) -> BookDocument:
    """Import RTF text, including escaped Unicode and Windows legacy code pages."""
    source = Path(path)
    try:
        if source.stat().st_size > MAX_RTF_FILE_SIZE:
            raise ValueError("RTF file exceeds the 128 MiB input safety limit.")
        with source.open("rb") as stream:
            raw_bytes = stream.read(MAX_RTF_FILE_SIZE + 1)
        if len(raw_bytes) > MAX_RTF_FILE_SIZE:
            raise ValueError("RTF file exceeds the 128 MiB input safety limit.")
        raw = raw_bytes.decode("latin-1")
    except OSError as exc:
        raise ValueError(f"Cannot read RTF document: {exc}") from exc
    from striprtf.striprtf import rtf_to_text

    # Keep paragraph boundaries distinct from soft line breaks. striprtf maps
    # both RTF control words to newline characters, so protect \par first.
    paragraph_marker = "__EINKXT_RTF_PARAGRAPH_BREAK__"
    while paragraph_marker in raw:
        paragraph_marker += "_"
    raw = re.sub(r"(?<!\\)\\par(?![a-z]) ?", paragraph_marker + " ", raw, flags=re.IGNORECASE)

    code_page = re.search(r"\\ansicpg(\d+)", raw[:4096], re.IGNORECASE)
    encoding = "cp1252"
    if code_page:
        candidate = f"cp{code_page.group(1)}"
        try:
            "".encode(candidate)
            encoding = candidate
        except LookupError:
            pass
    text = rtf_to_text(raw, encoding=encoding, errors="replace")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if paragraph_marker in text:
        # Split on the protected RTF paragraph control word itself.  Keeping
        # empty interior segments preserves intentional blank paragraphs
        # (often used as scene spacing); trimming only the document edges
        # avoids manufacturing empty blocks for a trailing \\par.
        paragraphs = [part.strip() for part in text.split(paragraph_marker)]
        while paragraphs and not paragraphs[0]:
            paragraphs.pop(0)
        while paragraphs and not paragraphs[-1]:
            paragraphs.pop()
    else:
        # Documents containing only soft line breaks remain a single
        # paragraph; legacy plain-text fallback is retained for unusual RTF.
        paragraphs = [text.strip()] if text.strip() else []
    def info_value(field: str) -> str:
        match = re.search(r"{\\" + re.escape(field) + r"\s((?:\\.|[^{}])*)}", raw, re.IGNORECASE)
        if not match:
            return ""
        value = rtf_to_text(r"{\rtf1\ansi " + match.group(1) + "}", encoding=encoding, errors="replace")
        return re.sub(r"\s+", " ", value).strip()

    title = info_value("title")
    authors = [value.strip() for value in info_value("author").split(";") if value.strip()]
    subjects = [value.strip() for value in info_value("keywords").split(";") if value.strip()]
    description = info_value("comment") or info_value("subject")
    book = BookDocument(
        metadata=BookMetadata(title=title or source.stem, authors=authors, subjects=subjects, description=description),
        source_format="rtf",
    )
    book.bodies = [ContentNode("body", children=[ContentNode("p", text=item) for item in paragraphs])] if paragraphs else []
    if not title:
        book.properties["title_inferred_from_filename"] = True
    return book
