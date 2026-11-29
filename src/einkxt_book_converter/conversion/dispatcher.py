from __future__ import annotations
from pathlib import Path
import shutil
from .calibre import convert_file as convert_with_calibre
from ..engine.native import can_convert_native, convert_native

def convert_file(source: Path, destination: Path, *, clean: bool = True, backend: str = "native", options=None) -> None:
    source, destination = Path(source), Path(destination)
    if not source.is_file():
        raise FileNotFoundError(source)
    if source.resolve() == destination.resolve():
        raise ValueError("Output path must differ from the source path.")
    if backend not in {"native", "calibre", "auto"}:
        raise ValueError(f"Unknown conversion backend: {backend}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Native is the default and preferred engine. Calibre is an explicit
    # fallback/optional backend, never a mandatory dependency.
    if backend in {"native", "auto"} and can_convert_native(source, destination):
        convert_native(source, destination, clean=clean, options=options)
        return
    if backend == "native":
        raise NotImplementedError(
            f"Native conversion for {source.suffix.upper()} → {destination.suffix.upper()} "
            "is not implemented yet. Use --backend calibre as an optional fallback."
        )
    convert_with_calibre(source, destination, clean=clean)
