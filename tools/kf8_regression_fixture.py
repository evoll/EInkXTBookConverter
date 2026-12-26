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
