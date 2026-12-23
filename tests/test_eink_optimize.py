from io import BytesIO
import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image
from einkxt_book_converter.conversion_options import ConversionOptions
from einkxt_book_converter.engine.eink_optimize import image_optimization_settings, optimize_image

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


@pytest.mark.parametrize(
    ("profile", "bounds"),
    [
        ("generic", (1200, 1200)),
        ("x4", (800, 480)),
        ("x4_classic", (800, 480)),
        ("x4_pro", (800, 480)),
        ("crosspoint", (800, 480)),
        ("xteink_x3", (792, 528)),
        ("metalio_eink4", (800, 480)),
        ("metalio_eink4_plus", (684, 1216)),
        ("kobo_clara_bw", (1072, 1448)),
        ("pocketbook_era", (1264, 1680)),
        ("kindle_paperwhite", (1236, 1648)),
    ],
)
def test_builtin_profiles_bound_width_and_height_without_max_side(profile, bounds):
    raw, media = optimize_image(make_image("RGB"), "image/png", profile=profile)
    image = Image.open(BytesIO(raw))
    assert media == "image/png"
    assert image.width <= bounds[0]
    assert image.height <= bounds[1]


def test_conversion_settings_use_profile_bounds_and_keep_manual_square_override():
    built_in = ConversionOptions(image_profile="x4", image_max_side=800).validate()
    custom_side = ConversionOptions(image_profile="x4", image_max_side=700).validate()
    assert image_optimization_settings(built_in)["max_side"] is None
    assert image_optimization_settings(built_in)["profile"] == "x4"
    assert image_optimization_settings(custom_side)["max_side"] == 700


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


def test_image_optimization_exclusions_preserve_selected_resources_and_cover():
    from einkxt_book_converter.book_model import BookDocument
    from einkxt_book_converter.engine.eink_optimize import optimize_document_images

    excluded = make_image("RGB")
    included = make_image("RGB")
    standalone_cover = make_image("RGB")
    book = BookDocument(
        cover_bytes=standalone_cover,
        cover_media_type="image/png",
        resources={
            "images/keep.png": ("image/png", excluded),
            "images/resize.png": ("image/png", included),
        },
    )
    optimize_document_images(book, profile="x4", excluded_paths=["images/keep.png", "@cover"])
    assert book.resources["images/keep.png"] == ("image/png", excluded)
    resized = Image.open(BytesIO(book.resources["images/resize.png"][1]))
    assert max(resized.size) == 800
    assert book.cover_bytes is standalone_cover


def test_atkinson_dither_quantizes_grayscale_to_sixteen_levels():
    from einkxt_book_converter.engine.eink_optimize import optimize_image

    image = Image.new("RGB", (64, 32))
    image.putdata([(x * 4, x * 4, x * 4) for y in range(32) for x in range(64)])
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    raw, media = optimize_image(
        buffer.getvalue(), "image/png", max_side=1200,
        grayscale=True, atkinson_dither=True,
    )
    result = Image.open(BytesIO(raw)).convert("L")
    assert media == "image/png"
    assert len(set(result.get_flattened_data())) <= 16
    assert len(set(result.get_flattened_data())) > 2


def test_atkinson_dither_is_ignored_without_grayscale():
    from einkxt_book_converter.engine.eink_optimize import optimize_image

    image = Image.new("RGB", (32, 16), (120, 80, 40))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    raw = buffer.getvalue()
    normal, normal_type = optimize_image(raw, "image/png", grayscale=False)
    requested, requested_type = optimize_image(raw, "image/png", grayscale=False, atkinson_dither=True)
    assert (requested, requested_type) == (normal, normal_type)


def test_atkinson_dither_preserves_png_alpha():
    from einkxt_book_converter.engine.eink_optimize import optimize_image

    image_source = Image.new("RGBA", (32, 16), (120, 80, 40, 100))
    buffer = BytesIO()
    image_source.save(buffer, format="PNG")
    raw = buffer.getvalue()
    result, media = optimize_image(raw, "image/png", grayscale=True, atkinson_dither=True)
    image = Image.open(BytesIO(result))
    assert media == "image/png"
    assert image.mode == "RGBA"
    assert image.getchannel("A").getextrema() == (100, 100)


