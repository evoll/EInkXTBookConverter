"""Native KFX writer backed by the MIT-licensed ebook-rs engine."""
from __future__ import annotations

from pathlib import Path
import re
import zipfile

from ..book_model import BookDocument
from ..exporters.epub import export_epub

MAX_KFX_OUTPUT_SIZE = 512 * 1024 * 1024


class KfxExportError(ValueError):
    pass


def _normalize_xhtml_prefixes(source: Path, destination: Path) -> None:
    """Use default XHTML namespaces for the ebook-rs HTML parser.

    The native EPUB writer emits valid prefixed XHTML. The adapter's parser
    otherwise treats the prefixed head and title as body text.
    """
    with zipfile.ZipFile(source) as incoming, zipfile.ZipFile(destination, "w") as outgoing:
        for entry in incoming.infolist():
            data = incoming.read(entry)
            if entry.filename.lower().endswith((".xhtml", ".html")):
                declaration = re.search(rb'xmlns:([A-Za-z_][\w.-]*)="http://www.w3.org/1999/xhtml"', data)
                if declaration:
                    prefix = declaration.group(1)
                    data = data.replace(declaration.group(0),
                        b'xmlns="http://www.w3.org/1999/xhtml" ' + declaration.group(0), 1)
                    data = re.sub(rb'(<\/?)' + re.escape(prefix) + rb':', rb'\1', data)
            outgoing.writestr(entry, data)


def export_kfx(book: BookDocument, path: Path) -> None:
    path = Path(path)
    if not book.bodies:
        raise KfxExportError("Cannot export an empty book to KFX.")
    try:
        from ebook_rs import Book
    except ImportError as exc:
        raise KfxExportError(
            "Native KFX support requires the optional ebook-rs package. "
            "Install EInkXT Book Converter with the [kfx] extra."
        ) from exc

    path.parent.mkdir(parents=True, exist_ok=True)
    import tempfile
    with tempfile.TemporaryDirectory(prefix="einkxt-kfx-") as temp_dir:
        epub_path = Path(temp_dir) / "source.epub"
        export_epub(book, epub_path, version="3.0")
        normalized_path = Path(temp_dir) / "normalized.epub"
        _normalize_xhtml_prefixes(epub_path, normalized_path)
        try:
            source_book = Book.open(str(normalized_path))
            output = source_book.export_kfx_bytes()
        except Exception as exc:
            raise KfxExportError(f"ebook-rs could not generate a KFX container: {exc}") from exc
    if not isinstance(output, (bytes, bytearray)) or not output.startswith(b"CONT"):
        raise KfxExportError("KFX engine returned a container without the expected CONT signature.")
    if len(output) > MAX_KFX_OUTPUT_SIZE:
        raise KfxExportError("KFX output exceeds the 512 MiB safety limit.")
    path.write_bytes(output)
