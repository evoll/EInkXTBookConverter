import asyncio

import httpx2 as httpx

from einkxt_book_converter import webapp


def test_chunked_multipart_is_bounded_before_conversion(monkeypatch, tmp_path):
    monkeypatch.setattr(webapp, "_max_upload_bytes", lambda: 64)
    monkeypatch.setattr(webapp, "_MULTIPART_OVERHEAD", 256)
    monkeypatch.setenv("EINKXT_TEMP_DIR", str(tmp_path))

    def unexpected_conversion(*args, **kwargs):
        raise AssertionError("Oversized upload reached conversion")

    monkeypatch.setattr(webapp, "convert_file", unexpected_conversion)

    async def chunks():
        yield b'--boundary\r\nContent-Disposition: form-data; name="file"; filename="book.txt"\r\n\r\n'
        for _ in range(10):
            yield b"x" * 64
        yield b'\r\n--boundary--\r\n'

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=webapp.app),
                                     base_url="http://test") as client:
            response = await client.post("/api/convert", content=chunks(),
                                        headers={"Content-Type": "multipart/form-data; boundary=boundary"})
            assert response.status_code == 413
            assert (await client.get("/api/health")).status_code == 200

    asyncio.run(run())
    assert not list(tmp_path.iterdir())


def test_negative_content_length_is_rejected(monkeypatch):
    monkeypatch.delenv("EINKXT_API_KEY", raising=False)

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=webapp.app),
                                     base_url="http://test") as client:
            response = await client.post("/api/convert", content=b"", headers={"Content-Length": "-1"})
            assert response.status_code == 400

    asyncio.run(run())
