"""Pure helpers for mapping desktop format labels to output paths/options."""
from __future__ import annotations


def output_spec(label: str) -> tuple[str, str]:
    """Return (extension, EPUB version) for a desktop format label."""
    normalized = " ".join(label.casefold().strip().split())
    mapping = {
        "epub 3": ("epub", "epub3"),
        "epub 2": ("epub", "epub2"),
        "kepub": ("kepub.epub", "auto"),
        "fb2": ("fb2", "auto"),
        "fb2.zip": ("fb2.zip", "auto"),
        "fb3": ("fb3", "auto"),
        "fb3.zip": ("fb3.zip", "auto"),
        "txt": ("txt", "auto"),
        "plain text": ("txt", "auto"),
        "markdown": ("md", "auto"),
        "md": ("md", "auto"),
        "azw3": ("azw3", "auto"),
        "azw3 (native)": ("azw3", "auto"),
        "azw8 (native)": ("azw8", "auto"),
        "mobi (native)": ("mobi", "auto"),
        "azw": ("azw", "auto"),
        "azw (native mobi6-compatible)": ("azw", "auto"),
        "mobi": ("mobi", "auto"),
        "pdf": ("pdf", "auto"),
        "rtf (native)": ("rtf", "auto"),
        "rtf": ("rtf", "auto"),
        "odt (native)": ("odt", "auto"),
        "odt": ("odt", "auto"),
        "docx (native)": ("docx", "auto"),
        "docx": ("docx", "auto"),
        "kfx": ("kfx", "auto"),
        "kfx (native)": ("kfx", "auto"),
    }
    try:
        return mapping[normalized]
    except KeyError as exc:
        raise ValueError(f"Unsupported desktop output format: {label}") from exc
