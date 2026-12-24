import struct
from pathlib import Path
import pytest
from einkxt_book_converter.importers.mobi import import_mobi, MobiImportError, _palm_doc

def make_mobi(path: Path, text: bytes, compression=1, encrypted=0):
    palm=bytearray(16)
    struct.pack_into('>H',palm,0,compression)
    struct.pack_into('>I',palm,4,len(text))
    struct.pack_into('>H',palm,8,1)
    struct.pack_into('>H',palm,10,4096)
    struct.pack_into('>H',palm,12,encrypted)
    mobi=bytearray(232)
    mobi[:4]=b'MOBI'; struct.pack_into('>I',mobi,4,232); struct.pack_into('>I',mobi,12,65001)
    struct.pack_into('>II',mobi,68,16+232,len(b'Test Book'))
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
    assert book.metadata.title == 'Test Book'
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
    rec0=bytearray(rec0)
    struct.pack_into('>I',rec0,0x6C,2)
    rec0=bytes(rec0)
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
    compressed = b''.join(bytes([8]) + b'12345678' for _ in range(4)) + bytes([0x81, 0x07])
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

def make_huff_record():
    record = bytearray(24 + 256 * 4 + 32 * 8)
    record[:4] = b"HUFF"
    struct.pack_into(">I", record, 4, len(record))
    struct.pack_into(">I", record, 8, 24)
    struct.pack_into(">I", record, 12, 24 + 256 * 4)
    for i in range(256):
        struct.pack_into(">I", record, 24 + i * 4, 0x00000181)
    return bytes(record)


def make_cdic_record(phrase0: bytes, phrase1: bytes):
    record = bytearray(16 + 4 + 4 + len(phrase0) + len(phrase1))
    record[:4] = b"CDIC"
    struct.pack_into(">I", record, 4, len(record))
    struct.pack_into(">I", record, 8, 2)
    struct.pack_into(">I", record, 12, 1)
    struct.pack_into(">H", record, 16, 4)
    struct.pack_into(">H", record, 18, 4 + 2 + len(phrase0))
    at = 20
    struct.pack_into(">H", record, at, 0x8000 | len(phrase0))
    record[at + 2:at + 2 + len(phrase0)] = phrase0
    at += 2 + len(phrase0)
    struct.pack_into(">H", record, at, 0x8000 | len(phrase1))
    record[at + 2:at + 2 + len(phrase1)] = phrase1
    return bytes(record)


def test_huffcdic_decodes_canonical_single_bit_codes():
    from einkxt_book_converter.importers.huffcdic import HuffCdic
    decoder = HuffCdic(make_huff_record(), [make_cdic_record(b"A", b"B")])
    assert decoder.decode(bytes([0]), 1) == b"B"
    assert decoder.decode(bytes([0x80]), 1) == b"A"


def test_import_mobi6_huffcdic_text(tmp_path):
    p = tmp_path / "huff.mobi"
    text = b"<html><body><p>HUFF decoded</p></body></html>"
    palm = bytearray(16)
    struct.pack_into(">H", palm, 0, 17480)
    struct.pack_into(">I", palm, 4, len(text))
    struct.pack_into(">H", palm, 8, 1)
    struct.pack_into(">H", palm, 10, 4096)
    struct.pack_into(">H", palm, 12, 0)
    mobi = bytearray(232)
    mobi[:4] = b"MOBI"
    struct.pack_into(">I", mobi, 4, 232)
    struct.pack_into(">I", mobi, 12, 65001)
    struct.pack_into(">I", mobi, 0x60, 2)
    struct.pack_into(">I", mobi, 0x64, 2)
    rec0 = bytes(palm + mobi) + b"Test Book"
    records = [rec0, bytes([0]), make_huff_record(), make_cdic_record(b"unused", text)]
    header = bytearray(78)
    header[60:68] = b"BOOKMOBI"
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray()
    offset = 78 + len(records) * 8
    for index, record in enumerate(records):
        table.extend(struct.pack(">I", offset) + bytes(3) + bytes([index]))
        offset += len(record)
    p.write_bytes(bytes(header) + bytes(table) + b"".join(records))
    book = import_mobi(p)
    assert any(node.tag == "p" and node.text == "HUFF decoded" for node in book.walk())
    assert book.properties["mobi_compression"] == 17480

