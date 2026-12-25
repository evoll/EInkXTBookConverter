"""Folder import, storage recovery and accessible controls across browser engines."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import threading

import pytest

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


# File System Access API test double. Real picker availability is browser-dependent.
OUTPUT_FS = """() => {
  localStorage.setItem('einkxt-language','en');
  const files=new Map(), directories=new Set();
  let pickerCalls=0, fail=true;
  const missing=()=>new DOMException('Missing','NotFoundError');
  function directory(path=''){
    return {
      async getDirectoryHandle(name,{create=false}={}){
        const full=path+name+'/';
        if(!directories.has(full)&&!create)throw missing();
        directories.add(full);return directory(full);
      },
      async getFileHandle(name,{create=false}={}){
        const full=path+name;
        if(!files.has(full)&&!create)throw missing();
        if(!files.has(full))files.set(full,null);
        return {async createWritable(){
          let data;
          return {
            async write(blob){
              if(fail){fail=false;throw new DOMException('No space','QuotaExceededError');}
              data=await blob.text();
            },
            async close(){files.set(full,data);},
            async abort(){}
          };
        }};
      }
    };
  }
  window.__testFiles=files;
  window.showDirectoryPicker=async()=>{
    if(++pickerCalls===1)throw new DOMException('Cancelled','AbortError');
    return directory();
  };
}"""


def test_folder_import_storage_recovery_and_accessible_controls(tmp_path):
    playwright = pytest.importorskip("playwright.sync_api")
    browser_name = os.environ.get("EINKXT_TEST_BROWSER", "chromium")
    if browser_name not in {"chromium", "firefox", "webkit"}:
        raise ValueError(f"Unknown browser: {browser_name}")
    library = tmp_path / "library"
    for volume in ("one", "two"):
        folder = library / volume
        folder.mkdir(parents=True)
        (folder / "book.txt").write_text(f"Text in {volume}.", encoding="utf-8")
    (library / "ignore.bin").write_bytes(b"unsupported")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT / "web")))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with playwright.sync_playwright() as runtime:
            options = {"executable_path": os.environ["EINKXT_BROWSER_EXECUTABLE"]} if os.environ.get("EINKXT_BROWSER_EXECUTABLE") else {}
            browser = getattr(runtime, browser_name).launch(**options)
            try:
                page = browser.new_page()
                page.add_init_script("(" + OUTPUT_FS + ")()")
                errors = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                assert page.get_by_role("button", name="Add folder…").count() == 1
                assert page.locator("#convert-books").is_disabled()
                assert page.locator("#api-status").get_attribute("role") == "status"
                assert page.locator("#convert-report").get_attribute("aria-live") == "polite"
                unnamed = page.evaluate(r"""() => [...document.querySelectorAll('button, select, input:not([type=hidden])')]
                  .filter(el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden')
                  .filter(el => !((el.getAttribute('aria-label') || '').trim() ||
                    (el.getAttribute('aria-labelledby') || '').split(/\s+/).some(id=>document.getElementById(id)?.textContent.trim()) ||
                    [...(el.labels || [])].some(label=>label.textContent.trim()) ||
                    (el.tagName==='BUTTON' && el.textContent.trim()) ||
                    (el.getAttribute('title') || '').trim()))
                  .map(el=>el.id || el.outerHTML.slice(0,100))""")
                assert not unnamed, unnamed
                page.locator("#language-button").focus()
                page.keyboard.press("Enter")
                assert page.locator("#language-menu").is_visible()
                page.locator("#language-button").press("Enter")
                assert page.locator("#language-menu").is_hidden()
                page.locator("#folder-files").set_input_files(str(library))
                page.wait_for_function("document.querySelectorAll('#filelist .file-remove').length === 2")
                page.locator("#output-format").select_option("fb2")
                page.locator("#choose-output-folder").click()  # cancelled picker
                assert page.locator("#clear-output-folder").is_hidden()
                page.locator("#choose-output-folder").click()
                assert page.locator("#clear-output-folder").is_visible()
                page.locator("#convert-books").click()
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Succeeded: 1/2')")
                assert "Not enough space" in page.locator("#convert-report").inner_text()
                assert page.evaluate("Array.from(window.__testFiles.values()).filter(v=>v!==null).length") == 1
                page.locator("#convert-books").click()
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Conversion finished')")
                stored = page.evaluate("Array.from(window.__testFiles.entries()).filter(([,v])=>v!==null)")
                assert len(stored) == 3
                assert {name.split('/')[0] for name, _ in stored} == {"one", "two"}
                assert any("Text in one." in value for _, value in stored)
                assert any("Text in two." in value for _, value in stored)
                assert not errors, errors
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
