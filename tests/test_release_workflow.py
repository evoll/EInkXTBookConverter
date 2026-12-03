from pathlib import Path
import json
import re
import textwrap


def test_release_workflow_embedded_python_scripts_compile():
    workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "release.yml"
    source = workflow.read_text(encoding="utf-8")
    scripts = re.findall(
        r"(?m)^[ \t]*python - <<'PY'\n(.*?)^[ \t]*PY[ \t]*$",
        source,
        flags=re.DOTALL,
    )
    assert len(scripts) == 2
    for index, script in enumerate(scripts):
        compile(textwrap.dedent(script), f"release-workflow-script-{index}", "exec")


def test_tagged_release_does_not_package_the_removed_webview_android_shell():
    root = Path(__file__).resolve().parents[1]
    release_workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    flutter_workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")

    assert "needs: build" in release_workflow
    assert "android/" not in release_workflow
    assert "EInkXTBookConverter-android-" not in release_workflow
    assert "flutter build apk --release" in flutter_workflow
    assert "mobile/flutter/" in flutter_workflow


def test_flutter_android_release_artifact_uses_versioned_product_filename():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")
    pubspec = (root / "mobile" / "flutter" / "pubspec.yaml").read_text(encoding="utf-8")
    package_version = re.search(
        r'^version = "([^"]+)"
    assert "VERSION=" in workflow
    assert "awk" in workflow
    assert "cut -d+ -f1" in workflow
    assert "EInkXTBookConverter-${VERSION}.apk" in workflow
    assert "EInkXTBookConverter-*.apk" in workflow
    assert "name: EInkXTBookConverter-android" in workflow
    assert "app-release.apk" in workflow
    assert f"version: {package_version}+{expected_build}" in pubspec


def test_conversion_helper_and_engine_status_are_centered():
    root = Path(__file__).resolve().parents[1]
    stylesheet = (root / "web" / "style.css").read_text(encoding="utf-8")

    assert '.convert-panel{\n  grid-template-columns:auto minmax(160px,1fr) auto;\n}' in stylesheet
    assert '.convert-panel > p[data-i18n="convertHelp"],\n.convert-panel > #api-status{' in stylesheet
    assert 'max-width:none;' in stylesheet
    assert 'justify-self:stretch;' in stylesheet
    assert 'text-align:center;' in stylesheet
,
        (root / "pyproject.toml").read_text(encoding="utf-8"),
        flags=re.MULTILINE,
    ).group(1)
    web_version = json.loads((root / "web" / "version.json").read_text(encoding="utf-8"))
    expected_build = web_version["stage"].replace(".", "")

    assert "flutter build apk --release" in workflow
    assert "VERSION=" in workflow
    assert "awk" in workflow
    assert "cut -d+ -f1" in workflow
    assert "EInkXTBookConverter-${VERSION}.apk" in workflow
    assert "EInkXTBookConverter-*.apk" in workflow
    assert "name: EInkXTBookConverter-android" in workflow
    assert "app-release.apk" in workflow
    assert "version: 0.4.163+4205" in pubspec


def test_conversion_helper_and_engine_status_are_centered():
    root = Path(__file__).resolve().parents[1]
    stylesheet = (root / "web" / "style.css").read_text(encoding="utf-8")

    assert '.convert-panel{\n  grid-template-columns:auto minmax(160px,1fr) auto;\n}' in stylesheet
    assert '.convert-panel > p[data-i18n="convertHelp"],\n.convert-panel > #api-status{' in stylesheet
    assert 'max-width:none;' in stylesheet
    assert 'justify-self:stretch;' in stylesheet
    assert 'text-align:center;' in stylesheet
