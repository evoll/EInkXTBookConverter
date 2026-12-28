"""Native EPUB 2/3 importer (ZIP + OPF + XHTML; no Calibre dependency)."""
from __future__ import annotations
import hashlib
import posixpath
import uuid
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlsplit
from ..archive_io import ArchiveSizeError, open_bounded_zip
from ..book_model import BookDocument
from ..engine.metadata_edit import read_epub_series
from ..xml_nodes import from_element, local_name, validate_xml_depth

class EPUBImportError(ValueError):
    pass

MAX_ARCHIVE_SIZE = 512 * 1024 * 1024
MAX_TOTAL_UNCOMPRESSED = 512 * 1024 * 1024
MAX_MEMBER = 128 * 1024 * 1024
MAX_MEMBERS = 100_000
MAX_EXPANSION_RATIO = 1000


def _parse_xml(data: bytes) -> ET.Element:
    """Validate depth before recursive markup sanitization or model conversion."""
    root = ET.fromstring(data)
    try:
        validate_xml_depth(root)
    except ValueError as exc:
        raise EPUBImportError(f"Invalid EPUB XML: {exc}") from exc
    return root

def _safe_member(base: str, href: str) -> str:
    href = unquote(href.split('#', 1)[0].split('?', 1)[0])
    if '\\' in href or '\x00' in href:
        raise EPUBImportError(f"Unsafe path in EPUB: {href}")
    joined = posixpath.normpath(posixpath.join(base, href))
    if joined.startswith('../') or joined == '..' or joined.startswith('/'):
        raise EPUBImportError(f"Unsafe path in EPUB: {href}")
    return joined

def _font_encryption(zf: zipfile.ZipFile, names: set[str], opf: ET.Element) -> dict[str, tuple[bytes, int]]:
    """Resolve EPUB font obfuscation keys. Other encryption is not supported."""
    if "META-INF/encryption.xml" not in names:
        return {}
    try:
        root = _parse_xml(zf.read("META-INF/encryption.xml"))
    except ET.ParseError as exc:
        raise EPUBImportError("Malformed EPUB encryption.xml.") from exc
    identifier_id = opf.get("unique-identifier", "")
    identifier = next(("".join(e.itertext()) for e in opf.iter()
                       if local_name(e.tag) == "identifier" and e.get("id") == identifier_id), "")
    result = {}
    for entry in root.iter():
        if local_name(entry.tag) != "EncryptedData":
            continue
        method = next((e.get("Algorithm", "") for e in entry.iter()
                       if local_name(e.tag) == "EncryptionMethod"), "")
        uri = next((e.get("URI", "") for e in entry.iter()
                    if local_name(e.tag) == "CipherReference"), "")
        if not uri or urlsplit(uri).scheme or urlsplit(uri).netloc or uri.startswith("/"):
            raise EPUBImportError("Unsafe EPUB encrypted resource reference.")
        member = _safe_member("", uri)
        if member in result or member not in names:
            raise EPUBImportError("Duplicate or missing EPUB encrypted resource.")
        if method == "http://www.idpf.org/2008/embedding":
            normalized = re.sub(r"[ \t\r\n]", "", identifier)
            if not normalized:
                raise EPUBImportError("Missing EPUB unique identifier for font deobfuscation.")
            key, limit = hashlib.sha1(normalized.encode("utf-8")).digest(), 1040
        elif method == "http://ns.adobe.com/pdf/enc#RC":
            try:
                key = uuid.UUID(identifier.strip().removeprefix("urn:uuid:")).bytes
            except ValueError as exc:
                raise EPUBImportError("Invalid EPUB UUID for Adobe font deobfuscation.") from exc
            limit = 1024
        else:
            raise EPUBImportError(f"Unsupported EPUB encryption algorithm: {method}")
        result[member] = key, limit
    return result


def _deobfuscate_font(data: bytes, key: bytes, limit: int) -> bytes:
    prefix = bytes(value ^ key[index % len(key)] for index, value in enumerate(data[:limit]))
    return prefix + data[limit:]


def _text(parent: ET.Element, name: str) -> str:
    el = next((x for x in parent.iter() if local_name(x.tag) == name), None)
    return ''.join(el.itertext()).strip() if el is not None else ''

