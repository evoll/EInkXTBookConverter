import pytest
from pathlib import Path

from tools.verify_candidate_apk import PRODUCTION_CERT, verify_metadata


def test_candidate_apk_metadata_and_signer():
    badging = "package: name='com.einkxt.flutter' versionCode='4478' versionName='0.4.478'\n"
    cert = f"Signer #1 certificate SHA-256 digest: {PRODUCTION_CERT}\n"
    verify_metadata(badging, cert, "0.4.478")
    with pytest.raises(ValueError, match="versionCode"):
        verify_metadata(badging.replace("4478", "4477"), cert, "0.4.478")
    with pytest.raises(ValueError, match="production certificate"):
        verify_metadata(badging, cert.replace(PRODUCTION_CERT, "00"), "0.4.478")
    with pytest.raises(ValueError, match="production certificate"):
        verify_metadata(badging, cert + cert, "0.4.478")


def test_android_gradle_uses_flutter_version_metadata():
    gradle = (Path(__file__).resolve().parents[1] / "mobile/flutter/android/app/build.gradle").read_text()
    assert "versionCode flutter.versionCode" in gradle
    assert "versionName flutter.versionName" in gradle
