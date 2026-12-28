import json
import tomllib
from pathlib import Path

from tools.audit_web_version import audit_web_build


def make_project(root: Path, version: str = "0.4.147", stage: str = "4.147") -> None:
    (root / "src" / "einkxt_book_converter").mkdir(parents=True)
    (root / "web").mkdir()
    (root / "docs").mkdir()
    (root / "tools").mkdir()
    (root / "mobile" / "flutter" / "android" / "app").mkdir(parents=True)
    (root / "README.md").write_text(
        f"Project status: active development, version {version} (Stages 4.98–{stage}). "
        f"Android build number {stage.replace('.', '')} is derived from the stage",
        encoding="utf-8",
    )
    (root / "pyproject.toml").write_text(
        f'[project]\nversion = "{version}"\n'
        '[tool.setuptools.data-files]\n'
        '"share/einkxt-book-converter/web" = ["web/version.json", "web/server-api.js"]\n',
        encoding="utf-8",
    )
    (root / "mobile" / "flutter" / "pubspec.yaml").write_text(
        f"name: einkxt_book_converter\nversion: {version}+{stage.replace(".", "")}\n", encoding="utf-8"
    )
    (root / "mobile" / "flutter" / "android" / "app" / "build.gradle").write_text(
        "android {\n defaultConfig {\n versionCode flutter.versionCode\n versionName flutter.versionName\n }\n}\n", encoding="utf-8"
    )
    (root / "src" / "einkxt_book_converter" / "__init__.py").write_text(
        f'__version__ = "{version}"\n', encoding="utf-8"
    )
    (root / "web" / "version.json").write_text(
        json.dumps({"version": version, "stage": stage}), encoding="utf-8"
    )
    (root / "web" / "index.html").write_text(
        f'<meta name="application-version" content="{version}" />'
        f'<meta name="application-stage" content="{stage}" />'
        f'<link rel="stylesheet" href="style.css?v={stage}.0" />'
        f'<span id="web-version" title="EInkXT Book Converter {version} · Stage {stage}">Web v{version}</span>'
        f'<script type="module" src="app.js?v={stage}.0"></script>', encoding="utf-8"
    )
    (root / "web" / "app.js").write_text(
        "import './local-converter.js?v=4.147.0'; loadWebVersion(); compareWebAndServerVersion(health.version); "
        "fetch('wasm/core.wasm?v=4.147.0')",
        encoding="utf-8",
    )
    (root / "web" / "local-converter.js").write_text(
        "import './mobi-browser.js?v=4.147.0';", encoding="utf-8"
    )
    (root / "web" / "mobi-browser.js").write_text(
        "import './kf8-browser.js?v=4.147.0';", encoding="utf-8"
    )
    (root / "web" / "kf8-browser.js").write_text(
        "import './huffcdic-browser.js?v=4.147.0';", encoding="utf-8"
    )
    (root / "CHANGELOG.md").write_text(f"## Stage {stage} — audit\n", encoding="utf-8")
    (root / "docs" / "ROADMAP.md").write_text(f"## Stage {stage} — audit\n", encoding="utf-8")


def test_web_build_version_audit_accepts_synchronized_metadata(tmp_path):
    make_project(tmp_path)
    assert audit_web_build(tmp_path) == []


def test_web_build_version_audit_rejects_hardcoded_android_version(tmp_path):
    make_project(tmp_path)
    gradle = tmp_path / "mobile/flutter/android/app/build.gradle"
    gradle.write_text(gradle.read_text().replace("flutter.versionCode", "1"))
    assert any("versionCode" in error for error in audit_web_build(tmp_path))


def test_web_build_version_audit_rejects_manifest_drift(tmp_path):
    make_project(tmp_path)
    manifest_path = tmp_path / "web" / "version.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["version"] = "0.4.146"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    assert any("web manifest version" in error for error in audit_web_build(tmp_path))


def test_web_build_version_audit_rejects_footer_tooltip_drift(tmp_path):
    make_project(tmp_path)
    html_path = tmp_path / "web" / "index.html"
    html_path.write_text(
        html_path.read_text(encoding="utf-8").replace("Stage 4.147", "Stage 4.146"),
        encoding="utf-8",
    )
    assert any("footer tooltip" in error for error in audit_web_build(tmp_path))


def test_web_build_version_audit_rejects_html_version_drift(tmp_path):
    make_project(tmp_path)
    html_path = tmp_path / "web" / "index.html"
    html_path.write_text(
        html_path.read_text(encoding="utf-8").replace("0.4.147", "0.4.146"),
        encoding="utf-8",
    )
    assert any("application-version metadata" in error for error in audit_web_build(tmp_path))


