"""Native EPUB 3/2 exporter. Builds a standards-based EPUB ZIP package."""
from __future__ import annotations
import posixpath
import re
import uuid
from datetime import datetime, timezone
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from urllib.parse import quote, unquote
from ..book_model import BookDocument, ContentNode
from ..engine.metadata_edit import read_epub_series
from ..xml_nodes import from_element, to_element, local_name

CONTAINER_NS = 'urn:oasis:names:tc:opendocument:xmlns:container'
OPF_NS = 'http://www.idpf.org/2007/opf'
DC_NS = 'http://purl.org/dc/elements/1.1/'
XHTML_NS = 'http://www.w3.org/1999/xhtml'
NCX_NS = 'http://www.daisy.org/z3986/2005/ncx/'
ET.register_namespace('', OPF_NS); ET.register_namespace('dc', DC_NS); ET.register_namespace('xhtml', XHTML_NS); ET.register_namespace('epub', 'http://www.idpf.org/2007/ops')

def _safe_name(name: str, fallback: str) -> str:
    name = posixpath.basename(name.replace('\\', '/'))
    name = re.sub(r'[^\w. -]+', '_', name, flags=re.UNICODE).strip(' .')
    return name or fallback

def _node_to_xhtml(node: ContentNode, resource_map: dict[str, str] | None = None,
                    chapter_link_map: dict[str, str] | None = None, current_chapter: str | None = None,
                    source_link_map: dict[str, str] | None = None,
                    source_chapter_href: str | None = None) -> ET.Element:
    lname = local_name(node.tag)
    tag_map = {
        'title': 'div', 'subtitle': 'div', 'emphasis': 'em', 'strikethrough': 'del',
        'empty-line': 'p', 'image': 'img', 'poem': 'blockquote', 'stanza': 'div',
        'v': 'p', 'text-author': 'p', 'date': 'p', 'code': 'code',
    }
    tag = tag_map.get(lname, lname)
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9._-]*', tag):
        tag = 'div'
    attrs = {}
    if lname in {'title', 'subtitle', 'empty-line', 'image', 'emphasis', 'strikethrough', 'poem', 'stanza', 'v', 'text-author', 'date'}:
        attrs['data-einkxt-fb2-tag'] = lname
    if lname in {'title', 'subtitle'}:
        attrs['class'] = 'fb2-title' if lname == 'title' else 'fb2-subtitle'
    alert_type = node.attributes.get('data-gfm-alert', '').lower() if lname == 'blockquote' else ''
    if alert_type in {'note', 'tip', 'important', 'warning', 'caution'}:
        attrs['class'] = 'markdown-alert markdown-alert-' + alert_type
    for key, value in node.attributes.items():
        # Preserve expanded XML names. In particular, EPUB's `type` is an
        # attribute in the OPS namespace, not an unqualified XHTML `type`.
        if key.startswith('{'):
            namespace, attr_name = key[1:].split('}', 1)
            k = f'{{{namespace}}}{attr_name}'
        else:
            k = key
        if k == 'epub:type':
            k = '{http://www.idpf.org/2007/ops}type'
        if k.lower().startswith('on') or k in {'xmlns', 'xmlns:fb'}:
            continue
        if lname == 'image' and k == 'href':
            k = 'src'
        if k in {'src', 'href'} and resource_map:
            # Local Markdown assets and imported EPUB manifest resources can be
            # referenced by either image src or ordinary download href. Resolve
            # only the path component and preserve query/fragment suffixes.
            try:
                parsed_value = urlsplit(value)
            except ValueError:
                continue
            resource_path = parsed_value.path
            if resource_path in resource_map:
                value = resource_map[resource_path]
                if parsed_value.query:
                    value += '?' + parsed_value.query
                if parsed_value.fragment:
                    value += '#' + parsed_value.fragment
            elif not parsed_value.path and parsed_value.fragment in resource_map:
                # FB2 binary IDs are represented as #id in the common model.
                value = resource_map[parsed_value.fragment]
                if parsed_value.query:
                    value += '?' + parsed_value.query
        if k == 'href' and value.startswith('#'):
            fragment = value[1:]
            # Resource references (e.g. FB2 image IDs) take precedence over
            # document fragments. Otherwise route cross-spine links to the
            # XHTML file containing the target ID.
            if resource_map and fragment in resource_map:
                value = resource_map[fragment]
            elif chapter_link_map and fragment in chapter_link_map:
                target_chapter = chapter_link_map[fragment]
                if current_chapter and target_chapter != current_chapter:
                    value = posixpath.basename(target_chapter) + '#' + fragment
        elif k == 'href' and source_link_map and source_chapter_href:
            try:
                parsed_link = urlsplit(value)
            except ValueError:
                continue
            if not parsed_link.scheme and not parsed_link.netloc and not value.startswith('//'):
                source_path = unquote(parsed_link.path)
                target_source = posixpath.normpath(posixpath.join(
                    posixpath.dirname(unquote(source_chapter_href)), source_path))
                target_chapter = source_link_map.get(target_source)
                if target_chapter:
                    output_dir = posixpath.dirname(current_chapter or '')
                    relative_target = posixpath.relpath(target_chapter, output_dir or '.')
                    value = quote(relative_target, safe='/._-')
                    if parsed_link.query:
                        value += '?' + parsed_link.query
                    if parsed_link.fragment:
                        value += '#' + parsed_link.fragment
        attrs[k] = value
    el = ET.Element(f'{{{XHTML_NS}}}{tag}', attrs)
    el.text, el.tail = node.text, node.tail
    children = node.children
    for child in children:
        el.append(_node_to_xhtml(child, resource_map, chapter_link_map, current_chapter,
                                   source_link_map, source_chapter_href))
    return el

