# WebAssembly format-policy core

The browser loads `format_core.wasm.b64` and instantiates it as WebAssembly. The WAT source is `format_core.wat`; CI decodes, validates and tests the compiled binary.

The module is a format-policy and route-validation layer:
- `is_epub_input(id)` and `needs_server_epub_tools(id)` identify EPUB/KEPUB inputs.
- `conversion_route(input_id, output_id)`, `supports_output(id)` and `supports_input(id)` validate format IDs and supported routes.

The complete ebook conversion engine is Python and is not compiled to WASM. The website and native API are served by one EInkXT FastAPI application. Browser requests use relative same-origin `/api/...` paths; the page has no external API/server address setting and does not send files to a configured third-party host.

GitHub Pages can build and publish static assets, but it cannot execute the Python conversion engine. The functional website must be opened from the self-hosted EInkXT application.

Input IDs: FB2=0, EPUB=1, KEPUB=2, AZW=3, AZW3=4, AZW8=5, MOBI=6, KFX=7, PDF=8, TXT=9, Markdown=10, HTML/XHTML=11, DOCX=12, ODT=13, RTF=14.

Output IDs: EPUB2=0, EPUB3=1, KEPUB=2, FB2=3, TXT=4, Markdown=5, MOBI=6, AZW3=7, AZW8=8, PDF=9, KFX=10, AZW=11.
