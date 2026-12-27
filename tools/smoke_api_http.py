#!/usr/bin/env python3
"""Exercise a running packaged conversion API using generated, non-private books."""
import argparse
import io
import json
import urllib.error
import urllib.request
from urllib.parse import urlsplit
import uuid
import zipfile


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never forward a test API key to a redirected destination."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def validate_base(url):
    try:
        parsed = urlsplit(url)
        _ = parsed.port  # reject malformed/out-of-range explicit ports
    except ValueError as exc:
        raise ValueError("Invalid API URL") from exc
    if not parsed.hostname or parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment:
        raise ValueError("API URL must not contain credentials, query or fragment")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and parsed.hostname in {"localhost", "127.0.0.1", "::1"}):
        raise ValueError("Use HTTPS for non-loopback API URLs")
    return url.rstrip("/")


def request(base, path, key=None, data=None, content_type=None):
    headers = {}
    if key is not None:
        headers["X-API-Key"] = key
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(base + path, data=data, headers=headers)
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=60) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def multipart(filename, content, output):
    boundary = "einkxt-" + uuid.uuid4().hex
    parts = []
    for name, value in (("output_format", output), ("backend", "native"), ("options", "{}")):
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{filename}"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode())
    parts.extend((content, f"\r\n--{boundary}--\r\n".encode()))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def check_epub(body, phrase):
    with zipfile.ZipFile(io.BytesIO(body)) as archive:
        if archive.testzip() is not None or archive.read("mimetype") != b"application/epub+zip":
            raise RuntimeError("Invalid EPUB archive")
        if not any(phrase.encode() in archive.read(n) for n in archive.namelist() if n.endswith(".xhtml")):
            raise RuntimeError("Converted EPUB lost source text")


def smoke(base, key, version):
    def require(condition, message):
        if not condition:
            raise RuntimeError(message)

    status, _ = request(base, "/api/health")
    require(status == 401, f"Unauthenticated health returned {status}")
    status, _ = request(base, "/api/health", "incorrect-" + key)
    require(status == 401, f"Invalid key returned {status}")
    status, body = request(base, "/api/health", key)
    require(status == 200 and json.loads(body)["version"] == version, "Health version mismatch")
    status, body = request(base, "/version.json")
    require(status == 200 and json.loads(body)["version"] == version, "Static web version mismatch")
    for path in ("/", "/vendor/pdfjs/build/pdf.mjs", "/vendor/pdfjs/build/pdf.worker.mjs",
                 "/vendor/tessdata/eng.traineddata.gz", "/vendor/tessdata/rus.traineddata.gz"):
        status, body = request(base, path)
        require(status == 200 and body, f"Static asset unavailable: {path} ({status})")
    phrase = "EInkXT smoke test. Пример книги."
    data, content_type = multipart("sample.txt", phrase.encode(), "fb2")
    for invalid_key in (None, "incorrect-" + key):
        status, _ = request(base, "/api/convert", invalid_key, data, content_type)
        require(status == 401, f"Unauthorized conversion returned {status}")
    status, body = request(base, "/api/convert", key, data, content_type)
    require(status == 200 and phrase.encode() in body, f"TXT to FB2 failed ({status})")
    zipped = io.BytesIO()
    with zipfile.ZipFile(zipped, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("sample.fb2", body)
    data, content_type = multipart("sample.fb2.zip", zipped.getvalue(), "epub3")
    status, body = request(base, "/api/convert", key, data, content_type)
    require(status == 200, f"FB2 ZIP to EPUB failed ({status})")
    check_epub(body, phrase)
    data, content_type = multipart("sample.txt", phrase.encode(), "fb3zip")
    status, fb3zip = request(base, "/api/convert", key, data, content_type)
    require(status == 200 and zipfile.is_zipfile(io.BytesIO(fb3zip)), f"TXT to FB3 ZIP failed ({status})")
    data, content_type = multipart("sample.fb3.zip", fb3zip, "epub3")
    status, body = request(base, "/api/convert", key, data, content_type)
    require(status == 200, f"FB3 ZIP to EPUB failed ({status})")
    check_epub(body, phrase)
    data, content_type = multipart("broken.fb3.zip", b"not a zip", "epub3")
    status, _ = request(base, "/api/convert", key, data, content_type)
    require(status == 422, f"Malformed FB3 ZIP returned {status}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    import os
    key = os.environ.get("EINKXT_API_KEY", "")
    if not key:
        parser.error("EINKXT_API_KEY is required")
    try:
        base = validate_base(args.url)
    except ValueError as error:
        parser.error(str(error))
    smoke(base, key, args.version)
    print("Packaged API HTTP smoke passed")


if __name__ == "__main__":
    main()
