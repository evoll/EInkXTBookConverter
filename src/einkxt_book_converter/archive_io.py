"""Read ZIP packages through a bounded snapshot of the source file."""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import zipfile


class ArchiveSizeError(ValueError):
    """The source archive exceeds the configured input limit."""


class _SnapshotReader:
    """Expose only the bytes present when the source was opened."""

    def __init__(self, stream, size: int):
        self._stream = stream
        self._size = size

    def tell(self):
        return self._stream.tell()

    def seek(self, offset, whence=os.SEEK_SET):
        if whence == os.SEEK_CUR:
            offset += self.tell()
        elif whence == os.SEEK_END:
            offset += self._size
        elif whence != os.SEEK_SET:
            raise ValueError("Invalid seek mode.")
        if offset < 0 or offset > self._size:
            raise OSError("Seek outside the archive snapshot.")
        return self._stream.seek(offset)

    def read(self, size=-1):
        remaining = max(0, self._size - self.tell())
        return self._stream.read(remaining if size is None or size < 0 else min(size, remaining))

    def seekable(self):
        return True

    def readable(self):
        return True


@contextmanager
def open_bounded_zip(path: Path, max_bytes: int):
    """Reject oversized sources before ZipFile reads the central directory."""
    with Path(path).open("rb") as stream:
        size = os.fstat(stream.fileno()).st_size
        if size > max_bytes:
            raise ArchiveSizeError(f"Archive input exceeds the {max_bytes}-byte safety limit.")
        with zipfile.ZipFile(_SnapshotReader(stream, size)) as archive:
            yield archive
