"""Private, persistent desktop library with original book copies."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import tempfile
import time
import uuid

MAX_BOOK_BYTES = 128 * 1024 * 1024


@dataclass(frozen=True)
class LibraryBook:
    id: str
    name: str
    title: str
    author: str
    size: int
    added_at: int
    position: int = 0
    favorite: bool = False
    pdf_position: int = 0

    @property
    def reading_position(self) -> int:
        return self.pdf_position if self.name.lower().endswith(".pdf") else self.position


def _valid_name(name: str) -> bool:
    return bool(name and name not in {".", "..", "record.json", "cover.jpg"} and len(name) <= 1024
                and Path(name).name == name and not re.search(r'[\\/\x00-\x1f]', name))


def _valid_id(value: str) -> bool:
    return bool(re.fullmatch(r"[a-f0-9]{32}", value))


def split_reader_text(text: str) -> list[str]:
    parts = []
    start = 0
    for i, char in enumerate(text, 1):
        if i - start >= 4000 or (i - start >= 1800 and char == "\n"):
            parts.append(text[start:i])
            start = i
    if start < len(text) or not parts:
        parts.append(text[start:])
    return parts


def search_reader_sections(parts: list[str], query: str) -> list[tuple[int, str]]:
    """One result per matching section; literal case-insensitive search."""
    needle = query.strip()
    if not needle:
        return []
    pattern = re.compile(re.escape(needle), re.IGNORECASE)
    result = []
    for index, part in enumerate(parts):
        match = pattern.search(part)
        if match is None:
            continue
        start, end = match.span()
        excerpt = ("…" if start > 40 else "") + part[max(0, start - 40):start]
        excerpt += part[start:min(end, start + 80)] + ("…" if end - start > 80 else "")
        excerpt += part[end:end + 70] + ("…" if end + 70 < len(part) else "")
        result.append((index, re.sub(r"\s+", " ", excerpt)))
    return result


class BookLibrary:
    def __init__(self, root: Path):
        self.root = root

    def path(self, book: LibraryBook) -> Path:
        if not _valid_id(book.id) or not _valid_name(book.name):
            raise ValueError("Invalid library record")
        return self.root / book.id / book.name

    def cover_path(self, book: LibraryBook) -> Path | None:
        cover = self.path(book).parent / "cover.jpg"
        return cover if cover.is_file() and cover.stat().st_size <= 256 * 1024 else None

    def list(self) -> list[LibraryBook]:
        self.root.mkdir(parents=True, exist_ok=True)
        books = []
        for directory in self.root.iterdir():
            if directory.is_symlink() or not directory.is_dir() or not _valid_id(directory.name):
                continue
            try:
                record = directory / "record.json"
                if record.stat().st_size > 64 * 1024:
                    continue
                data = json.loads(record.read_text(encoding="utf-8"))
                if data.pop("schema") != 1:
                    continue
                book = LibraryBook(**data)
                source = self.path(book)
                if (book.id == directory.name and type(book.size) is int
                        and 0 < book.size <= MAX_BOOK_BYTES and type(book.position) is int
                        and book.position >= 0 and type(book.added_at) is int
                        and isinstance(book.title, str) and isinstance(book.author, str)
                        and not source.is_symlink() and source.stat().st_size == book.size):
                    books.append(replace(book, favorite=self.is_favorite(book), pdf_position=self.read_pdf_position(book)))
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                continue
        return sorted(books, key=lambda book: book.added_at, reverse=True)

    @staticmethod
    def _write_record(directory: Path, book: LibraryBook) -> None:
        # Atomic replace preserves the prior record if writing is interrupted.
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                         prefix=".record-", delete=False) as stream:
            temporary = Path(stream.name)
            try:
                data = asdict(book)
                data.pop("favorite")
                data.pop("pdf_position")
                json.dump({"schema": 1, **data}, stream, ensure_ascii=False)
                stream.flush()
            except BaseException:
                stream.close()
                temporary.unlink(missing_ok=True)
                raise
        try:
            temporary.replace(directory / "record.json")
        finally:
            temporary.unlink(missing_ok=True)

    def add(self, source: Path) -> LibraryBook:
        from .conversion_options import ConversionOptions
        from .engine.native import import_native_book

        name = source.name
        if not _valid_name(name):
            raise ValueError("Invalid book name")
        self.root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=".import-", dir=self.root) as temporary:
            staging = Path(temporary)
            payload = staging / name
            digest = hashlib.sha256()
            length = 0
            with source.open("rb") as input_stream, payload.open("xb") as output_stream:
                while chunk := input_stream.read(64 * 1024):
                    length += len(chunk)
                    if length > MAX_BOOK_BYTES:
                        raise ValueError("Book exceeds the 128 MiB input safety limit")
                    digest.update(chunk)
                    output_stream.write(chunk)
            if not length:
                raise ValueError("Empty book")
            for book in self.list():
                if book.name != name or book.size != length:
                    continue
                with self.path(book).open("rb") as existing:
                    if hashlib.file_digest(existing, "sha256").digest() == digest.digest():
                        return book
            title, author = name, ""
            try:
                document = import_native_book(payload, ConversionOptions(pdf_ocr_mode="off"))
                metadata = document.metadata
                title = (metadata.title or name)[:2048]
                author = "; ".join(metadata.authors)[:4096]
                if document.cover_bytes and document.cover_media_type in {"image/jpeg", "image/png"}:
                    from PIL import Image, ImageOps
                    with Image.open(BytesIO(document.cover_bytes)) as image:
                        if image.width * image.height <= 16 * 1024 * 1024:
                            thumb = ImageOps.exif_transpose(image)
                            thumb.thumbnail((320, 320))
                            buffer = BytesIO()
                            thumb.convert("RGB").save(buffer, format="JPEG", quality=80)
                            if buffer.tell() <= 256 * 1024:
                                (staging / "cover.jpg").write_bytes(buffer.getvalue())
            except Exception:
                # The original is still useful for later conversion or repair.
                pass
            book = LibraryBook(uuid.uuid4().hex, name, title, author, length,
                               time.time_ns() // 1_000_000)
            self._write_record(staging, book)
            destination = self.root / book.id
            staging.rename(destination)
            return book

    def save_position(self, book: LibraryBook, position: int) -> LibraryBook:
        if type(position) is not int or position < 0:
            raise ValueError("Invalid reading position")
        updated = replace(book, position=position)
        self._write_record(self.path(book).parent, updated)
        return updated

    def _bookmark_path(self, book: LibraryBook) -> Path:
        source = self.path(book)
        path = source.parent / "bookmarks.json"
        if source.name.casefold() == path.name.casefold():
            raise ValueError("Book name conflicts with reader metadata")
        return path

    def read_bookmarks(self, book: LibraryBook) -> list[int]:
        """Invalid sidecars never hide or prevent reading the original book."""
        try:
            path = self._bookmark_path(book)
            if path.is_symlink() or path.stat().st_size > 8 * 1024 * 1024:
                return []
            values = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(values, list):
                return []
            return sorted({value for value in values if type(value) is int and value >= 0})
        except (OSError, ValueError, TypeError):
            return []

    def save_bookmarks(self, book: LibraryBook, positions: list[int]) -> None:
        if any(type(value) is not int or value < 0 for value in positions):
            raise ValueError("Invalid bookmark")
        path = self._bookmark_path(book)
        data = json.dumps(sorted(set(positions)))
        if len(data) > 8 * 1024 * 1024:
            raise ValueError("Bookmark sidecar exceeds safety limit")
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=".bookmarks-", delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(data)
                stream.flush()
            except BaseException:
                stream.close()
                temporary.unlink(missing_ok=True)
                raise
        try:
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)

    def _pdf_position_path(self, book: LibraryBook) -> Path:
        source = self.path(book)
        path = source.parent / "pdf-position"
        if source.name.casefold() == path.name.casefold():
            raise ValueError("Book name conflicts with reader metadata")
        return path

    def read_pdf_position(self, book: LibraryBook) -> int:
        try:
            path = self._pdf_position_path(book)
            if path.is_symlink() or path.stat().st_size > 32:
                return 0
            return max(0, int(path.read_text(encoding="ascii")))
        except (OSError, ValueError):
            return 0

    def save_pdf_position(self, book: LibraryBook, page: int) -> None:
        if type(page) is not int or page < 0:
            raise ValueError("Invalid PDF page")
        path = self._pdf_position_path(book)
        with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", dir=path.parent,
                                         prefix=".pdf-position-", delete=False) as stream:
            temporary = Path(stream.name)
            try:
                stream.write(str(page))
                stream.flush()
            except BaseException:
                stream.close()
                temporary.unlink(missing_ok=True)
                raise
        try:
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)

    def _favorite_path(self, book: LibraryBook) -> Path:
        source = self.path(book)
        path = source.parent / "favorite"
        if source.name.casefold() == path.name.casefold():
            raise ValueError("Book name conflicts with reader metadata")
        return path

    def is_favorite(self, book: LibraryBook) -> bool:
        try:
            path = self._favorite_path(book)
            return not path.is_symlink() and path.is_file()
        except (OSError, ValueError):
            return False

    def set_favorite(self, book: LibraryBook, favorite: bool) -> None:
        path = self._favorite_path(book)
        if favorite:
            try:
                with path.open("xb"):
                    pass
            except FileExistsError:
                if path.is_symlink() or not path.is_file():
                    raise ValueError("Invalid favorites marker")
        else:
            path.unlink(missing_ok=True)

    def remove(self, book: LibraryBook) -> None:
        shutil.rmtree(self.path(book).parent)

    def read_text(self, book: LibraryBook) -> str:
        from .conversion_options import ConversionOptions
        from .engine.native import import_native_book
        from .exporters.text import render_text

        source = self.path(book)
        if source.stat().st_size != book.size:
            raise ValueError("Book size changed")
        return render_text(import_native_book(source, ConversionOptions(pdf_ocr_mode="off")))
