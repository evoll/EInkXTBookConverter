from __future__ import annotations
from pathlib import Path
from uuid import uuid4
import shutil
from .calibre import convert_file as convert_with_calibre
from ..engine.native import can_convert_native, convert_native
from ..engine.book_images import supports_cover_override

def convert_file(source: Path, destination: Path, *, clean: bool = True, backend: str = "native", options=None) -> None:
    source, destination = Path(source), Path(destination)
    if not source.is_file():
        raise FileNotFoundError(source)
    if source.resolve() == destination.resolve():
        raise ValueError("Output path must differ from the source path.")
    if backend not in {"native", "calibre", "auto"}:
        raise ValueError(f"Unknown conversion backend: {backend}")
    if getattr(options, "cover_override", None) and not supports_cover_override(destination):
        raise ValueError("Cover edits require EPUB, FB2, FB3, MOBI or KF8 output.")
    if getattr(options, "cover_override", None) and (
        backend == "calibre" or not can_convert_native(source, destination)
    ):
        raise ValueError("Cover edits require native conversion for the selected formats.")
    if getattr(options, "metadata_overrides", None) and (
        backend == "calibre" or not can_convert_native(source, destination)
    ):
        raise ValueError("Metadata edits require native EPUB, FB2, FB3, MOBI or KF8 conversion.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Native is the default and preferred engine. Calibre is an explicit
    # fallback/optional backend, never a mandatory dependency.
    if backend in {"native", "auto"} and can_convert_native(source, destination):
        # Stage beside destination; publish only after native verification.
        staged = destination.with_name("." + uuid4().hex + "-" + destination.name)
        try:
            convert_native(source, staged, clean=clean, options=options)
            if not staged.is_file():
                raise RuntimeError("Native conversion completed without creating an output file.")
            staged.replace(destination)
        finally:
            staged.unlink(missing_ok=True)
        return
    if backend == "native":
        raise NotImplementedError(
            f"Native conversion for {source.suffix.upper()} → {destination.suffix.upper()} "
            "is not implemented yet. Use --backend calibre as an optional fallback."
        )
    staged = destination.with_name('.' + uuid4().hex + '-' + destination.name)
    try:
        convert_with_calibre(source, staged, clean=clean)
        if not staged.is_file():
            raise RuntimeError('Calibre conversion completed without creating an output file.')
        staged.replace(destination)
    finally:
        staged.unlink(missing_ok=True)
