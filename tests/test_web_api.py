import json
from pathlib import Path

from fastapi.testclient import TestClient

from einkxt_book_converter.webapp import app


client = TestClient(app)


def test_web_api_health_and_native_format_catalog():
    assert client.get("/api/health").json()["status"] == "ok"
    formats = client.get("/api/formats").json()["formats"]
    assert {item["id"] for item in formats} >= {"fb2", "epub2", "epub3", "kepub", "txt", "md", "mobi", "azw3", "azw8", "pdf", "kfx"}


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
        data={"output_format": "fb2", "backend": "calibre", "options": "{}"},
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
    cases = [
        ("azw3", import_kf8, "converted.azw3"),
        ("azw8", import_kf8, "converted.azw8"),
        ("mobi", import_mobi, "converted.mobi"),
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
