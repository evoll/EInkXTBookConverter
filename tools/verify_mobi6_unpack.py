#!/usr/bin/env python3
"""Verify synthetic MOBI6 fixtures with the independent KindleUnpack reader."""
import argparse
from html.parser import HTMLParser
from pathlib import Path
import shutil

import mobi


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sources = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.sources.append(dict(attrs).get("src", ""))


def verify(path):
    root, output = mobi.extract(path)
    try:
        html = Path(output).read_text(encoding="utf-8")
        assert "Проверка текста." in html
        parser = Images()
        parser.feed(html)
        assert parser.sources, "No extracted inline images"
        for source in parser.sources:
            image = Path(output).parent / source
            assert image.is_file() and image.stat().st_size > 8, source
    finally:
        shutil.rmtree(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    for filename in parser.parse_args().files:
        verify(filename)
        print(f"KindleUnpack verified {filename}")
