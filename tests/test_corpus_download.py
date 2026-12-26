import http.client
import io
import urllib.error

import pytest

from tools import corpus_download as downloads


def test_transient_http_error_retries_and_resets_stream(monkeypatch):
    calls, delays = [], []
    def open_url(request, timeout):
        calls.append(request.full_url)
        if len(calls) == 1:
            raise urllib.error.HTTPError(request.full_url, 503, "busy", {"Retry-After": "3"}, None)
        return io.BytesIO(b"complete")
    monkeypatch.setattr(downloads.urllib.request, "urlopen", open_url)
    monkeypatch.setattr(downloads.time, "sleep", delays.append)
    target = io.BytesIO(b"stale data")
    downloads.download_to("https://example.org/book", target, 100, "test")
    assert target.getvalue() == b"complete"
    assert len(calls) == 2 and delays == [3]


def test_nonretryable_status_and_size_limit_fail_immediately(monkeypatch):
    def missing(request, timeout):
        raise urllib.error.HTTPError(request.full_url, 404, "missing", {}, None)
    monkeypatch.setattr(downloads.urllib.request, "urlopen", missing)
    monkeypatch.setattr(downloads.time, "sleep", lambda _: pytest.fail("unexpected retry"))
    with pytest.raises(urllib.error.HTTPError):
        downloads.download_bytes("https://example.org/book", 100, "test")
    monkeypatch.setattr(downloads.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"too large"))
    with pytest.raises(ValueError, match="size limit"):
        downloads.download_bytes("https://example.org/book", 2, "test")


def test_interrupted_response_restarts_from_zero(monkeypatch):
    class Interrupted(io.BytesIO):
        def read(self, size=-1):
            if self.tell():
                raise http.client.IncompleteRead(b"")
            return super().read(3)
    responses = iter([Interrupted(b"partial"), io.BytesIO(b"complete")])
    monkeypatch.setattr(downloads.urllib.request, "urlopen", lambda *a, **k: next(responses))
    monkeypatch.setattr(downloads.time, "sleep", lambda _: None)
    assert downloads.download_bytes("https://example.org/book", 100, "test") == b"complete"

def test_corpus_tools_import_as_package():
    from importlib import import_module
    for name in ("corpus_smoke", "extended_corpus_smoke", "navigation_corpus_smoke", "browser_navigation_corpus"):
        assert import_module("tools." + name).main


def test_pinned_raw_github_falls_back_to_cdn_on_service_failure(monkeypatch):
    from tools import extended_corpus_smoke as corpus

    calls = []
    def fetch(url, limit, agent):
        calls.append(url)
        if len(calls) == 1:
            raise urllib.error.HTTPError(url, 503, "busy", {}, None)
        return b"pinned bytes"

    corpus.fetch.cache_clear()
    monkeypatch.setattr(corpus, "download_bytes", fetch)
    revision = "a" * 40
    url = f"https://raw.githubusercontent.com/owner/repo/{revision}/book.txt"
    assert corpus.fetch(url) == b"pinned bytes"
    assert calls == [url, f"https://cdn.jsdelivr.net/gh/owner/repo@{revision}/book.txt"]
    corpus.fetch.cache_clear()


def test_corpus_fallback_does_not_hide_missing_source(monkeypatch):
    from tools import extended_corpus_smoke as corpus

    def missing(url, *args):
        raise urllib.error.HTTPError(url, 404, "missing", {}, None)

    monkeypatch.setattr(corpus, "download_bytes", missing)
    with pytest.raises(urllib.error.HTTPError):
        corpus.fetch("https://raw.githubusercontent.com/owner/repo/" + "b" * 40 + "/book.txt")


def test_extended_raw_github_sources_use_immutable_revisions():
    import json
    import re
    from tools import extended_corpus_smoke as corpus
    for entry in json.loads(corpus.MANIFEST.read_text(encoding="utf-8")):
        source = entry["source"]
        if source.startswith("https://raw.githubusercontent.com/"):
            assert re.match(r"https://raw\.githubusercontent\.com/[^/]+/[^/]+/[0-9a-f]{40}/", source), entry["id"]
