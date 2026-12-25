"""The offline browser parser must remain intact and included in Python packages."""
import hashlib
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    "web/vendor/markdown-it/markdown-it.esm.min.mjs": "45ddda4ba70c7fc97745bad22464c61a2426f8f7b91032f43726a00fafcc18eb",
    "web/vendor/markdown-it/LICENSE.txt": "792c48c5a849a15fdf9e37e8bcf9e6d1dd13b32b46c642a748a0a46a9919d473",
    "web/vendor/markdown-it/THIRD-PARTY-LICENSES.txt": "a80662a49fb34e4bd1b494281bd981d38ba73a8eaa277e6a7376c8314280f463",
}


def test_browser_markdown_bundle_is_pinned_and_packaged():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    packaged = config["tool"]["setuptools"]["data-files"]["share/einkxt-book-converter/web"]
    for name, digest in ASSETS.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest
        assert name in packaged
    converter = (ROOT / "web/local-converter.js").read_text(encoding="utf-8")
    assert "./vendor/markdown-it/markdown-it.esm.min.mjs" in converter
