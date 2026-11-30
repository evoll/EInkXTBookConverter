"""Native KFX writer backed by the MIT-licensed ebook-rs engine."""
from __future__ import annotations

from pathlib import Path

from ..book_model import BookDocument
from ..exporters.epub import export_epub

MAX_KFX_OUTPUT_SIZE = 512 * 1024 * 1024


class KfxExportError(ValueError):
    pass


def export_kfx(book: BookDocument, path: Path) -> None:
    path = Path(path)
    if not book.bodies:
        raise KfxExportError("Cannot export an empty book to KFX.")
    try:
        from ebook_rs import PyBook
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
        try:
            source_book = PyBook.open(str(epub_path))
            output = source_book.export_kfx_bytes()
        except Exception as exc:
            raise KfxExportError(f"ebook-rs could not generate a KFX container: {exc}") from exc
    if not isinstance(output, (bytes, bytearray)) or not output.startswith(b"CONT"):
        raise KfxExportError("KFX engine returned a container without the expected CONT signature.")
    if len(output) > MAX_KFX_OUTPUT_SIZE:
        raise KfxExportError("KFX output exceeds the 512 MiB safety limit.")
    path.write_bytes(output)
