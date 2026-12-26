"""Conservative native importer for unencrypted Mobipocket 6/PalmDOC books."""
from __future__ import annotations
from html.parser import HTMLParser
from pathlib import Path
import struct
from ..book_model import BookDocument, BookMetadata, ContentNode
from .huffcdic import HuffCdic, HuffCdicError

class MobiImportError(ValueError):
    pass

MAX_MOBI_FILE_SIZE = 512 * 1024 * 1024

def _text_record_payload(record: bytes, header: bytes) -> bytes:
    """Remove optional MOBI record trailers before decompressing text."""
    if len(header) < 0xF4 or struct.unpack_from('>I', header, 20)[0] < 0xE4:
        return record
    flags = struct.unpack_from('>H', header, 0xF2)[0]
    end = len(record)
    for bit in range(1, 16):
        if not flags & (1 << bit):
            continue
        size = 0
        consumed = 0
        for index in range(end - 1, max(-1, end - 5), -1):
            value = record[index]
            size |= (value & 0x7F) << (7 * consumed)
            consumed += 1
            if value & 0x80:
                break
        else:
            raise MobiImportError('Invalid MOBI trailing-data length.')
        if size < consumed or size > end:
            raise MobiImportError('MOBI trailing data exceeds its text record.')
        end -= size
    if flags & 1:
        if not end:
            raise MobiImportError('Missing MOBI multibyte trailer.')
        size = (record[end - 1] & 3) + 1
        if size > end:
            raise MobiImportError('Invalid MOBI multibyte trailer length.')
        end -= size
    return record[:end]

def _palm_doc(data: bytes, max_output: int | None = None) -> bytes:
    """Decode PalmDOC compression with an optional strict expansion limit."""
    out = bytearray(); i = 0
    while i < len(data):
        c = data[i]; i += 1
        if c == 0:
            out.append(0)
            if max_output is not None and len(out) > max_output:
                raise MobiImportError('PalmDOC output exceeds the declared text length.')
        elif 1 <= c <= 8:
            if i + c > len(data): raise MobiImportError('Truncated PalmDOC literal run.')
            out.extend(data[i:i+c]); i += c
            if max_output is not None and len(out) > max_output:
                raise MobiImportError('PalmDOC output exceeds the declared text length.')
        elif 0xC0 <= c <= 0xFF:
            out.extend((0x20, c ^ 0x80))
            if max_output is not None and len(out) > max_output:
                raise MobiImportError('PalmDOC output exceeds the declared text length.')
        elif 0x80 <= c <= 0xBF:
            if i >= len(data): raise MobiImportError('Truncated PalmDOC back-reference.')
            pair = (c << 8) | data[i]; i += 1
            distance = (pair >> 3) & 0x7FF; length = (pair & 7) + 3
            if distance == 0 or distance > len(out): raise MobiImportError('Invalid PalmDOC back-reference distance.')
            for _ in range(length):
                out.append(out[-distance])
                if max_output is not None and len(out) > max_output:
                    raise MobiImportError('PalmDOC output exceeds the declared text length.')
        else:
            out.append(c)
            if max_output is not None and len(out) > max_output:
                raise MobiImportError('PalmDOC output exceeds the declared text length.')
    return bytes(out)

def _image_type(data: bytes) -> str | None:
    if data.startswith(bytes.fromhex('ffd8ff')): return 'image/jpeg'
    if data.startswith(bytes.fromhex('89504e470d0a1a0a')): return 'image/png'
    if data.startswith((b'GIF87a', b'GIF89a')): return 'image/gif'
    if data.startswith(b'BM'): return 'image/bmp'
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP': return 'image/webp'
    return None

class _Markup(HTMLParser):
    VOID = {'br','hr','img','meta','link','input'}
    def __init__(self, record_resources=None, image_start=0):
        super().__init__(convert_charrefs=True); self.root=ContentNode('body'); self.stack=[self.root]
        self.record_resources = record_resources or {}
        self.image_start = image_start
    def handle_starttag(self, tag, attrs):
        attributes={k:v for k,v in attrs if k and v is not None}
        if tag.lower() == 'img':
            ri=attributes.pop('recindex', None)
            src=attributes.get('src', '')
            resource_name=None
            if ri is not None and ri.isdigit():
                resource_name=self.record_resources.get(self.image_start + int(ri) - 1) if self.image_start > 0 and int(ri) > 0 else None
                if resource_name is None:
                    resource_name=self.record_resources.get(int(ri))
            if resource_name is None and src.startswith('kindle:embed:'):
                token=src.split(':', 2)[2].split('?', 1)[0]
                try:
                    embed_index=str(int(token, 32))
                except ValueError:
                    embed_index=''
                resource_name=self.record_resources.get(embed_index)
            if resource_name is None and src.isdigit():
                resource_name=self.record_resources.get(int(src))
            if resource_name:
                attributes['src']=resource_name
        node=ContentNode(tag.lower(), attributes=attributes)
        self.stack[-1].children.append(node)
        if tag.lower() not in self.VOID: self.stack.append(node)
    def handle_startendtag(self, tag, attrs): self.handle_starttag(tag,attrs); self.handle_endtag(tag)
    def handle_endtag(self, tag):
        tag=tag.lower()
        for idx in range(len(self.stack)-1,0,-1):
            if self.stack[idx].tag==tag:
                del self.stack[idx:]; break
    def handle_data(self, data):
        if not data: return
        node=self.stack[-1]
        if node.children:
            last=node.children[-1]; last.tail=(last.tail or '')+data
        else: node.text=(node.text or '')+data

