import base64
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

import pytest

from einkxt_book_converter.book_model import ContentNode
from einkxt_book_converter.conversion.dispatcher import convert_file
from einkxt_book_converter.conversion_options import ConversionOptions
from einkxt_book_converter.exporters.epub import export_epub
from einkxt_book_converter.importers.epub import import_epub
from einkxt_book_converter.importers.fb2 import import_fb2
from einkxt_book_converter.importers.fb2_archive import import_fb2_zip
from einkxt_book_converter.importers.fb3 import import_fb3
from einkxt_book_converter.importers.kf8 import import_kf8
from einkxt_book_converter.importers.mobi import import_mobi
from einkxt_book_converter.importers.text import import_txt
from einkxt_book_converter.xml_nodes import from_element


@pytest.fixture
def source_epub(tmp_path: Path) -> Path:
    text = tmp_path / "source.txt"
    text.write_text("Body remains unchanged.", encoding="utf-8")
    book = import_txt(text)
    book.metadata.title = "Original Title"
    book.metadata.authors = ["Original Author"]
    book.metadata.language = "en"
    book.metadata.identifiers = ["urn:example:original"]
    book.metadata.description = "Original description"
    book.metadata.publisher = "Original publisher"
    book.metadata.series = "Original series"
    book.metadata.series_index = "1"
    book.metadata.subjects = ["Original subject"]
    book.metadata.date = "2020-01-02"
    book.properties["epub_metadata_xml"] = from_element(ET.fromstring(
        '<metadata xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/">'
        '<dc:creator id="author">Original Author</dc:creator>'
        '<meta refines="#author" property="role">aut</meta>'
        '<dc:rights>Retain this note.</dc:rights>'
        '<meta id="collection" property="belongs-to-collection">Unrelated set</meta>'
        '<meta refines="#collection" property="collection-type">set</meta>'
        '</metadata>'
    ))
    image_payload = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l6sAAAAASUVORK5CYII=")
    book.resources["fixture-image"] = ("image/png", image_payload)
    book.bodies[0].children.append(ContentNode("p", children=[
        ContentNode("img", attributes={"src": "fixture-image", "alt": "Fixture image"})
    ]))
    destination = tmp_path / "source.epub"
    export_epub(book, destination, version="3.0")
    return destination


@pytest.mark.parametrize("version", ["epub2", "epub3"])
def test_native_epub_metadata_edits_preserve_source_and_unedited_fields(source_epub, tmp_path, version):
    source_bytes = source_epub.read_bytes()
    destination = tmp_path / "edited.epub"
    options = ConversionOptions.from_dict({
        "output_version": version,
        "metadata_overrides": {
            "title": "New title",
            "authors": ["New author", "Second author"],
            "identifiers": ["urn:example:new"],
            "description": "",
            "language": "",
            "series": "New series",
            "series_index": "2.5",
        },
    })
    convert_file(source_epub, destination, options=options)
    assert source_epub.read_bytes() == source_bytes
    result = import_epub(destination)
    assert result.metadata.title == "New title"
    assert result.metadata.authors == ["New author", "Second author"]
    assert result.metadata.identifiers == ["urn:example:new"]
    assert result.metadata.description == ""
    assert result.metadata.language == "und"
    assert result.metadata.publisher == "Original publisher"
    assert (result.metadata.series, result.metadata.series_index) == ("New series", "2.5")
    with ZipFile(destination) as archive:
        opf = archive.read("OEBPS/content.opf")
    assert b"Retain this note." in opf and b' refines="#author"' not in opf
    if version == "epub3":
        assert b"Unrelated set" in opf


def test_metadata_edits_reject_unsupported_output_and_invalid_values(source_epub, tmp_path):
    for fields in ({"authors": "a single string"}, {"unknown": "a value"}, {"title": "\x00"}, {"series_index": "second"}):
        with pytest.raises(ValueError):
            ConversionOptions.from_dict({"metadata_overrides": fields})
    output = tmp_path / "output.txt"
    with pytest.raises(ValueError, match="native EPUB"):
        convert_file(source_epub, output, options=ConversionOptions(metadata_overrides={"title": "Unused"}))
    assert not output.exists()


