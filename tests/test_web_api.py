import json
import io
import zipfile
from pathlib import Path
from types import SimpleNamespace

from fastapi.testclient import TestClient

from einkxt_book_converter.engine.resource_audit import ResourceRepairSuggestion
from einkxt_book_converter.book_model import BookDocument, ContentNode
from einkxt_book_converter.webapp import _audit_payload, app


client = TestClient(app)


def test_web_api_health_and_native_format_catalog():
    health = client.get("/api/health").json()
    assert health["status"] == "ok"
    assert health["features"]["kfx"] is False
    catalog = client.get("/api/formats").json()
    formats = catalog["formats"]
    assert {".fb2", ".fb2.zip", ".fb3", ".fb3.zip", ".fbz", ".kepub.epub", ".pdf", ".rtf"} <= set(catalog["input_extensions"])
    assert ".kfx" not in catalog["input_extensions"]
    assert {item["id"] for item in formats} >= {"fb2", "epub2", "epub3", "kepub", "txt", "md", "mobi", "azw", "azw3", "azw8", "pdf", "rtf", "odt", "docx"}
    assert all(item["backend"] == "native" for item in formats)
    assert catalog["available_backends"] == ["native"] or catalog["available_backends"] == ["native", "calibre", "auto"]
    assert not any("calibre" in item["id"].lower() for item in formats)

    rtf_output = client.post(
        "/api/convert",
        files={"file": ("source.txt", "Native RTF output.".encode("utf-8"), "text/plain")},
        data={"output_format": "rtf", "backend": "native", "options": "{}"},
    )
    assert rtf_output.status_code == 200
    assert rtf_output.content.startswith(b"{\\rtf1")

    odt_output = client.post(
        "/api/convert",
        files={"file": ("source.txt", "Native ODT output.".encode("utf-8"), "text/plain")},
        data={"output_format": "odt", "backend": "native", "options": "{}"},
    )
    assert odt_output.status_code == 200
    with zipfile.ZipFile(io.BytesIO(odt_output.content)) as archive:
        assert "content.xml" in archive.namelist()

    docx_output = client.post(
        "/api/convert",
        files={"file": ("source.txt", "Native DOCX output.".encode("utf-8"), "text/plain")},
        data={"output_format": "docx", "backend": "native", "options": "{}"},
    )
    assert docx_output.status_code == 200
    with zipfile.ZipFile(io.BytesIO(docx_output.content)) as archive:
        assert "word/document.xml" in archive.namelist()

    calibre_output = client.post(
        "/api/convert",
        files={"file": ("source.txt", b"Native only web.", "text/plain")},
        data={"output_format": "azw3_calibre", "backend": "native", "options": "{}"},
    )
    assert calibre_output.status_code == 400


