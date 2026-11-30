from __future__ import annotations

import sys
import tarfile
import zipfile
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
wheels = sorted(root.glob("*.whl"))
sdists = sorted(root.glob("*.tar.gz"))
if len(wheels) != 1 or len(sdists) != 1:
    raise SystemExit(f"Expected one wheel and one sdist in {root}; found {len(wheels)} wheel(s), {len(sdists)} sdist(s)")

required = {
    "index.html",
    "app.js",
    "style.css",
    "icon.svg",
    "format_core.wasm.b64",
}
with zipfile.ZipFile(wheels[0]) as archive:
    names = archive.namelist()
    web_files = {Path(name).name for name in names if "/share/einkxt-book-converter/web/" in name}
    missing = required - web_files
    if missing:
        raise SystemExit(f"Wheel is missing web assets: {sorted(missing)}")
    if "einkxt_book_converter/ui/icon.svg" not in names:
        raise SystemExit("Wheel is missing the packaged desktop SVG icon")
    if not any(name.endswith("/web/wasm/format_core.wasm.b64") for name in names):
        raise SystemExit("Wheel is missing the browser WebAssembly format core")
    if not any(name.endswith(".dist-info/entry_points.txt") for name in names):
        raise SystemExit("Wheel has no console entry-point metadata")
with tarfile.open(sdists[0], "r:gz") as archive:
    names = archive.getnames()
    missing = [
        f"web/{asset}" for asset in required
        if asset != "format_core.wasm.b64"
        and not any(member.endswith(f"/web/{asset}") for member in names)
    ]
    if not any(member.endswith("/web/wasm/format_core.wasm.b64") for member in names):
        missing.append("web/wasm/format_core.wasm.b64")
    if missing:
        raise SystemExit(f"Source distribution is missing web assets: {missing}")
    if not any(member.endswith("/src/einkxt_book_converter/ui/icon.svg") for member in names):
        raise SystemExit("Source distribution is missing the packaged desktop SVG icon")
    if not any(member.endswith("/web/wasm/format_core.wasm.b64") for member in names):
        raise SystemExit("Source distribution is missing the browser WebAssembly format core")
print(f"Distribution audit passed: {wheels[0].name}, {sdists[0].name}; all web assets and console scripts are packaged.")
