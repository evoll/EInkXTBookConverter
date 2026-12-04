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



def test_windows_packaging_keeps_portable_and_installer_separate(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    package = _load_script(
        "package_installers_main_under_test", ROOT / "tools" / "package_installers.py"
    )
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "EInkXTBookConverter.exe").write_bytes(b"portable-executable")
    (bundle / "data").mkdir()
    (bundle / "data" / "runtime.dat").write_bytes(b"runtime")
    output = tmp_path / "release-assets"
    monkeypatch.setattr(package, "BUNDLE", bundle)
    monkeypatch.setattr(package, "OUT", output)
    monkeypatch.setattr(package, "architecture", lambda: "x64")
    monkeypatch.setattr(package.sys, "platform", "win32")
    monkeypatch.setattr(package.sys, "argv", ["package_installers.py"])

    installer = output / f"EInkXTBookConverter-{package.package_version()}-win-x64.exe"

    def fake_build_installer(version: str, arch: str) -> Path:
        assert version == package.package_version()
        assert arch == "x64"
        installer.write_bytes(b"installer")
        return installer

    monkeypatch.setattr(package, "build_windows_installer", fake_build_installer)

    assert package.main() == 0
    portable = output / f"EInkXTBookConverter-{package.package_version()}-win-x64-portable.zip"
    assert portable.is_file()
    assert installer.is_file()
    with zipfile.ZipFile(portable) as archive:
        names = archive.namelist()
        assert "EInkXTBookConverter/EInkXTBookConverter.exe" in names
        assert "EInkXTBookConverter/data/runtime.dat" in names
        assert not any(name.lower().endswith(".exe") and "setup" in name.lower() for name in names)
        assert not any(name.lower().endswith("-win-x64.exe") for name in names)



@pytest.mark.skipif(os.name != "posix", reason="Unix mode and symlink metadata")
def test_portable_zip_preserves_executable_mode_and_symlink(tmp_path: Path) -> None:
    package = _load_script(
        "package_installers_metadata_under_test", ROOT / "tools" / "package_installers.py"
    )
    bundle = tmp_path / "EInkXTBookConverter"
    bundle.mkdir()
    executable = bundle / "converter"
    executable.write_bytes(b"binary")
    executable.chmod(0o755)
    target = bundle / "runtime.dat"
    target.write_bytes(b"runtime")
    link = bundle / "runtime-link"
    link.symlink_to("runtime.dat")
    archive_path = tmp_path / "portable.zip"

    package.zip_bundle(bundle, archive_path, "EInkXTBookConverter")

    with zipfile.ZipFile(archive_path) as archive:
        executable_info = archive.getinfo("EInkXTBookConverter/converter")
        mode = executable_info.external_attr >> 16
        assert mode & 0o111 == 0o111
        link_info = archive.getinfo("EInkXTBookConverter/runtime-link")
        assert link_info.external_attr >> 16 & 0o170000 == 0o120000
        assert archive.read("EInkXTBookConverter/runtime-link") == b"runtime.dat"