def test_web_build_version_audit_rejects_html_stage_drift(tmp_path):
    make_project(tmp_path)
    html_path = tmp_path / "web" / "index.html"
    html_path.write_text(
        html_path.read_text(encoding="utf-8").replace("4.147", "4.146"),
        encoding="utf-8",
    )
    assert any("application-stage metadata" in error for error in audit_web_build(tmp_path))


def test_web_build_version_audit_rejects_stage_drift(tmp_path):
    make_project(tmp_path, stage="4.147")
    (tmp_path / "docs" / "ROADMAP.md").write_text("## Stage 4.146 — stale\n", encoding="utf-8")
    assert any("ROADMAP stage" in error for error in audit_web_build(tmp_path))


def test_web_build_version_audit_rejects_flutter_version_drift(tmp_path):
    make_project(tmp_path)
    pubspec = tmp_path / "mobile" / "flutter" / "pubspec.yaml"
    pubspec.write_text("name: einkxt_book_converter\nversion: 0.4.146+4147\n", encoding="utf-8")
    assert any("Flutter version" in error for error in audit_web_build(tmp_path))


def test_web_build_version_audit_rejects_flutter_stage_build_drift(tmp_path):
    make_project(tmp_path)
    pubspec = tmp_path / "mobile" / "flutter" / "pubspec.yaml"
    pubspec.write_text("name: einkxt_book_converter\nversion: 0.4.147+4146\n", encoding="utf-8")
    assert any("Flutter build number" in error for error in audit_web_build(tmp_path))



def test_web_build_version_audit_rejects_stale_asset_cache_keys(tmp_path):
    make_project(tmp_path)
    script_path = tmp_path / "web" / "app.js"
    script_path.write_text(
        script_path.read_text(encoding="utf-8").replace("v=4.147.0", "v=4.146.0"),
        encoding="utf-8",
    )
    assert any("cache-busting key" in error for error in audit_web_build(tmp_path))


def test_web_build_version_audit_rejects_stale_module_cache_keys(tmp_path):
    make_project(tmp_path)
    module_path = tmp_path / "web" / "local-converter.js"
    module_path.write_text("import './mobi-browser.js?v=4.146.0';", encoding="utf-8")
    assert any("local-converter.js cache-busting key" in error for error in audit_web_build(tmp_path))



def test_web_build_version_audit_rejects_stale_transitive_module_cache_keys(tmp_path):
    make_project(tmp_path)
    module_path = tmp_path / "web" / "mobi-browser.js"
    module_path.write_text("import './kf8-browser.js?v=4.146.0';", encoding="utf-8")
    assert any("mobi-browser.js cache-busting key" in error for error in audit_web_build(tmp_path))





def test_web_build_version_audit_rejects_mismatched_stage_even_if_metadata_agrees(tmp_path):
    make_project(tmp_path, version="0.4.146")
    assert any("package version must derive" in error for error in audit_web_build(tmp_path))


def test_web_build_version_audit_rejects_readme_build_number_drift(tmp_path):
    make_project(tmp_path)
    readme = tmp_path / "README.md"
    readme.write_text(readme.read_text().replace("4147", "4146"))
    assert any("README Android build number" in error for error in audit_web_build(tmp_path))


def test_stage_build_numbers_remain_monotonic_across_major_versions():
    from tools.audit_web_version import stage_build_number
    assert stage_build_number("4.635") == "4635"
    assert stage_build_number("5.0") == "5000"
    assert stage_build_number("5.200") == "5200"


def test_stage_build_numbers_reject_ambiguous_stages():
    import pytest
    from tools.audit_web_version import stage_build_number
    for stage in ("5.000", "5.1000", "0.5", "5.-1", "5", ""):
        with pytest.raises(ValueError):
            stage_build_number(stage)


def test_web_build_version_audit_accepts_new_major(tmp_path):
    make_project(tmp_path, version="0.5.0", stage="5.0")
    for path in (tmp_path / "web").glob("*.js"):
        path.write_text(path.read_text().replace("v=4.147.0", "v=5.0.0"))
    for path in (tmp_path / "README.md", tmp_path / "mobile/flutter/pubspec.yaml"):
        path.write_text(path.read_text().replace("number 50 ", "number 5000 ").replace("+50", "+5000"))
    assert audit_web_build(tmp_path) == []
