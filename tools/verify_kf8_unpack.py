#!/usr/bin/env python3
"""Verify synthetic chapter fixtures with the independent KindleUnpack reader."""
import argparse
import shutil
import xml.etree.ElementTree as ET
import zipfile

import mobi


def verify(path):
    root, output = mobi.extract(path)
    try:
        with zipfile.ZipFile(output) as archive:
            ncx = ET.fromstring(archive.read("OEBPS/toc.ncx"))
            labels = [node.text for node in ncx.iter()
                      if node.tag.endswith("}text")]
            assert "Первая глава" in labels and "Вторая глава" in labels, labels
            ns = {"n": "http://www.daisy.org/z3986/2005/ncx/"}
            parents = ncx.findall("./n:navMap/n:navPoint", ns)
            assert any(
                "Первая глава" == parent.findtext("./n:navLabel/n:text", namespaces=ns)
                and "Вторая глава" == child.findtext("./n:navLabel/n:text", namespaces=ns)
                for parent in parents for child in parent.findall("./n:navPoint", ns)
            ), "Nested chapter navigation was not preserved"
            text = "".join(
                "".join(ET.fromstring(archive.read(name)).itertext())
                for name in archive.namelist()
                if name.startswith("OEBPS/Text/") and name.endswith(".xhtml")
            )
            assert "Первый текст." in text and "Второй текст." in text
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    for filename in parser.parse_args().files:
        verify(filename)
        print(f"KindleUnpack verified {filename}")
