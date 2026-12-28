from pathlib import Path

import yaml


def test_flutter_validation_runs_tests_before_main_only_builds():
    workflow = yaml.load(
        (Path(__file__).resolve().parents[1] / ".github/workflows/flutter-android.yml").read_text(),
        Loader=yaml.BaseLoader,
    )
    jobs = workflow["jobs"]
    steps = jobs["flutter"]["steps"]
    named = {step["name"]: step for step in steps if "name" in step}
    condition = "github.ref == 'refs/heads/main' || startsWith(github.ref, 'refs/tags/') || github.event_name == 'workflow_dispatch'"
    for name in ("Analyze Dart sources", "Run conversion unit tests and native MOBI interoperability",
                 "Run Android SAF filename policy JVM tests"):
        assert "if" not in named[name]
    for name in ("Build dedicated Android debug APK", "Build ARM64 Android release APK",
                 "Build 32-bit ARM Android release APK", "Build universal Android release APK"):
        assert named[name]["if"] == condition
    upload = next(step for step in steps if step.get("uses") == "actions/upload-artifact@v7")
    assert upload["if"] == condition
    assert jobs["android-emulator-smoke"]["if"] == condition
