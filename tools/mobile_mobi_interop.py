#!/usr/bin/env python3
"""Exercise native/Android MOBI interoperability using a synthetic book."""
import base64
from pathlib import Path
import sys

from einkxt_book_converter.book_model import BookDocument, BookMetadata, ContentNode
from einkxt_book_converter.exporters.mobi import export_mobi
from einkxt_book_converter.exporters.kf8 import export_kf8
from einkxt_book_converter.importers.mobi import import_mobi

IMAGE = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==")
ILLUSTRATION = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==")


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
    elif action == "verify":
        for filename in ("android.mobi", "android-from-kf8.mobi"):
            book = import_mobi(root / filename)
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