def _sanitize_css(css: str) -> str:
    css = re.sub(r"@import\s+[^;]+;?", "", css, flags=re.IGNORECASE)
    css = re.sub(r"expression\s*\([^)]*\)", "none", css, flags=re.IGNORECASE)
    css = re.sub(r"url\(\s*(['\"]?)(?:https?:|//|javascript:)[^)]*\)", "none", css, flags=re.IGNORECASE)
    return css


def _sanitize_active_markup(root: ET.Element, diagnostics: list[str], context: str) -> None:
    active_tags = {"script", "iframe", "object", "embed", "applet", "foreignobject", "form", "base"}

    def clean_attributes(element: ET.Element) -> None:
        for attr, value in list(element.attrib.items()):
            name = local_name(attr).lower()
            if name.startswith("on") or name in {"srcdoc", "formaction"}:
                del element.attrib[attr]
                diagnostics.append(f"Removed active attribute {name!r} from {context}.")
                continue
            if name in {"href", "src", "action", "xlink:href"}:
                try:
                    scheme = urlsplit(value.strip()).scheme.lower()
                except ValueError:
                    del element.attrib[attr]
                    diagnostics.append(f"Removed malformed {name} URL from {context}.")
                    continue
                if scheme in {"javascript", "vbscript", "file"}:
                    del element.attrib[attr]
                    diagnostics.append(f"Removed unsafe {name} URL from {context}.")
            elif name == "style":
                safe_css = _sanitize_css(value)
                if safe_css != value:
                    del element.attrib[attr]
                    diagnostics.append(f"Removed unsafe inline CSS from {context}.")

    def visit(parent: ET.Element) -> None:
        clean_attributes(parent)
        for child in list(parent):
            tag = local_name(child.tag).lower()
            if tag in active_tags or (tag == "meta" and child.attrib.get("http-equiv", "").lower() == "refresh"):
                parent.remove(child)
                diagnostics.append(f"Removed active EPUB content <{tag}> from {context}.")
                continue
            if tag == "link":
                href = child.attrib.get("href", "").strip()
                try:
                    scheme = urlsplit(href).scheme.lower()
                except ValueError:
                    parent.remove(child)
                    diagnostics.append(f"Removed malformed resource link from {context}.")
                    continue
                if scheme in {"http", "https"} or href.startswith("//"):
                    parent.remove(child)
                    diagnostics.append(f"Removed external stylesheet/resource link from {context}.")
                    continue
            visit(child)
            if tag == "style" and child.text:
                safe_css = _sanitize_css(child.text)
                if safe_css != child.text:
                    child.text = safe_css
                    diagnostics.append(f"Removed unsafe CSS directives from {context}.")
    visit(root)


def validate_epub_archive(zf: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    """Validate ZIP metadata before reading or decompressing EPUB members."""
    infos = zf.infolist()
    if len(infos) > MAX_MEMBERS:
        raise EPUBImportError("EPUB contains more than 100,000 ZIP members.")
    if any(info.flag_bits & 0x1 for info in infos):
        raise EPUBImportError("Encrypted ZIP members are not supported in EPUB.")
    if any(info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED} for info in infos):
        raise EPUBImportError("EPUB uses an unsupported ZIP compression method.")
    member_names = [info.filename for info in infos]
    if len(member_names) != len(set(member_names)):
        raise EPUBImportError("EPUB contains duplicate ZIP member names.")
    normalized_member_names = set()
    for member_name in member_names:
        normalized_name = member_name.rstrip('/')
        parts = normalized_name.split('/')
        if (not normalized_name or member_name.startswith('/') or '\\' in member_name
                or '\x00' in member_name or any(part in {'', '.', '..'} for part in parts)):
            raise EPUBImportError("EPUB contains an unsafe ZIP member path.")
        if normalized_name in normalized_member_names:
            raise EPUBImportError("EPUB contains colliding normalized ZIP member paths.")
        normalized_member_names.add(normalized_name)
    if sum(i.file_size for i in infos) > MAX_TOTAL_UNCOMPRESSED:
        raise EPUBImportError("EPUB exceeds the 512 MiB uncompressed safety limit.")
    if any(i.file_size > MAX_MEMBER for i in infos):
        raise EPUBImportError("EPUB contains a member larger than 128 MiB.")
    if any(
        info.file_size
        and (not info.compress_size or info.file_size / info.compress_size > MAX_EXPANSION_RATIO)
        for info in infos
    ):
        raise EPUBImportError(
            f"EPUB ZIP member exceeds the {MAX_EXPANSION_RATIO}:1 expansion-ratio limit."
        )
    return infos


