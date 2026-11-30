from __future__ import annotations

import importlib.util
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "package_installers", ROOT / "tools" / "package_installers.py"
)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_portable_archive_contains_app_and_data_but_not_installer(tmp_path: Path):
    bundle = tmp_path / "EInkXTBookConverter"
    (bundle / "data").mkdir(parents=True)
    (bundle / "EInkXTBookConverter.exe").write_bytes(b"portable executable")
    (bundle / "data" / "python-runtime.dll").write_bytes(b"runtime")
    # The installer is intentionally created in release-assets, not in the PyInstaller bundle.
    installer = tmp_path / "EInkXTBookConverter-Setup.exe"
    installer.write_bytes(b"installer")
    archive_path = tmp_path / "portable.zip"

    MODULE.zip_bundle(bundle, archive_path, "EInkXTBookConverter")

    with zipfile.ZipFile(archive_path) as archive:
        members = set(archive.namelist())
    assert "EInkXTBookConverter/EInkXTBookConverter.exe" in members
    assert "EInkXTBookConverter/data/python-runtime.dll" in members
    assert not any(name.endswith("-Setup.exe") for name in members)
    assert not any("/_internal/" in name for name in members)
    assert installer.is_file()
