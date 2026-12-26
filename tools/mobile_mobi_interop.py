#!/usr/bin/env python3
"""Exercise native/Android MOBI interoperability using a synthetic book."""
import base64
from pathlib import Path
import sys
import struct

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.mobi import export_mobi
from einkxt_book_converter.exporters.kf8 import export_kf8
from einkxt_book_converter.importers.kf8 import import_kf8
from einkxt_book_converter.importers.mobi import import_mobi

IMAGE = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==")
ILLUSTRATION = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==")


def combine_mobi_kf8(mobi: bytes, kf8: bytes) -> bytes:
    def records(data: bytes) -> list[bytes]:
        count = struct.unpack_from(">H", data, 76)[0]
        offsets = [struct.unpack_from(">I", data, 78 + i * 8)[0] for i in range(count)]
        offsets.append(len(data))
        return [data[offsets[i]:offsets[i + 1]] for i in range(count)]

    parts = records(mobi) + [b"BOUNDARY"] + records(kf8)
    header = bytearray(mobi[:78])
    struct.pack_into(">H", header, 76, len(parts))
    offset = 78 + len(parts) * 8
    table = bytearray()
    for i, part in enumerate(parts):
        table.extend(struct.pack(">I", offset) + bytes([0]) + i.to_bytes(3, "big"))
        offset += len(part)
    return bytes(header) + bytes(table) + b"".join(parts)


def main() -> None:
    action, directory = sys.argv[1:]
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    if action == "create":
        book = BookDocument(
            metadata=BookMetadata(title="Книга", authors=["Автор"], language="ru",
                                  publisher="Издатель", identifiers=["urn:test:book"]),
            bodies=[ContentNode("body", children=[ContentNode("p", text="Проверка текста."),
                                                  ContentNode("image", attributes={"href": "images/figure.gif"})])],
            resources={"images/figure.gif": ("image/gif", ILLUSTRATION)},
            cover_bytes=IMAGE, cover_media_type="image/png",
        )
        export_mobi(book, root / "native.mobi")
        export_kf8(book, root / "native.azw3")
        chapters = BookDocument(metadata=BookMetadata(title="Главы", language="ru", authors=["Первый", "Второй"],
                                                       identifiers=["urn:test:one", "urn:test:two"]), bodies=[
            ContentNode("body", children=[ContentNode("h1", text="Первая глава"), ContentNode("p", text="Первый текст.")]),
            ContentNode("body", children=[ContentNode("h2", text="Вторая глава"), ContentNode("p", text="Второй текст.")]),
        ])
        export_kf8(chapters, root / "chapters.azw3")
        if __package__:
            from .kf8_regression_fixture import skeleton_only_book, shared_resource_combo
        else:
            from kf8_regression_fixture import skeleton_only_book, shared_resource_combo
        skeleton_only_book(root / "skeleton-only.azw3")
        shared_resource_combo(root / "shared-images.mobi")
        (root / "combo.mobi").write_bytes(combine_mobi_kf8(
            (root / "native.mobi").read_bytes(), (root / "native.azw3").read_bytes()))
    elif action == "verify":
        books = [import_mobi(root / name) for name in (
            "android.mobi", "android-from-kf8.mobi", "android-from-combo.mobi")]
        books.append(import_kf8(root / "android.azw3"))
        chapters = import_kf8(root / "android-chapters.azw3")
        assert chapters.metadata.authors == ["Первый", "Второй"], chapters.metadata.authors
        assert chapters.metadata.identifiers == ["urn:test:one", "urn:test:two"], chapters.metadata.identifiers
        toc = chapters.properties["native_toc_entries"]
        labels = [entry["label"] for entry in toc]
        assert "Первая глава" in labels and "Вторая глава" in labels, labels
        first = next(entry["body_index"] for entry in toc if entry["label"] == "Первая глава")
        second = next(entry["body_index"] for entry in toc if entry["label"] == "Вторая глава")
        assert first < second, toc
        shared = import_mobi(root / "android-shared-images.mobi")
        assert shared.cover_bytes == IMAGE
        assert any(shared.resources.get(node.attributes.get("src"), (None, None))[1] == ILLUSTRATION
                   for node in shared.walk() if node.tag == "img")
        linked = import_kf8(root / "android-links.azw3")
        links = {node.text: node.attributes["href"] for node in linked.walk()
                 if node.tag == "a"}
        assert links["Note"].endswith("0002.xhtml#note"), links
        assert links["Back"].endswith("0001.xhtml#ref"), links
        for book in books:
            assert book.metadata.title == "Книга"
            assert book.metadata.authors == ["Автор"]
            assert book.metadata.publisher == "Издатель"
            assert book.metadata.identifiers == ["urn:test:book"]
            assert book.cover_bytes == IMAGE
            figures = [node for node in book.walk() if node.tag == "img"]
            assert any(book.resources.get(node.attributes.get("src"), (None, None))[1] == ILLUSTRATION
                       for node in figures), "Inline illustration was not preserved"
            assert "Проверка текста." in "".join(node.text or "" for node in book.walk())
    else:
        raise ValueError("Expected create or verify")


if __name__ == "__main__":
    main()
