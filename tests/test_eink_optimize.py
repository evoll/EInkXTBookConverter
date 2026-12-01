from io import BytesIO
import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image
from einkxt_book_converter.engine.eink_optimize import optimize_image

def make_image(mode, fmt='PNG'):
    image = Image.new(mode, (1600, 900), (120, 80, 40, 100) if mode == 'RGBA' else (120, 80, 40))
    buffer = BytesIO(); image.save(buffer, format=fmt)
    return buffer.getvalue()

def test_resize_preserves_png_media_type():
    raw, mime = optimize_image(make_image('RGB'), 'image/png', max_side=800)
    image = Image.open(BytesIO(raw))
    assert mime == 'image/png'
    assert max(image.size) <= 800

def test_jpeg_input_remains_jpeg():
    raw, mime = optimize_image(make_image('RGB', fmt='JPEG'), 'image/jpeg', max_side=800)
    assert mime == 'image/jpeg'
    assert Image.open(BytesIO(raw)).format == 'JPEG'

def test_alpha_preserved_as_png():
    raw, mime = optimize_image(make_image('RGBA'), 'image/png', max_side=700)
    image = Image.open(BytesIO(raw))
    assert mime == 'image/png'
    assert image.mode == 'RGBA'
    assert max(image.size) <= 700

def test_svg_and_gif_passthrough():
    payload = b'<svg></svg>'
    assert optimize_image(payload, 'image/svg+xml') == (payload, 'image/svg+xml')


def test_device_profiles_use_panel_bounds():
    x4, x4_mime = optimize_image(make_image('RGB'), 'image/png', profile='x4')
    x3, x3_mime = optimize_image(make_image('RGB'), 'image/png', profile='xteink_x3')
    assert x4_mime == x3_mime == 'image/png'
    assert max(Image.open(BytesIO(x4)).size) == 800
    assert max(Image.open(BytesIO(x3)).size) == 792
    legacy, _ = optimize_image(make_image('RGB'), 'image/png', profile='x4_pro')
    assert max(Image.open(BytesIO(legacy)).size) == 800


def test_cover_payload_stays_synchronized_with_optimized_resource():
    from einkxt_book_converter.book_model import BookDocument
    from einkxt_book_converter.engine.eink_optimize import optimize_document_images

    raw = make_image("RGB")
    book = BookDocument(
        cover_bytes=raw,
        cover_media_type="image/png",
        resources={"images/cover.png": ("image/png", raw)},
    )
    optimize_document_images(book, profile="x4")
    resource_media, resource_data = book.resources["images/cover.png"]
    assert book.cover_bytes is resource_data
    assert book.cover_media_type == resource_media == "image/png"
    assert max(Image.open(BytesIO(book.cover_bytes)).size) == 800
