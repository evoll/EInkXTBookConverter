"""Render the repository's shared SVG identity into native desktop icon assets."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    from PIL import Image

    app = QGuiApplication.instance() or QGuiApplication([])
    source = ROOT / "web" / "icon.svg"
    output_dir = ROOT / "packaging"
    output_dir.mkdir(parents=True, exist_ok=True)
    renderer = QSvgRenderer(str(source))
    if not renderer.isValid():
        raise RuntimeError(f"Invalid SVG icon: {source}")

    image = QImage(1024, 1024, QImage.Format.Format_RGBA8888)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    renderer.render(painter, QRectF(0, 0, 1024, 1024))
    painter.end()

    png = output_dir / "icon.png"
    if not image.save(str(png), "PNG"):
        raise RuntimeError("Unable to write PNG application icon.")

    pil_image = Image.open(png).convert("RGBA")
    ico = output_dir / "icon.ico"
    pil_image.save(ico, format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])

    if sys.platform == "darwin":
        iconset = output_dir / "EInkXTBookConverter.iconset"
        iconset.mkdir(exist_ok=True)
        sizes = {
            "icon_16x16.png": 16,
            "icon_16x16@2x.png": 32,
            "icon_32x32.png": 32,
            "icon_32x32@2x.png": 64,
            "icon_128x128.png": 128,
            "icon_128x128@2x.png": 256,
            "icon_256x256.png": 256,
            "icon_256x256@2x.png": 512,
            "icon_512x512.png": 512,
            "icon_512x512@2x.png": 1024,
        }
        for filename, size in sizes.items():
            resized = pil_image.resize((size, size), Image.Resampling.LANCZOS)
            resized.save(iconset / filename, format="PNG")
        icns = output_dir / "icon.icns"
        subprocess.run(["iconutil", "-c", "icns", "-o", str(icns), str(iconset)], check=True)

    del app
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
