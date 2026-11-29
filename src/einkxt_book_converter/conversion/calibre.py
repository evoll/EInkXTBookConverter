from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class BackendUnavailable(RuntimeError):
    pass


def find_ebook_convert() -> str | None:
    """Return the ebook-convert executable path if available."""
    return shutil.which("ebook-convert")


def convert_file(source: Path, destination: Path, *, clean: bool = True) -> None:
    """Convert one book using Calibre, without modifying the source.

    Same-format conversion is intentionally a byte-for-byte copy. Running a
    format through an import/export round trip can discard source-specific
    semantics (for example, FB2 section/title hierarchy). A future native
    cleanup pass must be explicitly format-aware and preserve those semantics.
    """
    source = source.resolve()
    destination = destination.resolve()

    if not source.is_file():
        raise FileNotFoundError(source)
    if source == destination:
        raise ValueError("Output path must differ from the source path.")

    destination.parent.mkdir(parents=True, exist_ok=True)

    if source.suffix.casefold() == destination.suffix.casefold():
        shutil.copy2(source, destination)
        if not destination.exists() or destination.stat().st_size != source.stat().st_size:
            raise RuntimeError("Same-format copy failed validation.")
        return

    executable = find_ebook_convert()
    if not executable:
        raise BackendUnavailable(
            "Calibre's ebook-convert was not found. Install Calibre and ensure its CLI is on PATH."
        )

    # Do not use --pretty-print as a cleanup option. It is not a semantic
    # repair engine and must not be used to claim that structure was improved.
    command = [executable, str(source), str(destination)]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "No backend details provided.").strip()
        raise RuntimeError(f"Conversion failed (exit {result.returncode}):\\n{detail}")
    if not destination.exists() or destination.stat().st_size == 0:
        raise RuntimeError("Backend reported success but output file is missing or empty.")
