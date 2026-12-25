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
    assert len(scripts) == 4
    for index, script in enumerate(scripts):
        compile(textwrap.dedent(script), f"release-workflow-script-{index}", "exec")


def test_desktop_release_matrix_keeps_both_macos_targets_available():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")

    assert '"artifact": "osx-arm64"' in workflow
    assert '"artifact": "osx-x64"' in workflow
    assert 'if os.environ["RELEASE_REF"] in {"refs/tags/v0.4.438", "refs/tags/v0.4.439"}' not in workflow


def test_tagged_release_uses_the_native_flutter_android_client():
    root = Path(__file__).resolve().parents[1]
    release_workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    flutter_workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")

    assert "needs: [build, android, epubcheck]" in release_workflow
    import re
    # The Flutter platform directory may appear inside mobile/flutter/android/.
    # Reject paths rooted at the former top-level Android project.
    assert not re.search(r"(?m)(?:^|[\s\"'])android/", release_workflow)
    assert "working-directory: android" not in release_workflow
    assert "EInkXTBookConverter-android-" not in release_workflow
    assert "mobile/flutter" in release_workflow
    assert "flutter build apk --release --target-platform android-arm64" in flutter_workflow
    assert "flutter build apk --release --target-platform android-arm" in flutter_workflow


def test_release_workflow_publishes_all_versioned_platform_installers():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    package_script = (root / "tools" / "package_installers.py").read_text(encoding="utf-8")

    assert "needs: [build, android, epubcheck]" in workflow
    assert "EInkXTBookConverter-*-win-x64.exe" in workflow
    assert "EInkXTBookConverter-*-win-x64-portable.zip" in workflow
    assert "EInkXTBookConverter-${{ steps.package-version.outputs.version }}-android" in workflow
    assert "EInkXTBookConverter-*-android-*.apk" in workflow
    assert "flutter build apk --release --target-platform android-arm64" in workflow
    assert "flutter build apk --release --target-platform android-arm" in workflow

    assert 'EInkXTBookConverter-{version}-win-{arch}.exe' in package_script
    assert 'EInkXTBookConverter-{args.version}-win-{arch}-portable.zip' in package_script
    assert 'EInkXTBookConverter-{version}-osx-{arch}.dmg' in package_script
    assert 'EInkXTBookConverter-{version}-osx-{arch}.pkg' in package_script
    assert 'EInkXTBookConverter-{version}-linux-{arch}.deb' in package_script
    assert 'EInkXTBookConverter-{version}-linux-{arch}.rpm' in package_script
    assert 'EInkXTBookConverter-{version}-linux-{arch}.run' in package_script
    assert "def build_macos_pkg(" in package_script
    assert "def build_linux_rpm(" in package_script
    assert "def build_linux_run(" in package_script


def test_flutter_android_ci_builds_separate_versioned_arm_apks():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")
    pubspec = (root / "mobile" / "flutter" / "pubspec.yaml").read_text(encoding="utf-8")
    package_version = next(
        line.split('"')[1]
        for line in (root / "pyproject.toml").read_text(encoding="utf-8").splitlines()
        if line.startswith("version = ")
    )
    web_version = json.loads((root / "web" / "version.json").read_text(encoding="utf-8"))
    expected_build = web_version["stage"].replace(".", "")

    assert "flutter build apk --release --target-platform android-arm64" in workflow
    assert "flutter build apk --release --target-platform android-arm" in workflow
    assert "EInkXTBookConverter-${VERSION}-android-arm64.apk" in workflow
    assert "EInkXTBookConverter-${VERSION}-android-arm.apk" in workflow
    assert "EInkXTBookConverter-${{ steps.package-version.outputs.version }}-android" in workflow
    assert f"version: {package_version}+{expected_build}" in pubspec


def test_conversion_helper_and_engine_status_are_centered():
    root = Path(__file__).resolve().parents[1]
    stylesheet = (root / "web" / "style.css").read_text(encoding="utf-8")

    assert ".convert-panel{display:grid;" in stylesheet
    assert '.convert-panel > p[data-i18n="convertHelp"],\n.convert-panel > #api-status{' in stylesheet
    assert 'max-width:none;' in stylesheet
    assert 'justify-self:stretch;' in stylesheet
    assert 'text-align:center;' in stylesheet