def _write_xhtml(book: BookDocument, version: str, resource_map: dict[str, str] | None = None, *,
                 body_indices: list[int] | None = None, stylesheet_href: str = '../styles/book.css',
                 chapter_link_map: dict[str, str] | None = None, current_chapter: str | None = None,
                 source_link_map: dict[str, str] | None = None,
                 source_chapter_href: str | None = None) -> bytes:
    html = ET.Element(f'{{{XHTML_NS}}}html', {'{http://www.w3.org/XML/1998/namespace}lang': book.metadata.language or 'en'})
    head = ET.SubElement(html, f'{{{XHTML_NS}}}head')
    ET.SubElement(head, f'{{{XHTML_NS}}}title').text = book.metadata.title or 'Book'
    if version == '2.0':
        ET.SubElement(head, f'{{{XHTML_NS}}}meta', {
            'http-equiv': 'Content-Type',
            'content': 'application/xhtml+xml; charset=utf-8',
        })
    else:
        ET.SubElement(head, f'{{{XHTML_NS}}}meta', {'charset': 'utf-8'})
    ET.SubElement(head, f'{{{XHTML_NS}}}link', {'rel':'stylesheet', 'type':'text/css', 'href':stylesheet_href})
    body = ET.SubElement(html, f'{{{XHTML_NS}}}body')
    selected = body_indices if body_indices is not None else list(range(len(book.bodies)))
    for body_index in selected:
        if body_index < 0 or body_index >= len(book.bodies):
            continue
        source_body = book.bodies[body_index]
        # XML/XHTML mixed content is ordered: body.text precedes the first
        # child. Wrap meaningful direct body text in a paragraph before emitting
        # child nodes; appending it afterward silently reordered book content.
        if source_body.text and source_body.text.strip():
            p = ET.SubElement(body, f'{{{XHTML_NS}}}p'); p.text = source_body.text
        for child in source_body.children:
            body.append(_node_to_xhtml(child, resource_map, chapter_link_map, current_chapter,
                                       source_link_map, source_chapter_href))
    return ET.tostring(html, encoding='utf-8', xml_declaration=True)


def _kepub_text_chunks(text: str, max_chunk_chars: int = 500) -> list[str]:
    """Split text into Kobo reading-location chunks without dropping whitespace."""
    if not text:
        return []
    sentences = re.split(r'(?<=[.!?…])(?=\s)', text)
    chunks = []
    for sentence in sentences:
        remaining = sentence
        while len(remaining) > max_chunk_chars:
            cut = remaining.rfind(' ', 0, max_chunk_chars + 1)
            if cut <= 0:
                cut = max_chunk_chars
            chunks.append(remaining[:cut])
            remaining = remaining[cut:]
        if remaining:
            chunks.append(remaining)
    return chunks


def _inject_kepub_spans(root: ET.Element, chapter_number: int) -> None:
    """Add Kobo reading-location spans while preserving XHTML mixed-content order."""
    body = next((element for element in root.iter()
                 if local_name(element.tag) == 'body'), None)
    if body is None:
        return
    existing_ids = [
        int(match.group(1))
        for element in body.iter()
        for match in [re.fullmatch(r'kobo\.\d+\.(\d+)', element.attrib.get('id', ''))]
        if match
    ]
    counter = max(existing_ids, default=0)

    def is_existing_span(element: ET.Element) -> bool:
        return 'koboSpan' in element.attrib.get('class', '').split()

    def add_spans(parent: ET.Element, text: str, insertion_index: int) -> int:
        nonlocal counter
        for chunk in _kepub_text_chunks(text):
            counter += 1
            span = ET.Element(f'{{{XHTML_NS}}}span', {
                'class': 'koboSpan',
                'id': f'kobo.{chapter_number}.{counter}',
            })
            span.text = chunk
            parent.insert(insertion_index, span)
            insertion_index += 1
        return insertion_index

    def visit(element: ET.Element) -> None:
        if is_existing_span(element):
            return
        original_children = list(element)
        if element.text:
            text = element.text
            element.text = None
            add_spans(element, text, 0)
        for child in original_children:
            tail = child.tail
            if tail:
                child.tail = None
                insertion_index = list(element).index(child) + 1
                add_spans(element, tail, insertion_index)
            if local_name(child.tag).lower() not in {'pre', 'code', 'script', 'style'}:
                visit(child)

    for child in list(body):
        if local_name(child.tag).lower() not in {'pre', 'code', 'script', 'style'}:
            visit(child)

