import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_server_bundle_contains_deployment_files_and_no_secrets(tmp_path):
    output = tmp_path / "server.zip"
    subprocess.run(
        [sys.executable, "tools/package_api_server.py", "--output", str(output)],
        cwd=ROOT, check=True,
    )
    with zipfile.ZipFile(output) as archive:
        names = set(archive.namelist())
        root = "EInkXTBookConverter-server/"
        for name in (
            "Dockerfile", "compose.yaml", "README.md", "SERVER-README.RU.md", "SERVER-README.EN.md", "env.example",
            "Caddyfile.example", "pyproject.toml", "LICENSE",
            "src/einkxt_book_converter/webapp.py", "web/index.html",
        ):
            assert root + name in names
        assert not any(name.endswith(("/.env", ".p12", ".pem", ".key")) for name in names)
        assert b"EINKXT_API_KEY" in archive.read(root + "compose.yaml")
        english = archive.read(root + "SERVER-README.EN.md").decode("utf-8")
        assert "docker compose up -d --build" in english
        assert "Test connection" in english
        russian = archive.read(root + "SERVER-README.RU.md").decode("utf-8")
        assert "SERVER-README.EN.md" in russian
        assert "SERVER-README.RU.md" in english
        assert archive.testzip() is None
