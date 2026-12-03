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


def test_android_release_artifacts_are_flat_and_included_in_release_manifest():
    root = Path(__file__).resolve().parents[1]
    android_workflow = (root / ".github" / "workflows" / "android.yml").read_text(encoding="utf-8")
    release_workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")

    expected_assets = (
        "EInkXTBookConverter-android-debug.apk",
        "EInkXTBookConverter-android-release-unsigned.apk",
    )
    assert "dist/android-artifacts/*" in android_workflow
    assert "dist/android-artifacts/*" in release_workflow
    for asset in expected_assets:
        assert asset in android_workflow
        assert asset in release_workflow

    assert "pattern: EInkXTBookConverter-*" in release_workflow
    assert "merge-multiple: true" in release_workflow
    assert "reactivecircus/android-emulator-runner@v2" in release_workflow
    assert "connectedDebugAndroidTest" in release_workflow
    assert 'if item.is_file() and item.name != "SHA256SUMS.txt"' in release_workflow


def test_android_workflow_keeps_app_bundle_as_manual_opt_in():
    root = Path(__file__).resolve().parents[1]
    android_workflow = (root / ".github" / "workflows" / "android.yml").read_text(encoding="utf-8")
    release_workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")

    assert ":app:assembleRelease" in android_workflow
    assert "build_aab:" in android_workflow
    assert "default: false" in android_workflow
    assert "inputs.build_aab == true" in android_workflow
    assert ":app:bundleRelease" in android_workflow
    assert "EInkXTBookConverter-android-release-unsigned.aab" in android_workflow

    # Tagged releases stay APK-only until the project is ready for Play Store delivery.
    assert ":app:assembleRelease" in release_workflow
    assert ":app:bundleRelease" not in release_workflow
    assert ".aab" not in release_workflow
    assert "App Bundle" not in release_workflow
    assert "EInkXTBookConverter-android-release-unsigned.apk" in release_workflow
