"""Small synthetic KF8 fixture for native and browser reconstruction tests."""
import struct
from pathlib import Path

from einkxt_book_converter.exporters.kf8 import _make_index, _position_uri


def multifragment_book(path: Path) -> None:
    skeleton = b"<html><body><div></div><div></div></body></html>"
    second_heading = b'<h2 title="x > y">'
    second = second_heading + b'Second</h2><p id="target">Second text</p>'
    target = second.index(b">", second.index(b'<p id=')) + 1
    link = _position_uri(1, target).encode("ascii")
    first = b'<h1>First</h1><p>First text <a href="' + link + b'">Next</a></p>'
    raw = skeleton + first + second
    insert1 = skeleton.index(b"</div>")
    insert2 = skeleton.rindex(b"</div>") + len(first)
    skel, skel_data, _, _ = _make_index(
        [(1, 1, 1, 0), (6, 2, 2, 0), (0, 0, 0, 1)],
        [("0", {1: [2], 6: [0, len(skeleton)]}, "")], cnc_count=0)
    # Tag 4 is a sequence number, not the global fragment table row (FID).
    frag, frag_data, frag_labels, _ = _make_index(
        [(2, 1, 1, 0), (3, 1, 2, 0), (4, 1, 4, 0), (6, 2, 8, 0), (0, 0, 0, 1)],
        [(str(insert1), {2: [0], 3: [0], 4: [0], 6: [0, len(first)]}, "kindle:pos:fid:0000:off:0000000000"),
         (str(insert2), {2: [1], 3: [0], 4: [0], 6: [len(first), len(second)]}, "kindle:pos:fid:0001:off:0000000000")],
        label_tag=2)
    ncx, ncx_data, labels, _ = _make_index(
        [(3, 1, 1, 0), (4, 1, 2, 0), (6, 2, 4, 0), (0, 0, 0, 1)],
        [("0", {3: [0], 4: [0], 6: [0, len(b"<h1>")]}, "First"),
         ("1", {3: [1], 4: [1], 6: [1, len(second_heading)]}, "Second")],
        label_tag=3)
    r0 = bytearray(264)
    struct.pack_into(">H", r0, 0, 1)
    struct.pack_into(">IHH", r0, 4, len(raw), 1, 4096)
    r0[16:20] = b"MOBI"
    struct.pack_into(">III", r0, 20, 248, 248, 65001)
    struct.pack_into(">I", r0, 36, 8)
    struct.pack_into(">I", r0, 108, 0xffffffff)
    struct.pack_into(">I", r0, 192, 2)
    struct.pack_into(">III", r0, 244, 7 + len(frag_labels), 5, 3)
    fdst = b"FDST" + struct.pack(">IIII", 20, 1, 0, len(raw))
    records = [bytes(r0), raw, fdst, skel, skel_data, frag, frag_data,
               *frag_labels, ncx, ncx_data, *labels]
    header = bytearray(78)
    header[60:68] = b"BOOKMOBI"
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray()
    position = 78 + len(records) * 8
    for i, record in enumerate(records):
        table.extend(struct.pack(">II", position, i))
        position += len(record)
    path.write_bytes(bytes(header) + bytes(table) + b"".join(records))


def combo_book(path: Path) -> None:
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.mobi import export_mobi
    if __package__:
        from .mobile_mobi_interop import combine_mobi_kf8
    else:
        from mobile_mobi_interop import combine_mobi_kf8

    legacy = path.with_suffix(".legacy.mobi")
    modern = path.with_suffix(".modern.azw3")
    old = BookDocument(metadata=BookMetadata(title="Legacy"), bodies=[
        ContentNode("body", children=[ContentNode("p", text="Legacy-only text")])
    ])
    export_mobi(old, legacy)
    multifragment_book(modern)
    path.write_bytes(combine_mobi_kf8(legacy.read_bytes(), modern.read_bytes()))


