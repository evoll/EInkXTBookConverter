import json
import zipfile

import pytest

from tools.audit_beta_assets import SERVER_FILES, SERVER_ROOT, audit_archive_members, audit_assets
from tools.create_candidate_manifest import candidate_manifest

VERSION = "0.4.999"


def make_assets(directory, *, missing=None, wrong_version=False):
    (directory / "verify-checksums.py").write_text("# verifier", encoding="utf-8")
    (directory / "candidate-manifest.json").write_text(json.dumps(candidate_manifest(
        VERSION, "evoll/EInkXTBookConverter", "a" * 40, "123", "1")), encoding="utf-8")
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
    assert len(hashes) == 6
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


@pytest.mark.parametrize("changes", [
    {"version": "0.4.2"}, {"stage": "4.2"}, {"android_build": 42},
    {"commit": "not-a-sha"}, {"workflow_run_id": "0"}, {"schema_version": 2},
])
def test_beta_assets_reject_inconsistent_provenance(tmp_path, changes):
    make_assets(tmp_path)
    manifest = tmp_path / "candidate-manifest.json"
    record = json.loads(manifest.read_text())
    record.update(changes)
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError):
        audit_assets(tmp_path, VERSION)


def test_beta_assets_require_provenance(tmp_path):
    make_assets(tmp_path)
    (tmp_path / "candidate-manifest.json").unlink()
    with pytest.raises(ValueError, match="candidate-manifest"):
        audit_assets(tmp_path, VERSION)


@pytest.mark.parametrize("args", [
    ("1.0", "evoll/repo", "a" * 40, "1", "1"),
    (VERSION, "../repo", "a" * 40, "1", "1"),
    (VERSION, "evoll/repo", "abc", "1", "1"),
    (VERSION, "evoll/repo", "a" * 40, "1", "0"),
])
def test_candidate_manifest_rejects_invalid_inputs(args):
    with pytest.raises(ValueError):
        candidate_manifest(*args)


def test_candidate_manifest_cli_and_direct_audit_import(tmp_path):
    import subprocess
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    result = subprocess.run([
        sys.executable, str(root / "tools/create_candidate_manifest.py"), str(tmp_path),
        "--version", VERSION, "--repository", "evoll/repo", "--commit", "a" * 40,
        "--run-id", "123", "--run-attempt", "2",
    ], capture_output=True, text=True, check=True)
    record = json.loads((tmp_path / "candidate-manifest.json").read_text())
    assert record["stage"] == "4.999"
    assert record["android_build"] == 4999
    assert record["workflow_url"].endswith("/runs/123/attempts/2")
    make_assets(tmp_path)
    audit = subprocess.run([sys.executable, str(root / "tools/audit_beta_assets.py"),
                            str(tmp_path), "--version", VERSION, "--write-checksums"],
                           capture_output=True, text=True, check=True)
    assert "candidate-manifest.json" in audit.stdout


@pytest.mark.parametrize("expected", [
    {"commit": "b" * 40}, {"repository": "other/repo"},
    {"run_id": "124"}, {"run_attempt": "2"},
])
def test_candidate_provenance_matches_build_context(tmp_path, expected):
    make_assets(tmp_path)
    with pytest.raises(ValueError, match="expected build"):
        audit_assets(tmp_path, VERSION, **expected)


def test_candidate_manifest_supports_new_major_and_stage_zero():
    from tools.create_candidate_manifest import candidate_manifest
    for version, stage, build in (("0.5.0", "5.0", 5000), ("0.5.200", "5.200", 5200)):
        result = candidate_manifest(version, "owner/repo", "a" * 40, "123", "1")
        assert result["stage"] == stage
        assert result["android_build"] == build


def test_candidate_manifest_rejects_noncanonical_versions():
    import pytest
    from tools.create_candidate_manifest import candidate_manifest
    for version in ("0.5.020", "0.5.1000", "1.5.0", "0.0.5", "0.5"):
        with pytest.raises(ValueError):
            candidate_manifest(version, "owner/repo", "a" * 40, "123", "1")