def test_release_publisher_runs_only_for_version_tags_and_uses_unambiguous_commands():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    publish = workflow.split("  publish:", 1)[1]

    assert "if: startsWith(github.ref, 'refs/tags/v')" in publish
    android_signing = workflow.split("name: Configure Android release signing when repository secrets are present", 1)[1].split("name: Resolve Flutter dependencies", 1)[0]
    android_certificate_check = workflow.split("name: Verify all release APKs use the configured production certificate", 1)[1].split("uses: actions/upload-artifact", 1)[0]
    assert "if: startsWith(github.ref, 'refs/tags/v')" in android_signing
    assert "if: startsWith(github.ref, 'refs/tags/v')" in android_certificate_check
    assert "if: startsWith(github.ref, 'refs/tags/v')" in workflow.split("name: Configure Android release signing when repository secrets are present", 1)[1].split("name: Resolve Flutter dependencies", 1)[0]
    assert "if: startsWith(github.ref, 'refs/tags/v')" in workflow.split("name: Verify all release APKs use the configured production certificate", 1)[1].split("uses: actions/upload-artifact", 1)[0]
    assert 'checksums.write(f"{digest}  {asset.name}\\n")' in workflow
    assert 'gh release create "$RELEASE_TAG" release-assets/* --title "EInkXT Book Converter $RELEASE_TAG" --target "$GITHUB_SHA" --generate-notes' in publish
    assert 'gh api "repos/${GITHUB_REPOSITORY}/releases/generate-notes" -f tag_name="$RELEASE_TAG" -f target_commitish="$GITHUB_SHA" --jq .body > release-notes.md' in publish
    assert 'gh release view "$RELEASE_TAG"' in publish
    assert 'git push --force origin "$GITHUB_SHA:refs/tags/$RELEASE_TAG"' in publish
    assert publish.index('git push --force origin "$GITHUB_SHA:refs/tags/$RELEASE_TAG"') < publish.index('if gh release view "$RELEASE_TAG"')
    assert 'gh release upload "$RELEASE_TAG" release-assets/* --clobber' in publish
    assert '--notes-file release-notes.md' in publish
    assert "permissions:\n  contents: write\n  actions: read" in workflow


def test_release_workflow_serializes_build_and_publish_runs_per_ref():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")

    assert "concurrency:\n  group: desktop-release-${{ github.ref }}\n  cancel-in-progress: false" in workflow


def test_android_workflow_checks_production_certificate_fingerprint_for_every_apk():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")

    assert 'EINKXT_PRODUCTION_SIGNING_CONFIGURED=true' in workflow
    assert 'EINKXT_PRODUCTION_SIGNING_CONFIGURED=false' in workflow
    assert 'keytool -exportcert -rfc -storetype PKCS12' in workflow
    assert 'openssl x509 -noout -fingerprint -sha256' in workflow
    assert 'verify --print-certs "$APK"' in workflow
    assert "certificate SHA-256 digest:" in workflow
    assert "ANDROID_DEBUG_KEYSTORE_BASE64" in workflow
    assert 'EINKXT_DEBUG_KEYSTORE_PATH' in workflow
    assert "flutter build apk --debug" in workflow
    assert "Verify Android debug APK certificate" in workflow
    assert "EINKXT_DEBUG_SIGNING_CONFIGURED=true" in workflow
    assert "EINKXT_DEBUG_SIGNING_CONFIGURED=false" in workflow
    assert "EInkXTBookConverter-${{ steps.package-version.outputs.version }}-android-debug.apk" in workflow
    assert "Dedicated Android debug signing certificate verified." in workflow
    assert "fdfdf542a13fd646805ec63b2aec22c98ce0fad9636a366722ba72517c2f94ad" in workflow
    assert "683a8857b7d6f72a5bd4b1bec5feb104ddffbc463d0631d0f9426526b4511307" in workflow
    assert 'signingConfigs.debug' in (root / "mobile" / "flutter" / "android" / "app" / "build.gradle").read_text(encoding="utf-8")
    assert 'EInkXTBookConverter-${{ steps.package-version.outputs.version }}-android-arm64.apk' in workflow
    assert 'EInkXTBookConverter-${{ steps.package-version.outputs.version }}-android-arm.apk' in workflow
    assert 'EInkXTBookConverter-${{ steps.package-version.outputs.version }}-android-universal.apk' in workflow
    assert 'Production signing certificate verified for ARM64, ARMv7 and universal APKs.' in workflow