def skeleton_only_book(path: Path) -> None:
    """A primary XHTML skeleton can be complete without inserted fragments."""
    first = b"<html><body><h1>First</h1><p>Skeleton-only text</p></body></html>"
    second = b"<html><body><h2>Second</h2><p></p></body></html>"
    fragment = b"Inserted text"
    raw = first + second + fragment
    offset = len(first)
    skel, skel_data, _, _ = _make_index(
        [(1, 1, 1, 0), (6, 2, 2, 0), (0, 0, 0, 1)],
        [("0", {1: [0], 6: [0, len(first)]}, ""),
         ("1", {1: [1], 6: [offset, len(second)]}, "")], cnc_count=0)
    frag, frag_data, frag_labels, _ = _make_index(
        [(2, 1, 1, 0), (3, 1, 2, 0), (4, 1, 4, 0), (6, 2, 8, 0), (0, 0, 0, 1)],
        [(str(offset + second.index(b"</p>")), {2: [0], 3: [1], 4: [0], 6: [0, len(fragment)]},
          "kindle:pos:fid:0000:off:0000000000")], label_tag=2)
    header = bytearray(264)
    struct.pack_into(">H", header, 0, 1)
    struct.pack_into(">IHH", header, 4, len(raw), 1, 4096)
    header[16:20] = b"MOBI"
    struct.pack_into(">III", header, 20, 248, 248, 65001)
    struct.pack_into(">I", header, 36, 8)
    struct.pack_into(">I", header, 108, 0xffffffff)
    struct.pack_into(">I", header, 192, 2)
    struct.pack_into(">III", header, 244, 0xffffffff, 5, 3)
    fdst = b"FDST" + struct.pack(">IIII", 20, 1, 0, len(raw))
    records = [bytes(header), raw, fdst, skel, skel_data, frag, frag_data, *frag_labels]
    pdb = bytearray(78)
    pdb[60:68] = b"BOOKMOBI"
    struct.pack_into(">H", pdb, 76, len(records))
    table = bytearray()
    position = 78 + len(records) * 8
    for i, record in enumerate(records):
        table.extend(struct.pack(">II", position, i))
        position += len(record)
    path.write_bytes(bytes(pdb) + bytes(table) + b"".join(records))


def shared_resource_combo(path: Path) -> None:
    from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
    from einkxt_book_converter.exporters.mobi import export_mobi
    from einkxt_book_converter.exporters.kf8 import export_kf8
    if __package__:
        from .mobile_mobi_interop import combine_mobi_kf8, IMAGE, ILLUSTRATION
    else:
        from mobile_mobi_interop import combine_mobi_kf8, IMAGE, ILLUSTRATION

    book = BookDocument(metadata=BookMetadata(title="Shared images"), bodies=[
        ContentNode("body", children=[ContentNode("p", text="Modern text"),
                                      ContentNode("image", attributes={"href": "images/figure.gif"})])
    ], resources={"images/figure.gif": ("image/gif", ILLUSTRATION),
                  "images/einkxt-cover": ("image/png", IMAGE)},
       cover_bytes=IMAGE, cover_media_type="image/png")
    legacy = path.with_suffix(".legacy.mobi")
    modern = path.with_suffix(".modern.azw3")
    export_mobi(book, legacy)
    export_kf8(book, modern)
    data = modern.read_bytes()
    count = struct.unpack_from(">H", data, 76)[0]
    offsets = [struct.unpack_from(">I", data, 78 + i * 8)[0] for i in range(count)]
    offsets.append(len(data))
    records = [data[offsets[i]:offsets[i + 1]] for i in range(count)]
    header = bytearray(records[0])
    resource_start = struct.unpack_from(">I", header, 108)[0]
    struct.pack_into(">I", header, 108, 0xffffffff)
    records = [bytes(header), *records[1:resource_start]]
    pdb = bytearray(data[:78])
    struct.pack_into(">H", pdb, 76, len(records))
    table = bytearray()
    position = 78 + len(records) * 8
    for i, record in enumerate(records):
        table.extend(struct.pack(">II", position, i))
        position += len(record)
    modern_data = bytes(pdb) + bytes(table) + b"".join(records)
    path.write_bytes(combine_mobi_kf8(legacy.read_bytes(), modern_data))
