import re
from pathlib import Path


def _version(pattern: str, source: str) -> str:
    match = re.search(pattern, source)
    assert match is not None, f"Missing versioned runtime asset reference: {pattern}"
    return match.group(1)


def test_web_runtime_assets_share_a_cache_busting_version():
    root = Path(__file__).resolve().parents[1]
    web = root / "web"
    html = (web / "index.html").read_text(encoding="utf-8")
    app = (web / "app.js").read_text(encoding="utf-8")
    converter = (web / "local-converter.js").read_text(encoding="utf-8")
    mobi = (web / "mobi-browser.js").read_text(encoding="utf-8")
    kf8 = (web / "kf8-browser.js").read_text(encoding="utf-8")

    versions = {
        _version(r'href="style\.css\?v=([0-9.]+)"', html),
        _version(r'src="app\.js\?v=([0-9.]+)"', html),
        _version(r"from ['\"]\./local-converter\.js\?v=([0-9.]+)['\"]", app),
        _version(r"wasm/format_core\.wasm\.b64\?v=([0-9.]+)", app),
        _version(r"from ['\"]\./mobi-browser\.js\?v=([0-9.]+)['\"]", converter),
        _version(r"from ['\"]\./kf8-browser\.js\?v=([0-9.]+)['\"]", converter),
        _version(r"from ['\"]\./kf8-browser\.js\?v=([0-9.]+)['\"]", mobi),
        _version(r"from ['\"]\./huffcdic-browser\.js\?v=([0-9.]+)['\"]", mobi),
        _version(r"from ['\"]\./huffcdic-browser\.js\?v=([0-9.]+)['\"]", kf8),
    }
    assert len(versions) == 1, f"Web runtime assets have mismatched cache keys: {sorted(versions)}"
    manifest = __import__("json").loads((web / "version.json").read_text(encoding="utf-8"))
    assert versions == {manifest["stage"] + ".0"}, "Web runtime cache keys must match the manifest stage"
