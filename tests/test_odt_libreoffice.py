"""Optional interoperability check against an installed LibreOffice Writer."""
import os
import shutil
import subprocess
import xml.etree.ElementTree as ET
import zipfile

import pytest

from einkxt_book_converter.exporters.odt import export_odt
from einkxt_book_converter.exporters.text import render_text
from einkxt_book_converter.importers.office import import_odt
from einkxt_book_converter.importers.text import import_markdown


@pytest.mark.skipif(os.environ.get("EINKXT_TEST_LIBREOFFICE") != "1",
                    reason="Set EINKXT_TEST_LIBREOFFICE=1 to run LibreOffice interoperability checks")
def test_odt_notes_open_in_libreoffice(tmp_path):
    executable = shutil.which(os.environ.get("EINKXT_LIBREOFFICE", "soffice"))
    if not executable:
        pytest.skip("LibreOffice executable not found")
    source = tmp_path / "source.md"
    source.write_text("Text[^alpha] again[^alpha].\n\n[^alpha]: A **rich** note.\n\n    Second paragraph.\n",
                      encoding="utf-8")
    odt = tmp_path / "source.odt"
    export_odt(import_markdown(source), odt)
    output = tmp_path / "converted"
    output.mkdir()
    profile = (tmp_path / "office-profile").as_uri()
    subprocess.run([executable, f"-env:UserInstallation={profile}", "--headless",
                    "--convert-to", "docx", "--outdir", str(output), str(odt)],
                   check=True, capture_output=True, timeout=60)
    with zipfile.ZipFile(output / "source.docx") as archive:
        root = ET.fromstring(archive.read("word/footnotes.xml"))
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        notes = [note for note in root.findall(ns + "footnote")
                 if note.get(ns + "type") is None]
        assert len(notes) == 1
        text = "".join(notes[0].itertext())
        assert "rich" in text and "Second paragraph." in text
        assert notes[0].find(".//" + ns + "b") is not None

    resaved = tmp_path / "resaved"
    resaved.mkdir()
    subprocess.run([executable, f"-env:UserInstallation={profile}", "--headless",
                    "--convert-to", "odt", "--outdir", str(resaved), str(odt)],
                   check=True, capture_output=True, timeout=60)
    with zipfile.ZipFile(resaved / "source.odt") as archive:
        root = ET.fromstring(archive.read("content.xml"))
        ns = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
        note = root.find(".//" + ns + "note")
        ref = root.find(".//" + ns + "note-ref")
        assert note is not None and ref is not None
        assert ref.get(ns + "ref-name") == note.get(ns + "id")
    markdown = render_text(import_odt(resaved / "source.odt"), markdown=True)
    assert markdown.count("[^footnote-1]") == 3
    assert "**rich**" in markdown and "Second paragraph" in markdown


@pytest.mark.skipif(os.environ.get("EINKXT_TEST_LIBREOFFICE") != "1",
                    reason="Set EINKXT_TEST_LIBREOFFICE=1 to run LibreOffice interoperability checks")
@pytest.mark.parametrize(("kind", "label"), [("footnote", "* & †"), ("endnote", "42")])
def test_custom_odt_labels_survive_libreoffice(tmp_path, kind, label):
    executable = shutil.which(os.environ.get("EINKXT_LIBREOFFICE", "soffice"))
    if not executable:
        pytest.skip("LibreOffice executable not found")
    source = tmp_path / "source.md"
    source.write_text("Text[^a] again[^a].\n\n[^a]: Note body.\n", encoding="utf-8")
    original = tmp_path / "original.odt"
    export_odt(import_markdown(source), original)
    custom = tmp_path / "custom.odt"
    ns = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"
    with zipfile.ZipFile(original) as src, zipfile.ZipFile(custom, "w") as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == "content.xml":
                root = ET.fromstring(data)
                root.find(".//" + ns + "note").set(ns + "note-class", kind)
                citation = root.find(".//" + ns + "note-citation")
                citation.set(ns + "label", label)
                citation.text = label
                root.find(".//" + ns + "note-ref").text = label
                root.find(".//" + ns + "note-ref").set(ns + "note-class", kind)
                data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
            dst.writestr(info, data)
    converted = tmp_path / "converted.odt"
    export_odt(import_odt(custom), converted)
    output = tmp_path / "resaved"
    output.mkdir()
    profile = (tmp_path / "office-profile").as_uri()
    subprocess.run([executable, f"-env:UserInstallation={profile}", "--headless",
                    "--convert-to", "odt", "--outdir", str(output), str(converted)],
                   check=True, capture_output=True, timeout=60)
    with zipfile.ZipFile(output / "converted.odt") as archive:
        root = ET.fromstring(archive.read("content.xml"))
        note = root.find(".//" + ns + "note")
        citation = root.find(".//" + ns + "note-citation")
        reference = root.find(".//" + ns + "note-ref")
        assert note.get(ns + "note-class") == kind
        assert citation.get(ns + "label") == label
        assert reference.text == label
        assert reference.get(ns + "ref-name") == note.get(ns + "id")
        assert reference.get(ns + "note-class") == kind