def test_web_frontend_uses_local_engine_and_optional_same_origin_api():
    root = Path(__file__).resolve().parents[1]
    html = (root / "web" / "index.html").read_text(encoding="utf-8")
    script = (root / "web" / "app.js").read_text(encoding="utf-8")
    manifest = json.loads((root / "web" / "version.json").read_text(encoding="utf-8"))
    assert manifest["features"]["kfx"] is False
    engine = (root / "web" / "local-converter.js").read_text(encoding="utf-8")
    assert 'id="api-base"' not in html
    assert 'id="save-api-base"' not in html
    assert 'id="api-status"' in html
    assert 'id="backend-control"' in html and 'id="backend"' in html
    assert "available_backends" in script and "form.append('backend'" in script
    assert "if(kfxRoute&&backendSelect.value!=='native')return false" in script
    assert 'class="github-link"' in html
    assert 'aria-label="GitHub repository"' in html
    assert 'target="_blank" rel="noopener noreferrer"' in html
    assert '<svg viewBox="0 0 24 24"' in html
    styles = (root / "web" / "style.css").read_text(encoding="utf-8")
    assert ".github-link{width:38px;height:38px" in styles
    assert ".github-link svg{display:block;width:19px;height:19px}" in styles
    assert any(line.strip().startswith('<script type="module" src="app.js') and line.strip().endswith('></script>') for line in html.splitlines())
    assert "from './local-converter.js" in script
    assert "convertBook(file,outputSelect.value" in script
    assert "auditEpub(file)" in script
    assert "serverApi.request('/api/health'" in script
    assert "serverApi.request('/api/formats'" in script
    assert "serverApi.request('/api/convert'" in script
    assert "refreshKfxFeature" in script and "kfxConfigured&&health.features?.kfx===true" in script
    assert "output_compression:$('#output-compression').value" in script and "cleanup:$('#cleanup').checked" in script
    assert "cleanBrowserMarkup" in engine and "opts.cleanup!==false" in engine
    assert "compressionMode==='maximum'" in engine and "compressionMode!=='fast'" in engine
    assert "$('#cleanup').disabled=!backendReady&&!serverAvailable" in script
    assert "conversionPresets" in script and "balancedPreset" in script
    assert "server-options-help" in script and "saved.preset='custom'" in script
    assert "kfxServerRequired" not in script
    assert "previewChapterSplit" in script and 'id="preview-split"' in html
    assert 'id="add-folder"' in html and 'id="clear-files"' in html and "webkitdirectory" in html
    assert "folderNoSupportedFiles" in script and "file.webkitRelativePath" in script
    assert "export async function previewChapterSplit" in engine
    assert "proposed_splits" in engine and "bytes_before" in engine
    assert 'id="preset"' in html and 'id="cleanup"' in html and 'id="output-compression"' in html
    assert '.kfx' not in html and 'value="kfx"' in html and "hidden disabled" in html
    assert "https://converter.example.com" not in script
    assert "apiUrl" not in script
    assert "einkxt-api-base" not in script
    assert "https://converter.example.com" not in html
    assert "export async function convertBook" in engine
    assert "export async function auditEpub" in engine
    assert "export async function repairEpub" in engine
    assert "export async function verifyEpub" in engine
    assert "new URL('./vendor/pdfjs/',import.meta.url)" in engine
    assert "https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/" in engine
    assert "new URL('build/pdf.mjs',localBase)" in engine
    assert "new URL('build/pdf.mjs',assetBase)" in engine
    assert "new URL('build/pdf.worker.mjs',assetBase).href" in engine
    assert "cMapUrl" in engine
    pages_workflow = (root / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
    assert "pdfjs-dist@6.5.438" in pages_workflow
    assert "vendor/pdfjs/build/pdf.mjs" in pages_workflow



def test_web_api_converts_uploaded_txt_to_fb2_and_cleans_temporary_files(tmp_path, monkeypatch):
    from einkxt_book_converter.importers.fb2 import import_fb2

    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))
    response = client.post(
        "/api/convert",
        files={"file": ("../../sample.txt", b"First paragraph.\n\nSecond paragraph.", "text/plain")},
        data={"output_format": "fb2", "backend": "native", "options": json.dumps({"cleanup": True})},
    )
    assert response.status_code == 200, response.text
    assert "sample.fb2" in response.headers["content-disposition"]
    output = tmp_path / "response.fb2"
    output.write_bytes(response.content)
    assert import_fb2(output).bodies
    assert not any(path.name.startswith("einkxt-convert-") for path in tmp_path.iterdir())


def test_web_api_forwards_desktop_cleanup_and_compression_options(tmp_path, monkeypatch):
    import einkxt_book_converter.webapp as webapp

    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))
    observed = {}

    def fake_convert(source, destination, **kwargs):
        options = kwargs["options"]
        observed["cleanup"] = kwargs["clean"]
        observed["compression"] = options.output_compression
        destination.write_bytes(b"compressed epub placeholder")

    monkeypatch.setattr(webapp, "convert_file", fake_convert)
    response = client.post(
        "/api/convert",
        files={"file": ("source.txt", b"Desktop option parity", "text/plain")},
        data={
            "output_format": "epub3",
            "backend": "native",
            "options": json.dumps({"cleanup": False, "output_compression": "maximum"}),
        },
    )
    assert response.status_code == 200, response.text
    assert observed == {"cleanup": False, "compression": "maximum"}


def test_web_api_rejects_unknown_output_and_invalid_options():
    unsupported = client.post(
        "/api/convert",
        files={"file": ("book.txt", b"Text", "text/plain")},
        data={"output_format": "unknown", "backend": "native"},
    )
    assert unsupported.status_code == 400
    invalid_options = client.post(
        "/api/convert",
        files={"file": ("book.txt", b"Text", "text/plain")},
        data={"output_format": "fb2", "backend": "native", "options": "not-json"},
    )
    assert invalid_options.status_code == 400


