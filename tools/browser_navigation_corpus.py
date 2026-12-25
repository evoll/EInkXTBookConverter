"""Audit pinned public EPUB editions and their browser-local EPUB 3 exports."""
from __future__ import annotations

import argparse
import base64
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading

if __package__:
    from .extended_corpus_smoke import MANIFEST, prepare
else:
    from extended_corpus_smoke import MANIFEST, prepare

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=Path.home() / ".cache/einkxt-extended-corpus")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--chromium", help="Optional Chromium executable path")
    parser.add_argument("--fictionbook-diagnostics", action="store_true")
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright

    entries = [e for e in json.loads(MANIFEST.read_text()) if e["id"].startswith("standard-") and e["filename"].endswith(".epub")]
    if not entries:
        raise ValueError("No pinned Standard Ebooks EPUB sources")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT / "web")))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    results = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(**({"executable_path": args.chromium} if args.chromium else {}))
            page = browser.new_page()
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            for entry in entries:
                result = {"id": entry["id"]}
                results.append(result)
                try:
                    path = prepare(entry, args.cache, args.download)
                    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
                    result.update(page.evaluate("""async ({data, name, diagnostics}) => {
                        const {auditEpub, convertBook} = await import('./local-converter.js');
                        const file = new File([Uint8Array.from(atob(data), c => c.charCodeAt(0))], name);
                        const snapshot = n => ({
                            notes: n.footnotes, backlinks: n.note_backlinks,
                            issues: n.issues.length,
                            issue_kinds: [...new Set(n.issues.map(i => i.kind))].sort()
                        });
                        const source = snapshot((await auditEpub(file)).navigation);
                        const output = await convertBook(file, 'epub3', {});
                        const exported = snapshot((await auditEpub(new File([output.blob], output.filename))).navigation);
                        const fictionbook = {};
                        if (diagnostics) for (const format of ['fb2', 'fb3zip']) {
                            try {
                                const intermediate = await convertBook(file, format, {});
                                const returned = await convertBook(new File([intermediate.blob], intermediate.filename), 'epub3', {});
                                fictionbook[format] = snapshot((await auditEpub(new File([returned.blob], returned.filename))).navigation);
                            } catch (error) { fictionbook[format] = {error: String(error)}; }
                        }
                        return {source, exported, ...(diagnostics ? {fictionbook} : {})};
                    }""", {"data": encoded, "name": path.name, "diagnostics": args.fictionbook_diagnostics}))
                    source, exported = result["source"], result["exported"]
                    result["ok"] = ((entry["id"] != "standard-castle-rackrent" or
                                      (source["notes"] == 50 and source["backlinks"] == 50))
                                    and source["notes"] == exported["notes"]
                                    and source["backlinks"] == exported["backlinks"]
                                    and exported["issues"] <= source["issues"])
                    if args.fictionbook_diagnostics:
                        for route in result.get("fictionbook", {}).values():
                            route["ok"] = (route.get("notes") == source["notes"]
                                           and route.get("backlinks") == source["backlinks"]
                                           and route.get("issues", float("inf")) <= source["issues"])
                            result["ok"] = result["ok"] and route["ok"]
                except Exception as exc:
                    result.update(ok=False, error=str(exc))
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    payload = json.dumps({"books": results}, ensure_ascii=False, indent=2)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return int(any(not item["ok"] for item in results))


if __name__ == "__main__":
    raise SystemExit(main())