@pytest.mark.parametrize(("extension", "importer"), [
    (".fb2", import_fb2),
    (".fb2.zip", import_fb2_zip),
    (".fb3", import_fb3),
    (".fb3.zip", import_fb3),
])
def test_fictionbook_metadata_edits_preserve_unedited_fields_and_image_references(
    source_epub, tmp_path, extension, importer
):
    source_bytes = source_epub.read_bytes()
    destination = tmp_path / f"edited{extension}"
    options = ConversionOptions(metadata_overrides={
        "title": "Edited title",
        "authors": ["Edited author", "Second author"],
    })

    convert_file(source_epub, destination, options=options)

    assert source_epub.read_bytes() == source_bytes
    restored = importer(destination)
    assert restored.metadata.title == "Edited title"
    assert restored.metadata.authors == ["Edited author", "Second author"]
    assert restored.metadata.language == "en"
    assert restored.metadata.identifiers == ["urn:example:original"]
    assert restored.metadata.description == "Original description"
    assert restored.metadata.publisher == "Original publisher"
    assert restored.metadata.subjects == ["Original subject"]
    assert restored.metadata.date == "2020-01-02"

    image_payload = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/l6sAAAAASUVORK5CYII=")
    assert any(payload == image_payload for _media, payload in restored.resources.values())
    image_references = []
    for node in restored.walk():
        if node.tag.rsplit("}", 1)[-1] not in {"image", "img"}:
            continue
        reference = (
            node.attributes.get("src")
            or node.attributes.get("href")
            or node.attributes.get("{http://www.w3.org/1999/xlink}href")
        )
        if reference:
            image_references.append(reference.removeprefix("#"))
    assert image_references
    assert all(reference in restored.resources for reference in image_references)


@pytest.mark.parametrize(("extension", "importer"), [
    (".mobi", import_mobi),
    (".azw3", import_kf8),
    (".azw8", import_kf8),
])
def test_kindle_metadata_edits_preserve_unedited_fields_and_source(
    source_epub, tmp_path, extension, importer
):
    source_bytes = source_epub.read_bytes()
    destination = tmp_path / f"edited{extension}"
    options = ConversionOptions(metadata_overrides={
        "title": "Edited Kindle title",
        "authors": ["Edited Kindle author", "Second Kindle author"],
    })

    convert_file(source_epub, destination, options=options)

    assert source_epub.read_bytes() == source_bytes
    restored = importer(destination)
    assert restored.metadata.title == "Edited Kindle title"
    assert restored.metadata.authors == ["Edited Kindle author", "Second Kindle author"]
    assert restored.metadata.language == "en"
    assert restored.metadata.publisher == "Original publisher"


@pytest.mark.parametrize(("extension", "importer"), [
    (".epub", import_epub), (".fb2", import_fb2), (".fb2.zip", import_fb2_zip),
    (".fb3", import_fb3), (".fb3.zip", import_fb3),
])
def test_rights_metadata_edits_and_clearing(source_epub, tmp_path, extension, importer):
    destination = tmp_path / ("edited" + extension)
    convert_file(source_epub, destination, options=ConversionOptions(metadata_overrides={"rights": "© Автор"}))
    assert importer(destination).metadata.rights == "© Автор"
    cleared = tmp_path / ("cleared" + extension)
    convert_file(destination, cleared, options=ConversionOptions(metadata_overrides={"rights": ""}))
    assert importer(cleared).metadata.rights == ""


def test_kindle_rejects_rights_edits(source_epub, tmp_path):
    with pytest.raises(ValueError, match="rights"):
        convert_file(source_epub, tmp_path / "book.azw3",
                     options=ConversionOptions(metadata_overrides={"rights": "Copyright"}))