def test_web_api_inspects_source_metadata_and_edits_epub_output(tmp_path):
    from einkxt_book_converter.importers.epub import import_epub

    file = {"file": ("source.txt", b"Original text.", "text/plain")}
    inspect = client.post("/api/book-metadata", files=file)
    assert inspect.status_code == 200 and inspect.json()["metadata"]["title"] == "source"
    response = client.post(
        "/api/convert", files=file,
        data={"output_format": "epub3", "options": json.dumps({"metadata_overrides": {"title": "New title"}})},
    )
    assert response.status_code == 200, response.text
    path = tmp_path / "edited.epub"
    path.write_bytes(response.content)
    assert import_epub(path).metadata.title == "New title"


def test_web_api_applies_tonal_options_to_embedded_images(tmp_path):
    from PIL import Image

    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.text import import_txt

    pixels = io.BytesIO()
    Image.new("RGBA", (8, 8), (160, 160, 160, 100)).save(pixels, format="PNG")
    book = import_txt(_write_text_fixture(tmp_path, "Image processing"))
    book.resources["OEBPS/images/example.png"] = ("image/png", pixels.getvalue())
    source = tmp_path / "source.epub"
    export_epub(book, source, version="3.0")
    file = {"file": (source.name, source.read_bytes(), "application/epub+zip")}
    options = json.dumps({
        "optimize_images": True,
        "image_brightness": 1.5,
        "image_contrast": 1.15,
        "image_whiten_background": 50,
        "image_grayscale": True,
        "image_gray_levels": 4,
        "image_dither": "floyd-steinberg",
    })
    inventory = client.post("/api/book-images", files=file)
    assert inventory.status_code == 200, inventory.text
    asset, = inventory.json()["images"]
    assert asset["previewable"] and asset["size_bytes"] == len(pixels.getvalue())
    assert client.post("/api/book-images", files=file, data={"index": 1}).status_code == 404
    preview = client.post(
        "/api/book-images", files=file,
        data={"index": 0, "processed": True, "options": options},
    )
    assert preview.status_code == 200, preview.text
    assert preview.headers["content-type"] == "image/png"
    assert preview.headers["x-image-width"] == preview.headers["x-image-height"] == "8"
    response = client.post(
        "/api/convert",
        files=file,
        data={"output_format": "epub3", "backend": "native", "options": options},
    )
    assert response.status_code == 200, response.text
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        path = next(name for name in archive.namelist() if name.endswith("/example.png"))
        assert archive.read(path) == preview.content
        with Image.open(io.BytesIO(preview.content)) as result:
            assert result.getpixel((0, 0)) == (255, 255, 255, 100)


def test_web_api_enforces_upload_limit_and_rejects_unsupported_input(tmp_path, monkeypatch):
    monkeypatch.setenv("EINKXT_MAX_UPLOAD_MB", "1")
    oversized = client.post(
        "/api/convert",
        files={"file": ("large.txt", b"x" * (1024 * 1024 + 1), "text/plain")},
        data={"output_format": "fb2", "backend": "native"},
    )
    assert oversized.status_code == 413
    unsupported = client.post(
        "/api/convert",
        files={"file": ("unknown.bin", b"data", "application/octet-stream")},
        data={"output_format": "fb2", "backend": "native"},
    )
    assert unsupported.status_code == 415


def test_web_api_accepts_kfx_input_extension(tmp_path, monkeypatch):
    import einkxt_book_converter.webapp as webapp

    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))
    monkeypatch.setenv("EINKXT_ENABLE_KFX", "1")

    def fake_convert(source, destination, **kwargs):
        assert source.suffix.lower() == ".kfx"
        assert source.read_bytes() == b"CONT test fixture"
        destination.write_bytes(b"converted KFX source")

    monkeypatch.setattr(webapp, "convert_file", fake_convert)
    response = client.post(
        "/api/convert",
        files={"file": ("source.kfx", b"CONT test fixture", "application/octet-stream")},
        data={"output_format": "fb2", "backend": "native", "options": "{}"},
    )
    assert response.status_code == 200, response.text
    assert response.content == b"converted KFX source"
    assert not any(path.name.startswith("einkxt-convert-") for path in tmp_path.iterdir())




def test_web_api_kfx_is_disabled_by_default_and_explicitly_opt_in(tmp_path, monkeypatch):
    monkeypatch.delenv("EINKXT_ENABLE_KFX", raising=False)
    assert client.get("/api/health").json()["features"]["kfx"] is False
    assert "kfx" not in {item["id"] for item in client.get("/api/formats").json()["formats"]}
    blocked_input = client.post(
        "/api/convert",
        files={"file": ("source.kfx", b"CONT fixture", "application/octet-stream")},
        data={"output_format": "fb2", "backend": "native", "options": "{}"},
    )
    assert blocked_input.status_code == 415
    blocked_output = client.post(
        "/api/convert",
        files={"file": ("source.txt", b"fixture", "text/plain")},
        data={"output_format": "kfx", "backend": "native", "options": "{}"},
    )
    assert blocked_output.status_code == 400
    monkeypatch.setenv("EINKXT_ENABLE_KFX", "true")
    assert client.get("/api/health").json()["features"]["kfx"] is True
    enabled_catalog = client.get("/api/formats").json()
    assert "kfx" in {item["id"] for item in enabled_catalog["formats"]}
    assert ".kfx" in enabled_catalog["input_extensions"]