def test_huffcdic_rejects_phrase_offset_into_offset_table():
    from einkxt_book_converter.importers.huffcdic import HuffCdic, HuffCdicError
    cdic = bytearray(make_cdic_record(b"A", b"B"))
    struct.pack_into(">H", cdic, 16, 0)
    with pytest.raises(HuffCdicError, match="overlaps"):
        HuffCdic(make_huff_record(), [bytes(cdic)])


def test_huffcdic_rejects_incomplete_phrase_table():
    from einkxt_book_converter.importers.huffcdic import HuffCdic, HuffCdicError
    cdic = bytearray(make_cdic_record(b"A", b"B"))
    struct.pack_into(">I", cdic, 8, 3)
    with pytest.raises(HuffCdicError, match="complete phrase table"):
        HuffCdic(make_huff_record(), [bytes(cdic)])

def test_mobi_exth_metadata_overrides_title_and_preserves_identifiers(tmp_path):
    p = tmp_path / "exth.mobi"
    palm = bytearray(16)
    struct.pack_into(">H", palm, 0, 1)
    struct.pack_into(">I", palm, 4, 4)
    struct.pack_into(">H", palm, 8, 1)
    struct.pack_into(">H", palm, 10, 4096)
    struct.pack_into(">H", palm, 12, 0)
    mobi = bytearray(232)
    mobi[:4] = b"MOBI"
    struct.pack_into(">I", mobi, 4, 232)
    struct.pack_into(">I", mobi, 12, 65001)
    struct.pack_into(">I", mobi, 0x70, 0x40)
    exth_entries = []
    for kind, value in [(104, b"9781234567890"), (106, b"2024"), (503, b"EXTH Title"), (524, b"ru")]:
        exth_entries.append(struct.pack(">II", kind, 8 + len(value)) + value)
    exth_body = b"".join(exth_entries)
    exth = b"EXTH" + struct.pack(">II", 12 + len(exth_body), len(exth_entries)) + exth_body
    rec0 = bytes(palm + mobi) + exth + b"Test Book"
    records = [rec0, b"Text"]
    header = bytearray(78)
    header[60:68] = b"BOOKMOBI"
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray()
    offset = 78 + len(records) * 8
    for index, record in enumerate(records):
        table.extend(struct.pack(">I", offset) + bytes(3) + bytes([index]))
        offset += len(record)
    p.write_bytes(bytes(header) + bytes(table) + b"".join(records))
    book = import_mobi(p)
    assert book.metadata.title == "EXTH Title"
    assert book.metadata.identifiers == ["9781234567890"]
    assert book.metadata.date == "2024"
    assert book.metadata.language == "ru"

def test_mobi_rejects_text_record_shorter_than_declared_length(tmp_path):
    p = tmp_path / "truncated-text.mobi"
    make_mobi(p, b"declared text")
    p.write_bytes(p.read_bytes()[:-3])
    with pytest.raises(MobiImportError, match="Declared MOBI text length"):
        import_mobi(p)


def test_native_dispatch_accepts_legacy_azw_extension(tmp_path):
    from einkxt_book_converter.engine.native import convert_native
    from einkxt_book_converter.importers.fb2 import import_fb2

    source = tmp_path / "legacy.azw"
    make_mobi(source, b"<html><body><h1>AZW Chapter</h1><p>AZW format text retained.</p></body></html>")
    output = tmp_path / "converted.fb2"

    convert_native(source, output, clean=False)

    imported = import_fb2(output)
    extracted = " ".join(node.text or "" for node in imported.walk())
    assert "AZW format text retained." in extracted


def test_palm_doc_ascii_and_back_reference():
    assert _palm_doc(b"@AZz~abc\x80\x18") == b"@AZz~abcabc"


def test_mobi_text_record_trailers():
    from einkxt_book_converter.importers.mobi import _text_record_payload
    header = bytearray(0xF4)
    struct.pack_into('>I', header, 20, 0xE4)
    struct.pack_into('>H', header, 0xF2, 3)
    assert _text_record_payload(b"hello" + b"\x00" + b"x\x82", header) == b"hello"
    with pytest.raises(MobiImportError, match='trailing'):
        _text_record_payload(b"bad", header)
    assert _text_record_payload(b"abc", b"short") == b"abc"
