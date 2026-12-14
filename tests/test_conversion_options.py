import pytest
from einkxt_book_converter.conversion_options import ConversionOptions

def test_options_roundtrip():
    options=ConversionOptions(optimize_images=True,image_profile='x4',image_max_side=800,jpeg_quality=90,atkinson_dither=True)
    assert ConversionOptions.from_dict(options.to_dict()) == options

def test_invalid_options_rejected():
    with pytest.raises(ValueError): ConversionOptions(image_max_side=10).validate()
    with pytest.raises(ValueError): ConversionOptions(backend='unknown').validate()

def test_named_presets_are_valid_and_device_specific():
    x4 = ConversionOptions.preset('eink_x4')
    x3 = ConversionOptions.preset('xteink_x3')
    assert x4.optimize_images and x4.image_profile == 'x4' and x4.image_max_side == 800 and x4.jpeg_quality == 88 and not x4.image_grayscale
    assert x3.optimize_images and x3.image_profile == 'xteink_x3' and x3.image_max_side == 792 and x3.jpeg_quality == 86 and not x3.image_grayscale
    assert ConversionOptions.preset('eink_x4_classic').image_profile == 'x4'
    assert ConversionOptions.preset('eink_x4_pro').image_profile == 'x4'
    assert ConversionOptions(image_profile='crosspoint').validate().image_profile == 'x4'
    archive = ConversionOptions.preset('archive')
    assert archive.embed_fonts and archive.preserve_styles and archive.preserve_cover
    assert 'crosspoint' not in ConversionOptions.preset_names()
    assert 'balanced' in ConversionOptions.preset_names()

def test_extended_options_roundtrip_and_validation():
    options = ConversionOptions(long_section_threshold_words=12000,
                                preserve_internal_links=False,
                                output_compression='maximum')
    assert ConversionOptions.from_dict(options.to_dict()) == options
    with pytest.raises(ValueError):
        ConversionOptions(output_compression='invalid').validate()
    with pytest.raises(ValueError):
        ConversionOptions(long_section_threshold_words=50).validate()
    excluded = ConversionOptions.from_dict({"image_optimization_exclusions": ["OEBPS/images/a.png", "OEBPS/images/a.png"]})
    assert excluded.image_optimization_exclusions == ["OEBPS/images/a.png"]
    with pytest.raises(ValueError):
        ConversionOptions(image_optimization_exclusions=["bad\npath"]).validate()

def test_unknown_preset_rejected():
    with pytest.raises(ValueError):
        ConversionOptions.preset('made_up')


def test_txt_options_roundtrip_and_validation():
    options = ConversionOptions(txt_encoding="cp1251", txt_line_mode="lines")
    assert ConversionOptions.from_dict(options.to_dict()) == options
    with pytest.raises(ValueError):
        ConversionOptions(txt_line_mode="guess").validate()
    with pytest.raises(ValueError):
        ConversionOptions(txt_encoding="made-up-codec").validate()


def test_pdf_page_size_option_validation():
    assert ConversionOptions(pdf_page_size="A5").validate().pdf_page_size == "A5"
    with pytest.raises(ValueError):
        ConversionOptions(pdf_page_size="POSTER").validate()


@pytest.mark.parametrize(
    ("profile", "expected"),
    [
        ("generic", {"optimize_images": False, "image_max_side": 1200, "jpeg_quality": 84, "image_grayscale": False, "atkinson_dither": False}),
        ("x4", {"optimize_images": True, "image_max_side": 800, "jpeg_quality": 88, "image_grayscale": False, "atkinson_dither": False}),
        ("xteink_x3", {"optimize_images": True, "image_max_side": 792, "jpeg_quality": 86, "image_grayscale": False, "atkinson_dither": False}),
        ("kobo_clara_bw", {"optimize_images": True, "image_max_side": 1448, "jpeg_quality": 90, "image_grayscale": False, "atkinson_dither": False}),
        ("pocketbook_era", {"optimize_images": True, "image_max_side": 1680, "jpeg_quality": 90, "image_grayscale": False, "atkinson_dither": False}),
        ("kindle_paperwhite", {"optimize_images": True, "image_max_side": 1648, "jpeg_quality": 88, "image_grayscale": False, "atkinson_dither": False}),
    ],
)
def test_image_profiles_define_complete_non_inheriting_defaults(profile, expected):
    assert ConversionOptions.image_profile_defaults(profile) == expected


def test_custom_image_profile_does_not_override_manual_values():
    with pytest.raises(ValueError, match="No built-in defaults"):
        ConversionOptions.image_profile_defaults("custom")


def test_atkinson_dither_option_requires_boolean():
    with pytest.raises(ValueError, match="Atkinson dithering"):
        ConversionOptions(atkinson_dither="yes").validate()