@pytest.mark.parametrize("levels", [2, 4, 16, 256])
@pytest.mark.parametrize("algorithm", ["none", "atkinson", "floyd-steinberg"])
def test_explicit_gray_levels(levels, algorithm):
    image = Image.new("L", (256, 8))
    image.putdata(list(range(256)) * 8)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    raw, _ = optimize_image(buffer.getvalue(), "image/png", grayscale=True,
                            gray_levels=levels, dither=algorithm)
    actual = set(Image.open(BytesIO(raw)).convert("L").get_flattened_data())
    assert actual <= {round(i * 255 / (levels - 1)) for i in range(levels)}
    assert len(actual) == levels


def test_tonal_controls_preserve_alpha():
    image = Image.new("RGBA", (4, 4), (220, 220, 220, 77))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    raw, _ = optimize_image(buffer.getvalue(), "image/png", whiten_background=50)
    assert Image.open(BytesIO(raw)).getpixel((0, 0)) == (255, 255, 255, 77)


def test_optimization_keeps_rgb_png_transparency():
    source = Image.new("RGB", (2, 1))
    source.putdata([(220, 220, 220), (40, 100, 160)])
    buffer = BytesIO()
    source.save(buffer, format="PNG", transparency=(220, 220, 220))
    raw, _ = optimize_image(buffer.getvalue(), "image/png", brightness=0.5)
    with Image.open(BytesIO(raw)) as result:
        assert list(result.get_flattened_data()) == [(110, 110, 110, 0), (20, 50, 80, 255)]


def test_animated_png_is_kept_intact():
    source = Image.new("RGB", (2, 2), "red")
    next_frame = Image.new("RGB", (2, 2), "green")
    buffer = BytesIO()
    source.save(buffer, format="PNG", save_all=True, append_images=[next_frame], duration=100)
    raw = buffer.getvalue()
    assert optimize_image(raw, "image/png", grayscale=True) == (raw, "image/png")


@pytest.mark.parametrize("options", [
    {"brightness": float("nan")}, {"contrast": -1},
    {"whiten_background": 101}, {"gray_levels": 3}, {"dither": "unknown"},
])
def test_invalid_tonal_options(options):
    buffer = BytesIO()
    Image.new("RGB", (4, 4)).save(buffer, format="PNG")
    with pytest.raises(ValueError):
        optimize_image(buffer.getvalue(), "image/png", **options)


def test_processed_cover_preview_matches_export_with_separate_scopes():
    from einkxt_book_converter.book_model import BookDocument
    from einkxt_book_converter.conversion_options import ConversionOptions
    from einkxt_book_converter.engine.eink_optimize import (
        image_optimization_settings, optimize_document_images, optimize_image,
    )

    source = make_image("RGB")
    options = ConversionOptions(
        optimize_images=True,
        optimize_cover_images=True,
        optimize_interior_images=False,
        image_max_side=128,
        image_grayscale=True,
        image_gray_levels=4,
        image_dither="atkinson",
        image_brightness=1.1,
    )
    settings = image_optimization_settings(options)
    preview, preview_media = optimize_image(source, "image/png", **settings)
    book = BookDocument(
        cover_bytes=source,
        cover_media_type="image/png",
        resources={"images/shared.png": ("image/png", source)},
    )

    changed = optimize_document_images(
        book,
        optimize_cover=options.optimize_cover_images,
        optimize_interior=options.optimize_interior_images,
        **settings,
    )

    assert changed == 1
    assert book.resources["images/shared.png"] == ("image/png", source)
    assert book.cover_bytes == preview
    assert book.cover_media_type == preview_media == "image/png"
    cover_copies = [
        (media, data) for key, (media, data) in book.resources.items()
        if key.startswith("images/shared.png.einkxt-cover")
    ]
    assert cover_copies == [(preview_media, preview)]
