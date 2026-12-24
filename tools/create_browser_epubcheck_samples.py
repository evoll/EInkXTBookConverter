"""Generate browser-local EPUB 2, EPUB 3 and KEPUB samples for EPUBCheck."""
from __future__ import annotations

import argparse
import base64
import io
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading

ROOT = Path(__file__).resolve().parents[1]

def source_epub() -> bytes:
    """Exercise source vocabulary prefixes and package metadata links as well as notes."""
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip")
        archive.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        archive.writestr("book.opf", '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:sample:book</dc:identifier><dc:title>Navigation sample</dc:title><dc:language>en</dc:language><meta property="dcterms:modified">2026-01-01T00:00:00Z</meta><link rel="record" href="record.xml" media-type="application/xml"/></metadata><manifest><item id="chapter" href="chapter.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="chapter"/></spine></package>')
        archive.writestr("chapter.xhtml", '<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" epub:prefix="example: https://example.org/vocab/"><head><title>Chapter</title></head><body><h1>Chapter</h1><p>First line<br/>Second line <span epub:type="example:term">term</span> <a id="ref" epub:type="noteref" href="#note">1</a>.</p><aside id="note" epub:type="footnote"><p>Note text. <a epub:type="backlink" href="#ref">Back</a></p></aside></body></html>')
        archive.writestr("record.xml", "<record/>")
    return output.getvalue()


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--chromium", help="Optional Chromium executable")
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright

    args.output.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT / "web")))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch(**({"executable_path": args.chromium} if args.chromium else {}))
            try:
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                for format in ("epub2", "epub3", "kepub"):
                    encoded = page.evaluate("""async ({sample, format}) => {
                        const {convertBook} = await import('./local-converter.js');
                        const result = await convertBook(new File([Uint8Array.from(atob(sample), c => c.charCodeAt(0))], 'sample.epub'), format, {});
                        const bytes = new Uint8Array(await result.blob.arrayBuffer());
                        let text = '';
                        for (let i = 0; i < bytes.length; i += 8192) text += String.fromCharCode(...bytes.slice(i, i + 8192));
                        return btoa(text);
                    }""", {"sample": base64.b64encode(source_epub()).decode("ascii"), "format": format})
                    (args.output / f"{format}.epub").write_bytes(base64.b64decode(encoded))
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    main()