def test_web_api_accepts_azw8_input_extension(tmp_path, monkeypatch):
    import einkxt_book_converter.webapp as webapp

    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))

    def fake_convert(source, destination, **kwargs):
        assert source.suffix.lower() == ".azw8"
        destination.write_bytes(b"converted book")

    monkeypatch.setattr(webapp, "convert_file", fake_convert)
    response = client.post(
        "/api/convert",
        files={"file": ("legacy.azw8", b"KF8 fixture", "application/octet-stream")},
        data={"output_format": "fb2", "backend": "native", "options": "{}"},
    )
    assert response.status_code == 200, response.text
    assert response.content == b"converted book"
    assert not any(path.name.startswith("einkxt-convert-") for path in tmp_path.iterdir())

def test_web_api_native_kindle_and_pdf_outputs(tmp_path, monkeypatch):
    from einkxt_book_converter.importers.kf8 import import_kf8
    from einkxt_book_converter.importers.mobi import import_mobi
    from einkxt_book_converter.importers.pdf import import_pdf
    from einkxt_book_converter.importers.kfx import import_kfx

    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))
    monkeypatch.setenv("EINKXT_ENABLE_KFX", "1")
    cases = [
        ("azw3", import_kf8, "converted.azw3"),
        ("azw8", import_kf8, "converted.azw8"),
        ("mobi", import_mobi, "converted.mobi"),
        ("azw", import_mobi, "converted.azw"),
        ("pdf", import_pdf, "converted.pdf"),
        ("kfx", import_kfx, "converted.kfx"),
    ]
    for output_format, importer, filename in cases:
        response = client.post(
            "/api/convert",
            files={"file": ("source.txt", b"Web native conversion content", "text/plain")},
            data={"output_format": output_format, "backend": "native", "options": json.dumps({"cleanup": False})},
        )
        assert response.status_code == 200, response.text
        output = tmp_path / filename
        output.write_bytes(response.content)
        imported = importer(output)
        assert any(node.text and "Web native conversion content" in node.text for node in imported.walk())



def test_epub_audit_and_repair_run_on_server(tmp_path, monkeypatch):
    import zipfile

    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.text import import_txt
    from einkxt_book_converter.importers.epub import import_epub

    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))
    book = import_txt(_write_text_fixture(tmp_path, "Server EPUB repair content."))
    book.resources["OEBPS/images/cover.png"] = ("image/png", b"cover")
    # Create a small valid package, then make its XHTML resource path broken.
    source = tmp_path / "broken.epub"
    export_epub(book, source, version="3.0")
    with zipfile.ZipFile(source) as archive:
        entries = [(info.filename, archive.read(info.filename)) for info in archive.infolist()]
    chapter_name = next(name for name, _ in entries if name.endswith(".xhtml") and "nav" not in name)
    entries = [
        (name, data.replace(b"cover.png", b"missing.png") if name == chapter_name else data)
        for name, data in entries
    ]
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for name, data in entries:
            if name != "mimetype":
                archive.writestr(name, data)

    audit = client.post("/api/epub/audit", files={"file": ("broken.epub", source.read_bytes(), "application/epub+zip")})
    assert audit.status_code == 200, audit.text
    report = audit.json()
    assert "unique_repairs" in report and "missing" in report
    assert report["checked"] >= 0
    assert report["navigation"]["footnotes"] == 0
    assert report["navigation"]["issues"] == []
    assert not list(tmp_path.glob("einkxt-epub-audit-*"))

    invalid_approvals = client.post(
        "/api/epub/repair",
        files={"file": ("broken.epub", source.read_bytes(), "application/epub+zip")},
        data={"approvals": "{}"},
    )
    assert invalid_approvals.status_code == 400

    repaired = client.post("/api/epub/repair", files={"file": ("broken.epub", source.read_bytes(), "application/epub+zip")})
    assert repaired.status_code in {200, 409}, repaired.text
    if repaired.status_code == 200:
        output = tmp_path / "returned.epub"
        output.write_bytes(repaired.content)
        with zipfile.ZipFile(output) as archive:
            assert archive.testzip() is None
            assert archive.namelist()[0] == "mimetype"
            assert archive.read("mimetype") == b"application/epub+zip"
        verified = client.post("/api/epub/verify", files={"file": ("returned.epub", repaired.content, "application/epub+zip")})
        assert verified.status_code == 200, verified.text
        assert verified.json()["zip_crc_verified"] is True
    assert not list(tmp_path.glob("einkxt-epub-repair-*"))


