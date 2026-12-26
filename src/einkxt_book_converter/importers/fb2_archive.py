"""Safe importer for ZIP-compressed FictionBook 2 (.fb2.zip / .fbz)."""
from __future__ import annotations

import zipfile
from pathlib import Path, PurePosixPath

from ..archive_io import ArchiveSizeError, open_bounded_zip
from .fb2 import import_fb2_bytes

MAX_ARCHIVE_SIZE = 256 * 1024 * 1024
MAX_MEMBERS = 10000
MAX_TOTAL_SIZE = 256 * 1024 * 1024
MAX_MEMBER_SIZE = 256 * 1024 * 1024


class FB2ArchiveError(ValueError):
    pass


def _validated_members(archive: zipfile.ZipFile):
    infos = archive.infolist()
    if not infos or len(infos) > MAX_MEMBERS:
        raise FB2ArchiveError("FB2 ZIP has no entries or exceeds the member-count limit.")
    names: set[str] = set()
    total = 0
    for info in infos:
        name = info.filename
        path = PurePosixPath(name)
        if (not name or name.startswith("/") or "\\" in name or "\x00" in name
                or any(part in {"", ".", ".."} for part in name.rstrip("/").split("/"))):
            raise FB2ArchiveError("FB2 ZIP contains an unsafe member path.")
        normalized = name.rstrip("/").casefold()
        if normalized in names:
            raise FB2ArchiveError("FB2 ZIP contains duplicate or colliding member names.")
        names.add(normalized)
        if info.flag_bits & 1:
            raise FB2ArchiveError("Encrypted FB2 ZIP members are unsupported.")
        if info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
            raise FB2ArchiveError("FB2 ZIP uses an unsupported compression method.")
        if info.file_size > MAX_MEMBER_SIZE:
            raise FB2ArchiveError("FB2 ZIP member exceeds the 256 MiB limit.")
        total += info.file_size
        if total > MAX_TOTAL_SIZE:
            raise FB2ArchiveError("FB2 ZIP exceeds the 256 MiB expanded-size limit.")
        if info.file_size and (not info.compress_size or info.file_size / info.compress_size > 1000):
            raise FB2ArchiveError("FB2 ZIP member exceeds the expansion-ratio limit.")
        if info.is_dir():
            continue
        mode = (info.external_attr >> 16) & 0xFFFF
        if mode and (mode & 0o170000) == 0o120000:
            raise FB2ArchiveError("Symbolic links are not allowed in FB2 ZIP.")
    return infos


def import_fb2_zip(path: Path):
    """Import one FB2 XML document from a ZIP archive without extracting paths."""
    path = Path(path)
    try:
        with open_bounded_zip(path, MAX_ARCHIVE_SIZE) as archive:
            infos = _validated_members(archive)
            candidates = [i for i in infos if not i.is_dir() and i.filename.lower().endswith(".fb2")]
            if len(candidates) != 1:
                raise FB2ArchiveError("FB2 ZIP must contain exactly one .fb2 document.")
            info = candidates[0]
            with archive.open(info) as source:
                payload = source.read(MAX_MEMBER_SIZE + 1)
            if len(payload) != info.file_size or len(payload) > MAX_MEMBER_SIZE:
                raise FB2ArchiveError("FB2 ZIP document size is invalid.")
    except FB2ArchiveError:
        raise
    except ArchiveSizeError as exc:
        raise FB2ArchiveError(f"Invalid FB2 ZIP: {exc}") from exc
    except (OSError, zipfile.BadZipFile, RuntimeError, EOFError) as exc:
        raise FB2ArchiveError(f"Invalid or unreadable FB2 ZIP: {exc}") from exc
    book = import_fb2_bytes(payload)
    book.source_format = "fb2.zip"
    return book
