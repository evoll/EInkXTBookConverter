import pytest
from einkxt_book_converter.conversion_options import ConversionOptions

def test_options_roundtrip():
    options=ConversionOptions(optimize_images=True,image_profile='x4_pro',image_max_side=800,jpeg_quality=90)
    assert ConversionOptions.from_dict(options.to_dict()) == options

def test_invalid_options_rejected():
    with pytest.raises(ValueError): ConversionOptions(image_max_side=10).validate()
    with pytest.raises(ValueError): ConversionOptions(backend='unknown').validate()

def test_named_presets_are_valid_and_device_specific():
    classic = ConversionOptions.preset('eink_x4_classic')
    pro = ConversionOptions.preset('eink_x4_pro')
    assert classic.optimize_images and classic.image_profile == 'x4_classic'
    assert pro.optimize_images and pro.image_profile == 'x4_pro'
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