def _write_text_fixture(directory: Path, content: str) -> Path:
    path = directory / "server-fixture.txt"
    path.write_text(content, encoding="utf-8")
    return path


def test_web_native_html_input_conversion(tmp_path, monkeypatch):
    from einkxt_book_converter.importers.fb2 import import_fb2
    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))
    html = b"""<!doctype html><html><head><title>HTML source title</title><script>alert('x')</script></head><body><h1>HTML chapter</h1><p>Native HTML import content.</p><img src="cover.png" onerror="alert(1)"></body></html>"""
    (tmp_path / "cover.png").write_bytes(b"fake image bytes")
    response = client.post(
        "/api/convert",
        files={"file": ("source.html", html, "text/html")},
        data={"output_format": "fb2", "backend": "native", "options": "{}"},
    )
    assert response.status_code == 200, response.text
    output = tmp_path / "html.fb2"
    output.write_bytes(response.content)
    imported = import_fb2(output)
    text_content = " ".join(node.text or "" for node in imported.walk())
    assert "Native HTML import content." in text_content
    assert "alert" not in text_content


def test_web_serves_browser_wasm_format_core():
    import base64

    response = client.get("/wasm/format_core.wasm.b64")
    assert response.status_code == 200
    module = base64.b64decode(response.text.strip(), validate=True)
    assert module.startswith(b"\x00asm\x01\x00\x00\x00")


def test_web_api_version_matches_package_version():
    from einkxt_book_converter import __version__

    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.json()["info"]["version"] == __version__


def test_web_translations_cover_every_localized_html_key():
    import re

    root = Path(__file__).resolve().parents[1]
    html = (root / "web" / "index.html").read_text(encoding="utf-8")
    script = (root / "web" / "app.js").read_text(encoding="utf-8")
    keys = set(re.findall(r'data-i18n="([^"]+)"', html))
    missing = [
        key for key in sorted(keys)
        if len(re.findall(rf"\b{re.escape(key)}\s*:", script)) < 2
    ]
    assert not missing, f"Missing English/Russian translations for: {missing}"
    assert 'data-language="auto"' in html


def test_browser_uses_local_wasm_routes_and_zip_engine():
    root = Path(__file__).resolve().parents[1]
    script = (root / "web" / "app.js").read_text(encoding="utf-8")
    engine = (root / "web" / "local-converter.js").read_text(encoding="utf-8")
    assert "WebAssembly.instantiate(bytes)" in script
    assert "convertBook(file,outputSelect.value" in script
    assert "postFile('/api/" not in script
    assert "fetch('/api/" not in script
    assert "JSZip" not in engine
    assert "function unzip(input)" in engine
    assert "function zip(entries" in engine
    assert "function toDocx" in engine
    assert "function toOdt" in engine
    assert "function htmlToRtf" in engine
    assert "function toRtf" in engine
    assert "function toHtml" in engine
    html = (root / "web" / "index.html").read_text(encoding="utf-8")
    assert 'id="api-base"' not in html
    assert 'id="api-status"' in html
    assert 'id="txt-encoding"' in html
    assert 'id="txt-line-mode"' in html


