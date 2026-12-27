from fastapi.testclient import TestClient

from einkxt_book_converter.webapp import app
from tools import smoke_api_http


def test_packaged_http_smoke_conversion_routes(monkeypatch):
    monkeypatch.setenv("EINKXT_API_KEY", "smoke-test-key")
    client = TestClient(app)

    def request(base, path, key=None, data=None, content_type=None):
        # Static assets are checked in the packaged candidate, not in this unit test.
        if path == "/version.json":
            import json
            return 200, json.dumps({"version": __version__}).encode()
        if not path.startswith("/api/"):
            return 200, b"asset"
        headers = {}
        if key is not None:
            headers["X-API-Key"] = key
        if content_type:
            headers["Content-Type"] = content_type
        response = client.request("POST" if data is not None else "GET", path,
                                  content=data, headers=headers)
        return response.status_code, response.content

    monkeypatch.setattr(smoke_api_http, "request", request)
    from einkxt_book_converter import __version__
    smoke_api_http.smoke("http://testserver", "smoke-test-key", __version__)



def test_smoke_api_requires_tls_except_loopback_and_does_not_follow_redirects():
    import pytest
    import urllib.request
    assert smoke_api_http.validate_base("http://127.0.0.1:8000/") == "http://127.0.0.1:8000"
    assert smoke_api_http.validate_base("https://converter.example.com") == "https://converter.example.com"
    for url in ("http://converter.example.com", "https://user:pass@example.com", "https://example.com?secret=x", "file:///tmp/service"):
        with pytest.raises(ValueError):
            smoke_api_http.validate_base(url)
    request = urllib.request.Request("https://converter.example.com/api/health", headers={"X-API-Key": "private"})
    assert smoke_api_http.NoRedirect().redirect_request(request, None, 302, "Found", {}, "https://elsewhere.example") is None


def test_smoke_fails_on_stale_web_version_or_unauthorized_conversion(monkeypatch):
    import json
    import pytest
    def stub(base, path, key=None, data=None, content_type=None):
        if path == "/api/health":
            return (200, b'{"version":"0.4.999"}') if key == "key" else (401, b"")
        if path == "/version.json":
            return 200, json.dumps({"version": "0.4.998"}).encode()
        return 200, b"asset"
    monkeypatch.setattr(smoke_api_http, "request", stub)
    with pytest.raises(RuntimeError, match="Static web version mismatch"):
        smoke_api_http.smoke("https://example.com", "key", "0.4.999")
    def bypass(base, path, key=None, data=None, content_type=None):
        return (200, b'{"version":"0.4.999"}') if path == "/version.json" else stub(base, path, key, data, content_type)
    monkeypatch.setattr(smoke_api_http, "request", bypass)
    with pytest.raises(RuntimeError, match="Unauthorized conversion returned 200"):
        smoke_api_http.smoke("https://example.com", "key", "0.4.999")
