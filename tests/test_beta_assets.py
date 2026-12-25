import json
import zipfile

import pytest

from tools.audit_beta_assets import SERVER_FILES, SERVER_ROOT, audit_archive_members, audit_assets

VERSION = "0.4.999"


def make_assets(directory, *, missing=None, wrong_version=False):
    (directory / "verify-checksums.py").write_text("# verifier", encoding="utf-8")
    for target, abis in [("arm64", ["arm64-v8a"]), ("arm", ["armeabi-v7a"]),
                         ("universal", ["arm64-v8a", "armeabi-v7a", "x86_64"])]:
        with zipfile.ZipFile(directory / f"EInkXTBookConverter-{VERSION}-android-{target}.apk", "w") as archive:
            for name in ["AndroidManifest.xml", "classes.dex", *(f"lib/{abi}/libapp.so" for abi in abis)]:
                archive.writestr(name, b"test")
    with zipfile.ZipFile(directory / f"EInkXTBookConverter-{VERSION}-server.zip", "w") as archive:
        for name in SERVER_FILES:
            if name == missing:
                continue
            data = (json.dumps({"version": "0.4.1" if wrong_version else VERSION}) if name == "web/version.json"
                    else f'[project]\nversion = "{VERSION}"\n' if name == "pyproject.toml" else "test")
            archive.writestr(f"{SERVER_ROOT}/{name}", data)


def test_beta_assets_checksums_and_universal_architectures(tmp_path):
    make_assets(tmp_path)
    hashes = audit_assets(tmp_path, VERSION)
    assert len(hashes) == 5
    assert all(len(value) == 64 for value in hashes.values())


@pytest.mark.parametrize("kwargs", [{"missing": "SERVER-README.EN.md"}, {"wrong_version": True}])
def test_beta_assets_reject_incomplete_server_bundle(tmp_path, kwargs):
    make_assets(tmp_path, **kwargs)
    with pytest.raises(ValueError):
        audit_assets(tmp_path, VERSION)


def test_beta_assets_reject_missing_apk(tmp_path):
    make_assets(tmp_path)
    next(tmp_path.glob("*-arm64.apk")).unlink()
    with pytest.raises(ValueError, match="Missing regular asset"):
        audit_assets(tmp_path, VERSION)


@pytest.mark.parametrize("names", [
    ["root/../escape"], ["/absolute"], ["root\\escape"], ["root/.env"],
    ["root/private.p12"], ["root/Book", "root/book"], ["root/book", "root/book"],
])
def test_archive_rejects_unsafe_or_ambiguous_members(tmp_path, names):
    path = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(path, "w") as archive:
        for name in names:
            archive.writestr(name, b"test")
    with zipfile.ZipFile(path) as archive, pytest.raises(ValueError):
        audit_archive_members(archive)
