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



def verify_inline(path):
    root, output = mobi.extract(path)
    try:
        with zipfile.ZipFile(output) as archive:
            ncx = ET.fromstring(archive.read("OEBPS/toc.ncx"))
            links = [node.attrib["src"] for node in ncx.iter() if node.tag.endswith("}content")]
            ns = {"n": "http://www.daisy.org/z3986/2005/ncx/"}
            labels = [node.text for node in ncx.findall(".//n:navLabel/n:text", ns)]
            assert labels == ["Первый", "Второй"], labels
            assert len(links) == 2 and links[0] != links[1] and all("#" in link for link in links), links
            for link in links:
                filename, anchor = link.split("#", 1)
                document = ET.fromstring(archive.read("OEBPS/" + filename))
                assert any(node.attrib.get("id") == anchor for node in document.iter()), link
    finally:
        shutil.rmtree(root)


def verify_links(path):
    root, output = mobi.extract(path)
    try:
        with zipfile.ZipFile(output) as archive:
            links = {}
            for name in archive.namelist():
                if name.startswith("OEBPS/Text/") and name.endswith(".xhtml"):
                    for node in ET.fromstring(archive.read(name)).iter():
                        if node.tag.endswith("}a"):
                            links[node.text] = node.attrib["href"]
            assert links["Note"] == "part0001.xhtml#note", links
            assert links["Back"] == "part0000.xhtml#ref", links
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--inline", action="store_true")
    mode.add_argument("--links", action="store_true")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()
    for filename in args.files:
        (verify_inline if args.inline else verify_links if args.links else verify)(filename)
        print(f"KindleUnpack verified {filename}")
