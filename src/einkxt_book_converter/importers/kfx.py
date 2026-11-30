"""Native DRM-free KFX container adapter backed by the MIT-licensed ebook-rs engine."""
from __future__ import annotations

import tempfile
from pathlib import Path

from ..book_model import BookDocument
from .epub import import_epub

MAX_KFX_FILE_SIZE = 512 * 1024 * 1024


class KfxImportError(ValueError):
    pass


def is_kfx_file(path: Path) -> bool:
    try:
        with Path(path).open("rb") as stream:
            return stream.read(4) == b"CONT"
    except OSError:
        return False


def _pybook(path: Path):
    try:
        from ebook_rs import PyBook
    except ImportError as exc:
        raise KfxImportError(
            "Native KFX support requires the optional ebook-rs package. "
            "Install EInkXT Book Converter with the [kfx] extra."
        ) from exc
    try:
        return PyBook.open(str(path))
    except Exception as exc:
        raise KfxImportError(f"ebook-rs could not parse this KFX book: {exc}") from exc


def import_kfx(path: Path) -> BookDocument:
    path = Path(path)
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise KfxImportError(f"Cannot stat KFX file: {exc}") from exc
    if size > MAX_KFX_FILE_SIZE:
        raise KfxImportError("KFX file exceeds the 512 MiB input safety limit.")
    if not is_kfx_file(path):
        raise KfxImportError("File does not have the recognized monolithic KFX CONT signature.")

    source_book = _pybook(path)
    try:
        epub_bytes = source_book.export_epub3_bytes()
    except Exception as exc:
        raise KfxImportError(f"Cannot convert KFX content to an EPUB package: {exc}") from exc
    if not isinstance(epub_bytes, (bytes, bytearray)) or not epub_bytes.startswith(b"PK"):
        raise KfxImportError("KFX parser did not produce a valid EPUB ZIP package.")
    if len(epub_bytes) > MAX_KFX_FILE_SIZE:
        raise KfxImportError("Expanded KFX EPUB exceeds the 512 MiB safety limit.")

    with tempfile.TemporaryDirectory(prefix="einkxt-kfx-") as temp_dir:
        epub_path = Path(temp_dir) / "kfx-converted.epub"
        epub_path.write_bytes(epub_bytes)
        try:
            book = import_epub(epub_path)
        except Exception as exc:
            raise KfxImportError(f"Generated EPUB could not be imported: {exc}") from exc
    book.source_format = "kfx"
    book.diagnostics.append(
        "KFX was parsed by the optional MIT-licensed ebook-rs engine and normalized through EPUB 3. "
        "Only readable DRM-free monolithic KFX containers are supported; encrypted multi-file KFX-ZIP "
        "packages, DRM, Kindle in Motion and specialized notebook variants are not supported."
    )
    book.properties["kfx_engine"] = "ebook-rs"
    return book


def import_azw8(path: Path) -> BookDocument:
    """Dispatch AZW8 by container magic: KFX CONT or standalone KF8/AZW3."""
    if is_kfx_file(path):
        return import_kfx(path)
    from .kf8 import import_kf8
    return import_kf8(path)
