import struct
from pathlib import Path
import pytest
from einkxt_book_converter.importers.mobi import import_mobi, MobiImportError, _palm_doc

def make_mobi(path: Path, text: bytes, compression=1, encrypted=0):
    palm=bytearray(16)
    struct.pack_into('>HHIHH',palm,0,compression,len(text),1,4096,encrypted)
    mobi=bytearray(232)
    mobi[:4]=b'MOBI'; struct.pack_into('>I',mobi,4,232); struct.pack_into('>I',mobi,12,65001)
    # Header's title offset/length points to the Palm record's trailing title string.
    rec0=bytes(palm+mobi)+b'Test Book'
    rec1=text if compression==1 else _palm_doc(text)
    header=bytearray(78); header[60:68]=b'BOOKMOBI'; struct.pack_into('>H',header,76,2)
    table=struct.pack('>I',94)+b'\0\0\0\1'+struct.pack('>I',94+len(rec0))+b'\0\0\0\2'
    path.write_bytes(bytes(header)+table+rec0+rec1)

def test_palm_doc_decompression_literals_and_space_pair():
    assert _palm_doc(bytes([3])+b'abc'+bytes([0xC1])) == b'abc A'

def test_import_mobi6_plain_text(tmp_path):
    p=tmp_path/'sample.mobi'; make_mobi(p,b'<html><body><h1>Chapter</h1><p>Hello MOBI</p></body></html>')
    book=import_mobi(p)
    assert book.source_format=='mobi6'
    assert book.bodies[0].children[0].tag=='html'
    assert any(n.tag=='p' and n.children==[] and n.text=='Hello MOBI' for n in book.walk())

def test_rejects_encrypted_mobi(tmp_path):
    p=tmp_path/'drm.mobi'; make_mobi(p,b'text',encrypted=1)
    with pytest.raises(MobiImportError,match='Encrypted'):
        import_mobi(p)

def test_extracts_image_records_and_maps_recindex(tmp_path):
    p=tmp_path/'with-image.mobi'
    text=b'<html><body><img recindex="2" /></body></html>'
    make_mobi(p,text)
    raw=bytearray(p.read_bytes())
    # Add a third Palm record containing a recognized PNG signature.
    count=struct.unpack_from('>H',raw,76)[0]
    rec0_start=struct.unpack_from('>I',raw,78)[0]
    rec1_start=struct.unpack_from('>I',raw,86)[0]
    rec0=bytes(raw[rec0_start:rec1_start])
    rec1=bytes(raw[rec1_start:])
    # MOBI image index is the Palm record index; first resource is record 2.
    mobi=bytearray(rec0[16:])
    struct.pack_into('>I',mobi,0x6C,2)
    rec0=rec0[:16]+bytes(mobi)
    header=bytearray(raw[:78]); struct.pack_into('>H',header,76,3)
    image=b'\x89PNG\r\n\x1a\n'+b'PNG_TEST_BYTES'
    records=[rec0,rec1,image]
    table=bytearray(); offset=78+3*8
    for idx,record in enumerate(records):
        table.extend(struct.pack('>I',offset)+b'\0\0\0'+bytes([idx]))
        offset+=len(record)
    p.write_bytes(bytes(header)+bytes(table)+b''.join(records))
    book=import_mobi(p)
    assert len(book.resources)==1
    resource_name, (media, payload)=next(iter(book.resources.items()))
    assert media=='image/png' and payload==image
    img=next(n for n in book.walk() if n.tag=='img')
    assert img.attributes['src']==resource_name


def test_rejects_record_offset_into_header(tmp_path):
    p=tmp_path/'bad-offset.mobi'; make_mobi(p,b'text')
    raw=bytearray(p.read_bytes()); struct.pack_into('>I',raw,78,80); p.write_bytes(raw)
    with pytest.raises(MobiImportError,match='overlaps'):
        import_mobi(p)

def test_palm_doc_enforces_expansion_limit():
    # 32 literal bytes followed by a 10-byte back-reference.
    compressed = b''.join(bytes([8]) + b'12345678' for _ in range(4)) + bytes([0x41, 0x07])
    with pytest.raises(MobiImportError, match='exceeds the declared'):
        _palm_doc(compressed, max_output=40)


def test_import_mobi_limits_palm_doc_expansion_to_declared_text_length(tmp_path):
    p=tmp_path/'oversized-expansion.mobi'
    make_mobi(p, b'placeholder')
    raw=bytearray(p.read_bytes())
    rec0_start=struct.unpack_from('>I',raw,78)[0]
    rec1_start=struct.unpack_from('>I',raw,86)[0]
    struct.pack_into('>H',raw,rec0_start,2)
    struct.pack_into('>H',raw,rec0_start+2,40)
    compressed=b''.join(bytes([8])+b'12345678' for _ in range(4))+bytes([0x41,0x07])
    p.write_bytes(bytes(raw[:rec1_start])+compressed)
    with pytest.raises(MobiImportError, match='exceeds the declared'):
        import_mobi(p)

@pytest.mark.parametrize(("compressed", "limit"), [(bytes([0]), 0), (bytes([0xC0]), 1)])
def test_palm_doc_enforces_limit_for_single_byte_expansion(compressed, limit):
    with pytest.raises(MobiImportError, match='exceeds the declared'):
        _palm_doc(compressed, max_output=limit)

def test_import_mobi_rejects_oversized_input_before_read(tmp_path):
    p=tmp_path/'oversized.mobi'
    with p.open('wb') as stream:
        stream.truncate(512 * 1024 * 1024 + 1)
    with pytest.raises(MobiImportError, match='input safety limit'):
        import_mobi(p)