def import_mobi(path: Path) -> BookDocument:
    path = Path(path)
    try:
        file_size = path.stat().st_size
    except OSError as e:
        raise MobiImportError(f'Cannot stat MOBI: {e}') from e
    if file_size > MAX_MOBI_FILE_SIZE:
        raise MobiImportError('MOBI file exceeds the 512 MiB input safety limit.')
    try:
        with path.open('rb') as source:
            raw = source.read(MAX_MOBI_FILE_SIZE + 1)
    except OSError as e:
        raise MobiImportError(f'Cannot read MOBI: {e}') from e
    if len(raw) > MAX_MOBI_FILE_SIZE:
        raise MobiImportError('MOBI file exceeds the 512 MiB input safety limit.')
    if len(raw)<86: raise MobiImportError('File is too short to be a Palm database.')
    if raw[60:68] not in (b'BOOKMOBI',b'TEXtREAd'): raise MobiImportError('Palm database is not a recognized Mobipocket/PalmDOC book.')
    count=struct.unpack_from('>H',raw,76)[0]
    if count<2 or 78+count*8>len(raw): raise MobiImportError('Invalid Palm record table.')
    offsets=[struct.unpack_from('>I',raw,78+i*8)[0] for i in range(count)]
    offsets.append(len(raw))
    if any(x>=y or y>len(raw) for x,y in zip(offsets,offsets[1:])): raise MobiImportError('Invalid Palm record offsets.')
    # Reject offsets into the Palm header/record table before slicing untrusted data.
    if offsets[0] < 78 + count * 8 or any(x < 78 + count * 8 for x in offsets[:-1]):
        raise MobiImportError('Palm record overlaps the database header or record table.')
    records=[raw[offsets[i]:offsets[i+1]] for i in range(count)]
    rec0=records[0]
    if len(rec0)<16: raise MobiImportError('Missing PalmDOC header.')
    compression=struct.unpack_from('>H',rec0,0)[0]
    text_len=struct.unpack_from('>I',rec0,4)[0]
    text_records=struct.unpack_from('>H',rec0,8)[0]
    record_size=struct.unpack_from('>H',rec0,10)[0]
    encryption=struct.unpack_from('>H',rec0,12)[0]
    if encryption!=0: raise MobiImportError('Encrypted MOBI is not supported (DRM).')
    mobi=rec0[16:]
    mobi_len=struct.unpack_from('>I',mobi,4)[0] if len(mobi)>=8 else 0
    if mobi[:4]!=b'MOBI' or mobi_len<24 or len(mobi)<mobi_len: raise MobiImportError('Missing or malformed MOBI header.')
    encoding=struct.unpack_from('>I',mobi,12)[0]
    file_version=struct.unpack_from('>I',mobi,20)[0] if len(mobi)>=24 else 0
    mobi_type=struct.unpack_from('>I',mobi,8)[0] if len(mobi)>=12 else 0
    if file_version>=8 or mobi_type==248:
        from .kf8 import _import_kf8_records
        return _import_kf8_records(path, records)
    from .kf8 import _find_kf8_combo_record
    if _find_kf8_combo_record(records, rec0) is not None:
        from .kf8 import _import_kf8_records
        return _import_kf8_records(path, records)
    codec={65001:'utf-8',1252:'cp1252',932:'cp932'}.get(encoding)
    if codec is None: raise MobiImportError(f'Unsupported MOBI text encoding: {encoding}.')
    title_off,title_len=struct.unpack_from('>II',rec0,0x54) if len(rec0)>=0x5C else (0,0)
    title=''
    if title_len and title_off+title_len<=len(rec0): title=rec0[title_off:title_off+title_len].decode(codec,'replace').strip('\x00 ')
    # EXTH records follow MOBI header when the EXTH flag is set.
    exth_start=16+mobi_len; metadata=BookMetadata(title=title)
    cover_offset=None
    if len(rec0)>=0x84 and struct.unpack_from('>I',rec0,0x80)[0]&0x40 and rec0[exth_start:exth_start+4]==b'EXTH':
        exth=rec0[exth_start:]; total,n=struct.unpack_from('>II',exth,4)
        if 12<=total<=len(exth):
            p=12
            for _ in range(min(n,1000)):
                if p+8>total: break
                typ,size=struct.unpack_from('>II',exth,p)
                if size<8 or p+size>total: break
                val=exth[p+8:p+size].decode(codec,'replace').strip('\x00 ')
                if typ==100 and val: metadata.authors.extend(a.strip() for a in val.split(';') if a.strip())
                elif typ==101 and val and not metadata.publisher: metadata.publisher=val
                elif typ==103 and val and not metadata.description: metadata.description=val
                elif typ==104 and val and val not in metadata.identifiers: metadata.identifiers.append(val)
                elif typ==105 and val and val not in metadata.subjects: metadata.subjects.append(val)
                elif typ==106 and val and not metadata.date: metadata.date=val
                elif typ==113 and val and val not in metadata.identifiers: metadata.identifiers.append(val)
                elif typ==201:
                    raw_cover=exth[p+8:p+size]
                    if raw_cover: cover_offset=int.from_bytes(raw_cover, 'big')
                if typ==503 and val: metadata.title=val
                elif typ==524 and val and not metadata.language: metadata.language=val
                p+=size
    if text_records < 1 or 1 + text_records > len(records):
        raise MobiImportError('PalmDOC text record count exceeds the record table.')
    if text_len > 256 * 1024 * 1024:
        raise MobiImportError('Declared MOBI text length exceeds the 256 MiB safety limit.')
    # Decode incrementally and enforce the declared output size while expanding.
    # Joining every record first can multiply attacker-controlled input in memory.
    payload_parts=[]; produced=0
    huff_decoder=None
    if compression==17480:
        if len(rec0)<120 or mobi_len<0x68:
            raise MobiImportError('MOBI header is too short for HUFF/CDIC record indices.')
        huff_index,huff_count=struct.unpack_from('>II',rec0,112)
        if huff_index==0xFFFFFFFF or huff_count<2 or huff_index+huff_count>len(records):
            raise MobiImportError('Invalid HUFF/CDIC record indices.')
        try:
            huff_decoder=HuffCdic(records[huff_index],records[huff_index+1:huff_index+huff_count])
        except HuffCdicError as exc:
            raise MobiImportError(f'Invalid HUFF/CDIC data: {exc}') from exc
    for record in records[1:1+text_records]:
        remaining=text_len-produced
        if remaining <= 0: break
        record = _text_record_payload(record, rec0)
        if compression==1:
            part=record[:remaining]
        elif compression==2:
            part=_palm_doc(record, max_output=remaining)
        elif compression==17480 and huff_decoder is not None:
            try:
                part=huff_decoder.decode(record,remaining)
            except HuffCdicError as exc:
                raise MobiImportError(f'Cannot decode HUFF/CDIC text: {exc}') from exc
        else:
            raise MobiImportError(f'Unsupported MOBI compression type: {compression}.')
        payload_parts.append(part); produced+=len(part)
    if compression not in (1,2,17480):
        raise MobiImportError(f'Unsupported MOBI compression type: {compression}.')
    if produced != text_len:
        raise MobiImportError(f'Declared MOBI text length is {text_len} bytes, but only {produced} bytes were decoded.')
    payload=b''.join(payload_parts)
    try: markup=payload.decode(codec,'replace')
    except LookupError as e: raise MobiImportError(f'Unsupported text encoding: {codec}') from e
    image_start=struct.unpack_from('>I',rec0,0x6C)[0] if len(rec0)>=0x70 else 0xFFFFFFFF
    resources={}; record_map={}
    if image_start != 0xFFFFFFFF and image_start < len(records):
        for ri in range(image_start,len(records)):
            data=records[ri]; media=_image_type(data)
            if not media: continue
            ext={'image/jpeg':'jpg','image/png':'png','image/gif':'gif','image/bmp':'bmp','image/webp':'webp'}[media]
            name=f'images/mobi-record-{ri}.{ext}'
            resources[name]=(media,data); record_map[ri]=name
    # Older EInkXT exports left first-non-text unset and used absolute
    # Palm record numbers for recindex. Preserve that interpretation.
    first_nontext = struct.unpack_from('>I', rec0, 0x50)[0] if len(rec0) >= 0x54 else 0
    parser=_Markup(record_map, image_start if first_nontext else 0); parser.feed(markup); parser.close()
    cover_bytes=None; cover_media=None
    if cover_offset is not None and image_start != 0xFFFFFFFF and image_start < len(records):
        ci=image_start+cover_offset
        if 0 <= ci < len(records):
            cover_bytes=records[ci]; cover_media=_image_type(cover_bytes)
            if not cover_media: cover_bytes=None
    doc=BookDocument(metadata=metadata,bodies=[parser.root],source_format='mobi6',
                     resources=resources,cover_bytes=cover_bytes,cover_media_type=cover_media)
    doc.properties['mobi_encoding']=encoding
    doc.properties['mobi_compression']=compression
    doc.properties['mobi_text_records']=text_records
    doc.diagnostics.append(f'Native MOBI6 import: parsed text/metadata and extracted {len(resources)} recognized image resource(s). Embedded fonts, DRM and KF8/AZW3 are not imported.')
    if cover_offset is not None and cover_bytes is None: doc.diagnostics.append('MOBI cover record was not recognized as a supported image.')
    return doc
