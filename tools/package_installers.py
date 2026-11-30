"""Package the PyInstaller desktop bundle as a native installer on each OS."""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import stat
import subprocess
import sys
import time
import tomllib
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "dist" / "EInkXTBookConverter"
OUT = ROOT / "dist" / "release-assets"


def package_version() -> str:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return data["project"]["version"]


def architecture() -> str:
    machine = platform.machine().lower()
    if machine in {"x86_64", "amd64"}:
        return "x64"
    if machine in {"aarch64", "arm64"}:
        return "arm64"
    raise RuntimeError(f"Unsupported desktop architecture: {machine}")


def zip_bundle(source: Path, destination: Path, archive_root: str) -> None:
    """Create a portable archive while retaining Unix executable bits and symlinks."""
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for item in sorted(source.rglob("*")):
            relative = Path(archive_root) / item.relative_to(source)
            name = relative.as_posix()
            info = zipfile.ZipInfo(name + ("/" if item.is_dir() else ""))
            info.create_system = 3
            mode = item.lstat().st_mode
            if stat.S_ISLNK(mode):
                info.external_attr = (stat.S_IFLNK | 0o777) << 16
                archive.writestr(info, os.readlink(item))
            elif item.is_dir():
                info.external_attr = (stat.S_IFDIR | 0o755) << 16
                archive.writestr(info, b"")
            elif item.is_file():
                info.external_attr = (stat.S_IFREG | (mode & 0o777)) << 16
                archive.writestr(info, item.read_bytes())


def build_windows_installer(version: str, arch: str) -> Path:
    script = ROOT / "packaging" / "windows" / "EInkXTBookConverter.iss"
    output = OUT / f"EInkXTBookConverter-{version}-windows-{arch}-Setup.exe"
    compiler = shutil.which("ISCC.exe") or shutil.which("iscc")
    if not compiler:
        candidates = [
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Inno Setup 6" / "ISCC.exe",
            Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Inno Setup 6" / "ISCC.exe",
        ]
        compiler = next((str(item) for item in candidates if item.is_file()), None)
    if not compiler:
        raise RuntimeError("Inno Setup 6 compiler (ISCC.exe) is required to create the Windows installer.")
    subprocess.run([
        compiler, str(script), f"/DAppVersion={version}", f"/DAppArchitecture={arch}",
    ], cwd=ROOT, check=True)
    if not output.is_file():
        raise RuntimeError(f"Inno Setup did not produce the expected installer: {output}")
    return output


def build_linux_deb(version: str, arch: str) -> Path:
    deb_arch = {"x64": "amd64", "arm64": "arm64"}[arch]
    stage = ROOT / "build" / f"deb-{deb_arch}"
    if stage.exists():
        shutil.rmtree(stage)
    app_dir = stage / "opt" / "einkxt-book-converter"
    shutil.copytree(BUNDLE, app_dir, symlinks=True)

    executable = stage / "usr" / "bin" / "einkxt-book-converter"
    executable.parent.mkdir(parents=True, exist_ok=True)
    executable.write_text(
        "#!/bin/sh\nexec /opt/einkxt-book-converter/EInkXTBookConverter \"$@\"\n",
        encoding="utf-8",
    )
    executable.chmod(0o755)

    desktop = stage / "usr" / "share" / "applications" / "einkxt-book-converter.desktop"
    desktop.parent.mkdir(parents=True, exist_ok=True)
    desktop.write_text(
        "[Desktop Entry]\n"
        "Name=EInkXT Book Converter\n"
        "Comment=Convert and clean electronic books\n"
        "Exec=einkxt-book-converter\n"
        "Icon=einkxt-book-converter\n"
        "Terminal=false\n"
        "Type=Application\n"
        "Categories=Office;Utility;\n",
        encoding="utf-8",
    )
    icon = stage / "usr" / "share" / "icons" / "hicolor" / "512x512" / "apps" / "einkxt-book-converter.png"
    icon.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "packaging" / "icon.png", icon)

    control = stage / "DEBIAN" / "control"
    control.parent.mkdir(parents=True, exist_ok=True)
    control.write_text(
        f"Package: einkxt-book-converter\n"
        f"Version: {version}\n"
        f"Section: utils\n"
        f"Priority: optional\n"
        f"Architecture: {deb_arch}\n"
        f"Maintainer: EInkXT Project <noreply@github.com>\n"
        f"Depends: libc6, libstdc++6, libgcc-s1, libglib2.0-0, libx11-6, "
        f"libxext6, libxrender1, libxcb1, libxcb-cursor0, libxcb-icccm4, "
        f"libxcb-keysyms1, libxcb-image0, libxcb-render-util0, libxcb-randr0, "
        f"libxcb-shape0, libxcb-xfixes0, libxcb-xinerama0, libxcb-xkb1, "
        f"libxkbcommon0, libxkbcommon-x11-0, libx11-xcb1, "
        f"libegl1, libgl1, libfontconfig1, libdbus-1-3\n"
        f"Description: EInkXT Book Converter\n"
        f" Desktop application for converting and cleaning ebook formats.\n",
        encoding="utf-8",
    )
    output = OUT / f"EInkXTBookConverter-{version}-linux-{arch}.deb"
    subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(stage), str(output)], check=True)
    subprocess.run(["dpkg-deb", "--info", str(output)], check=True, stdout=subprocess.DEVNULL)
    return output


