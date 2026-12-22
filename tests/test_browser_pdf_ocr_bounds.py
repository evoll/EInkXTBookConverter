from pathlib import Path


def test_browser_searchable_pdf_bounds_extracted_and_ocr_text_together():
    source = (
        Path(__file__).resolve().parents[1] / "web" / "searchable-pdf.js"
    ).read_text(encoding="utf-8")

    assert "totalChars+=selectable.length;" in source
    assert "totalChars+=recognized.length;" in source
    assert source.count("if(totalChars>MAX_TEXT_CHARS)") == 2
    assert source.count(
        "PDF extracted and OCR text exceeds the 16-million-character browser safety limit."
    ) == 2


def test_reflowed_browser_pdf_exports_an_invisible_unicode_text_layer():
    root = Path(__file__).resolve().parents[1]
    converter = (root / "web" / "local-converter.js").read_text(encoding="utf-8")
    pdf = (root / "web" / "searchable-pdf.js").read_text(encoding="utf-8")

    assert "textPages.at(-1).push({text:content,x:M,y:H-y,size});" in converter
    assert "makeReflowedSearchablePdf(rendered.pages,rendered.textPages,pageSize)" in converter
    assert "page.drawText(run.text,{x,y,size,font:run.font,opacity:0})" in pdf
    for asset in (
        "web/vendor/pdf-lib/pdf-lib.min.js",
        "web/vendor/pdf-lib/fontkit.umd.min.js",
        "web/vendor/pdf-lib/dejavu-sans.ttf",
        "web/vendor/pdf-lib/DEJAVU-LICENSE.txt",
    ):
        assert asset in (root / "pyproject.toml").read_text(encoding="utf-8")
