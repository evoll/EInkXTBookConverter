import struct
from pathlib import Path
import pytest
from einkxt_book_converter.importers.kf8 import import_kf8, MobiImportError


def _varlen(value):
    parts = [value & 0x7F]
    value >>= 7
    while value:
        parts.append(value & 0x7F)
        value >>= 7
    parts.reverse()
    parts[-1] |= 0x80
    return bytes(parts)


def _indx(tag_rows, entry_name, control, values, cnc_count=0):
    tagx = b"TAGX" + struct.pack(">II", 12 + 4 * len(tag_rows), 1) + b"".join(bytes(row) for row in tag_rows)
    first = bytearray(56)
    first[:4] = b"INDX"
    struct.pack_into(">I", first, 4, 56)
    struct.pack_into(">I", first, 24, 1)
    struct.pack_into(">I", first, 52, cnc_count)
    entry = bytes([len(entry_name)]) + entry_name.encode("ascii") + bytes([control]) + b"".join(_varlen(v) for v in values)
    entry_record = bytearray(56 + len(entry) + 6)
    entry_record[:4] = b"INDX"
    struct.pack_into(">I", entry_record, 20, 56 + len(entry))
    struct.pack_into(">I", entry_record, 24, 1)
    entry_record[56:56 + len(entry)] = entry
    idxt = 56 + len(entry)
    entry_record[idxt:idxt + 4] = b"IDXT"
    struct.pack_into(">H", entry_record, idxt + 4, 56)
    return bytes(first) + tagx, bytes(entry_record)


def _write_kf8(path: Path):
    skeleton = b'<html><body><p></p><img src="kindle:embed:0001"/></body></html>'
    fragment = b"KF8 native"
    insert_at = skeleton.index(b"</p>")
    raw_flow = skeleton + fragment
    fdst = bytearray(20)
    fdst[:4] = b"FDST"
    struct.pack_into(">I", fdst, 4, len(fdst))
    struct.pack_into(">I", fdst, 8, 1)
    struct.pack_into(">II", fdst, 12, 0, len(raw_flow))

    skel_tags = [(1, 1, 1, 0), (6, 2, 2, 0), (0, 0, 0, 1)]
    skel_first, skel_entry = _indx(skel_tags, "0", 0x03, [1, 0, len(skeleton)])
    frag_tags = [(2, 1, 1, 0), (3, 1, 2, 0), (4, 1, 4, 0), (6, 2, 8, 0), (0, 0, 0, 1)]
    frag_first, frag_entry = _indx(frag_tags, str(insert_at), 0x0F, [0, 0, 0, 0, len(fragment)])

    palm = bytearray(16)
    struct.pack_into(">H", palm, 0, 1)
    struct.pack_into(">I", palm, 4, len(raw_flow))
    struct.pack_into(">H", palm, 8, 1)
    struct.pack_into(">H", palm, 10, 4096)
    struct.pack_into(">H", palm, 12, 0)
    mobi = bytearray(248)
    mobi[:4] = b"MOBI"
    struct.pack_into(">I", mobi, 4, 248)
    struct.pack_into(">I", mobi, 8, 248)
    struct.pack_into(">I", mobi, 12, 65001)
    struct.pack_into(">I", mobi, 20, 8)
    struct.pack_into(">I", mobi, 176, 2)  # FDST record index at record-0 offset 192
    struct.pack_into(">I", mobi, 228, 8) # NCX index at record-0 offset 244
    struct.pack_into(">I", mobi, 232, 5) # FRAG index at record-0 offset 248
    struct.pack_into(">I", mobi, 236, 3) # SKEL index at record-0 offset 252
    struct.pack_into(">I", mobi, 92, 7)  # resourceStart at record-0 offset 108
    rec0 = bytes(palm + mobi)
    image = bytes([0x89]) + b"PNG\r\n\x1a\n" + b"KF8_IMAGE"
    ncx_tags = [(3, 1, 1, 0), (4, 1, 2, 0), (6, 2, 4, 0), (0, 0, 0, 1)]
    ncx_first, ncx_entry = _indx(ncx_tags, "0", 0x07, [0, 0, 0, 0], cnc_count=1)
    label = b"Chapter One"
    cncx = _varlen(len(label)) + label
    records = [rec0, raw_flow, bytes(fdst), skel_first, skel_entry, frag_first, frag_entry, image,
               ncx_first, ncx_entry, cncx]
    header = bytearray(78)
    header[60:68] = b"BOOKMOBI"
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray()
    offset = 78 + len(records) * 8
    for index, record in enumerate(records):
        table.extend(struct.pack(">I", offset) + bytes(3) + bytes([index]))
        offset += len(record)
    path.write_bytes(bytes(header) + bytes(table) + b"".join(records))


