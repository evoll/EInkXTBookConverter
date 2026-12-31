"""On-demand rendering of local PDF pages for the desktop library reader."""
from __future__ import annotations

from io import BytesIO
import math
from pathlib import Path

MAX_PAGE_SIDE = 2048


class PdfPageReader:
    def __init__(self, path: Path):
        import pypdfium2 as pdfium
        self.document = pdfium.PdfDocument(str(path))
        try:
            self.page_count = len(self.document)
            if self.page_count <= 0:
                raise ValueError("PDF has no pages")
        except BaseException:
            self.document.close()
            raise

    def close(self):
        self.document.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def render(self, index: int) -> bytes:
        if type(index) is not int or not 0 <= index < self.page_count:
            raise ValueError("Invalid PDF page")
        page = self.document[index]
        try:
            width, height = page.get_size()
            if not all(math.isfinite(value) and value > 0 for value in (width, height)):
                raise ValueError("Invalid PDF page dimensions")
            scale = MAX_PAGE_SIDE / max(width, height)
            bitmap = page.render(scale=scale, fill_color=(255, 255, 255, 255))
            try:
                image = bitmap.to_pil()
                try:
                    # PDFium may round the dimensions upward with floating point.
                    if max(image.size) > MAX_PAGE_SIDE:
                        from PIL import Image
                        image.thumbnail((MAX_PAGE_SIDE, MAX_PAGE_SIDE), Image.Resampling.LANCZOS)
                    buffer = BytesIO()
                    image.save(buffer, "PNG")
                    return buffer.getvalue()
                finally:
                    image.close()
            finally:
                bitmap.close()
        finally:
            page.close()
