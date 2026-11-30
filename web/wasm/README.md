# Browser WebAssembly format core

The website loads `format_core.wasm.b64` and instantiates it as WebAssembly. The checked-in WAT source is `format_core.wat`; the compact base64 file is the binary artifact served by FastAPI and included in the wheel.

The core is intentionally limited to format policy:
- `is_epub_input(id)` and `needs_server_epub_tools(id)`: identify EPUB and KEPUB input IDs (1 and 2). The browser uses the latter to reveal EPUB audit/repair/verification controls. Those operations still call the server API; the EPUB is not audited or repaired in the browser.
- `conversion_route(input_id, output_id)`: returns 1 for a recognized input/output pair and 0 for unknown IDs. The web UI uses this to gate conversion and route accepted jobs to the server.
- `supports_output(id)`: returns 1 for the 12 native output IDs (0–11).
- `supports_input(id)`: returns 1 for the 15 supported input IDs (0–14).

Input IDs: FB2=0, EPUB=1, KEPUB=2, AZW=3, AZW3=4, AZW8=5, MOBI=6, KFX=7, PDF=8, TXT=9, Markdown=10, HTML/XHTML=11, DOCX=12, ODT=13, RTF=14.

Output IDs: EPUB2=0, EPUB3=1, KEPUB=2, FB2=3, TXT=4, Markdown=5, MOBI=6, AZW3=7, AZW8=8, PDF=9, KFX=10, AZW=11.

This is a WebAssembly policy module, not a claim that the complete interface or conversion engine has been compiled to WASM. Book conversion and all EPUB audit/repair operations are server-side.
