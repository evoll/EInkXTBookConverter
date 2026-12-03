from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_pdfjs_prefers_same_origin_assets_and_has_a_pinned_cdn_fallback():
    source = (ROOT / "web" / "local-converter.js").read_text(encoding="utf-8")
    local = "new URL('./vendor/pdfjs/',import.meta.url)"
    fallback = "https://cdn.jsdelivr.net/npm/pdfjs-dist@6.5.438/"
    assert local in source
    assert fallback in source
    assert source.index(local) < source.index(fallback)
    assert "new URL('build/pdf.worker.mjs',assetBase).href" in source
    assert "new URL('cmaps/',assetBase).href" in source
    assert "new URL('standard_fonts/',assetBase).href" in source
    assert "new URL('wasm/',assetBase).href" in source
