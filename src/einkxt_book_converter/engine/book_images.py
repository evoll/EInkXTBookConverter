from __future__ import annotations

from dataclasses import dataclass

from ..book_model import BookDocument


def supports_cover_override(destination) -> bool:
    name = str(destination).lower()
    return name.endswith((".epub", ".kepub", ".epub2", ".epub3", ".fb2", ".fb2.zip",
                          ".fbz", ".fb3", ".fb3.zip", ".mobi", ".azw", ".azw3", ".azw8"))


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


def validate_cover_override(values: object) -> dict[str, str]:
    """Validate an output-only cover action referencing an imported resource."""
    if values is None or values == {}:
        return {}
    if not isinstance(values, dict):
        raise ValueError("Cover override must be an object.")
    action = values.get("action")
    if action == "remove" and set(values) == {"action"}:
        return {"action": "remove"}
    if action != "set" or set(values) != {"action", "path"}:
        raise ValueError("Cover override must select an image resource or remove the cover.")
    path = values.get("path")
    if (not isinstance(path, str) or not path or len(path) > 2048
            or any(ord(char) < 32 or ord(char) == 127 for char in path)):
        raise ValueError("Cover resource path is invalid.")
    return {"action": "set", "path": path}


def validate_image_optimization_exclusions(values: object) -> list[str]:
    """Validate the per-book resource keys skipped by image optimization."""
    if values is None:
        return []
    if not isinstance(values, (list, tuple)) or len(values) > 5000:
        raise ValueError("Image optimization exclusions must be a list of resource paths.")
    output = []
    seen = set()
    for path in values:
        if (not isinstance(path, str) or not path or len(path) > 2048
                or any(ord(char) < 32 or ord(char) == 127 for char in path)):
            raise ValueError("An image optimization exclusion path is invalid.")
        if path not in seen:
            seen.add(path)
            output.append(path)
    return output


def apply_cover_override(book: BookDocument, values: object) -> None:
    """Apply a validated per-export cover change without mutating source bytes."""
    override = validate_cover_override(values)
    if not override:
        return
    if override["action"] == "remove":
        book.cover_bytes = None
        book.cover_media_type = None
        return
    path = override["path"]
    resource = book.resources.get(path)
    if resource is None or not resource[0].lower().startswith("image/"):
        raise ValueError("The selected cover does not match an embedded image resource.")
    book.cover_media_type, book.cover_bytes = resource
