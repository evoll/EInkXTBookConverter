"""Native EPUB 2/3 importer (ZIP + OPF + XHTML; no Calibre dependency)."""
from __future__ import annotations
import posixpath
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote
from ..book_model import BookDocument
from ..xml_nodes import from_element, local_name

class EPUBImportError(ValueError):
    pass

MAX_TOTAL_UNCOMPRESSED = 512 * 1024 * 1024
MAX_MEMBER = 128 *  1024 * 1024

def _safe_member(base: str, href: str) -> str:
    href = unquote(href.split('#', 1)[0].split('?', 1)[0])
    joined = posixpath.normpath(posixpath.join(base, href))
    if joined.startswith('../') or joined == '..' or joined.startswith('/'):
        raise EPUBImportError(f"Unsafe path in EPUB: {href}")
    return joined

def _text(parent: ET.Element, name: str) -> str:
    el = next((x for x in parent.iter() if local_name(x.tag) == name), None)
    return ''.join(el.itertext()).strip() if el is not None else ''

def import_epub(path: Path) -> BookDocument:
    path = Path(path)
    try:
        with zipfile.ZipFile(path) as zf:
            infos = zf.infolist()
            if sum(i.file_size for i in infos) > MAX_TOTAL_UNCOMPRESSED:
                raise EPUBImportError("EPUB exceeds the 512 MiB uncompressed safety limit.")
            if any(i.file_size > MAX_MEMBER for i in infos):
                raise EPUBImportError("EPUB contains a member larger than 128 MiB.")
            names = set(i.filename for i in infos)
            if 'META-INF/container.xml' not in names:
                raise EPUBImportError("Missing META-INF/container.xml.")
            container = ET.fromstring(zf.read('META-INF/container.xml'))
            rootfile = next((e for e in container.iter() if local_name(e.tag) == 'rootfile'), None)
            if rootfile is None or not rootfile.attrib.get('full-path'):
                raise EPUBImportError("container.xml does not identify an OPF package.")
            opf_path = posixpath.normpath(rootfile.attrib['full-path'])
            if opf_path.startswith('../') or opf_path.startswith('/'):
                raise EPUBImportError("Unsafe OPF path in container.xml.")
            opf = ET.fromstring(zf.read(opf_path))
            opf_dir = posixpath.dirname(opf_path)
            package_version = opf.attrib.get('version', '2.0')
            metadata_el = next((e for e in opf if local_name(e.tag) == 'metadata'), None)
            manifest_el = next((e for e in opf if local_name(e.tag) == 'manifest'), None)
            spine_el = next((e for e in opf if local_name(e.tag) == 'spine'), None)
            if manifest_el is None or spine_el is None:
                raise EPUBImportError("OPF is missing manifest or spine.")
            manifest = {e.attrib.get('id'): e for e in manifest_el if local_name(e.tag) == 'item' and e.attrib.get('id')}
            doc = BookDocument(source_format='epub')
            doc.properties.update({'epub_version': package_version, 'opf_path': opf_path,
                                  'epub_package_attributes': dict(opf.attrib),
                                  'epub_spine_attributes': dict(spine_el.attrib),
                                  'epub_manifest': [], 'epub_metadata_xml': None,
                                  'epub_toc_id': spine_el.attrib.get('toc', ''),
                                  'epub_spine_items': []})
            if metadata_el is not None:
                doc.properties['epub_metadata_xml'] = from_element(metadata_el)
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
                if media.startswith('image/') or media in {'font/ttf','font/otf','application/vnd.ms-opentype','application/font-woff','font/woff','font/woff2'}:
                    data = zf.read(member)
                    doc.resources[resource_key] = (media, data)
                    if 'cover-image' in item.attrib.get('properties', '') or item_id.lower() == 'cover':
                        doc.cover_bytes, doc.cover_media_type = data, media
            spine_items = [e for e in spine_el if local_name(e.tag) == 'itemref']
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
                    xhtml = ET.fromstring(zf.read(member))
                except ET.ParseError as exc:
                    raise EPUBImportError(f"XHTML parse error in {member}: {exc}") from exc
                body = next((e for e in xhtml.iter() if local_name(e.tag) == 'body'), None)
                if body is None:
                    doc.diagnostics.append(f"XHTML has no body: {member}")
                    continue
                # Normalize local image references to manifest hrefs so the
                # exporter can preserve resources and FB2 can re-embed them.
                content_href = item.attrib.get('href', '')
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
                        if tag == 'a' and linked_media in {'application/xhtml+xml', 'text/html'}:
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
                if member in names and resource_key not in doc.resources and media not in {'application/xhtml+xml', 'text/html', 'application/x-dtbncx+xml', 'application/oebps-package+xml'} and 'nav' not in item.attrib.get('properties', '').split():
                    doc.resources[resource_key] = (media, zf.read(member))
            doc.properties['epub_uid'] = opf.attrib.get('unique-identifier', '')
            doc.properties['epub_dir'] = opf_dir
            return doc
    except EPUBImportError:
        raise
    except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError) as exc:
        raise EPUBImportError(f"Invalid or unreadable EPUB: {exc}") from exc
