"""Build the cross-platform desktop bundle with native KFX extension and license notices."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    separator = ";" if os.name == "nt" else ":"
    command = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--windowed",
        "--hidden-import", "ebook_rs",
        "--add-data", f"{ROOT / 'THIRD_PARTY_NOTICES.md'}{separator}.",
        "--add-data", f"{ROOT / 'licenses' / 'ebook-rs-MIT.txt'}{separator}licenses",
        "--name", "EInkXTBookConverter",
        "packaging/desktop_entry.py",
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
