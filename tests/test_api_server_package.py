import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_server_bundle_contains_deployment_files_and_no_secrets(tmp_path, monkeypatch):
    output = tmp_path / "server.zip"
    from tools import package_api_server
    monkeypatch.setattr(package_api_server, "pdfjs_assets", lambda _: {
        "build/pdf.mjs": b"test runtime", "build/pdf.worker.mjs": b"test worker",
        "LICENSE": b"test license",
    })
    monkeypatch.setattr(package_api_server, "browser_ocr_assets", lambda _: {"tessdata/rus.traineddata.gz": b"model"})
    package_api_server.package(output)
    with zipfile.ZipFile(output) as archive:
        names = set(archive.namelist())
        root = "EInkXTBookConverter-server/"
        for name in (
            "Dockerfile", "compose.yaml", "README.md", "SERVER-README.RU.md", "SERVER-README.EN.md", "env.example",
            "Caddyfile.example", "pyproject.toml", "LICENSE",
            "src/einkxt_book_converter/webapp.py", "web/index.html",
            "web/vendor/pdfjs/build/pdf.mjs", "web/vendor/pdfjs/build/pdf.worker.mjs",
            "web/vendor/pdfjs/LICENSE", "web/vendor/tessdata/rus.traineddata.gz",
        ):
            assert root + name in names
        assert not any(name.endswith(("/.env", ".p12", ".pem", ".key")) for name in names)
        assert b"EINKXT_API_KEY" in archive.read(root + "compose.yaml")
        for name in ("build/pdf.mjs", "build/pdf.worker.mjs", "LICENSE"):
            assert (archive.getinfo(root + "web/vendor/pdfjs/" + name).external_attr >> 16) & 0o777 == 0o644
        english = archive.read(root + "SERVER-README.EN.md").decode("utf-8")
        assert "docker compose up -d --build" in english
        assert "Test connection" in english
        russian = archive.read(root + "SERVER-README.RU.md").decode("utf-8")
        assert "SERVER-README.EN.md" in russian
        assert "SERVER-README.RU.md" in english
        assert archive.testzip() is None


def test_server_bundle_rejects_unpinned_pdfjs_archive(tmp_path):
    import pytest
    from tools.package_api_server import pdfjs_assets
    archive = tmp_path / "pdfjs.tgz"
    archive.write_bytes(b"unexpected archive")
    with pytest.raises(ValueError, match="SHA-256"):
        pdfjs_assets(archive)


def test_ocr_rejects_unpinned_archive(tmp_path):
    import pytest
    from tools.browser_ocr_assets import PACKAGES, browser_ocr_assets
    (tmp_path / PACKAGES[0][0]).write_bytes(b"unexpected archive")
    with pytest.raises(ValueError, match="SHA-256"):
        browser_ocr_assets(tmp_path)
