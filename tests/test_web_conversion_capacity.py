import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from einkxt_book_converter import webapp


@pytest.mark.parametrize(("setting", "expected"), [("0", 1), ("99", 8), ("bad", 2), ("3", 3)])
def test_conversion_slot_configuration_is_bounded(monkeypatch, setting, expected):
    monkeypatch.setenv("EINKXT_CONCURRENT_CONVERSIONS", setting)
    slots = webapp._conversion_slots()
    acquired = 0
    while slots.acquire(blocking=False):
        acquired += 1
    assert acquired == expected


def test_conversion_capacity_keeps_health_responsive_and_releases_slot(tmp_path, monkeypatch):
    entered, finish = threading.Event(), threading.Event()
    monkeypatch.setattr(webapp, "_CONVERSION_SLOTS", threading.BoundedSemaphore(1))
    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))

    def blocked_convert(source, destination, **kwargs):
        entered.set()
        if not finish.wait(10):
            raise RuntimeError("Test conversion timed out")
        destination.write_bytes(b"converted")

    monkeypatch.setattr(webapp, "convert_file", blocked_convert)

    def convert():
        with TestClient(webapp.app) as client:
            return client.post("/api/convert", files={"file": ("book.txt", b"Text")},
                               data={"output_format": "fb2"})

    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(convert)
        try:
            assert entered.wait(5)
            with TestClient(webapp.app) as client:
                assert client.get("/api/health").status_code == 200
                busy = client.post("/api/convert", files={"file": ("other.txt", b"Other")},
                                   data={"output_format": "fb2"})
                assert busy.status_code == 503
                assert busy.headers["Retry-After"] == "5"
        finally:
            finish.set()
        assert first.result(timeout=10).status_code == 200
    assert convert().status_code == 200
    assert not list(tmp_path.iterdir())


def test_conversion_slot_is_released_after_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(webapp, "_CONVERSION_SLOTS", threading.BoundedSemaphore(1))
    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))

    def fail(*args, **kwargs):
        raise ValueError("Invalid book")

    monkeypatch.setattr(webapp, "convert_file", fail)
    with TestClient(webapp.app) as client:
        for _ in range(2):
            response = client.post("/api/convert", files={"file": ("book.txt", b"Text")},
                                   data={"output_format": "fb2"})
            assert response.status_code == 422
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(("endpoint", "worker"), [
    ("/api/book-metadata", "import_native_book"),
    ("/api/book-images", "_render_book_image_preview"),
    ("/api/chapter-split/preview", "_chapter_preview"),
    ("/api/epub/audit", "audit_epub_file"),
    ("/api/epub/repair", "_repair_epub"),
    ("/api/epub/verify", "_verify_epub"),
])
def test_book_workers_share_capacity_and_leave_health_responsive(tmp_path, monkeypatch, endpoint, worker):
    from fastapi import HTTPException

    entered, finish = threading.Event(), threading.Event()
    monkeypatch.setattr(webapp, "_CONVERSION_SLOTS", threading.BoundedSemaphore(1))
    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))

    def blocked(*args, **kwargs):
        entered.set()
        if not finish.wait(10):
            raise RuntimeError("Test worker timed out")
        raise HTTPException(status_code=422, detail="Invalid test book")

    monkeypatch.setattr(webapp, worker, blocked)

    def request():
        with TestClient(webapp.app) as client:
            return client.post(endpoint, files={"file": ("book.epub", b"test")})

    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(request)
        try:
            assert entered.wait(5)
            with TestClient(webapp.app) as client:
                assert client.get("/api/health").status_code == 200
                busy = client.post("/api/convert", files={"file": ("book.txt", b"Text")},
                                   data={"output_format": "fb2"})
                assert busy.status_code == 503
                assert busy.headers["Retry-After"] == "5"
        finally:
            finish.set()
        assert first.result(timeout=10).status_code == 422
    assert webapp._CONVERSION_SLOTS.acquire(blocking=False)
    webapp._CONVERSION_SLOTS.release()
    assert not list(tmp_path.iterdir())