def test_web_api_accepts_compound_fictionbook_inputs_and_outputs(tmp_path, monkeypatch):
    import einkxt_book_converter.webapp as webapp

    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))
    def fake_convert(source, destination, **kwargs):
        assert source.name.lower().endswith((".fb2.zip", ".fb3.zip"))
        assert destination.name.lower().endswith(".fb3.zip")
        destination.write_bytes(b"FB3 ZIP package")
    monkeypatch.setattr(webapp, "convert_file", fake_convert)
    response = client.post(
        "/api/convert",
        files={"file": ("sample.fb2.zip", b"fixture", "application/zip")},
        data={"output_format": "fb3zip", "backend": "native", "options": "{}"},
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-disposition"].lower().endswith('filename="sample.fb3.zip"')
    assert response.content == b"FB3 ZIP package"




def test_server_epub_audit_includes_navigation_integrity():
    book = BookDocument(bodies=[ContentNode(
        tag="body",
        children=[
            ContentNode(tag="a", attributes={"id": "ref-1", "epub:type": "noteref", "href": "#note-1"}),
            ContentNode(tag="aside", attributes={"id": "note-1", "epub:type": "footnote"}, children=[
                ContentNode(tag="a", attributes={"epub:type": "backlink", "href": "#ref-1"}),
            ]),
            ContentNode(tag="a", attributes={"href": "#missing-target"}),
        ],
    )])
    report = SimpleNamespace(
        checked=0,
        content_checked=0,
        css_checked=0,
        missing=[],
        missing_content_references=[],
        missing_css_references=[],
        missing_manifest_resources=[],
    )
    payload = _audit_payload(book, report, [])
    navigation = payload["navigation"]
    assert navigation["footnotes"] == 1
    assert navigation["internal_links"] == 3
    assert navigation["note_backlinks"] == 1
    assert navigation["orphan_footnotes"] == []
    assert navigation["missing_backlinks"] == []
    assert navigation["missing_fragments"] == ["missing-target"]
    assert any(issue["kind"] == "missing-fragment" for issue in navigation["issues"])
    assert navigation["healthy"] is False


def test_server_epub_audit_exposes_explicit_ambiguous_repair_choices():
    report = SimpleNamespace(
        checked=1,
        content_checked=1,
        css_checked=0,
        missing=["missing/image.png"],
        missing_content_references=["missing/image.png"],
        missing_css_references=[],
        missing_manifest_resources=[],
    )
    suggestion = ResourceRepairSuggestion(
        source="body[0]/img/@src",
        target="missing/image.png",
        replacement=None,
        candidates=("OEBPS/images/image.png", "OEBPS/Images/image.png"),
        reason="ambiguous filename; choose a candidate manually",
        body_index=0,
        attribute="src",
    )
    payload = _audit_payload(None, report, [suggestion])
    issue = payload["ambiguous_repairs"][0]
    assert issue["kind"] == "content"
    assert issue["body_index"] == 0
    assert issue["attribute"] == "src"
    assert issue["candidates"] == list(suggestion.candidates)
    assert payload["repairable"] is True


def test_chapter_split_preview_api_uses_existing_html_heading_boundaries():
    html = (
        "<!doctype html><html><body>"
        "<h1>Chapter One</h1><p>First section text.</p>"
        "<h1>Chapter Two</h1><p>Second section text.</p>"
        "</body></html>"
    )
    response = client.post(
        "/api/chapter-split/preview",
        files={"file": ("chapters.html", html.encode("utf-8"), "text/html")},
        data={"options": json.dumps({"split_target_kb": 30})},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["chapter_count"] == 2
    assert [item["title"] for item in payload["proposed_splits"]] == ["Chapter One", "Chapter Two"]


def test_web_api_advertises_optional_calibre_backend(monkeypatch):
    import einkxt_book_converter.webapp as webapp

    monkeypatch.setattr(webapp, "find_ebook_convert", lambda: "/usr/bin/ebook-convert")
    catalog = client.get("/api/formats").json()
    assert catalog["available_backends"] == ["native", "calibre", "auto"]


def test_web_api_can_use_optional_calibre_backend(tmp_path, monkeypatch):
    import einkxt_book_converter.webapp as webapp

    monkeypatch.setattr(webapp, "find_ebook_convert", lambda: "/usr/bin/ebook-convert")
    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))
    observed = {}

    def fake_convert(source, destination, **kwargs):
        observed["backend"] = kwargs["backend"]
        observed["options_backend"] = kwargs["options"].backend
        destination.write_bytes(b"Calibre-backed output")

    monkeypatch.setattr(webapp, "convert_file", fake_convert)
    response = client.post(
        "/api/convert",
        files={"file": ("source.txt", b"Calibre backend test", "text/plain")},
        data={"output_format": "epub3", "backend": "calibre", "options": "{}"},
    )
    assert response.status_code == 200, response.text
    assert response.content == b"Calibre-backed output"
    assert observed == {"backend": "calibre", "options_backend": "calibre"}


def test_web_api_rejects_calibre_when_server_does_not_have_it(monkeypatch):
    import einkxt_book_converter.webapp as webapp

    monkeypatch.setattr(webapp, "find_ebook_convert", lambda: None)
    response = client.post(
        "/api/convert",
        files={"file": ("source.txt", b"Text", "text/plain")},
        data={"output_format": "epub3", "backend": "calibre", "options": "{}"},
    )
    assert response.status_code == 503
    assert "Calibre is not installed" in response.json()["detail"]


