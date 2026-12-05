# Browser-local conversion core

`format_core.wat` is compiled to WebAssembly during CI and GitHub Pages deployment using WABT. The generated module exports the supported local input/output IDs and conversion-route policy.

- `is_epub_input(id)` identifies EPUB and KEPUB inputs.
- `needs_local_epub_tools(id)` activates the browser EPUB audit/repair controls.
- `supports_input(id)` and `supports_output(id)` restrict the formats advertised by the Pages UI.
- `conversion_route(input, output)` rejects routes outside the browser's implemented format set.

The ZIP reader/writer, ebook importers/exporters and EPUB audit/repair logic are in `web/local-converter.js`. They run in the browser; no file is uploaded to an API. The WASM module is currently a route-policy core, not the complete native Python conversion engine.

Input IDs: FB2=0, EPUB=1, KEPUB=2, AZW=3, AZW3=4, AZW8=5, MOBI=6, KFX=7, PDF=8, TXT=9, Markdown=10, HTML/XHTML=11, DOCX=12, ODT=13, RTF=14.

Output IDs: EPUB2=0, EPUB3=1, KEPUB=2, FB2=3, TXT=4, Markdown=5, MOBI=6, AZW3=7, AZW8=8, PDF=9, KFX=10, AZW=11. GitHub Pages browser-local output enables IDs 0–9 and 11–15. This includes MOBI6, basic AZW3/AZW8 KF8, reflowed PDF, and AZW/MOBI output; KFX input ID 7 and output ID 10 remain disabled in WASM because the browser runtime has no KFX parser/writer. The self-hosted FastAPI web application supports KFX input and output through the native Python `ebook-rs` adapter instead.
