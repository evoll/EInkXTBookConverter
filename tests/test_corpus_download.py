import hashlib
from io import BytesIO

import pytest

from tools import corpus_smoke


def test_corpus_download_checks_hash_and_reuses_cache(tmp_path, monkeypatch):
    payload = b"fixture"
    entry = {"id": "11", "sha256": hashlib.sha256(payload).hexdigest()}
    calls = []

    def fetch(request, timeout):
        calls.append(request.full_url)
        return BytesIO(payload)

    monkeypatch.setattr(corpus_smoke.urllib.request, "urlopen", fetch)
    path = corpus_smoke.prepare(entry, tmp_path, True)
    assert path.read_bytes() == payload
    assert corpus_smoke.prepare(entry, tmp_path, False) == path
    assert len(calls) == 1


def test_corpus_download_rejects_changed_edition_and_cleans_temp(tmp_path, monkeypatch):
    monkeypatch.setattr(corpus_smoke.urllib.request, "urlopen", lambda *a, **k: BytesIO(b"changed"))
    with pytest.raises(ValueError, match="SHA-256"):
        corpus_smoke.prepare({"id": "11", "sha256": "0" * 64}, tmp_path, True)
    assert list(tmp_path.iterdir()) == []


def test_corpus_download_enforces_size_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(corpus_smoke, "MAX_BYTES", 2)
    monkeypatch.setattr(corpus_smoke.urllib.request, "urlopen", lambda *a, **k: BytesIO(b"large"))
    with pytest.raises(ValueError, match="size limit"):
        corpus_smoke.prepare({"id": "11", "sha256": "0" * 64}, tmp_path, True)
    assert list(tmp_path.iterdir()) == []
