"""Regression tests for portable desktop bundle layout."""

from __future__ import annotations

import importlib.util
import os
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load_script(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_portable_zip_uses_data_directory_and_excludes_installer(tmp_path: Path) -> None:
    package = _load_script("package_installers_under_test", ROOT / "tools" / "package_installers.py")
    bundle = tmp_path / "EInkXTBookConverter"
    (bundle / "data").mkdir(parents=True)
    (bundle / "EInkXTBookConverter.exe").write_bytes(b"portable-executable")
    (bundle / "data" / "python-runtime.dat").write_bytes(b"runtime")
    installer = tmp_path / "EInkXTBookConverter-setup.exe"
    installer.write_bytes(b"installer")
    archive_path = tmp_path / "portable.zip"

    package.zip_bundle(bundle, archive_path, "EInkXTBookConverter")

    with zipfile.ZipFile(archive_path) as archive:
        names = set(archive.namelist())
        assert "EInkXTBookConverter/EInkXTBookConverter.exe" in names
        assert "EInkXTBookConverter/data/python-runtime.dat" in names
        assert not any("_internal" in name for name in names)
        assert not any("setup.exe" in name for name in names)
        assert b"runtime" == archive.read("EInkXTBookConverter/data/python-runtime.dat")


def test_pyinstaller_build_uses_data_contents_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    build = _load_script("build_desktop_under_test", ROOT / "tools" / "build_desktop.py")
    monkeypatch.setattr(build, "ROOT", tmp_path)
    monkeypatch.setattr(build.sys, "platform", "win32")
    calls: list[list[str]] = []

    def fake_run(command: list[str], *, cwd: Path, check: bool) -> None:
        calls.append(command)
        assert cwd == tmp_path
        assert check is True

    monkeypatch.setattr(build.subprocess, "run", fake_run)

    assert build.main() == 0
    pyinstaller = calls[-1]
    contents_index = pyinstaller.index("--contents-directory")
    assert pyinstaller[contents_index + 1] == "data"
