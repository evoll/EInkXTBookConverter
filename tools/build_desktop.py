"""Build the cross-platform desktop bundle with the shared native app icon."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    separator = ";" if os.name == "nt" else ":"
    subprocess.run([sys.executable, "tools/audit_web_version.py"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "tools/generate_icon_assets.py"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "tools/build_wasm_core.py"], cwd=ROOT, check=True)

    if sys.platform == "win32":
        icon = ROOT / "packaging" / "icon.ico"
    elif sys.platform == "darwin":
        icon = ROOT / "packaging" / "icon.icns"
    else:
        icon = ROOT / "packaging" / "icon.png"

    command = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--windowed",
        "--contents-directory", "data",
        "--hidden-import", "ebook_rs",
        "--add-data", f"{ROOT / 'THIRD_PARTY_NOTICES.md'}{separator}.",
        "--add-data", f"{ROOT / 'licenses' / 'ebook-rs-MIT.txt'}{separator}licenses",
        "--add-data", f"{ROOT / 'packaging' / 'icon.png'}{separator}packaging",
        "--name", "EInkXTBookConverter",
        "--icon", str(icon),
        "packaging/desktop_entry.py",
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
