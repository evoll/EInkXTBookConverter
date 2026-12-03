from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_web_device_profiles_are_localized_and_available():
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    assert 'Xteink X4/X4C/X4 Pro' in html
    assert 'value="kobo_clara_bw"' in html
    assert 'value="pocketbook_era"' in html
    assert 'value="kindle_paperwhite"' in html
    assert app.count("profileKoboClara:'Kobo Clara BW'") == 2
    assert "profilePocketBookEra:'PocketBook Era'" in app
    assert "profileKindlePaperwhite:'Kindle Paperwhite'" in app


def test_reader_profiles_apply_device_presets_and_manual_changes_become_custom():
    app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    assert "kobo_clara_bw:{'max-side':1448,quality:90,optimize:true" in app
    assert "pocketbook_era:{'max-side':1680,quality:90,optimize:true" in app
    assert "kindle_paperwhite:{'max-side':1648,quality:88,optimize:true" in app
    assert "if(id==='profile')applyDeviceProfile($('#profile').value)" in app
    assert "$('#profile').value='custom'" in app


def test_web_conversion_status_layout_and_encoding_are_correct():
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert '<option value="auto" data-i18n="paragraphAuto">Auto</option>' in html
    assert '.convert-panel #api-status' in css
    assert 'text-align:center' in css
    assert 'white-space:normal' in css


def test_android_manifest_declares_launcher_icon_resources():
    manifest = (ROOT / "android" / "app" / "src" / "main" / "AndroidManifest.xml").read_text(encoding="utf-8")
    assert 'android:icon="@mipmap/ic_launcher"' in manifest
    assert (ROOT / "android/app/src/main/res/mipmap-anydpi/ic_launcher.xml").is_file()
    assert (ROOT / "android/app/src/main/res/mipmap-anydpi-v26/ic_launcher.xml").is_file()
