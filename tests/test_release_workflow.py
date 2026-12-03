from pathlib import Path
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