def export_epub(book: BookDocument, path: Path, *, version: str | None = None, compression: str = "standard") -> None:
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    kepub_mode = path.name.lower().endswith('.kepub.epub') or path.suffix.lower() == '.kepub'
    if version is None:
        version = '2.0' if path.suffix.lower() == '.epub2' else '3.0'
    if kepub_mode and version != '3.0':
        raise ValueError('KEPUB output requires EPUB 3.0.')
    if version not in {'2.0', '3.0'}:
        raise ValueError('EPUB version must be 2.0 or 3.0')
    compression_levels = {'fast': 1, 'standard': 6, 'maximum': 9}
    if compression not in compression_levels:
        raise ValueError('EPUB compression must be fast, standard or maximum')
    compression_level = compression_levels[compression]
    source_metadata_node = book.properties.get('epub_metadata_xml')
    source_uid_id = book.properties.get('epub_uid', '')
    source_uid_value = ''
    if source_metadata_node is not None and source_uid_id:
        source_metadata_element = to_element(source_metadata_node)
        source_uid_element = next((child for child in list(source_metadata_element)
                                   if local_name(child.tag) == 'identifier'
                                   and child.attrib.get('id') == source_uid_id), None)
        if source_uid_element is not None:
            source_uid_value = ''.join(source_uid_element.itertext()).strip()
    uid = source_uid_value or (book.metadata.identifiers[0] if book.metadata.identifiers else f'urn:uuid:{uuid.uuid4()}')
    uid_id = source_uid_id if source_uid_value else 'book-id'
    output_identifiers = list(book.metadata.identifiers)
    if uid in output_identifiers:
        uid_index = output_identifiers.index(uid)
        output_identifiers = [uid] + output_identifiers[:uid_index] + output_identifiers[uid_index + 1:]
    else:
        output_identifiers = [uid] + output_identifiers
    title = book.metadata.title or path.stem
    package_attrs = dict(book.properties.get('epub_package_attributes', {}))
    if version == '2.0':
        package_attrs.pop('prefix', None)  # EPUB 3 package extension declaration.
    # Retain package-level EPUB extensions (prefixes, rendition metadata, etc.)
    # while regenerating the structural attributes controlled by this exporter.
    package_attrs.update({'version': version, 'unique-identifier': uid_id})
    package_lang_attr = '{http://www.w3.org/XML/1998/namespace}lang'
    if version == '2.0':
        # The EPUB 2 OPF schema does not allow xml:lang on the package element.
        package_attrs.pop(package_lang_attr, None)
    else:
        package_attrs[package_lang_attr] = book.metadata.language or 'en'
    opf = ET.Element(f'{{{OPF_NS}}}package', package_attrs)
    metadata = ET.SubElement(opf, f'{{{OPF_NS}}}metadata',
                            dict(book.properties.get('epub_metadata_attributes', {})))
    core_nodes = {}
    identifier_node = ET.SubElement(metadata, f'{{{DC_NS}}}identifier', {'id':uid_id})
    identifier_node.text = uid
    core_nodes.setdefault('identifier', []).append(identifier_node)
    for identifier in output_identifiers[1:]:
        core_nodes.setdefault('identifier', []).append(ET.SubElement(metadata, f'{{{DC_NS}}}identifier'))
        core_nodes['identifier'][-1].text = identifier
    title_node = ET.SubElement(metadata, f'{{{DC_NS}}}title')
    title_node.text = title
    core_nodes.setdefault('title', []).append(title_node)
    language_node = ET.SubElement(metadata, f'{{{DC_NS}}}language')
    language_node.text = book.metadata.language or 'en'
    core_nodes.setdefault('language', []).append(language_node)
    for author in book.metadata.authors:
        core_nodes.setdefault('creator', []).append(ET.SubElement(metadata, f'{{{DC_NS}}}creator'))
        core_nodes['creator'][-1].text = author
    for field_name, field_value in (('description', book.metadata.description), ('publisher', book.metadata.publisher), ('date', book.metadata.date), ('rights', book.metadata.rights)):
        if field_value:
            core_nodes.setdefault(field_name, []).append(ET.SubElement(metadata, f'{{{DC_NS}}}{field_name}'))
            core_nodes[field_name][-1].text = field_value
    for subject in book.metadata.subjects:
        core_nodes.setdefault('subject', []).append(ET.SubElement(metadata, f'{{{DC_NS}}}subject'))
        core_nodes['subject'][-1].text = subject
    # Preserve source core-element IDs as well as non-core metadata. IDs are
    # referenced by EPUB 3 refinements (creator roles, collection metadata,
    # accessibility properties), so dropping them would leave dangling refs.
    source_metadata = book.properties.get('epub_metadata_xml')
    if source_metadata is not None:
        source_el = to_element(source_metadata)
        source_core_counts = {}
        mapped_identifier_nodes = set()
        for child in list(source_el):
            child_name = local_name(child.tag)
            child_namespace = child.tag.split('}', 1)[0][1:] if child.tag.startswith('{') else ''
            if child_namespace == DC_NS and child_name in {"title", "creator", "language", "identifier", "description", "publisher", "date", "subject", "rights"}:
                source_core_counts[child_name] = source_core_counts.get(child_name, 0) + 1
                targets = core_nodes.get(child_name, [])
                if child_name == 'identifier':
                    source_value = ''.join(child.itertext()).strip()
                    if child.attrib.get('id') == source_uid_id and targets:
                        target = targets[0]
                    else:
                        target = next((node for node in targets
                                      if node.text == source_value and node not in mapped_identifier_nodes), None)
                    if target is not None:
                        target.attrib.update(child.attrib)
                        mapped_identifier_nodes.add(target)
                    else:
                        metadata.append(child)
                    continue
                index = source_core_counts[child_name] - 1
                if index < len(targets):
                    targets[index].attrib.update(child.attrib)
                else:
                    # Preserve source metadata entries not represented by the
                    # normalized model (for example repeated creators).
                    metadata.append(child)
                continue
            if version == '3.0' and child_name == 'meta' and child.attrib.get('property') == 'dcterms:modified':
                continue  # Emit one fresh EPUB 3 modified timestamp below.
            if child_name == 'meta' and child.get('name', '').lower() == 'cover':
                continue  # The manifest resource ID is regenerated below.
            if version == '2.0' and child_name == 'meta' and ('property' in child.attrib or 'refines' in child.attrib):
                continue  # EPUB 3 refinement syntax is not valid in an EPUB 2 package.
            metadata.append(child)
    if book.metadata.series and not read_epub_series(from_element(metadata))[0]:
        if version == '2.0':
            ET.SubElement(metadata, f'{{{OPF_NS}}}meta',
                          {'name': 'calibre:series', 'content': book.metadata.series})
            if book.metadata.series_index:
                ET.SubElement(metadata, f'{{{OPF_NS}}}meta',
                              {'name': 'calibre:series_index', 'content': book.metadata.series_index})
        else:
            ids = {node.get('id') for node in metadata.iter()}
            collection_id = 'einkxt-series'
            index = 2
            while collection_id in ids:
                collection_id = f'einkxt-series-{index}'
                index += 1
            ET.SubElement(metadata, f'{{{OPF_NS}}}meta',
                          {'id': collection_id, 'property': 'belongs-to-collection'}).text = book.metadata.series
            refines = '#' + collection_id
            ET.SubElement(metadata, f'{{{OPF_NS}}}meta',
                          {'refines': refines, 'property': 'collection-type'}).text = 'series'
            if book.metadata.series_index:
                ET.SubElement(metadata, f'{{{OPF_NS}}}meta',
                              {'refines': refines, 'property': 'group-position'}).text = book.metadata.series_index
    if version == '3.0':
        ET.SubElement(metadata, f'{{{OPF_NS}}}meta', {'property':'dcterms:modified'}).text = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    manifest = ET.SubElement(opf, f'{{{OPF_NS}}}manifest')
    spine_attrs = dict(book.properties.get('epub_spine_attributes', {}))
    spine_attrs.pop('toc', None)  # EPUB 2 NCX is regenerated with a new manifest ID.
    spine = ET.SubElement(opf, f'{{{OPF_NS}}}spine', spine_attrs)
    chapter_files = []
    source_spine = book.properties.get('epub_spine_items', [])
    source_spine_files = book.properties.get('epub_spine_files', [])
    for body_index in range(max(1, len(book.bodies))):
        content_id = f'content-{body_index + 1}'
        chapter_href = f'text/chapter-{body_index + 1:04d}.xhtml'
        chapter_files.append((content_id, chapter_href, body_index))
        manifest_attrs = {'id': content_id, 'href': chapter_href, 'media-type': 'application/xhtml+xml'}
        if version == '3.0' and body_index < len(source_spine):
            source_properties = source_spine[body_index].get('manifest_properties', '')
            if source_properties:
                manifest_attrs['properties'] = source_properties
        ET.SubElement(manifest, f'{{{OPF_NS}}}item', manifest_attrs)
        itemref_attrs = {}
        if body_index < len(source_spine):
            itemref_attrs = dict(source_spine[body_index].get('itemref_attributes', {}))
        itemref_attrs.pop('idref', None)
        itemref_attrs['idref'] = content_id
        ET.SubElement(spine, f'{{{OPF_NS}}}itemref', itemref_attrs)
    # Resource hrefs are kept when safe and unique; paths are stored beneath OEBPS.
    resource_entries = []
    resource_map = {}
    source_manifest = book.properties.get('epub_manifest', [])
    source_item_by_href = {unquote(item.get('href', '')): item for item in source_manifest}
    source_id_to_new = {}
    for body_index, spine_item in enumerate(source_spine):
        source_id = spine_item.get('idref', '')
        if source_id and body_index < len(chapter_files):
            source_id_to_new[source_id] = chapter_files[body_index][0]
    for index, href in enumerate(book.resources, 1):
        source_item = source_item_by_href.get(href)
        if source_item and source_item.get('id'):
            source_id_to_new[source_item['id']] = f'res{index}'
    used = {'nav.xhtml', 'toc.ncx', 'styles/book.css'} | {href for _cid, href, _index in chapter_files}
    cover_id = None
    for index, (href, (media, data)) in enumerate(book.resources.items(), 1):
        clean = href.replace('\\', '/')
        clean = posixpath.normpath(clean)
        if clean.startswith('./'):
            clean = clean[2:]
        if clean in {'', '.', '..'} or clean.startswith('../') or clean.startswith('/') or clean in used:
            clean = f'resources/{index}_{_safe_name(clean, "resource.bin")}'
        used.add(clean)
        resource_entries.append((clean, media, data, f'res{index}'))
        encoded_clean = quote(clean, safe='/._-')
        resource_map[href] = '../' + encoded_clean
        resource_map[href.lstrip('#')] = '../' + encoded_clean
        attrs = {'id':f'res{index}', 'href':encoded_clean, 'media-type':media}
        is_cover = cover_id is None and book.cover_bytes is data and media.startswith('image/')
        if is_cover:
            cover_id = attrs['id']
        source_item = source_item_by_href.get(href)
        if source_item and version == '3.0':
            properties = [token for token in source_item.get('properties', '').split()
                          if token not in {'nav', 'cover-image'}]
            if is_cover:
                properties.append('cover-image')
            if properties:
                attrs['properties'] = ' '.join(properties)
        elif is_cover and version == '3.0':
            attrs['properties'] = 'cover-image'
        if source_item:
            fallback = source_item.get('fallback', '')
            mapped_fallback = source_id_to_new.get(fallback)
            if mapped_fallback:
                attrs['fallback'] = mapped_fallback
        ET.SubElement(manifest, f'{{{OPF_NS}}}item', attrs)
    if cover_id is None and book.cover_bytes and (book.cover_media_type or '').startswith('image/'):
        media = book.cover_media_type
        suffix = {'image/jpeg': 'jpg', 'image/png': 'png', 'image/gif': 'gif',
                  'image/svg+xml': 'svg', 'image/webp': 'webp'}.get(media, 'bin')
        cover_href = f'images/cover.{suffix}'
        index = 2
        while cover_href in used:
            cover_href = f'images/cover-{index}.{suffix}'
            index += 1
        cover_id = f'res{len(resource_entries) + 1}'
        resource_entries.append((cover_href, media, book.cover_bytes, cover_id))
        attrs = {'id': cover_id, 'href': cover_href, 'media-type': media}
        if version == '3.0':
            attrs['properties'] = 'cover-image'
        ET.SubElement(manifest, f'{{{OPF_NS}}}item', attrs)
    if version == '2.0' and cover_id:
        ET.SubElement(metadata, f'{{{OPF_NS}}}meta', {'name': 'cover', 'content': cover_id})
    if version == '3.0':
        nav = ET.SubElement(manifest, f'{{{OPF_NS}}}item', {'id':'nav', 'href':'nav.xhtml', 'media-type':'application/xhtml+xml', 'properties':'nav'})
    else:
        ET.SubElement(manifest, f'{{{OPF_NS}}}item', {'id':'ncx', 'href':'toc.ncx', 'media-type':'application/x-dtbncx+xml'})
        spine.set('toc', 'ncx')
    css = b'body { margin: 5%; line-height: 1.4; } p { text-indent: 1.2em; margin: 0.35em 0; } h1, h2, h3, h4, h5, h6 { text-align: center; page-break-after: avoid; } .fb2-title, .fb2-subtitle { text-align: center; margin: 1.25em 0; } .fb2-title p, .fb2-subtitle p { text-indent: 0; margin: 0.25em 0; } p[data-einkxt-fb2-tag=empty-line] { text-indent: 0; min-height: 1em; margin: 0; } img { max-width: 100%; height: auto; } blockquote.markdown-alert { margin: 0.8em 0; padding: 0.2em 0.8em; border-left: 0.25em solid currentColor; } blockquote.markdown-alert p { text-indent: 0; }'
    ET.SubElement(manifest, f'{{{OPF_NS}}}item', {'id':'css', 'href':'styles/book.css', 'media-type':'text/css'})
    # Map every preserved element ID to the XHTML document that will contain
    # it. This is essential when chapter splitting turns formerly local links
    # into cross-document links.
    chapter_link_map: dict[str, str] = {}
    for _content_id, chapter_href, body_index in chapter_files:
        if body_index >= len(book.bodies):
            continue
        def walk_content(node):
            yield node
            for child in node.children:
                yield from walk_content(child)
        for node in walk_content(book.bodies[body_index]):
            for key, value in node.attributes.items():
                local_key = key.rsplit('}', 1)[-1].split(':')[-1]
                if local_key == 'id' and value:
                    chapter_link_map.setdefault(value, chapter_href)
    xroots = []
    source_link_map = {}
    for body_index, source_href in enumerate(source_spine_files):
        if body_index < len(chapter_files):
            source_key = posixpath.normpath(unquote(source_href.split('#', 1)[0].split('?', 1)[0]))
            source_link_map.setdefault(source_key, chapter_files[body_index][1])
    for _content_id, chapter_href, body_index in chapter_files:
        source_chapter_href = source_spine_files[body_index] if body_index < len(source_spine_files) else None
        xroot = ET.fromstring(_write_xhtml(book, version, resource_map, body_indices=[body_index],
                                          chapter_link_map=chapter_link_map, current_chapter=chapter_href,
                                          source_link_map=source_link_map,
                                          source_chapter_href=source_chapter_href))
        if kepub_mode:
            _inject_kepub_spans(xroot, body_index + 1)
        xroots.append((chapter_href, xroot))
    # Add preserved stylesheets to each content document, relative to OEBPS/text.
    for _chapter_href, xroot in xroots:
        xhead = next((e for e in xroot if local_name(e.tag) == 'head'), None)
        if xhead is not None:
            for href, media, _data, _rid in resource_entries:
                if media == 'text/css' and href != 'styles/book.css':
                    ET.SubElement(xhead, f'{{{XHTML_NS}}}link', {'rel':'stylesheet','type':'text/css','href':'../' + quote(href, safe='/._-')})
    toc_entries = []
    heading_counter = 0
    for chapter_href, xroot in xroots:
        parent_map = {child: parent for parent in xroot.iter() for child in parent}
        for heading in xroot.iter():
            is_fb2_title = heading.attrib.get('data-einkxt-fb2-tag') == 'title'
            is_heading = local_name(heading.tag) in {'h1','h2','h3','h4','h5','h6'}
            if is_fb2_title or is_heading:
                heading_counter += 1
                hid = heading.attrib.get('id') or f'einkxt-heading-{heading_counter}'
                heading.set('id', hid)
                if is_fb2_title:
                    paragraphs = [e for e in heading.iter() if local_name(e.tag) == 'p' and ''.join(e.itertext()).strip()]
                    label = ''.join(paragraphs[-1].itertext()).strip() if paragraphs else ''.join(heading.itertext()).strip()
                    parent = parent_map.get(heading)
                    level = 1
                    while parent is not None:
                        if local_name(parent.tag) == 'section':
                            level += 1
                        parent = parent_map.get(parent)
                    level = min(level, 6)
                else:
                    label = ''.join(heading.itertext()).strip()
                    level = int(local_name(heading.tag)[1])
                if label:
                    toc_entries.append((chapter_href, chapter_href + '#' + hid, label, level))
    # Native KF8 navigation labels and targets come from its NCX INDX
    # record. Use them when available; the importer inserts stable anchors
    # into the reconstructed section bodies.
    native_toc = book.properties.get('native_toc_entries', [])
    if native_toc and not book.properties.get("rebuild_toc", False):
        native_entries = []
        for entry in native_toc:
            body_index = int(entry.get('body_index', 0))
            if 0 <= body_index < len(chapter_files) and entry.get('label'):
                chapter_href = chapter_files[body_index][1]
                anchor = entry.get('anchor', '')
                target = chapter_href + (('#' + anchor) if anchor else '')
                native_entries.append((chapter_href, target, entry['label'],
                                       max(1, min(int(entry.get('level', 1)), 6))))
        if native_entries:
            toc_entries = native_entries
    # Prefer a source EPUB navigation map when available. It can contain
    # editorial labels and hierarchy not inferable from document headings.
    source_toc = book.properties.get('epub_toc_entries', [])
    if source_toc and source_spine_files and not book.properties.get("rebuild_toc", False):
        source_to_body = {}
        for body_index, source_href in enumerate(source_spine_files):
            normalized = posixpath.normpath(posixpath.join(
                book.properties.get('epub_dir', ''),
                unquote(source_href.split('#', 1)[0].split('?', 1)[0])))
            source_to_body.setdefault(normalized, body_index)
        preserved_toc = []
        for entry in source_toc:
            source_href = entry.get('href', '')
            if not source_href:
                continue
            path_part, separator, fragment = source_href.partition('#')
            fragment = unquote(fragment)
            normalized = posixpath.normpath(posixpath.join(
                book.properties.get('epub_dir', ''), unquote(path_part.split('?', 1)[0])))
            body_index = source_to_body.get(normalized)
            if body_index is None or body_index >= len(chapter_files):
                continue
            chapter_href = chapter_files[body_index][1]
            target = chapter_href + (('#' + fragment) if separator and fragment else '')
            preserved_toc.append((chapter_href, target, entry.get('label', '').strip(),
                                  max(1, min(int(entry.get('level', 1)), 6))))
        if preserved_toc:
            toc_entries = preserved_toc
    # Resolve auxiliary EPUB navigation targets against the source package.
    auxiliary_navigation = book.properties.get('epub_nav_aux_entries', {})
    auxiliary_source_to_body = {}
    for body_index, source_href in enumerate(source_spine_files):
        normalized = posixpath.normpath(posixpath.join(
            book.properties.get('epub_dir', ''),
            unquote(source_href.split('#', 1)[0].split('?', 1)[0])))
        auxiliary_source_to_body.setdefault(normalized, body_index)
    auxiliary_resource_targets = {}
    for source_href, output_entry in zip(book.resources, resource_entries):
        normalized = posixpath.normpath(posixpath.join(
            book.properties.get('epub_dir', ''), unquote(source_href.split('#', 1)[0])))
        auxiliary_resource_targets[normalized] = output_entry[0]

    def resolve_auxiliary_target(source_href):
        path_part, separator, fragment = source_href.partition('#')
        normalized = posixpath.normpath(posixpath.join(
            book.properties.get('epub_dir', ''), unquote(path_part.split('?', 1)[0])))
        body_index = auxiliary_source_to_body.get(normalized)
        if body_index is not None and body_index < len(chapter_files):
            target = chapter_files[body_index][1]
        else:
            target = auxiliary_resource_targets.get(normalized)
        if not target:
            return ''
        if separator and fragment:
            target += '#' + unquote(fragment)
        return target

    xhtml_files = [(href, ET.tostring(root, encoding='utf-8', xml_declaration=True)) for href, root in xroots]
    if version == '3.0':
        navroot = ET.Element(f'{{{XHTML_NS}}}html', {'{http://www.w3.org/XML/1998/namespace}lang': book.metadata.language or 'en'})
        navhead = ET.SubElement(navroot, f'{{{XHTML_NS}}}head'); ET.SubElement(navhead, f'{{{XHTML_NS}}}title').text = 'Contents'
        navbody = ET.SubElement(navroot, f'{{{XHTML_NS}}}body'); navel = ET.SubElement(navbody, f'{{{XHTML_NS}}}nav', {'{http://www.idpf.org/2007/ops}type':'toc'})
        ET.SubElement(navel, f'{{{XHTML_NS}}}h1').text = 'Contents'
        ol = ET.SubElement(navel, f'{{{XHTML_NS}}}ol')
        if toc_entries:
            toc_tree = []
            stack = [(0, toc_tree)]
            for entry in toc_entries:
                chapter_href, target_href, label, level = entry
                level = max(1, min(int(level), 6))
                while stack[-1][0] >= level:
                    stack.pop()
                item = {'entry': entry, 'children': []}
                stack[-1][1].append(item)
                stack.append((level, item['children']))
            def render_nav(parent_ol, nodes):
                for item in nodes:
                    _chapter_href, target_href, label, _level = item['entry']
                    li = ET.SubElement(parent_ol, f'{{{XHTML_NS}}}li')
                    ET.SubElement(li, f'{{{XHTML_NS}}}a', {'href':target_href}).text = label
                    if item['children']:
                        child_ol = ET.SubElement(li, f'{{{XHTML_NS}}}ol')
                        render_nav(child_ol, item['children'])
            render_nav(ol, toc_tree)
        else:
            fallback_href = chapter_files[0][1] if chapter_files else 'text/chapter-0001.xhtml'
            li = ET.SubElement(ol, f'{{{XHTML_NS}}}li'); ET.SubElement(li, f'{{{XHTML_NS}}}a', {'href':fallback_href}).text = title
        for nav_type, heading_text in (('landmarks', 'Landmarks'), ('page-list', 'Pages')):
            auxiliary_entries = auxiliary_navigation.get(nav_type, [])
            if not auxiliary_entries:
                continue
            auxiliary_nav = ET.SubElement(
                navbody, f'{{{XHTML_NS}}}nav',
                {'{http://www.idpf.org/2007/ops}type': nav_type})
            ET.SubElement(auxiliary_nav, f'{{{XHTML_NS}}}h2').text = heading_text
            auxiliary_ol = ET.SubElement(auxiliary_nav, f'{{{XHTML_NS}}}ol')
            for entry in auxiliary_entries:
                target = resolve_auxiliary_target(entry.get('href', ''))
                label = entry.get('label', '').strip()
                if not target or not label:
                    continue
                auxiliary_li = ET.SubElement(auxiliary_ol, f'{{{XHTML_NS}}}li')
                link_attrs = {'href': target}
                entry_type = entry.get('type', '').strip()
                if entry_type:
                    link_attrs['{http://www.idpf.org/2007/ops}type'] = entry_type
                ET.SubElement(auxiliary_li, f'{{{XHTML_NS}}}a', link_attrs).text = label
        navdata = ET.tostring(navroot, encoding='utf-8', xml_declaration=True)
    else:
        ncx = ET.Element(f'{{{NCX_NS}}}ncx', {'version':'2005-1'}); ncxhead = ET.SubElement(ncx, f'{{{NCX_NS}}}head')
        ET.SubElement(ncxhead, f'{{{NCX_NS}}}meta', {'name':'dtb:uid','content':uid})
        ET.SubElement(ncx, f'{{{NCX_NS}}}docTitle').append(ET.Element(f'{{{NCX_NS}}}text')); ncx.find(f'{{{NCX_NS}}}docTitle/{{{NCX_NS}}}text').text = title
        navmap = ET.SubElement(ncx, f'{{{NCX_NS}}}navMap')
        entries = toc_entries or [(chapter_files[0][1] if chapter_files else 'text/chapter-0001.xhtml', chapter_files[0][1] if chapter_files else 'text/chapter-0001.xhtml', title, 1)]
        toc_tree = []
        stack = [(0, toc_tree)]
        for entry in entries:
            level = max(1, min(int(entry[3]), 6))
            while stack[-1][0] >= level:
                stack.pop()
            item = {'entry': entry, 'children': []}
            stack[-1][1].append(item)
            stack.append((level, item['children']))
        play_order = 0
        def write_navpoints(parent, nodes):
            nonlocal play_order
            for item in nodes:
                play_order += 1
                _chapter_href, target_href, label, _level = item['entry']
                np = ET.SubElement(parent, f'{{{NCX_NS}}}navPoint', {'id':f'navpoint-{play_order}','playOrder':str(play_order)})
                navlabel = ET.SubElement(np, f'{{{NCX_NS}}}navLabel'); ET.SubElement(navlabel, f'{{{NCX_NS}}}text').text = label
                ET.SubElement(np, f'{{{NCX_NS}}}content', {'src':target_href})
                write_navpoints(np, item['children'])
        write_navpoints(navmap, toc_tree)
        page_entries = auxiliary_navigation.get('page-list', [])
        if page_entries:
            page_list = ET.SubElement(ncx, f'{{{NCX_NS}}}pageList')
            for index, entry in enumerate(page_entries, 1):
                target = resolve_auxiliary_target(entry.get('href', ''))
                label = entry.get('label', '').strip()
                if not target or not label:
                    continue
                page_type = entry.get('type', 'normal').strip() or 'normal'
                page_target = ET.SubElement(page_list, f'{{{NCX_NS}}}pageTarget', {
                    'id': f'pageTarget-{index}',
                    'type': page_type,
                    'value': label,
                    'playOrder': str(play_order + index),
                })
                page_label = ET.SubElement(page_target, f'{{{NCX_NS}}}navLabel')
                ET.SubElement(page_label, f'{{{NCX_NS}}}text').text = label
                ET.SubElement(page_target, f'{{{NCX_NS}}}content', {'src': target})
        navdata = ET.tostring(ncx, encoding='utf-8', xml_declaration=True)
    if version == '2.0':
        guide_entries = book.properties.get('epub_guide_entries') or auxiliary_navigation.get('landmarks', [])
        valid_guide_entries = []
        for entry in guide_entries:
            target = resolve_auxiliary_target(entry.get('href', ''))
            entry_type = entry.get('type', '').strip()
            title_text = (entry.get('title') or entry.get('label') or '').strip()
            if target and entry_type:
                valid_guide_entries.append((target, entry_type, title_text))
        if valid_guide_entries:
            guide = ET.SubElement(opf, f'{{{OPF_NS}}}guide')
            for target, entry_type, title_text in valid_guide_entries:
                attrs = {'type': entry_type, 'href': target}
                if title_text:
                    attrs['title'] = title_text
                ET.SubElement(guide, f'{{{OPF_NS}}}reference', attrs)
    container = ET.Element(f'{{{CONTAINER_NS}}}container', {'version':'1.0'}); rf = ET.SubElement(ET.SubElement(container, f'{{{CONTAINER_NS}}}rootfiles'), f'{{{CONTAINER_NS}}}rootfile', {'full-path':'OEBPS/content.opf','media-type':'application/oebps-package+xml'})
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=compression_level) as zf:
        zf.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
        zf.writestr('META-INF/container.xml', ET.tostring(container, encoding='utf-8', xml_declaration=True))
        zf.writestr('OEBPS/content.opf', ET.tostring(opf, encoding='utf-8', xml_declaration=True))
        for chapter_href, chapter_data in xhtml_files:
            zf.writestr('OEBPS/' + chapter_href, chapter_data)
        if not any(media == 'text/css' and href == 'styles/book.css' for href, media, _data, _rid in resource_entries):
            zf.writestr('OEBPS/styles/book.css', css)
        zf.writestr('OEBPS/nav.xhtml' if version == '3.0' else 'OEBPS/toc.ncx', navdata)
        for href, media, data, rid in resource_entries:
            zf.writestr('OEBPS/' + href, data)
