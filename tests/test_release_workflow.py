from pathlib import Path
import re
import textwrap


def test_release_workflow_embedded_python_scripts_compile():
    workflow = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "release.yml"
    source = workflow.read_text(encoding="utf-8")
    scripts = re.findall(
        r"(?m)^[ \\t]*python - <<'PY'\\n(.*?)^[ \\t]*PY[ \\t]*$",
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


def test_flutter_android_release_artifact_uses_product_filename():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")

    assert "flutter build apk --release" in workflow
    assert "mv build/app/outputs/flutter-apk/app-release.apk build/app/outputs/flutter-apk/EInkXTBookConverter.apk" in workflow
    assert "name: EInkXTBookConverter-android" in workflow
    assert "path: mobile/flutter/build/app/outputs/flutter-apk/EInkXTBookConverter.apk" in workflow
    assert "path: mobile/flutter/build/app/outputs/flutter-apk/app-release.apk" not in workflow


def test_conversion_helper_and_engine_status_are_centered():
    root = Path(__file__).resolve().parents[1]
    stylesheet = (root / "web" / "style.css").read_text(encoding="utf-8")

    assert '.convert-panel p[data-i18n="convertHelp"]{text-align:center}' in stylesheet
    assert '#api-status{grid-column:1/-1;display:flex;align-items:center;justify-content:center' in stylesheet
