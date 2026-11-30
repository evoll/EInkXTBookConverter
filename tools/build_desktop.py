"""Build the cross-platform desktop bundle with native KFX extension and license notices."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    separator = ";" if os.name == "nt" else ":"
    from io import BytesIO
    import cairosvg
    from PIL import Image

    icon_png = ROOT / "packaging" / "icon.png"
    icon_png.parent.mkdir(parents=True, exist_ok=True)
    cairosvg.svg2png(url=str(ROOT / "web" / "icon.svg"), write_to=str(icon_png), output_width=512, output_height=512)
    icon_ico = ROOT / "packaging" / "icon.ico"
    Image.open(icon_png).save(icon_ico, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    icon = icon_ico if os.name == "nt" else icon_png

    command = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--windowed",
        "--hidden-import", "ebook_rs",
        "--add-data", f"{ROOT / 'THIRD_PARTY_NOTICES.md'}{separator}.",
        "--add-data", f"{ROOT / 'licenses' / 'ebook-rs-MIT.txt'}{separator}licenses",
        "--name", "EInkXTBookConverter",
        "--icon", str(icon),
        "packaging/desktop_entry.py",
    ]
    subprocess.run(command, cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
