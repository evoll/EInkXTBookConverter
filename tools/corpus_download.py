"""Bounded, retrying downloads for pinned public corpus sources."""
from __future__ import annotations

import http.client
import time
import urllib.error
import urllib.request

RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}


def download_to(url: str, stream, limit: int, user_agent: str, attempts: int = 5) -> None:
    """Replace a seekable stream with a bounded download, retrying transient failures."""
    if limit < 1 or attempts < 1:
        raise ValueError("Download limit and attempts must be positive")
    for attempt in range(attempts):
        stream.seek(0)
        stream.truncate()
        try:
            request = urllib.request.Request(url, headers={"User-Agent": user_agent})
            with urllib.request.urlopen(request, timeout=60) as response:
                total = 0
                while chunk := response.read(64 * 1024):
                    total += len(chunk)
                    if total > limit:
                        raise ValueError("Download exceeds corpus size limit")
                    stream.write(chunk)
            return
        except urllib.error.HTTPError as error:
            if error.code not in RETRYABLE_STATUS or attempt + 1 == attempts:
                raise
            retry_after = error.headers.get("Retry-After", "") if error.headers else ""
            delay = min(30, int(retry_after)) if retry_after.isdecimal() else min(20, 2 ** (attempt + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.IncompleteRead):
            if attempt + 1 == attempts:
                raise
            delay = min(20, 2 ** (attempt + 1))
        time.sleep(delay)


def download_bytes(url: str, limit: int, user_agent: str) -> bytes:
    import io
    stream = io.BytesIO()
    download_to(url, stream, limit, user_agent)
    return stream.getvalue()
