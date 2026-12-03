"""Keep the package and README development version in sync."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_package_version_matches_readme_and_runtime() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project_version = project["project"]["version"]
    runtime = (ROOT / "src" / "einkxt_book_converter" / "__init__.py").read_text(encoding="utf-8")
    match = re.search(r'^__version__ = "([^"]+)"$', runtime, re.MULTILINE)
    assert match is not None
    assert match.group(1) == project_version

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    status = re.search(
        r"Project status: active development, version ([0-9]+\.[0-9]+\.[0-9]+) "
        r"\(Stages [^)]+\)\.",
        readme,
    )
    assert status is not None
    assert status.group(1) == project_version

    import json

    web_manifest = json.loads((ROOT / "web" / "version.json").read_text(encoding="utf-8"))
    current_stage = web_manifest["stage"]

    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert changelog.startswith(f"## Stage {current_stage} — ")

    roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
    assert roadmap.startswith(f"## Stage {current_stage} ")

    assert web_manifest["version"] == project_version

    flutter_pubspec = (ROOT / "mobile" / "flutter" / "pubspec.yaml").read_text(encoding="utf-8")
    flutter_version = re.search(r"^version:\s*([0-9]+\.[0-9]+\.[0-9]+)\+([0-9]+)$", flutter_pubspec, re.MULTILINE)
    assert flutter_version is not None
    assert flutter_version.group(1) == project_version
    assert flutter_version.group(2) == current_stage.replace(".", "")
    flutter_gradle = (ROOT / "mobile" / "flutter" / "android" / "app" / "build.gradle").read_text(encoding="utf-8")
    assert not re.search(r"^\s*version(?:Code|Name)\s+", flutter_gradle, re.MULTILINE)
    web_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    assert f"Web v{project_version}" in web_html
    assert 'id="web-version"' in web_html
    assert f"EInkXT Book Converter {project_version} · Stage {current_stage}" in web_html
    assert f'<meta name="application-version" content="{project_version}" />' in web_html
    assert f'<meta name="application-stage" content="{current_stage}" />' in web_html
    assert "web/version.json" in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    web_script = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    assert "loadWebVersion();" in web_script
    assert "compareWebAndServerVersion(health.version)" in web_script
    desktop_build = (ROOT / "tools" / "build_desktop.py").read_text(encoding="utf-8")
    android_build = (ROOT / "android" / "app" / "build.gradle.kts").read_text(encoding="utf-8")
    for variable in (
        "EINKXT_ANDROID_KEYSTORE_PATH",
        "EINKXT_ANDROID_KEYSTORE_PASSWORD",
        "EINKXT_ANDROID_KEY_ALIAS",
        "EINKXT_ANDROID_KEY_PASSWORD",
    ):
        assert f'System.getenv("{variable}")' in android_build
    assert "androidReleaseSigningEnabled" in android_build
    for workflow_name in ("android.yml", "release.yml"):
        workflow = (ROOT / ".github" / "workflows" / workflow_name).read_text(encoding="utf-8")
        assert "Configure optional Android release signing" in workflow
        assert "Smoke-test signed Android outputs with a temporary CI key" in workflow
    installer_build = (ROOT / "tools" / "package_installers.py").read_text(encoding="utf-8")
    assert "tools/audit_web_version.py" in desktop_build
    assert "tools/audit_web_version.py" in installer_build
    assert "args.version != package_version()" in installer_build
