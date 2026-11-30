import pytest

from einkxt_book_converter.ui.format_options import output_spec


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("EPUB 3", ("epub", "epub3")),
        ("EPUB 2", ("epub", "epub2")),
        ("KEPUB", ("kepub.epub", "auto")),
        ("FB2", ("fb2", "auto")),
        ("TXT", ("txt", "auto")),
        ("Markdown", ("md", "auto")),
        ("AZW3 (Native)", ("azw3", "auto")),
        ("AZW8 (Native)", ("azw8", "auto")),
        ("MOBI (Native)", ("mobi", "auto")),
        ("KFX (Native)", ("kfx", "auto")),
        ("AZW3 (Calibre)", ("azw3", "auto")),
        ("AZW (Calibre)", ("azw", "auto")),
        ("MOBI (Calibre)", ("mobi", "auto")),
        ("PDF (Calibre)", ("pdf", "auto")),
        ("KFX (Calibre)", ("kfx", "auto")),
    ],
)
def test_desktop_output_spec(label, expected):
    assert output_spec(label) == expected


def test_desktop_output_spec_rejects_unknown_label():
    with pytest.raises(ValueError, match="Unsupported desktop output format"):
        output_spec("Unknown format")
