"""Guard against stalled native API response bodies in Android."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "mobile" / "flutter" / "lib" / "native_api_service.dart").read_text(encoding="utf-8")


def test_native_api_response_stream_has_an_idle_timeout() -> None:
    assert "this.responseIdleTimeout = const Duration(seconds: 30)" in SOURCE
    assert "final Duration responseIdleTimeout;" in SOURCE
    assert "Duration get _responseIdleTimeout => responseIdleTimeout;" in SOURCE
    reader = SOURCE.split("Future<Uint8List> _readBytes", 1)[1].split("String _errorMessage", 1)[0]
    assert "response.timeout(_responseIdleTimeout)" in reader
    assert "await for (final chunk in response.timeout(_responseIdleTimeout))" in reader
    assert "receivedBytes > maxBytes" in reader
    assert "response.contentLength > maxBytes" in reader


def test_all_native_api_response_bodies_use_the_shared_reader() -> None:
    assert SOURCE.count("_readBytes(response, maxBytes:") == 2
    assert "maxResponseBytes: maxBinaryResponseBytes" in SOURCE
    assert "static const int _maxJsonResponseBytes = 8 * 1024 * 1024;" in SOURCE
