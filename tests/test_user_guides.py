"""Check the launch-facing bilingual documentation for stable local links."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]
GUIDES = ("docs/USER_GUIDE.EN.md", "docs/USER_GUIDE.RU.md")
LINK = re.compile(r"\[[^\]\n]+\]\(([^)\s]+)\)")


@pytest.mark.parametrize("filename", (*GUIDES, "docs/PUBLIC_RELEASE.md",
                    "docs/RELEASE_CANDIDATE.md", "docs/BROWSER_ACCEPTANCE.md"))
def test_release_documentation_local_links(filename):
    path = ROOT / filename
    text = path.read_text(encoding="utf-8")
    for link in LINK.findall(text):
        target = urlsplit(link)
        if target.scheme or target.netloc or not target.path:
            continue
        resolved = (path.parent / unquote(target.path)).resolve()
        assert resolved.is_relative_to(ROOT), link
        assert resolved.is_file(), f"{filename}: missing {link}"
        # The guide's installation link is a heading in README.
        if target.fragment == "installation":
            assert "## Installation" in resolved.read_text(encoding="utf-8")


@pytest.mark.parametrize("filename, other, server", (
    (GUIDES[0], "USER_GUIDE.RU.md", "SERVER-README.EN.md"),
    (GUIDES[1], "USER_GUIDE.EN.md", "SERVER-README.RU.md"),
))
def test_public_guides_cross_link_and_cover_core_topics(filename, other, server):
    text = (ROOT / filename).read_text(encoding="utf-8")
    assert other in text
    assert server in text
    for topic in ("Android", "Web", "Desktop", "EPUB", "MOBI", "FB2", "FB3",
                  "KFX", "PDF", "OCR", "DRM", "HTTPS", "API", ".fb2.zip", ".fb3.zip"):
        assert topic in text, topic
    for target in ("PDF_OCR.md", "BROWSER_ACCEPTANCE.md", "FORMAT_POLICY.md"):
        assert target in text
    assert filename in (ROOT / "README.md").read_text(encoding="utf-8")
