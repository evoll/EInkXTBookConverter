import json

import pytest
from reportlab.pdfgen import canvas

from tools.render_conversion_review import create_review


def test_review_renders_source_and_reflow_without_overwriting(tmp_path):
    pytest.importorskip("pypdfium2")
    source = tmp_path / "input.pdf"
    pdf = canvas.Canvas(str(source))
    pdf.drawString(60, 750, "A selectable paragraph for conversion review.")
    pdf.save()
    destination = tmp_path / "review"
    report = create_review(source, destination, limit=1)
    assert report["source_pdf"]["page_count"] == 1
    assert (destination / "source-1.png").read_bytes().startswith(b"\x89PNG")
    assert (destination / "reflow-1.png").read_bytes().startswith(b"\x89PNG")
    assert json.loads((destination / "review.json").read_text()) == report
    assert (destination / "index.html").is_file()
    with pytest.raises(FileExistsError):
        create_review(source, destination)
    with pytest.raises(ValueError):
        create_review(source, tmp_path / "invalid", limit=0)