def build_macos_dmg(version: str, arch: str) -> Path:
    app_bundle = BUNDLE.with_suffix(".app")
    if not app_bundle.is_dir():
        raise RuntimeError(f"PyInstaller .app bundle is missing: {app_bundle}")
    staging = ROOT / "build" / "macos-dmg-root"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    shutil.copytree(app_bundle, staging / app_bundle.name, symlinks=True)
    (staging / "Applications").symlink_to("/Applications")
    output = OUT / f"EInkXTBookConverter-{version}-macos-{arch}.dmg"
    command = [
        "hdiutil", "create", "-volname", "EInkXT Book Converter",
        "-srcfolder", str(staging), "-ov", "-format", "UDZO", str(output),
    ]
    # Intel macOS runners occasionally report a transient "Resource busy"
    # while the disk-image service releases a previous temporary mount.
    for attempt, delay in enumerate((0, 5, 12), start=1):
        if delay:
            time.sleep(delay)
        output.unlink(missing_ok=True)
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode == 0:
            break
        message = (result.stderr or result.stdout or "").strip()
        if "Resource busy" not in message or attempt == 3:
            raise subprocess.CalledProcessError(
                result.returncode, command, output=result.stdout, stderr=result.stderr
            )
        print(f"hdiutil reported Resource busy; retry {attempt}/2 after transient failure.")
    else:
        raise RuntimeError("Unable to create macOS disk image after retries.")
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default=package_version())
    args = parser.parse_args()

    if not BUNDLE.is_dir():
        raise SystemExit(f"PyInstaller application bundle is missing: {BUNDLE}")
    if sys.platform == "win32":
        runtime_data = BUNDLE / "data"
        legacy_internal = BUNDLE / "_internal"
        if not runtime_data.is_dir():
            raise SystemExit(f"Windows desktop bundle must contain the PyInstaller data directory: {runtime_data}")
        if legacy_internal.exists():
            raise SystemExit(f"Windows desktop bundle still contains the legacy _internal directory: {legacy_internal}")
        if not (BUNDLE / "EInkXTBookConverter.exe").is_file():
            raise SystemExit("Windows desktop bundle is missing EInkXTBookConverter.exe")
    OUT.mkdir(parents=True, exist_ok=True)
    arch = architecture()

    if sys.platform == "win32":
        portable = OUT / f"EInkXTBookConverter-{args.version}-windows-{arch}-portable.zip"
        zip_bundle(BUNDLE, portable, "EInkXTBookConverter")
        with zipfile.ZipFile(portable) as archive:
            members = set(archive.namelist())
            if not any(name.startswith("EInkXTBookConverter/data/") for name in members):
                raise SystemExit("Windows portable ZIP is missing its data/ runtime directory")
            if "EInkXTBookConverter/EInkXTBookConverter.exe" not in members:
                raise SystemExit("Windows portable ZIP is missing the application executable")
            if any("/_internal/" in name for name in members):
                raise SystemExit("Windows portable ZIP contains the legacy _internal directory")
            if any(name.lower().endswith("-setup.exe") for name in members):
                raise SystemExit("Windows installer must not be included inside the portable ZIP")
        installer = build_windows_installer(args.version, arch)
        if installer == portable or installer.suffix.lower() != ".exe":
            raise SystemExit("Windows installer and portable ZIP must be distinct deliverables")
    elif sys.platform == "darwin":
        app_bundle = BUNDLE.with_suffix(".app")
        portable = OUT / f"EInkXTBookConverter-{args.version}-macos-{arch}-portable.zip"
        zip_bundle(app_bundle, portable, app_bundle.name)
        installer = build_macos_dmg(args.version, arch)
    elif sys.platform.startswith("linux"):
        portable = OUT / f"EInkXTBookConverter-{args.version}-linux-{arch}-portable.zip"
        zip_bundle(BUNDLE, portable, "EInkXTBookConverter")
        installer = build_linux_deb(args.version, arch)
    else:
        raise SystemExit(f"Unsupported operating system: {sys.platform}")

    print(f"Created installer: {installer}")
    print(f"Created portable archive: {portable}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
