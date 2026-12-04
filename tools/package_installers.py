"""Build versioned, platform-specific desktop installers and portable archives."""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import stat
import subprocess
import sys
import textwrap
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
    output = OUT / f"EInkXTBookConverter-{version}-win-{arch}.exe"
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


def _linux_payload(root: Path) -> None:
    """Stage a relocatable app tree and its desktop integration files."""
    app_dir = root / "opt" / "einkxt-book-converter"
    app_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(BUNDLE, app_dir, symlinks=True)

    executable = root / "usr" / "bin" / "einkxt-book-converter"
    executable.parent.mkdir(parents=True, exist_ok=True)
    executable.write_text(
        '#!/bin/sh\nexec /opt/einkxt-book-converter/EInkXTBookConverter "$@"\n',
        encoding="utf-8",
    )
    executable.chmod(0o755)

    desktop = root / "usr" / "share" / "applications" / "einkxt-book-converter.desktop"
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
    icon = root / "usr" / "share" / "icons" / "hicolor" / "512x512" / "apps" / "einkxt-book-converter.png"
    icon.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "packaging" / "icon.png", icon)


def build_linux_deb(version: str, arch: str) -> Path:
    deb_arch = {"x64": "amd64", "arm64": "arm64"}[arch]
    stage = ROOT / "build" / f"deb-{deb_arch}"
    if stage.exists():
        shutil.rmtree(stage)
    _linux_payload(stage)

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
    output.unlink(missing_ok=True)
    subprocess.run(["dpkg-deb", "--root-owner-group", "--build", str(stage), str(output)], check=True)
    subprocess.run(["dpkg-deb", "--info", str(output)], check=True, stdout=subprocess.DEVNULL)
    return output


def build_linux_rpm(version: str, arch: str) -> Path:
    rpm_arch = {"x64": "x86_64", "arm64": "aarch64"}[arch]
    top = ROOT / "build" / f"rpm-{rpm_arch}"
    if top.exists():
        shutil.rmtree(top)
    payload = top / "SOURCES" / "payload"
    _linux_payload(payload)
    spec_dir = top / "SPECS"
    spec_dir.mkdir(parents=True)
    spec = spec_dir / "einkxt-book-converter.spec"
    spec.write_text(textwrap.dedent(f"""
        Name:           einkxt-book-converter
        Version:        {version}
        Release:        1
        Summary:        EInkXT Book Converter desktop application
        License:        MIT
        BuildArch:      {rpm_arch}
        Requires:       glibc, libstdc++, libgcc, glib2, libX11, libXext, libXrender
        Requires:       libxcb, libxkbcommon, mesa-libEGL, mesa-libGL, fontconfig, dbus-libs

        %description
        Desktop application for converting and cleaning electronic books.

        %prep

        %build

        %install
        mkdir -p %{{buildroot}}
        cp -a {payload}/. %{{buildroot}}/

        %files
        /opt/einkxt-book-converter
        /usr/bin/einkxt-book-converter
        /usr/share/applications/einkxt-book-converter.desktop
        /usr/share/icons/hicolor/512x512/apps/einkxt-book-converter.png
        """).lstrip(), encoding="utf-8")
    subprocess.run(["rpmbuild", "-bb", str(spec), "--define", f"_topdir {top}"], cwd=ROOT, check=True)
    built = top / "RPMS" / rpm_arch / f"einkxt-book-converter-{version}-1.{rpm_arch}.rpm"
    if not built.is_file():
        raise RuntimeError(f"rpmbuild did not produce the expected package: {built}")
    output = OUT / f"EInkXTBookConverter-{version}-linux-{arch}.rpm"
    shutil.copy2(built, output)
    subprocess.run(["rpm", "-qpi", str(output)], check=True, stdout=subprocess.DEVNULL)
    return output