def test_web_api_keeps_kfx_on_native_backend(monkeypatch):
    import einkxt_book_converter.webapp as webapp

    monkeypatch.setenv("EINKXT_ENABLE_KFX", "1")
    monkeypatch.setattr(webapp, "find_ebook_convert", lambda: "/usr/bin/ebook-convert")
    response = client.post(
        "/api/convert",
        files={"file": ("source.kfx", b"KFX placeholder", "application/octet-stream")},
        data={"output_format": "epub3", "backend": "calibre", "options": "{}"},
    )
    assert response.status_code == 400
    assert "KFX conversion requires the native backend" in response.json()["detail"]


def test_optional_api_key_protects_all_api_routes(monkeypatch):
    monkeypatch.setenv("EINKXT_API_KEY", "test-secret-key")
    for route in ("/api/health", "/api/formats"):
        assert client.get(route).status_code == 401
        assert client.get(route, headers={"X-API-Key": "wrong"}).status_code == 401
        assert client.get(route, headers={"X-API-Key": "test-secret-key"}).status_code == 200
    assert client.post("/api/convert").status_code == 401
    monkeypatch.delenv("EINKXT_API_KEY")
    assert client.get("/api/health").status_code == 200


def test_long_unicode_upload_preserves_compound_extension():
    from einkxt_book_converter.webapp import _safe_filename

    original = "Книга😀" * 100 + ".FB2.ZIP"
    safe = _safe_filename(original)
    assert safe.endswith(".FB2.ZIP")
    assert len(safe.encode("utf-8")) <= 180
    assert _safe_filename(r"..\..\book.fb3.zip") == "book.fb3.zip"

    packed = client.post(
        "/api/convert",
        files={"file": ("source.txt", "Проверка книги.".encode(), "text/plain")},
        data={"output_format": "fb2zip", "backend": "native"},
    )
    assert packed.status_code == 200
    converted = client.post(
        "/api/convert",
        files={"file": (original, packed.content, "application/zip")},
        data={"output_format": "txt", "backend": "native"},
    )
    assert converted.status_code == 200
    assert "Проверка книги." in converted.content.decode("utf-8")


def test_epub_verify_rejects_invalid_zip():
    response = client.post("/api/epub/verify", files={"file": ("broken.epub", b"not a zip")})
    assert response.status_code == 422


def test_repair_approved_source_does_not_replace_uploaded_path(tmp_path, monkeypatch):
    import einkxt_book_converter.webapp as webapp

    suggestion = ResourceRepairSuggestion(
        source="styles/book.css", target="missing.png", replacement=None,
        candidates=("images/a.png", "images/b.png"), reason="ambiguous",
    )
    report = SimpleNamespace(missing_manifest_resources=[], missing=[])

    def audit(path):
        return BookDocument(), report, [suggestion] if path.name == "book.epub" else []

    def export(book, path, **kwargs):
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("mimetype", b"application/epub+zip", compress_type=zipfile.ZIP_STORED)

    monkeypatch.setattr(webapp, "audit_epub_file", audit)
    monkeypatch.setattr(webapp, "apply_css_resource_repairs", lambda book, repairs: len(repairs))
    monkeypatch.setattr(webapp, "apply_content_resource_repairs", lambda book, repairs: 0)
    monkeypatch.setattr(webapp, "export_epub", export)
    approvals = [{"source": "styles/book.css", "target": "missing.png", "candidate": "images/a.png"}]
    response = client.post("/api/epub/repair", files={"file": ("book.epub", b"test")},
                           data={"approvals": json.dumps(approvals)})
    assert response.status_code == 200, response.text
    assert response.headers["X-EInkXT-Repairs-Applied"] == "1"
    assert "book_repaired.epub" in response.headers["content-disposition"]

    approvals[0]["body_index"] = []
    response = client.post("/api/epub/repair", files={"file": ("book.epub", b"test")},
                           data={"approvals": json.dumps(approvals)})
    assert response.status_code == 400


def test_epub_verify_checks_archive_limits_before_crc(monkeypatch):
    import einkxt_book_converter.importers.epub as epub

    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr("mimetype", b"application/epub+zip")
        archive.writestr("oversized", b"123456789")
    monkeypatch.setattr(epub, "MAX_MEMBER", 5)

    def unexpected_crc(self):
        raise AssertionError("CRC must not run before archive validation")

    monkeypatch.setattr(zipfile.ZipFile, "testzip", unexpected_crc)
    response = client.post("/api/epub/verify", files={"file": ("book.epub", data.getvalue())})
    assert response.status_code == 422
    assert "128 MiB" in response.json()["detail"]