def test_import_kf8_reconstructs_skeleton_and_fragment(tmp_path):
    source = tmp_path / "synthetic.azw3"
    _write_kf8(source)
    book = import_kf8(source)
    assert book.source_format == "azw3"
    assert len(book.bodies) == 1
    assert any(node.tag == "p" and node.text == "KF8 native" for node in book.walk())
    image_node = next(node for node in book.walk() if node.tag == "img")
    assert image_node.attributes["src"] in book.resources
    assert book.resources[image_node.attributes["src"]][0] == "image/png"
    assert book.properties["native_toc_entries"][0]["label"] == "Chapter One"
    assert book.properties["native_toc_entries"][0]["body_index"] == 0


def test_kf8_rejects_encrypted_input(tmp_path):
    source = tmp_path / "encrypted.azw3"
    _write_kf8(source)
    raw = bytearray(source.read_bytes())
    rec0 = struct.unpack_from(">I", raw, 78)[0]
    struct.pack_into(">H", raw, rec0 + 12, 1)
    source.write_bytes(raw)
    with pytest.raises(MobiImportError, match="Encrypted"):
        import_kf8(source)

def test_import_mobi_dispatches_version8_to_kf8(tmp_path):
    source = tmp_path / "synthetic.mobi"
    _write_kf8(source)
    from einkxt_book_converter.importers.mobi import import_mobi
    book = import_mobi(source)
    assert book.source_format == "azw3"
    assert any(node.tag == "p" and node.text == "KF8 native" for node in book.walk())


def test_native_dispatch_accepts_azw3_and_azw8_sources(tmp_path):
    from einkxt_book_converter.engine.native import can_convert_native
    azw3 = tmp_path / "book.azw3"
    azw8 = tmp_path / "book.azw8"
    out = tmp_path / "book.epub"
    azw3.write_bytes(b"placeholder")
    azw8.write_bytes(b"placeholder")
    assert can_convert_native(azw3, out)
    assert can_convert_native(azw8, out)

def test_kf8_native_toc_is_written_to_epub_nav(tmp_path):
    source = tmp_path / "synthetic.azw3"
    _write_kf8(source)
    book = import_kf8(source)
    from einkxt_book_converter.exporters.epub import export_epub
    output = tmp_path / "out.epub"
    export_epub(book, output)
    import zipfile
    with zipfile.ZipFile(output) as archive:
        nav = archive.read("OEBPS/nav.xhtml").decode("utf-8")
    assert "Chapter One" in nav

def test_kf8_rejects_text_records_shorter_than_declared_length(tmp_path):
    source = tmp_path / "truncated-text.azw3"
    _write_kf8(source)
    raw = bytearray(source.read_bytes())
    rec0 = struct.unpack_from(">I", raw, 78)[0]
    declared = struct.unpack_from(">I", raw, rec0 + 4)[0]
    struct.pack_into(">I", raw, rec0 + 4, declared + 7)
    source.write_bytes(raw)
    with pytest.raises(MobiImportError, match="Declared AZW3 text length"):
        import_kf8(source)

def _write_combo(path: Path):
    _write_kf8(path)
    raw = path.read_bytes()
    count = struct.unpack_from(">H", raw, 76)[0]
    offsets = [struct.unpack_from(">I", raw, 78 + i * 8)[0] for i in range(count)]
    offsets.append(len(raw))
    kf8_records = [raw[offsets[i]:offsets[i + 1]] for i in range(count)]

    boundary_index = 2
    old_text = b"<html><body>Legacy KF7 text</body></html>"
    old_palm = bytearray(16)
    struct.pack_into(">H", old_palm, 0, 1)
    struct.pack_into(">I", old_palm, 4, len(old_text))
    struct.pack_into(">H", old_palm, 8, 1)
    struct.pack_into(">H", old_palm, 10, 4096)
    struct.pack_into(">H", old_palm, 12, 0)
    old_mobi = bytearray(232)
    old_mobi[:4] = b"MOBI"
    struct.pack_into(">I", old_mobi, 4, 232)
    struct.pack_into(">I", old_mobi, 8, 2)
    struct.pack_into(">I", old_mobi, 12, 65001)
    struct.pack_into(">I", old_mobi, 20, 6)
    struct.pack_into(">I", old_mobi, 112, 0x40)
    exth_record = struct.pack(">II", 121, 12) + struct.pack(">I", boundary_index)
    exth = b"EXTH" + struct.pack(">II", 12 + len(exth_record), 1) + exth_record
    title = b"Combo Test"
    title_offset = len(old_palm) + len(old_mobi) + len(exth)
    struct.pack_into(">II", old_mobi, 68, title_offset, len(title))
    old_rec0 = bytes(old_palm + old_mobi) + exth + title

    records = [old_rec0, old_text, b"BOUNDARY", *kf8_records]
    header = bytearray(78)
    header[60:68] = b"BOOKMOBI"
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray()
    offset = 78 + len(records) * 8
    for index, record in enumerate(records):
        table.extend(struct.pack(">I", offset) + bytes([0]) + index.to_bytes(3, "big"))
        offset += len(record)
    path.write_bytes(bytes(header) + bytes(table) + b"".join(records))