def build_linux_run(version: str, arch: str) -> Path:
    makeself = shutil.which("makeself")
    if not makeself:
        raise RuntimeError("makeself is required to create the Linux self-installing .run package.")
    staging = ROOT / "build" / f"linux-run-{arch}"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    payload = staging / "payload"
    _linux_payload(payload)

    installer = staging / "install.sh"
    installer.write_text(textwrap.dedent("""
        #!/bin/sh
        set -eu
        SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
        DEFAULT_DIR="$HOME/.local/opt/einkxt-book-converter"
        printf '\\nEInkXT Book Converter installer\\n'
        printf 'Installation directory [%s]: ' "$DEFAULT_DIR"
        IFS= read -r INSTALL_DIR || true
        INSTALL_DIR="${INSTALL_DIR:-$DEFAULT_DIR}"
        case "$INSTALL_DIR" in
          /*) ;;
          *) INSTALL_DIR="$PWD/$INSTALL_DIR" ;;
        esac
        mkdir -p "$INSTALL_DIR"
        cp -a "$SCRIPT_DIR/payload/opt/einkxt-book-converter/." "$INSTALL_DIR/"
        BIN_DIR="$HOME/.local/bin"
        mkdir -p "$BIN_DIR"
        ln -sfn "$INSTALL_DIR/EInkXTBookConverter" "$BIN_DIR/einkxt-book-converter"
        APP_DIR="$HOME/.local/share/applications"
        ICON_DIR="$HOME/.local/share/icons/hicolor/512x512/apps"
        mkdir -p "$APP_DIR" "$ICON_DIR"
        cp "$SCRIPT_DIR/payload/usr/share/icons/hicolor/512x512/apps/einkxt-book-converter.png" "$ICON_DIR/"
        printf '[Desktop Entry]\\nName=EInkXT Book Converter\\nComment=Convert and clean electronic books\\nExec="%s/EInkXTBookConverter"\\nIcon=einkxt-book-converter\\nTerminal=false\\nType=Application\\nCategories=Office;Utility;\\n' "$INSTALL_DIR" > "$APP_DIR/einkxt-book-converter.desktop"
        printf '\\nInstalled to %s\\n' "$INSTALL_DIR"
        printf 'Make sure %s is in PATH to launch from a terminal.\\n' "$BIN_DIR"
        """).lstrip(), encoding="utf-8")
    installer.chmod(0o755)
    subprocess.run(["sh", "-n", str(installer)], check=True)
    output = OUT / f"EInkXTBookConverter-{version}-linux-{arch}.run"
    output.unlink(missing_ok=True)
    subprocess.run([
        makeself, "--nox11", str(staging), str(output),
        f"EInkXT Book Converter {version} installer", "./install.sh",
    ], cwd=ROOT, check=True)
    output.chmod(0o755)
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
    output = OUT / f"EInkXTBookConverter-{version}-osx-{arch}.dmg"
    command = [
        "hdiutil", "create", "-volname", "EInkXT Book Converter",
        "-srcfolder", str(staging), "-ov", "-format", "UDZO", str(output),
    ]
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


def build_macos_pkg(version: str, arch: str) -> Path:
    app_bundle = BUNDLE.with_suffix(".app")
    if not app_bundle.is_dir():
        raise RuntimeError(f"PyInstaller .app bundle is missing: {app_bundle}")
    output = OUT / f"EInkXTBookConverter-{version}-osx-{arch}.pkg"
    output.unlink(missing_ok=True)
    subprocess.run([
        "pkgbuild", "--component", str(app_bundle),
        "--install-location", "/Applications",
        "--identifier", "com.einkxt.book-converter",
        "--version", version,
        str(output),
    ], cwd=ROOT, check=True)
    if not output.is_file():
        raise RuntimeError(f"pkgbuild did not produce the expected installer: {output}")
    subprocess.run(["pkgutil", "--payload-files", str(output)], check=True, stdout=subprocess.DEVNULL)
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default=package_version())
    args = parser.parse_args()

    subprocess.run([sys.executable, "tools/audit_web_version.py"], cwd=ROOT, check=True)
    if args.version != package_version():
        raise SystemExit(f"Requested package version {args.version} does not match project version {package_version()}")

    if not BUNDLE.is_dir():
        raise SystemExit(f"PyInstaller application bundle is missing: {BUNDLE}")
    OUT.mkdir(parents=True, exist_ok=True)
    arch = architecture()

    if sys.platform == "win32":
        portable = OUT / f"EInkXTBookConverter-{args.version}-win-{arch}-portable.zip"
        zip_bundle(BUNDLE, portable, "EInkXTBookConverter")
        installer = build_windows_installer(args.version, arch)
    elif sys.platform == "darwin":
        app_bundle = BUNDLE.with_suffix(".app")
        portable = OUT / f"EInkXTBookConverter-{args.version}-osx-{arch}-portable.zip"
        zip_bundle(app_bundle, portable, app_bundle.name)
        installer = build_macos_dmg(args.version, arch)
        build_macos_pkg(args.version, arch)
    elif sys.platform.startswith("linux"):
        portable = OUT / f"EInkXTBookConverter-{args.version}-linux-{arch}-portable.zip"
        zip_bundle(BUNDLE, portable, "EInkXTBookConverter")
        installer = build_linux_deb(args.version, arch)
        build_linux_rpm(args.version, arch)
        build_linux_run(args.version, arch)
    else:
        raise SystemExit(f"Unsupported operating system: {sys.platform}")

    print(f"Created installer: {installer}")
    print(f"Created portable archive: {portable}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