def test_chapter_preview_uses_conversion_import_options(monkeypatch, tmp_path):
    import einkxt_book_converter.webapp as webapp
    from einkxt_book_converter.conversion_options import ConversionOptions

    options = ConversionOptions.from_dict({"pdf_ocr_mode": "off", "pdf_ocr_dpi": 450, "cleanup": False})
    source = tmp_path / "scan.pdf"
    observed = []

    def importer(path, selected):
        observed.append((path, selected))
        return BookDocument()

    monkeypatch.setattr(webapp, "import_native_book", importer)
    webapp._import_book_for_preview(source, options)
    assert observed == [(source, options)]


def test_chapter_preview_rejects_disabled_kfx(monkeypatch, tmp_path):
    import einkxt_book_converter.webapp as webapp
    from fastapi import HTTPException
    import pytest
    from einkxt_book_converter.conversion_options import ConversionOptions

    monkeypatch.delenv("EINKXT_ENABLE_KFX", raising=False)
    with pytest.raises(HTTPException) as error:
        webapp._import_book_for_preview(tmp_path / "book.kfx", ConversionOptions())
    assert error.value.status_code == 415


def test_cancelled_upload_releases_temporary_directory(tmp_path, monkeypatch):
    import pytest
    import asyncio
    from einkxt_book_converter import webapp

    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))
    original = webapp.tempfile.TemporaryDirectory
    retained = []

    def track_directory(*args, **kwargs):
        directory = original(*args, **kwargs)
        retained.append(directory)
        return directory

    monkeypatch.setattr(webapp.tempfile, "TemporaryDirectory", track_directory)

    class CancelledUpload:
        filename = "book.txt"
        closed = False

        async def read(self, size):
            raise asyncio.CancelledError()

        async def close(self):
            self.closed = True

    upload = CancelledUpload()
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(webapp.convert(upload, "epub3", "{}", "native"))
    assert upload.closed
    assert retained and not list(tmp_path.iterdir())


def test_temporary_response_cleans_up_on_send_failure(tmp_path, monkeypatch):
    import asyncio
    import tempfile
    import pytest
    from einkxt_book_converter import webapp

    directory = tempfile.TemporaryDirectory(dir=tmp_path)
    path = __import__("pathlib").Path(directory.name) / "book.epub"
    path.write_bytes(b"book")
    response = webapp._TemporaryFileResponse(path, temporary=directory)

    async def fail_send(self, scope, receive, send):
        raise asyncio.CancelledError()

    monkeypatch.setattr(webapp.FileResponse, "__call__", fail_send)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(response({}, None, None))
    assert not list(tmp_path.iterdir())


def test_cancelled_repair_releases_temporary_directory(tmp_path, monkeypatch):
    import asyncio
    import pytest
    from einkxt_book_converter import webapp

    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))

    async def cancelled(*args):
        raise asyncio.CancelledError()

    monkeypatch.setattr(webapp, "_save_epub_upload", cancelled)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(webapp.repair_epub_upload(object(), "[]"))
    assert not list(tmp_path.iterdir())


def test_web_api_preserves_and_clears_rights_metadata(tmp_path):
    from einkxt_book_converter.importers.epub import import_epub

    file = {"file": ("source.txt", b"Original text.", "text/plain")}
    response = client.post(
        "/api/convert", files=file,
        data={"output_format": "epub3", "backend": "native",
              "options": json.dumps({"metadata_overrides": {"rights": "© Автор"}})},
    )
    assert response.status_code == 200, response.text
    target = tmp_path / "edited.epub"
    target.write_bytes(response.content)
    assert import_epub(target).metadata.rights == "© Автор"
    inspect = client.post("/api/book-metadata", files={"file": ("edited.epub", response.content, "application/epub+zip")})
    assert inspect.status_code == 200
    assert inspect.json()["metadata"]["rights"] == "© Автор"
    cleared = client.post(
        "/api/convert", files={"file": ("edited.epub", response.content, "application/epub+zip")},
        data={"output_format": "epub3", "backend": "native",
              "options": json.dumps({"metadata_overrides": {"rights": ""}})},
    )
    assert cleared.status_code == 200, cleared.text
    target.write_bytes(cleared.content)
    assert import_epub(target).metadata.rights == ""
