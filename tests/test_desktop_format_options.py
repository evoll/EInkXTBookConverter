import pytest

from einkxt_book_converter.ui.format_options import output_spec


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("EPUB 3", ("epub", "epub3")),
        ("EPUB 2", ("epub", "epub2")),
        ("KEPUB", ("kepub.epub", "auto")),
        ("FB2", ("fb2", "auto")),
        ("FB2.zip", ("fb2.zip", "auto")),
        ("FB3", ("fb3", "auto")),
        ("FB3.zip", ("fb3.zip", "auto")),
        ("TXT", ("txt", "auto")),
        ("Markdown", ("md", "auto")),
        ("AZW3 (Native)", ("azw3", "auto")),
        ("AZW8 (Native)", ("azw8", "auto")),
        ("MOBI (Native)", ("mobi", "auto")),
        ("AZW (Native MOBI6-compatible)", ("azw", "auto")),
        ("KFX (Native)", ("kfx", "auto")),
        ("RTF (Native)", ("rtf", "auto")),
        ("DOCX (Native)", ("docx", "auto"))
    ],
)
def test_desktop_output_spec(label, expected):
    assert output_spec(label) == expected


def test_desktop_output_spec_rejects_unknown_label():
    with pytest.raises(ValueError, match="Unsupported desktop output format"):
        output_spec("Unknown format")


@pytest.mark.parametrize("label", ["AZW3 (Calibre)", "MOBI (Calibre)", "PDF (Calibre)"])
def test_desktop_format_spec_rejects_legacy_calibre_choices(label):
    with pytest.raises(ValueError, match="Unsupported desktop output format"):
        output_spec(label)
