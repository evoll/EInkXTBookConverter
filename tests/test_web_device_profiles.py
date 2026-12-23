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


def test_browser_optimizer_uses_two_profile_dimensions_and_custom_square_limits():
    converter = (ROOT / "web" / "local-converter.js").read_text(encoding="utf-8")
    assert "x4:[800,480]" in converter
    assert "metalio_eink4_plus:[684,1216]" in converter
    assert "Math.min(1,widthBound/bitmap.width,heightBound/bitmap.height)" in converter
    assert "max===Math.max(...profileBounds)" in converter


def test_reader_profiles_apply_device_presets_and_manual_changes_become_custom():
    app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    assert "kobo_clara_bw:{'max-side':1448,quality:90,optimize:true" in app
    assert "pocketbook_era:{'max-side':1680,quality:90,optimize:true" in app
    assert "kindle_paperwhite:{'max-side':1648,quality:88,optimize:true" in app
    assert "else if(id==='profile'){applyDeviceProfile($('#profile').value);$('#preset').value='custom';}" in app
    assert "conversionPresets" in app and "archive:{...balancedPreset,cleanup:false,'embed-fonts':true}" in app
    assert "$('#profile').value='custom'" in app


def test_web_conversion_status_layout_and_encoding_are_correct():
    html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    css = (ROOT / "web" / "style.css").read_text(encoding="utf-8")
    assert '<option value="auto" data-i18n="paragraphAuto">Auto</option>' in html
    assert '.convert-panel #api-status' in css
    assert 'text-align:center' in css
    assert '.convert-panel p[data-i18n="convertHelp"]{white-space:nowrap' in css
    assert '@media(max-width:650px){.convert-panel p[data-i18n="convertHelp"]{white-space:normal' in css
    assert 'display:flex;align-items:center;justify-content:center;justify-self:stretch' in css


def test_flutter_android_is_the_only_android_application():
    root = Path(__file__).resolve().parents[1]
    assert not (root / "android").exists()
    assert (root / "mobile" / "flutter" / "android" / "app" / "src" / "main" / "AndroidManifest.xml").is_file()
    assert (root / ".github" / "workflows" / "flutter-android.yml").is_file()
    assert not (root / ".github" / "workflows" / "android.yml").exists()



def test_generic_universal_profile_restores_all_default_image_and_preservation_settings():
    app = (ROOT / "web" / "app.js").read_text(encoding="utf-8")
    assert "generic:{'max-side':1200,quality:84,optimize:false,gray:false" in app
    assert "'preserve-metadata':true,'preserve-styles':true,'preserve-links':true" in app
    assert "'preserve-footnotes':true,'preserve-cover':true,'embed-fonts':false,'rebuild-toc':true" in app
    assert "else if(id==='profile'){applyDeviceProfile($('#profile').value);$('#preset').value='custom';}" in app


def test_all_web_profiles_are_accepted_by_shared_native_options():
    source = (ROOT / "src" / "einkxt_book_converter" / "conversion_options.py").read_text(encoding="utf-8")
    for profile in ("generic", "x4", "xteink_x3", "kobo_clara_bw", "pocketbook_era", "kindle_paperwhite", "custom"):
        assert f'"{profile}"' in source


def test_flutter_uses_the_same_reader_profile_ids_and_launcher_icon():
    root = Path(__file__).resolve().parents[1]
    mobile = (root / "mobile" / "flutter" / "lib" / "main.dart").read_text(encoding="utf-8")
    manifest = (root / "mobile" / "flutter" / "android" / "app" / "src" / "main" / "AndroidManifest.xml").read_text(encoding="utf-8")
    icon = root / "mobile" / "flutter" / "android" / "app" / "src" / "main" / "res" / "drawable" / "ic_launcher.xml"
    for profile in ("generic", "x4", "xteink_x3", "kobo_clara_bw", "pocketbook_era", "kindle_paperwhite", "custom"):
        assert f"_ReaderProfile('{profile}'" in mobile
    assert "String _profile = 'generic'" in mobile
    assert "_ReaderProfile('generic', 'Универсальный', 'Максимальная сторона 1200 px', 1200, 1200, 1200, 84, false)" in mobile
    assert 'android:icon="@drawable/ic_launcher"' in manifest
    assert icon.is_file()
