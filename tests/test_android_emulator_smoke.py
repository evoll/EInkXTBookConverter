"""Guard the Android emulator smoke test against flaky package verification."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (ROOT / "scripts" / "android-emulator-smoke.sh").read_text(
    encoding="utf-8"
)


def test_emulator_installer_disables_verification_and_retries_transient_timeouts() -> None:
    assert "package_verifier_enable 0" in SCRIPT
    assert "verifier_verify_adb_installs 0" in SCRIPT
    assert "verifier_timeout 0" in SCRIPT
    assert "verifier_default_response 1" in SCRIPT
    assert "for attempt in $(seq 1 3)" in SCRIPT
    assert "INSTALL_FAILED_VERIFICATION_FAILURE" in SCRIPT
    assert 'adb install -r "$apk_path"' in SCRIPT


def test_emulator_smoke_still_bounds_install_and_launch_and_checks_process() -> None:
    assert "timeout=int(sys.argv[1])" in SCRIPT
    assert "180 adb install" in SCRIPT
    assert "20 adb shell am start" in SCRIPT
    assert "adb shell pidof com.einkxt.flutter" in SCRIPT
    assert "Application process did not remain running after launch retries." in SCRIPT
