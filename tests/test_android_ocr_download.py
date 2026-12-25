import base64
import io
import json
import urllib.error

from tools import prepare_android_ocr_models as models


def test_ocr_download_falls_back_to_verified_git_blob(monkeypatch):
    data = b"pinned OCR model"
    sha = models.git_blob_sha1(data)
    calls = []

    def open_url(request, timeout):
        calls.append(request.full_url)
        if "raw.githubusercontent.com" in request.full_url:
            raise urllib.error.HTTPError(request.full_url, 503, "unavailable", {}, None)
        return io.BytesIO(json.dumps({"encoding": "base64",
            "content": base64.b64encode(data).decode()}).encode())

    monkeypatch.setattr(models.urllib.request, "urlopen", open_url)
    monkeypatch.setattr(models.time, "sleep", lambda _: None)
    assert models.download_model("eng", sha, len(data)) == data
    assert len(calls) == 2 and calls[1].endswith("/git/blobs/" + sha)


def test_ocr_download_never_accepts_unverified_content(monkeypatch):
    import pytest
    monkeypatch.setattr(models.urllib.request, "urlopen",
                        lambda *args, **kwargs: io.BytesIO(b"bad"))
    monkeypatch.setattr(models.time, "sleep", lambda _: None)
    with pytest.raises(RuntimeError, match="Could not download verified"):
        models.download_model("eng", "0" * 40, 3)
