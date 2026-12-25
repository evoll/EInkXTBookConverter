from fastapi.testclient import TestClient

from einkxt_book_converter.webapp import app
from tools import smoke_api_http


def test_packaged_http_smoke_conversion_routes(monkeypatch):
    monkeypatch.setenv("EINKXT_API_KEY", "smoke-test-key")
    client = TestClient(app)

    def request(base, path, key=None, data=None, content_type=None):
        # Static assets are checked in the packaged candidate, not in this unit test.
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