def import_epub(path: Path) -> BookDocument:
    path = Path(path)
    try:
        with open_bounded_zip(path, MAX_ARCHIVE_SIZE) as zf:
            infos = validate_epub_archive(zf)
            names = set(i.filename for i in infos)
            mimetype_issue = None
            if not infos or infos[0].filename != 'mimetype':
                mimetype_issue = "EPUB mimetype member is missing or is not the first ZIP member."
            elif infos[0].compress_type != zipfile.ZIP_STORED:
                mimetype_issue = "EPUB mimetype member is compressed; it must be stored."
            elif zf.read('mimetype') != b'application/epub+zip':
                mimetype_issue = "EPUB mimetype member has an invalid value."
            if 'META-INF/container.xml' not in names:
                raise EPUBImportError("Missing META-INF/container.xml.")
            container = _parse_xml(zf.read('META-INF/container.xml'))
            rootfile = next((e for e in container.iter() if local_name(e.tag) == 'rootfile'), None)
            if rootfile is None or not rootfile.attrib.get('full-path'):
                raise EPUBImportError("container.xml does not identify an OPF package.")
            rootfile_path = unquote(rootfile.attrib['full-path'].split('#', 1)[0].split('?', 1)[0])
            if '\\' in rootfile_path or '\x00' in rootfile_path:
                raise EPUBImportError("Unsafe OPF path in container.xml.")
            opf_path = posixpath.normpath(rootfile_path)
            if opf_path.startswith('../') or opf_path.startswith('/'):
                raise EPUBImportError("Unsafe OPF path in container.xml.")
            opf = _parse_xml(zf.read(opf_path))
            font_encryption = _font_encryption(zf, names, opf)
            opf_dir = posixpath.dirname(opf_path)
            package_version = opf.attrib.get('version', '2.0')
            metadata_el = next((e for e in opf if local_name(e.tag) == 'metadata'), None)
            manifest_el = next((e for e in opf if local_name(e.tag) == 'manifest'), None)
            spine_el = next((e for e in opf if local_name(e.tag) == 'spine'), None)
            if manifest_el is None or spine_el is None:
                raise EPUBImportError("OPF is missing manifest or spine.")
            manifest_items = [e for e in manifest_el if local_name(e.tag) == 'item' and e.attrib.get('id')]
            manifest_ids = [e.attrib['id'] for e in manifest_items]
            if len(manifest_ids) != len(set(manifest_ids)):
                raise EPUBImportError("OPF manifest contains duplicate item IDs.")
            manifest = {}
            manifest_members = {}
            for item in manifest_items:
                href = item.attrib.get('href', '')
                if not href:
                    raise EPUBImportError("OPF manifest item has an empty href.")
                member = _safe_member(opf_dir, href)
                previous_id = manifest_members.get(member)
                if previous_id is not None:
                    raise EPUBImportError(
                        f"OPF manifest items {previous_id!r} and {item.attrib['id']!r} resolve to the same resource path.")
                manifest_members[member] = item.attrib['id']
                manifest[item.attrib['id']] = item
            doc = BookDocument(source_format='epub')
            if mimetype_issue:
                doc.diagnostics.append(mimetype_issue)
            doc.properties.update({'epub_version': package_version, 'opf_path': opf_path,
                                  'epub_package_attributes': dict(opf.attrib),
                                  'epub_spine_attributes': dict(spine_el.attrib),
                                  'epub_manifest': [], 'epub_metadata_xml': None,
                                  'epub_toc_id': spine_el.attrib.get('toc', ''),
                                  'epub_spine_items': []})
            legacy_cover_id = None
            if metadata_el is not None:
                doc.properties['epub_metadata_xml'] = from_element(metadata_el)
                doc.metadata.series, doc.metadata.series_index = read_epub_series(doc.properties['epub_metadata_xml'])
                doc.properties['epub_metadata_attributes'] = dict(metadata_el.attrib)
                for e in metadata_el.iter():
                    n = local_name(e.tag); value = ''.join(e.itertext()).strip()
                    if n == 'title' and value and not doc.metadata.title: doc.metadata.title = value
                    elif n == 'creator' and value: doc.metadata.authors.append(value)
                    elif n == 'language' and value and not doc.metadata.language: doc.metadata.language = value
                    elif n == 'identifier' and value: doc.metadata.identifiers.append(value)
                    elif n == 'subject' and value: doc.metadata.subjects.append(value)
                    elif n == 'description' and value and not doc.metadata.description: doc.metadata.description = value
                    elif n == 'publisher' and value and not doc.metadata.publisher: doc.metadata.publisher = value
                    elif n == 'date' and value and not doc.metadata.date: doc.metadata.date = value
                    elif n == 'rights' and value and not doc.metadata.rights: doc.metadata.rights = value
                    elif n == 'meta' and e.get('name', '').lower() == 'cover' and legacy_cover_id is None:
                        legacy_cover_id = e.get('content')
            cover_priority = 0
            for item_id, item in manifest.items():
                href = item.attrib.get('href', '')
                resource_key = unquote(href)
                media = item.attrib.get('media-type', 'application/octet-stream')
                member = _safe_member(opf_dir, href)
                if member not in names:
                    doc.diagnostics.append(f"Missing manifest resource: {href}")
                    continue
                doc.properties['epub_manifest'].append({'id': item_id, 'href': href, 'media_type': media,
                    'properties': item.attrib.get('properties', ''), 'fallback': item.attrib.get('fallback', '')})
                is_font = media.startswith("font/") or media in {
                    "application/vnd.ms-opentype", "application/font-woff", "application/font-sfnt",
                    "application/x-font-ttf", "application/x-font-opentype"}
                if member in font_encryption and not is_font:
                    raise EPUBImportError("EPUB obfuscation is only supported for font resources.")
                if media.startswith('image/') or is_font:
                    data = zf.read(member)
                    if member in font_encryption:
                        data = _deobfuscate_font(data, *font_encryption[member])
                    doc.resources[resource_key] = (media, data)
                    if media.startswith('image/'):
                        priority = 0
                        if 'cover-image' in item.get('properties', '').split():
                            priority = 3
                        elif item_id == legacy_cover_id:
                            priority = 2
                        elif item_id.lower() == 'cover':
                            priority = 1
                        if priority > cover_priority:
                            doc.cover_bytes, doc.cover_media_type = data, media
                            cover_priority = priority
            spine_items = [e for e in spine_el if local_name(e.tag) == 'itemref']
            spine_resource_ids = {e.attrib.get('idref', '') for e in spine_items}
            for spine_index, spine_item in enumerate(spine_items):
                idref = spine_item.attrib.get('idref')
                item = manifest.get(idref)
                if item is None:
                    doc.diagnostics.append(f"Spine references missing manifest id: {idref}")
                    continue
                member = _safe_member(opf_dir, item.attrib.get('href', ''))
                if member not in names:
                    continue
                try:
                    xhtml = _parse_xml(zf.read(member))
                except ET.ParseError as exc:
                    raise EPUBImportError(f"XHTML parse error in {member}: {exc}") from exc
                _sanitize_active_markup(xhtml, doc.diagnostics, member)
                body = next((e for e in xhtml.iter() if local_name(e.tag) == 'body'), None)
                if body is None:
                    doc.diagnostics.append(f"XHTML has no body: {member}")
                    continue
                # Normalize local image references to manifest hrefs so the
                # exporter can preserve resources and FB2 can re-embed them.
                content_href = unquote(item.attrib.get('href', '').split('#', 1)[0].split('?', 1)[0])
                content_dir = posixpath.dirname(content_href)
                href_to_id = {unquote(entry.attrib.get('href', '')).split('#', 1)[0].split('?', 1)[0]: entry.attrib.get('id', '') for entry in manifest.values()}
                for element in body.iter():
                    tag = local_name(element.tag)
                    if tag == 'img':
                        attribute = 'src' if element.attrib.get('src') else '{http://www.gribuser.ru/xml/fictionbook/2.0}href'
                    elif tag == 'a':
                        attribute = 'href'
                    else:
                        continue
                    source_ref = element.attrib.get(attribute, '')
                    if not source_ref or source_ref.startswith(('data:', 'http:', 'https:', '//', '#')):
                        continue
                    source_parts = source_ref.split('#', 1)
                    source_path = source_parts[0].split('?', 1)[0]
                    normalized = posixpath.normpath(posixpath.join(content_dir, unquote(source_path)))
                    resource_id = href_to_id.get(normalized)
                    if resource_id:
                        linked_media = manifest[resource_id].attrib.get('media-type', '')
                        # Keep relative XHTML spine links in their source form;
                        # the Markdown consolidator resolves them against each
                        # chapter's original directory later.
                        if (tag == 'a' and linked_media in {'application/xhtml+xml', 'text/html'}
                                and resource_id in spine_resource_ids):
                            continue
                        manifest_href = unquote(manifest[resource_id].attrib.get('href', normalized))
                        suffix = ('?' + source_ref.split('?', 1)[1].split('#', 1)[0]) if '?' in source_ref else ''
                        suffix += ('#' + source_parts[1]) if len(source_parts) > 1 else ''
                        element.set(attribute, manifest_href + suffix)
                # Preserve each XHTML spine resource as its own body in reading
                # order; also retain itemref flags so later exporters can honor
                # linear/non-linear reading order metadata.
                doc.bodies.append(from_element(body))
                spine_href = item.attrib.get('href', '')
                doc.properties.setdefault('epub_spine_files', []).append(spine_href)
                doc.properties['epub_spine_items'].append({
                    'index': spine_index, 'idref': idref, 'href': spine_href,
                    'itemref_attributes': dict(spine_item.attrib),
                    'manifest_properties': item.attrib.get('properties', ''),
                    'media_type': item.attrib.get('media-type', ''),
                })
            if not doc.bodies:
                raise EPUBImportError("EPUB spine has no readable XHTML content.")
            # Keep non-image manifest resources (stylesheets, fonts, SVG, etc.) for round-trip.
            for item_id, item in manifest.items():
                href = item.attrib.get('href', ''); resource_key = unquote(href); media = item.attrib.get('media-type', 'application/octet-stream')
                member = _safe_member(opf_dir, href)
                is_spine_document = item_id in spine_resource_ids
                excluded_package_resource = media in {'application/x-dtbncx+xml', 'application/oebps-package+xml'}
                if (member in names and resource_key not in doc.resources and not excluded_package_resource
                        and not (is_spine_document and media in {'application/xhtml+xml', 'text/html'})
                        and 'nav' not in item.attrib.get('properties', '').split()):
                    media_lower = media.lower()
                    if media_lower in {'application/javascript', 'text/javascript', 'application/ecmascript'}:
                        doc.diagnostics.append(f"Removed active script resource from EPUB: {resource_key}")
                        continue
                    data = zf.read(member)
                    if media_lower in {'image/svg+xml', 'application/svg+xml'}:
                        try:
                            svg_root = _parse_xml(data)
                            _sanitize_active_markup(svg_root, doc.diagnostics, resource_key)
                            data = ET.tostring(svg_root, encoding='utf-8', xml_declaration=True)
                        except ET.ParseError:
                            doc.diagnostics.append(f"Removed malformed SVG resource from EPUB: {resource_key}")
                            continue
                    elif media_lower == 'text/css':
                        css = data.decode('utf-8', errors='replace')
                        safe_css = _sanitize_css(css)
                        if safe_css != css:
                            doc.diagnostics.append(f"Removed unsafe CSS directives from EPUB resource: {resource_key}")
                            data = safe_css.encode('utf-8')
                    doc.resources[resource_key] = (media, data)
            # Apply a final pass to every retained resource. This is intentionally
            # redundant with the manifest loop above: it also covers resources
            # populated by future import paths and prevents active SVG/CSS from
            # slipping through an alternate resource-loading branch.
            for resource_key, (resource_media, resource_data) in list(doc.resources.items()):
                resource_type = resource_media.lower()
                if resource_type in {'image/svg+xml', 'application/svg+xml'}:
                    try:
                        svg_root = _parse_xml(resource_data)
                        _sanitize_active_markup(svg_root, doc.diagnostics, resource_key)
                        doc.resources[resource_key] = (
                            resource_media,
                            ET.tostring(svg_root, encoding='utf-8', xml_declaration=True),
                        )
                    except ET.ParseError:
                        doc.resources.pop(resource_key, None)
                        doc.diagnostics.append(f"Removed malformed SVG resource from EPUB: {resource_key}")
                elif resource_type == 'text/css':
                    css = resource_data.decode('utf-8', errors='replace')
                    safe_css = _sanitize_css(css)
                    if safe_css != css:
                        doc.resources[resource_key] = (resource_media, safe_css.encode('utf-8'))
                        doc.diagnostics.append(f"Removed unsafe CSS directives from EPUB resource: {resource_key}")
            # Preserve the source table of contents, including labels and
            # hierarchy that may not be represented by XHTML heading tags.
            toc_entries = []
            nav_item = next((item for item in manifest.values()
                             if 'nav' in item.attrib.get('properties', '').split()), None)
            if nav_item is not None:
                nav_href = nav_item.attrib.get('href', '')
                nav_member = _safe_member(opf_dir, nav_href)
                if nav_member in names:
                    nav_root = _parse_xml(zf.read(nav_member))
                    toc_nav = next((element for element in nav_root.iter()
                                    if local_name(element.tag) == 'nav'
                                    and 'toc' in element.attrib.get('{http://www.idpf.org/2007/ops}type', '').split()), None)
                    if toc_nav is not None:
                        nav_base = posixpath.dirname(nav_member)
                        def parse_nav_list(ol, level=1):
                            for li in (child for child in list(ol) if local_name(child.tag) == 'li'):
                                link = next((element for element in list(li)
                                             if local_name(element.tag) in {'a', 'span'}
                                             and (element.attrib.get('href') or local_name(element.tag) == 'span')), None)
                                if link is not None:
                                    href = link.attrib.get('href', '')
                                    if href:
                                        target = _safe_member(nav_base, href)
                                        relative = posixpath.relpath(target, opf_dir)
                                        fragment = unquote(href.split('#', 1)[1]) if '#' in href else ''
                                        if fragment:
                                            relative += '#' + fragment
                                        label = ''.join(link.itertext()).strip()
                                        if label:
                                            toc_entries.append({'href': relative, 'label': label, 'level': level})
                                nested = next((child for child in list(li) if local_name(child.tag) == 'ol'), None)
                                if nested is not None:
                                    parse_nav_list(nested, level + 1)
                        toc_list = next((element for element in toc_nav.iter()
                                         if local_name(element.tag) == 'ol'), None)
                        if toc_list is not None:
                            parse_nav_list(toc_list)
            if not toc_entries:
                ncx_id = spine_el.attrib.get('toc', '')
                ncx_item = manifest.get(ncx_id) if ncx_id else next(
                    (item for item in manifest.values()
                     if item.attrib.get('media-type') == 'application/x-dtbncx+xml'), None)
                if ncx_item is not None:
                    ncx_member = _safe_member(opf_dir, ncx_item.attrib.get('href', ''))
                    if ncx_member in names:
                        ncx_root = _parse_xml(zf.read(ncx_member))
                        nav_map = next((element for element in ncx_root.iter()
                                        if local_name(element.tag) == 'navMap'), None)
                        if nav_map is not None:
                            ncx_base = posixpath.dirname(ncx_member)
                            def parse_ncx_points(parent, level=1):
                                for point in (child for child in list(parent) if local_name(child.tag) == 'navPoint'):
                                    label_el = next((element for element in point.iter()
                                                     if local_name(element.tag) == 'text'), None)
                                    content_el = next((element for element in point.iter()
                                                       if local_name(element.tag) == 'content'), None)
                                    if label_el is not None and content_el is not None:
                                        href = content_el.attrib.get('src', '')
                                        if href:
                                            target = _safe_member(ncx_base, href)
                                            relative = posixpath.relpath(target, opf_dir)
                                            fragment = unquote(href.split('#', 1)[1]) if '#' in href else ''
                                            if fragment:
                                                relative += '#' + fragment
                                            label = ''.join(label_el.itertext()).strip()
                                            if label:
                                                toc_entries.append({'href': relative, 'label': label, 'level': level})
                                    parse_ncx_points(point, level + 1)
                            parse_ncx_points(nav_map)
            # Preserve EPUB 3 auxiliary navigation lists (landmarks and
            # page-list) separately from the table of contents. These are useful
            # navigation semantics even when they do not map to body headings.
            auxiliary_navigation = {'landmarks': [], 'page-list': []}
            # EPUB 2 package guide references are the predecessor of EPUB 3
            # landmarks. Normalize both into the shared auxiliary nav model.
            guide_entries = []
            guide_element = next((element for element in list(opf)
                                      if local_name(element.tag) == 'guide'), None)
            if guide_element is not None:
                for reference in (element for element in list(guide_element)
                                      if local_name(element.tag) == 'reference'):
                    href = reference.attrib.get('href', '')
                    if not href:
                        continue
                    target = _safe_member(opf_dir, href)
                    relative = posixpath.relpath(target, opf_dir)
                    fragment = unquote(href.split('#', 1)[1]) if '#' in href else ''
                    if fragment:
                        relative += '#' + fragment
                    entry_type = reference.attrib.get('type', '').strip()
                    title = reference.attrib.get('title', '').strip()
                    guide_entries.append({'href': relative, 'type': entry_type, 'title': title})
                    auxiliary_navigation['landmarks'].append({
                        'href': relative,
                        'label': title or entry_type,
                        'type': entry_type,
                    })
            # EPUB 2 NCX carries pagination in pageList/pageTarget rather than
            # an EPUB 3 Navigation Document. Preserve these entries for EPUB2
            # round trips and when exporting to EPUB3.
            if nav_item is None:
                ncx_id = spine_el.attrib.get('toc', '')
                ncx_item = manifest.get(ncx_id) if ncx_id else next(
                    (item for item in manifest.values()
                     if item.attrib.get('media-type') == 'application/x-dtbncx+xml'), None)
                if ncx_item is not None:
                    ncx_member = _safe_member(opf_dir, ncx_item.attrib.get('href', ''))
                    if ncx_member in names:
                        ncx_root = _parse_xml(zf.read(ncx_member))
                        ncx_base = posixpath.dirname(ncx_member)
                        page_list = next((element for element in ncx_root.iter()
                                          if local_name(element.tag) == 'pageList'), None)
                        if page_list is not None:
                            for page_target in (element for element in page_list.iter()
                                                if local_name(element.tag) == 'pageTarget'):
                                label_element = next((element for element in page_target.iter()
                                                      if local_name(element.tag) == 'text'), None)
                                content_element = next((element for element in page_target.iter()
                                                        if local_name(element.tag) == 'content'), None)
                                if label_element is None or content_element is None:
                                    continue
                                href = content_element.attrib.get('src', '')
                                if not href:
                                    continue
                                target = _safe_member(ncx_base, href)
                                relative = posixpath.relpath(target, opf_dir)
                                fragment = unquote(href.split('#', 1)[1]) if '#' in href else ''
                                if fragment:
                                    relative += '#' + fragment
                                label = ''.join(label_element.itertext()).strip()
                                if label:
                                    auxiliary_navigation['page-list'].append({
                                        'href': relative,
                                        'label': label,
                                        'type': page_target.attrib.get('type', 'normal'),
                                    })
            if nav_item is not None and nav_member in names:
                nav_base = posixpath.dirname(nav_member)
                for nav_type in auxiliary_navigation:
                    nav_element = next((element for element in nav_root.iter()
                                        if local_name(element.tag) == 'nav'
                                        and nav_type in element.attrib.get(
                                            '{http://www.idpf.org/2007/ops}type', '').split()), None)
                    if nav_element is None:
                        continue
                    nav_list = next((element for element in nav_element.iter()
                                     if local_name(element.tag) == 'ol'), None)
                    if nav_list is None:
                        continue
                    def parse_auxiliary_list(parent):
                        for list_item in (child for child in list(parent) if local_name(child.tag) == 'li'):
                            link = next((child for child in list(list_item)
                                         if local_name(child.tag) == 'a' and child.attrib.get('href')), None)
                            if link is not None:
                                href = link.attrib.get('href', '')
                                target = _safe_member(nav_base, href)
                                relative = posixpath.relpath(target, opf_dir)
                                fragment = unquote(href.split('#', 1)[1]) if '#' in href else ''
                                if fragment:
                                    relative += '#' + fragment
                                label = ''.join(link.itertext()).strip()
                                if label:
                                    auxiliary_navigation[nav_type].append({
                                        'href': relative,
                                        'label': label,
                                        'type': link.attrib.get(
                                            '{http://www.idpf.org/2007/ops}type', ''),
                                    })
                            nested_list = next((child for child in list(list_item)
                                                if local_name(child.tag) == 'ol'), None)
                            if nested_list is not None:
                                parse_auxiliary_list(nested_list)
                    parse_auxiliary_list(nav_list)
            doc.properties['epub_nav_aux_entries'] = auxiliary_navigation
            doc.properties['epub_guide_entries'] = guide_entries
            doc.properties['epub_toc_entries'] = toc_entries
            doc.properties['epub_uid'] = opf.attrib.get('unique-identifier', '')
            doc.properties['epub_dir'] = opf_dir
            return doc
    except EPUBImportError:
        raise
    except ArchiveSizeError as exc:
        raise EPUBImportError(f"Invalid EPUB: {exc}") from exc
    except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        raise EPUBImportError(f"Invalid or unreadable EPUB: {exc}") from exc
