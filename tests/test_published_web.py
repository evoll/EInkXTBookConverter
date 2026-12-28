import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "verify_published_web", Path(__file__).resolve().parents[1] / "tools/verify_published_web.py"
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

EXPECTED = {"version": "0.4.123", "stage": "4.123"}
HTML = ('<meta name="application-version" content="0.4.123">'
        '<meta name="application-stage" content="4.123">'
        '<span id="web-version">Web v0.4.123</span>'
        '<script src="app.js?v=4.123.0"></script>')


def test_published_web_checks_both_resources_and_base_path():
    urls = []

    def fetch(url):
        urls.append(url)
        return json.dumps(EXPECTED) if "version.json" in url else HTML

    module.verify("https://example.org/project", EXPECTED, fetch, "123")
    assert urls == ["https://example.org/project/version.json?deployment_check=123",
                    "https://example.org/project/?deployment_check=123"]


@pytest.mark.parametrize("manifest,html", [
    ({"version": "0.4.122", "stage": "4.122"}, HTML),
    (EXPECTED, HTML.replace('content="4.123"', 'content="4.122"')),
    (EXPECTED, HTML.replace('id="web-version"', 'id="other"')),
    (EXPECTED, HTML.replace("Web v0.4.123", "Web v0.4.122")),
    (EXPECTED, HTML.replace("app.js?v=4.123.0", "app.js?v=4.122.0")),
])
def test_published_web_rejects_stale_or_mixed_deployment(manifest, html):
    with pytest.raises(ValueError):
        module.verify("https://example.org/project/", EXPECTED,
                      lambda url: json.dumps(manifest) if "version.json" in url else html)


def test_published_web_checks_commit_identity():
    commit = "a" * 40

    def fetch(url):
        if "version.json" in url:
            return json.dumps(EXPECTED)
        if "build-info.json" in url:
            return json.dumps({**EXPECTED, "commit": commit})
        return HTML

    module.verify("https://example.org/project/", EXPECTED, fetch, commit=commit)
    with pytest.raises(ValueError, match="build identity"):
        module.verify("https://example.org/project/", EXPECTED, fetch, commit="b" * 40)
