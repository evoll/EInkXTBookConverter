# Browser WebAssembly format-policy core

The website loads `format_core.wasm.b64` and instantiates it as WebAssembly. The checked-in WAT source is `format_core.wat`; the base64 binary is validated and packaged by the web build.

The module is deliberately a format-policy layer, not a conversion engine:
- `is_epub_input(id)` and `needs_server_epub_tools(id)` identify EPUB/KEPUB input IDs.
- `conversion_route(input_id, output_id)`, `supports_output(id)` and `supports_input(id)` expose the supported format policy.
- The static GitHub Pages build does not call a server format catalog or upload book files.

EPUB resource audit, conservative unique-basename repair, ZIP CRC validation and post-repair verification are implemented in `web/epub-local.js`. They run in the browser without uploading the selected EPUB. The local ZIP writer puts the required `mimetype` entry first and stores entries uncompressed.

Full format conversion is not compiled to WASM. The static website disables conversion when no backend is configured; the desktop application or a separately deployed FastAPI server provides the native conversion engine.

Input IDs: FB2=0, EPUB=1, KEPUB=2, AZW=3, AZW3=4, AZW8=5, MOBI=6, KFX=7, PDF=8, TXT=9, Markdown=10, HTML/XHTML=11, DOCX=12, ODT=13, RTF=14.

Output IDs: EPUB2=0, EPUB3=1, KEPUB=2, FB2=3, TXT=4, Markdown=5, MOBI=6, AZW3=7, AZW8=8, PDF=9, KFX=10, AZW=11.