def test_import_kf8_reconstructs_combo_file_from_boundary(tmp_path):
    source = tmp_path / "combo.azw3"
    _write_combo(source)
    book = import_kf8(source)
    assert book.source_format == "azw3"
    assert any(node.tag == "p" and node.text == "KF8 native" for node in book.walk())


def test_import_mobi_dispatches_combo_file_to_kf8(tmp_path):
    from einkxt_book_converter.importers.mobi import import_mobi
    source = tmp_path / "combo.mobi"
    _write_combo(source)
    book = import_mobi(source)
    assert book.source_format == "azw3"
    assert any(node.tag == "p" and node.text == "KF8 native" for node in book.walk())


def test_kf8_cncx_alignment_padding_and_body_only(tmp_path):
    from einkxt_book_converter.importers.kf8 import _parse_index, _BodyMarkup
    first, entry = _indx([(1, 1, 1, 0), (0, 0, 0, 1)], "0", 1, [0], cnc_count=1)
    records = [first, entry, _varlen(3) + b"abc" + b"\x00\x00"]
    _entries, phrases = _parse_index(records, 0)
    assert phrases == {0: "abc"}
    parser = _BodyMarkup({})
    parser.feed("<html><head><title>Metadata</title></head><body><p>Text</p></body></html>")
    parser.close()
    assert parser.found_body
    assert len(parser.root.children) == 1
    assert parser.root.children[0].text == "Text"


def test_kf8_multiple_fragments_keep_markup_navigation_and_row_id(tmp_path):
    from tools.kf8_regression_fixture import multifragment_book
    source = tmp_path / "multiple.azw3"
    multifragment_book(source)
    book = import_kf8(source)
    headings = [node for node in book.walk() if node.tag in ("h1", "h2")]
    assert [node.text for node in headings] == ["First", "Second"]
    assert [node.attributes["id"] for node in headings] == [
        item["anchor"] for item in book.properties["native_toc_entries"]]
    assert any(node.tag == "p" and node.text == "Second text" for node in book.walk())
    assert next(node.attributes["href"] for node in book.walk() if node.tag == "a").endswith("#target")


def test_kf8_reconstruction_work_limit(tmp_path, monkeypatch):
    from einkxt_book_converter.importers import kf8
    from tools.kf8_regression_fixture import multifragment_book
    source = tmp_path / "multiple.azw3"
    multifragment_book(source)
    monkeypatch.setattr(kf8, "MAX_RECONSTRUCTION_WORK", 100)
    with pytest.raises(MobiImportError, match="reconstruction exceeds"):
        import_kf8(source)


def test_mobi_dispatch_reuses_snapshot_for_kf8_and_combo(tmp_path, monkeypatch):
    from einkxt_book_converter.importers.mobi import import_mobi
    from tools.kf8_regression_fixture import combo_book, multifragment_book
    original = Path.open
    for name, create in (("standalone.azw3", multifragment_book), ("combined.mobi", combo_book)):
        source = tmp_path / name
        create(source)
        reads = []
        def counted_open(path, *args, **kwargs):
            if path == source and args and args[0] == "rb":
                reads.append(path)
            return original(path, *args, **kwargs)
        with monkeypatch.context() as patch:
            patch.setattr(Path, "open", counted_open)
            book = import_mobi(source)
        assert reads == [source]
        assert book.source_format == "azw3"
        assert any(node.text == "Second text" for node in book.walk())


def test_kf8_keeps_complete_skeleton_without_fragments(tmp_path):
    from tools.kf8_regression_fixture import skeleton_only_book
    source = tmp_path / "skeleton.azw3"
    skeleton_only_book(source)
    book = import_kf8(source)
    assert len(book.bodies) == 2
    assert [node.text for node in book.walk() if node.tag == "p"] == [
        "Skeleton-only text", "Inserted text"]


def test_kf8_combo_recovers_shared_cover_and_illustration(tmp_path):
    from tools.kf8_regression_fixture import shared_resource_combo
    from tools.mobile_mobi_interop import IMAGE, ILLUSTRATION
    source = tmp_path / "shared.mobi"
    shared_resource_combo(source)
    book = import_kf8(source)
    assert book.cover_bytes == IMAGE
    assert any(book.resources.get(node.attributes.get("src"), (None, None))[1] == ILLUSTRATION
               for node in book.walk() if node.tag == "img")
