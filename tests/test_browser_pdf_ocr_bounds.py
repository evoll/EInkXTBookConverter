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
