from pathlib import Path

from einkxt_book_converter.conversion_options import ConversionOptions
from einkxt_book_converter.engine.native import convert_native
from einkxt_book_converter.importers.fb2 import import_fb2


def test_native_txt_conversion_honors_encoding_and_line_mode(tmp_path: Path):
    source = tmp_path / "source.txt"
    destination = tmp_path / "converted.fb2"
    source.write_bytes("Первый\nВторой\n\nТретий".encode("cp1251"))

    options = ConversionOptions(txt_encoding="cp1251", txt_line_mode="lines")
    convert_native(source, destination, clean=False, options=options)

    book = import_fb2(destination)
    paragraphs = [node.text for node in book.bodies[0].children if node.tag.endswith("}p") or node.tag == "p"]
    assert paragraphs == ["Первый", "Второй", "Третий"]


def test_native_txt_default_uses_auto_and_paragraphs(tmp_path: Path):
    source = tmp_path / "source.txt"
    destination = tmp_path / "converted.fb2"
    source.write_text("Wrapped\nline\n\nSecond paragraph", encoding="utf-8")

    convert_native(source, destination, clean=False, options=ConversionOptions())

    book = import_fb2(destination)
    paragraphs = [node.text for node in book.bodies[0].children if node.tag.endswith("}p") or node.tag == "p"]
    assert paragraphs == ["Wrapped line", "Second paragraph"]
