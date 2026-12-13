from __future__ import annotations

from dataclasses import dataclass

from ..book_model import BookDocument


@dataclass(frozen=True)
class BookImage:
    path: str
    media_type: str
    data: bytes
    cover: bool = False


def book_images(book: BookDocument) -> list[BookImage]:
    """List a book's image resources with its cover first, without copying payloads."""
    images = []
    cover = None
    for path, (media, data) in book.resources.items():
        if not media.lower().startswith("image/"):
            continue
        if cover is None and data is book.cover_bytes:
            cover = BookImage(path, media, data, cover=True)
        else:
            images.append(BookImage(path, media, data))
    if cover is None and book.cover_bytes is not None:
        media = book.cover_media_type or "application/octet-stream"
        cover = BookImage("", media, book.cover_bytes, cover=True)
    if cover is not None:
        images.insert(0, cover)
    return images