def test_tagged_android_release_requires_and_verifies_production_signing():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")

    assert 'secrets.ANDROID_KEYSTORE_BASE64' in workflow
    assert 'Production Android signing secrets are required for tagged releases.' in workflow
    assert 'keytool -list -storetype PKCS12' in workflow
    assert 'Verify all release APKs use the configured production certificate' in workflow
    assert 'openssl x509 -noout -fingerprint -sha256' in workflow
    assert 'android-arm64.apk' in workflow
    assert 'android-arm.apk' in workflow
    assert 'android-universal.apk' in workflow
    assert 'All tagged-release APKs are signed by the configured production certificate.' in workflow




def test_flutter_dependencies_target_current_dart_and_plugin_apis():
    root = Path(__file__).resolve().parents[1]
    pubspec = (root / "mobile" / "flutter" / "pubspec.yaml").read_text(encoding="utf-8")
    main = (root / "mobile" / "flutter" / "lib" / "main.dart").read_text(encoding="utf-8")

    assert 'sdk: \">=3.14.0 <4.0.0\"' in pubspec
    assert 'file_picker: ^13.6.3' in pubspec
    assert 'xml: ^7.2.0' in pubspec
    assert 'markdown: ^7.4.0' in pubspec
    assert 'flutter_lints: ^6.0.0' in pubspec
    assert 'FilePicker.pickFiles(' in main
    assert 'FilePicker.saveFile(' in main
    assert 'file.readAsBytes()' in main
    assert 'allowMultiple:' not in main
    assert 'FilePicker.platform.pickFiles(' not in main
    assert 'FilePicker.platform.saveFile(' not in main
    assert 'withData: true' not in main

def test_flutter_android_toolchain_versions_are_pinned_to_current_compatible_stable_releases():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")
    release_workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    settings = (root / "mobile" / "flutter" / "android" / "settings.gradle").read_text(encoding="utf-8")

    assert 'flutter-version: "3.50.3"' in workflow
    assert 'flutter-version: "3.50.3"' in release_workflow
    assert 'gradle-version: "9.9.4"' in workflow
    assert 'gradle-version: "9.9.4"' in release_workflow
    assert "run: flutter pub get --enforce-lockfile" in workflow
    assert "run: flutter pub get --enforce-lockfile" in release_workflow
    assert 'id "com.android.application" version "9.5.3" apply false' in settings
    assert 'id "org.jetbrains.kotlin.android" version "2.5.0" apply false' in settings


def test_flutter_android_workflow_cancels_superseded_commit_runs():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")

    assert "group: flutter-android-${{ github.ref }}" in workflow
    assert "cancel-in-progress: true" in workflow


def test_android_emulator_smoke_uses_action_managed_boot_and_bounded_adb_commands():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")
    smoke_script = (root / "scripts" / "android-emulator-smoke.sh").read_text(encoding="utf-8")

    smoke = workflow.split("name: Verify universal APK installation and launch", 1)[1]
    assert "runs-on: ubuntu-latest" in workflow
    assert "Enable KVM group permissions" in workflow
    assert "ANDROID_I_WANT_MY_TCG" not in smoke
    assert "emulator-boot-timeout: 900" in smoke
    assert "script: bash scripts/android-emulator-smoke.sh" in smoke
    assert "timeout=int(sys.argv[1])" in smoke_script
    assert "180 adb install -r" in smoke_script
    assert "verifier_timeout 0" in smoke_script
    assert "verifier_default_response 1" in smoke_script
    assert "INSTALL_FAILED_VERIFICATION_FAILURE" in smoke_script
    assert "20 adb shell am start -n com.einkxt.flutter/.MainActivity" in smoke_script
    assert "for attempt in $(seq 1 3)" in smoke_script
    assert "for process_attempt in $(seq 1 60)" in smoke_script
    assert "Application launch attempt" in smoke_script
    assert "5 adb shell pidof com.einkxt.flutter" in smoke_script
    assert "20 adb shell dumpsys activity activities" in smoke_script
    assert "20 adb logcat -d -t 500" in smoke_script
    assert "recover_emulator_transport()" in smoke_script
    assert smoke_script.index("adb wait-for-device") > smoke_script.index("recover_emulator_transport()")

