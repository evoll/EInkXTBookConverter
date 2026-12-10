"""Keep the Android launcher artwork aligned with the Desktop application icon."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANDROID_RES = ROOT / "mobile" / "flutter" / "android" / "app" / "src" / "main" / "res"
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


def _fill_colors(path: Path) -> set[str]:
    root = ET.parse(path).getroot()
    return {
        value.upper()
        for element in root.iter()
        if (value := element.attrib.get(f"{ANDROID_NS}fillColor")) is not None
    }


def test_android_launcher_uses_desktop_brand_palette_without_green_theme() -> None:
    legacy = ANDROID_RES / "drawable" / "ic_launcher.xml"
    adaptive = ANDROID_RES / "drawable" / "ic_launcher_foreground.xml"
    background = ANDROID_RES / "values" / "colors.xml"

    legacy_colors = _fill_colors(legacy)
    foreground_colors = _fill_colors(adaptive)
    background_text = background.read_text(encoding="utf-8").upper()

    expected = {"#111923", "#EEF2F6", "#BDC9D6", "#526171", "#70D6C7", "#4B9FE8"}
    assert expected.issubset(legacy_colors)
    assert expected - {"#111923"} <= foreground_colors
    assert "#111923" in background_text
    assert "#A8E063" not in legacy.read_text(encoding="utf-8").upper()
    assert "#A8E063" not in adaptive.read_text(encoding="utf-8").upper()


def test_adaptive_launcher_uses_the_shared_foreground_artwork() -> None:
    adaptive_icon = ANDROID_RES / "mipmap-anydpi-v26" / "ic_launcher.xml"
    xml = ET.parse(adaptive_icon).getroot()
    assert xml.tag == "adaptive-icon"
    assert any(element.attrib.get(f"{ANDROID_NS}drawable") == "@drawable/ic_launcher_foreground" for element in xml)