def test_flutter_android_ci_enforces_the_committed_application_lockfile():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")
    release_workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    gitignore = (root / ".gitignore").read_text(encoding="utf-8")
    pubspec = root / "mobile" / "flutter" / "pubspec.yaml"
    lockfile = root / "mobile" / "flutter" / "pubspec.lock"

    assert pubspec.is_file()
    assert lockfile.is_file()
    assert "run: flutter pub get --enforce-lockfile" in workflow
    assert "run: flutter pub get --enforce-lockfile" in release_workflow
    assert "flutter-pubspec-lock-" not in workflow
    assert "pubspec.lock" not in gitignore

    locked = lockfile.read_text(encoding="utf-8")
    expected = {
        "archive": "4.7.1",
        "file_picker": "13.6.3",
        "flutter_lints": "6.0.0",
        "html": "0.15.8",
        "image": "4.13.1",
        "markdown": "7.4.0",
        "xml": "7.2.0",
    }
    for package, version in expected.items():
        match = re.search(
            rf"(?ms)^  {re.escape(package)}:\n.*?^    version: \"([^\"]+)\"",
            locked,
        )
        assert match is not None, package
        assert match.group(1) == version, package
    assert 'dart: ">=3.14.0 <4.0.0"' in locked
    assert 'flutter: ">=3.41.0"' in locked

def test_manual_release_workflow_dispatch_on_main_builds_without_publishing():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    build = workflow.split("  build:", 1)[1].split("  android:", 1)[0]
    publish = workflow.split("  publish:", 1)[1]

    assert "workflow_dispatch:" in workflow
    assert "if: startsWith(github.ref, 'refs/tags/v') || startsWith(github.ref, 'refs/heads/release/v')" in build
    assert "if: startsWith(github.ref, 'refs/tags/v')" in publish

def test_webassembly_tool_audit_uses_runner_with_wabt_package():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")
    audit = workflow.split("  python-version-audit:", 1)[1].split("  test:", 1)[0]

    assert "runs-on: ubuntu-24.04" in audit
    assert "apt-get install -y wabt" in audit
    assert "wat2wasm web/wasm/format_core.wat" in audit



def test_flutter_android_jvm_tests_retry_transient_corrupt_sdk_downloads():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github" / "workflows" / "flutter-android.yml").read_text(encoding="utf-8")
    step = workflow.split("name: Run Android SAF filename policy JVM tests", 1)[1].split("- name:", 1)[0]
    assert "Archive is not a ZIP archive" in step
    assert "Error reading Zip content from a SeekableByteChannel" in step
    assert "InstallFailedException: Failed to install" in step
    assert "Retrying after a transient Android SDK download or metadata failure" in step
    assert "for ATTEMPT in 1 2 3" in step


def test_source_checkpoint_does_not_depend_on_optional_desktop_bundles():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github/workflows/tests.yml").read_text(encoding="utf-8")
    desktop = workflow.split("  desktop-bundle:", 1)[1].split("  release-archive-smoke:", 1)[0]
    checkpoint = workflow.split("  source-checkpoint:", 1)[1].split("  api-server-bundle:", 1)[0]
    assert "github.event_name == 'workflow_dispatch' && inputs.desktop_bundles" in desktop
    needs = checkpoint.split("needs:", 1)[1].splitlines()[0]
    assert "desktop-bundle" not in needs
    for required in ("test", "browser-integration", "browser-navigation-matrix", "api-server-bundle"):
        assert required in needs

def test_candidate_requires_manual_dispatch_or_explicit_main_commit_marker():
    root = Path(__file__).resolve().parents[1]
    workflow = (root / ".github/workflows/beta-candidate.yml").read_text(encoding="utf-8")
    assert "workflow_dispatch:" in workflow
    assert "branches: [main]" in workflow
    assert "github.event_name == 'workflow_dispatch' || contains(github.event.head_commit.message, '[beta-candidate]')" in workflow
    assert "contents: read" in workflow
    assert "gh release" not in workflow
