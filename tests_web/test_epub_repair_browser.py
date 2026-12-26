"""Browser integration for GitHub Pages' local-only conversion workflow."""
from __future__ import annotations

import base64
import io
import os
import re
import socket
import struct
import subprocess
import time
import zipfile
import zlib
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def capture_local_download(
    page, *, timeout=30000, button_selector="#convert-books",
    report_selector="#convert-report", wait_for=None,
) -> bytes:
    page.evaluate("""() => {
        window.__lastLocalDownloadBlob = null;
        if (!window.__captureLocalDownload) {
            const original = URL.createObjectURL.bind(URL);
            URL.createObjectURL = (blob) => {
                window.__lastLocalDownloadBlob = blob;
                return original(blob);
            };
            window.__captureLocalDownload = true;
        }
    }""")
    page.locator(report_selector).evaluate("(e) => { e.textContent = ''; }")
    page.locator(button_selector).click()
    if wait_for:
        page.wait_for_function(wait_for, timeout=timeout)
        report = page.locator(report_selector).inner_text()
    else:
        page.wait_for_function(
            "document.querySelector('#convert-report').textContent.includes('Conversion finished') "
            "|| document.querySelector('#convert-report').textContent.includes('Conversion failed') "
            "|| document.querySelector('#convert-report').textContent.includes('Конвертация завершена') "
            "|| document.querySelector('#convert-report').textContent.includes('Ошибка конвертации')",
            timeout=timeout,
        )
        report = page.locator("#convert-report").inner_text()
        success = "Conversion finished" in report or "Конвертация завершена" in report
        if not success:
            stack = page.evaluate("window.__lastConversionErrorStack || ''")
            assert success, report + ("\\n" + stack if stack else "")
    encoded = page.evaluate("""async () => {
        const blob = window.__lastLocalDownloadBlob;
        if (!blob) return null;
        const bytes = new Uint8Array(await blob.arrayBuffer());
        let binary = '';
        for (let offset = 0; offset < bytes.length; offset += 0x8000) {
            binary += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000));
        }
        return btoa(binary);
    }""")
    assert encoded is not None, report
    return base64.b64decode(encoded)




def png_rgb(width: int, height: int, color: tuple[int, int, int] = (120, 160, 200)) -> bytes:
    raw = b"".join(b"\x00" + bytes(color) * width for _ in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def make_epub(path: Path) -> None:
    opf = '''<?xml version="1.0" encoding="UTF-8"?>
    <package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid">
      <metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">test-book</dc:identifier><dc:title>Integration fixture</dc:title><dc:language>en</dc:language></metadata>
      <manifest>
        <item id="chapter" href="text/chapter.xhtml" media-type="application/xhtml+xml"/>
        <item id="chapter2" href="text/chapter2.xhtml" media-type="application/xhtml+xml"/>
        <item id="wide" href="text/wide.png" media-type="image/png"/>
        <item id="style" href="styles/book.css" media-type="text/css"/>
        <item id="theme" href="assets/theme.css" media-type="text/css"/>
        <item id="good" href="assets/missing.png" media-type="image/png"/>
        <item id="amb1" href="assets/one/ambiguous.png" media-type="image/png"/>
        <item id="amb2" href="assets/two/ambiguous.png" media-type="image/png"/>
        <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
        <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
      </manifest><spine toc="ncx"><itemref idref="chapter"/><itemref idref="chapter2"/></spine>
    </package>'''
    chapter = '''<?xml version="1.0" encoding="UTF-8"?>
    <html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><body><h1>Chapter</h1><p style="background-image: url('../images/missing.png')">Local EPUB repair fixture. Literal path: ../images/missing.png</p><link rel="stylesheet" href="../styles/book.css"/><p><a href="chapter2.xhtml#section-target">Jump to section</a></p><a id="noteref-1" epub:type="noteref" href="#fn-1">1</a><aside id="fn-1" epub:type="footnote"><a href="#noteref-1" epub:type="backlink">↩</a></aside><a id="noteref-2" epub:type="noteref" href="#fn-2">2</a><aside id="fn-2" epub:type="footnote"><a href="#wrong-ref" epub:type="backlink">↩</a></aside><aside id="orphan" epub:type="footnote">Orphan note</aside><img src="wide.png" alt="wide"/><img src=" ../images/missing.png " alt="spaced"/><img src="../images/missing.png" srcset="data:image/png;base64,AAAA 1x, ../images/missing.png 2x"/><img src="../images/ambiguous.png"/></body></html>'''
    entries = [
        ("mimetype", "application/epub+zip"),
        ("META-INF/container.xml", '''<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'''),
        ("OEBPS/content.opf", opf),
        ("OEBPS/text/chapter.xhtml", chapter),
        ("OEBPS/text/chapter2.xhtml", '''<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><h1>Second chapter</h1><h2 id="section-target">Section target</h2><p>Second chapter body.</p><img src="wide.png" alt="wide2"/></body></html>'''),
        ("OEBPS/text/wide.png", png_rgb(800, 400)),
        ("OEBPS/styles/book.css", b'@import "../missing/theme.css";\nbody { background: url("../images/missing.png"); }'),
        ("OEBPS/assets/theme.css", b"body { color: black; }"),
        ("OEBPS/nav.xhtml", '''<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><body><nav epub:type="landmarks"><ol><li><a href="text/chapter.xhtml">Start of book</a></li></ol></nav><nav epub:type="page-list"><ol><li><a href="text/chapter.xhtml#page1">Page 1</a></li></ol></nav></body></html>'''),
        ("OEBPS/toc.ncx", '''<?xml version="1.0"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/"><navMap><navPoint id="chapter" playOrder="1"><navLabel><text>NCX editorial label</text></navLabel><content src="text/chapter.xhtml"/><navPoint id="chapter2" playOrder="2"><navLabel><text>NCX second chapter</text></navLabel><content src="text/chapter2.xhtml#section-target"/></navPoint></navPoint></navMap></ncx>'''),
        ("OEBPS/assets/missing.png", bytes([137, 80, 78, 71, 13, 10, 26, 10])),
        ("OEBPS/assets/one/ambiguous.png", bytes([1, 2, 3])),
        ("OEBPS/assets/two/ambiguous.png", bytes([4, 5, 6])),
    ]
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for name, value in entries[1:]:
            archive.writestr(name, value, compress_type=zipfile.ZIP_STORED)




def cross_spine_notes(*, wrong_backlink: bool = False) -> bytes:
    """Two documents deliberately reuse IDs; links cross document boundaries."""
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip")
        archive.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        archive.writestr("OEBPS/package.opf", '<package xmlns="http://www.idpf.org/2007/opf" version="3.0"><manifest><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/><item id="b" href="b.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/><itemref idref="b"/></spine></package>')
        for name, other in [("a", "b"), ("b", "a")]:
            back = name if wrong_backlink and name == "b" else other
            archive.writestr(
                f"OEBPS/{name}.xhtml",
                f'<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"><body>'
                f'<h2 id="heading">Heading</h2><p><span id="inline">Target</span>'
                f'<a href="{other}.xhtml">Chapter</a><a href="{other}.xhtml#heading">Heading</a>'
                f'<a href="{other}.xhtml#inline">Inline</a></p>'
                f'<a id="ref" epub:type="noteref" href="{other}.xhtml#note">1</a>'
                f'<aside id="note" epub:type="footnote"><a epub:type="backlink" href="{back}.xhtml#ref">Back</a></aside>'
                '</body></html>',
            )
    return output.getvalue()


def make_eocd_comment_epub(path: Path, source: Path) -> None:
    """Place an EOCD signature-shaped record inside a valid ZIP comment."""
    fake_eocd = struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, 0, 0, 0, 0, 0)
    data = bytearray(source.read_bytes())
    eocd = data.rfind(b"PK\x05\x06")
    if eocd < 0:
        raise ValueError("Source ZIP has no end-of-central-directory record")
    comment = b"embedded signature:" + fake_eocd + b"tail"
    data[eocd + 20:eocd + 22] = struct.pack("<H", len(comment))
    data.extend(comment)
    path.write_bytes(data)


def make_trailing_data_epub(path: Path, source: Path) -> None:
    """Append bytes after a valid ZIP end-of-central-directory record."""
    path.write_bytes(source.read_bytes() + b"\x00trailing-data")



def make_malformed_extra_epub(path: Path, source: Path) -> None:
    """Create an EPUB whose central and local ZIP extra fields are truncated."""
    with zipfile.ZipFile(source) as original, zipfile.ZipFile(path, "w") as output:
        for member in original.infolist():
            info = zipfile.ZipInfo(member.filename)
            info.compress_type = member.compress_type
            if member.filename == "OEBPS/content.opf":
                # Header declares five data bytes but contains only one.
                info.extra = b"\x34\x12\x05\x00\xff"
            output.writestr(info, original.read(member.filename))



def make_odt(path: Path) -> None:
    content = '''<?xml version="1.0" encoding="UTF-8"?>
    <office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
      xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
      xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
      xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
      xmlns:xlink="http://www.w3.org/1999/xlink" office:version="1.2">
      <office:automatic-styles>
       <style:style style:name="ODTBold" style:family="text"><style:text-properties fo:font-weight="bold"/></style:style>
       <style:style style:name="ODTBoldItalic" style:family="text" style:parent-style-name="ODTBold"><style:text-properties fo:font-style="italic"/></style:style>
       <style:style style:name="ODTStrikeSuper" style:family="text"><style:text-properties style:text-line-through-style="solid" style:text-position="super 58%"/></style:style>
      </office:automatic-styles>
      <office:body><office:text><text:h text:outline-level="1">ODT fixture</text:h>
      <text:p>ODT local conversion paragraph.</text:p>
      <text:p>ODT rich <text:span text:style-name="ODTBoldItalic">bold italic inline</text:span> and <text:span text:style-name="ODTStrikeSuper">strike superscript</text:span>.</text:p>
      <text:p><text:a xlink:href="#odt_target">Jump to ODT bookmark</text:a></text:p>
      <text:p><text:bookmark-start text:name="odt_target"/>ODT bookmark target<text:bookmark-end text:name="odt_target"/></text:p>
      </office:text></office:body></office:document-content>'''
    styles = '''<?xml version="1.0"?><office:document-styles xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" office:version="1.2"><office:styles/></office:document-styles>'''
    meta = '''<?xml version="1.0"?><office:document-meta xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:dc="http://purl.org/dc/elements/1.1/" office:version="1.2"><office:meta><dc:title>ODT fixture</dc:title><dc:language>en</dc:language></office:meta></office:document-meta>'''
    manifest = '''<?xml version="1.0"?><manifest:manifest xmlns:manifest="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0" manifest:version="1.2"><manifest:file-entry manifest:full-path="/" manifest:media-type="application/vnd.oasis.opendocument.text"/><manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/><manifest:file-entry manifest:full-path="styles.xml" manifest:media-type="text/xml"/><manifest:file-entry manifest:full-path="meta.xml" manifest:media-type="text/xml"/></manifest:manifest>'''
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("mimetype", "application/vnd.oasis.opendocument.text", compress_type=zipfile.ZIP_STORED)
        archive.writestr("content.xml", content)
        archive.writestr("styles.xml", styles)
        archive.writestr("meta.xml", meta)
        archive.writestr("META-INF/manifest.xml", manifest)


def make_docx(path: Path) -> None:
    document = '''<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>DOCX fixture</w:t></w:r></w:p><w:p><w:r><w:t>DOCX local conversion paragraph. </w:t><w:footnoteReference w:id="7"/><w:t> and repeated </w:t><w:footnoteReference w:id="7"/><w:t> plus endnote </w:t><w:endnoteReference w:id="3"/></w:r></w:p><w:p><w:hyperlink w:anchor="docx_target"><w:r><w:t>Jump to bookmark</w:t></w:r></w:hyperlink></w:p><w:p><w:bookmarkStart w:id="0" w:name="docx_target"/><w:r><w:t>DOCX bookmark target.</w:t></w:r><w:bookmarkEnd w:id="0"/></w:p></w:body></w:document>'''
    styles = '''<?xml version="1.0"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/></w:style></w:styles>'''
    rels = '''<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rIdNotes1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes" Target="footnotes.xml"/><Relationship Id="rIdNotes2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/endnotes" Target="endnotes.xml"/></Relationships>'''
    core = '''<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>DOCX fixture</dc:title></cp:coreProperties>'''
    types = '''<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/footnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"/><Override PartName="/word/endnotes.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.endnotes+xml"/></Types>'''
    root_rels = '''<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'''
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", types)
        archive.writestr("_rels/.rels", root_rels)
        archive.writestr("word/document.xml", document)
        archive.writestr("word/styles.xml", styles)
        archive.writestr("word/_rels/document.xml.rels", rels)
        archive.writestr("word/footnotes.xml", '''<?xml version="1.0"?><w:footnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:footnote><w:footnote w:id="7"><w:p><w:r><w:t>Browser footnote body.</w:t></w:r></w:p></w:footnote></w:footnotes>''')
        archive.writestr("word/endnotes.xml", '''<?xml version="1.0"?><w:endnotes xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:endnote w:id="3"><w:p><w:r><w:t>Browser endnote body.</w:t></w:r></w:p></w:endnote></w:endnotes>''')
        archive.writestr("docProps/core.xml", core)


def make_mobi(path: Path) -> None:
    """Build an independent minimal uncompressed MOBI6 fixture."""
    import struct

    title = b"Synthetic MOBI6 fixture"
    markup = b'<html><head><meta charset="utf-8"/></head><body><h1>MOBI fixture</h1><p>Synthetic MOBI6 import fixture.</p></body></html>'
    palm = bytearray(16)
    struct.pack_into(">H", palm, 0, 1)
    struct.pack_into(">I", palm, 4, len(markup))
    struct.pack_into(">H", palm, 8, 1)
    struct.pack_into(">H", palm, 10, 4096)
    mobi = bytearray(232)
    mobi[:4] = b"MOBI"
    struct.pack_into(">I", mobi, 4, len(mobi))
    struct.pack_into(">I", mobi, 8, 2)
    struct.pack_into(">I", mobi, 12, 65001)
    struct.pack_into(">I", mobi, 20, 6)
    struct.pack_into(">I", mobi, 0x44, 16 + len(mobi))
    struct.pack_into(">I", mobi, 0x48, len(title))
    struct.pack_into(">I", mobi, 0x5C, 0xFFFFFFFF)
    records = [bytes(palm + mobi + title), markup]
    header = bytearray(78)
    header[:len(title)] = title
    header[60:68] = b"BOOKMOBI"
    struct.pack_into(">I", header, 68, 1)
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray(len(records) * 8)
    offset = 78 + len(table)
    for index, record in enumerate(records):
        struct.pack_into(">I", table, index * 8, offset)
        table[index * 8 + 5:index * 8 + 8] = index.to_bytes(3, "big")
        offset += len(record)
    path.write_bytes(bytes(header + table) + b"".join(records))


def kf8_varlen(value: int) -> bytes:
    parts = [value & 0x7F]
    value >>= 7
    while value:
        parts.append(value & 0x7F)
        value >>= 7
    parts.reverse()
    parts[-1] |= 0x80
    return bytes(parts)


def kf8_index(tag_rows, entry_name, control, values):
    tagx = b"TAGX" + struct.pack(">II", 12 + 4 * len(tag_rows), 1) + b"".join(bytes(row) for row in tag_rows)
    first = bytearray(56)
    first[:4] = b"INDX"
    struct.pack_into(">I", first, 4, 56)
    struct.pack_into(">I", first, 24, 1)
    entry = bytes([len(entry_name)]) + entry_name.encode("ascii") + bytes([control]) + b"".join(kf8_varlen(v) for v in values)
    entry_record = bytearray(56 + len(entry) + 6)
    entry_record[:4] = b"INDX"
    struct.pack_into(">I", entry_record, 20, 56 + len(entry))
    struct.pack_into(">I", entry_record, 24, 1)
    entry_record[56:56 + len(entry)] = entry
    idxt = 56 + len(entry)
    entry_record[idxt:idxt + 4] = b"IDXT"
    struct.pack_into(">H", entry_record, idxt + 4, 56)
    return bytes(first) + tagx, bytes(entry_record)


def make_huff_mobi(path: Path) -> None:
    """Create a minimal HUFF/CDIC-compressed MOBI6 fixture."""
    huff = bytearray(1304)
    huff[:4] = b"HUFF"
    struct.pack_into(">I", huff, 8, 24)
    struct.pack_into(">I", huff, 12, 1048)
    for first in range(256):
        struct.pack_into(">I", huff, 24 + first * 4, (first << 8) | 0x80 | 8)
    cdic = bytearray(21)
    cdic[:4] = b"CDIC"
    struct.pack_into(">I", cdic, 4, len(cdic))
    struct.pack_into(">I", cdic, 8, 1)
    struct.pack_into(">I", cdic, 12, 0)
    struct.pack_into(">H", cdic, 16, 2)
    struct.pack_into(">H", cdic, 18, 0x8001)
    cdic[20] = ord("A")
    palm = bytearray(16)
    struct.pack_into(">H", palm, 0, 17480)
    struct.pack_into(">I", palm, 4, 1)
    struct.pack_into(">H", palm, 8, 1)
    struct.pack_into(">H", palm, 10, 4096)
    mobi = bytearray(232)
    mobi[:4] = b"MOBI"
    struct.pack_into(">I", mobi, 4, len(mobi))
    struct.pack_into(">I", mobi, 8, 2)
    struct.pack_into(">I", mobi, 12, 65001)
    struct.pack_into(">I", mobi, 20, 6)
    struct.pack_into(">I", mobi, 0x5C, 0xFFFFFFFF)
    struct.pack_into(">I", mobi, 96, 2)
    struct.pack_into(">I", mobi, 100, 2)
    records = [bytes(palm + mobi), b"\x00", bytes(huff), bytes(cdic)]
    header = bytearray(78)
    header[60:68] = b"BOOKMOBI"
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray()
    offset = 78 + len(records) * 8
    for index, record in enumerate(records):
        table.extend(struct.pack(">I", offset) + bytes(3) + bytes([index]))
        offset += len(record)
    path.write_bytes(bytes(header) + bytes(table) + b"".join(records))


def make_kf8(path: Path) -> None:
    """Create a small independent KF8 skeleton/fragment/image fixture."""
    import struct
    skeleton = b'<html><body><p></p><img src="kindle:embed:0001"/></body></html>'
    fragment = b"KF8 native"
    insert_at = skeleton.index(b"</p>")
    raw_flow = skeleton + fragment
    fdst = bytearray(20)
    fdst[:4] = b"FDST"
    struct.pack_into(">I", fdst, 4, len(fdst))
    struct.pack_into(">I", fdst, 8, 1)
    struct.pack_into(">II", fdst, 12, 0, len(raw_flow))
    skel_tags = [(1, 1, 1, 0), (6, 2, 2, 0), (0, 0, 0, 1)]
    skel_first, skel_entry = kf8_index(skel_tags, "0", 0x03, [1, 0, len(skeleton)])
    frag_tags = [(2, 1, 1, 0), (3, 1, 2, 0), (4, 1, 4, 0), (6, 2, 8, 0), (0, 0, 0, 1)]
    frag_first, frag_entry = kf8_index(frag_tags, str(insert_at), 0x0F, [0, 0, 0, 0, len(fragment)])
    palm = bytearray(16)
    struct.pack_into(">H", palm, 0, 1)
    struct.pack_into(">I", palm, 4, len(raw_flow))
    struct.pack_into(">H", palm, 8, 1)
    struct.pack_into(">H", palm, 10, 4096)
    mobi = bytearray(248)
    mobi[:4] = b"MOBI"
    struct.pack_into(">I", mobi, 4, 248)
    struct.pack_into(">I", mobi, 8, 248)
    struct.pack_into(">I", mobi, 12, 65001)
    struct.pack_into(">I", mobi, 20, 8)
    struct.pack_into(">I", mobi, 176, 2)
    struct.pack_into(">I", mobi, 228, 8)
    struct.pack_into(">I", mobi, 232, 5)
    struct.pack_into(">I", mobi, 236, 3)
    struct.pack_into(">I", mobi, 92, 7)
    rec0 = bytes(palm + mobi)
    image = bytes([0x89]) + b"PNG\r\n\x1a\n" + b"KF8_IMAGE"
    ncx_tags = [(3, 1, 1, 0), (4, 1, 2, 0), (6, 2, 4, 0), (0, 0, 0, 1)]
    ncx_first, ncx_entry = kf8_index(ncx_tags, "0", 0x07, [0, 0, 0, 0])
    ncx_first = bytearray(ncx_first)
    struct.pack_into(">I", ncx_first, 52, 1)  # One CNCX label record.
    records = [rec0, raw_flow, bytes(fdst), skel_first, skel_entry, frag_first, frag_entry, image, ncx_first, ncx_entry, kf8_varlen(11) + b"Chapter One"]
    header = bytearray(78)
    header[60:68] = b"BOOKMOBI"
    struct.pack_into(">H", header, 76, len(records))
    table = bytearray()
    offset = 78 + len(records) * 8
    for index, record in enumerate(records):
        table.extend(struct.pack(">I", offset) + bytes(3) + bytes([index]))
        offset += len(record)
    path.write_bytes(bytes(header) + bytes(table) + b"".join(records))


def make_cover_epub(path: Path) -> None:
    """Build a minimal EPUB3 package with a manifest-declared cover image."""
    container = b'<?xml version="1.0"?><container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'
    opf = b'<?xml version="1.0"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="uid"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="uid">urn:uuid:cover-fixture</dc:identifier><dc:title>Cover metadata fixture</dc:title><dc:language>en</dc:language><dc:creator id="author">Legacy author</dc:creator><meta refines="#author" property="role">aut</meta><dc:rights>Unrelated rights note</dc:rights></metadata><manifest><item id="cover" href="images/cover.png" media-type="image/png" properties="cover-image"/><item id="chapter" href="text/chapter.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="chapter"/></spine></package>'
    chapter = b'<?xml version="1.0"?><html xmlns="http://www.w3.org/1999/xhtml"><body><p>Cover metadata extraction.</p></body></html>'
    image = png_rgb(80, 60)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        archive.writestr("META-INF/container.xml", container)
        archive.writestr("OEBPS/content.opf", opf)
        archive.writestr("OEBPS/text/chapter.xhtml", chapter)
        archive.writestr("OEBPS/images/cover.png", image)


def test_github_pages_local_conversion_and_epub_repair(tmp_path: Path):
    """Prove conversion/audit/repair run in the browser without an API server."""
    import urllib.request
    from reportlab.pdfgen import canvas as pdf_canvas

    if sync_playwright is None:
        pytest.skip("Install the optional browser-test extra to run Playwright integration tests")
    chromium_path = os.environ.get("CHROMIUM_PATH")
    if chromium_path is None and Path("/usr/bin/chromium").exists():
        chromium_path = "/usr/bin/chromium"

    fixture = tmp_path / "integration.epub"
    make_epub(fixture)
    malformed_extra_fixture = tmp_path / "malformed-extra.epub"
    make_malformed_extra_epub(malformed_extra_fixture, fixture)
    eocd_comment_fixture = tmp_path / "eocd-comment.epub"
    make_eocd_comment_epub(eocd_comment_fixture, fixture)
    trailing_data_fixture = tmp_path / "trailing-data.epub"
    make_trailing_data_epub(trailing_data_fixture, fixture)
    cleanup_html = tmp_path / "cleanup.html"
    cleanup_html.write_text("<html><body><h1>Cleanup fixture</h1><p><span></span>Text survives.</p></body></html>", encoding="utf-8")
    text_file = tmp_path / "ordinary.txt"
    text_file.write_text("A regular text file.\n\nSecond paragraph.", encoding="utf-8")
    split_html = tmp_path / "heading-split.html"
    split_html.write_text(
        "<html><body><h1>First chapter</h1><p>First body.</p>"
        "<h1>Second chapter</h1><p>Second body.</p></body></html>",
        encoding="utf-8",
    )
    long_structure_html = tmp_path / "long-structure.html"
    long_structure_html.write_text(
        "<html><body><section><p>" + ("alpha " * 3500) + "</p>"
        "<h2>Section B</h2><p>" + ("beta " * 3500) + "</p>"
        "<h2>Section C</h2><p>" + ("gamma " * 3500) + "</p>"
        "</section></body></html>",
        encoding="utf-8",
    )
    other_text_file = tmp_path / "replacement.txt"
    other_text_file.write_text("Replacement selection.", encoding="utf-8")
    mobi_fixture = tmp_path / "synthetic.mobi"
    make_mobi(mobi_fixture)
    azw_fixture = tmp_path / "synthetic.azw"
    make_mobi(azw_fixture)
    azw3_fixture = tmp_path / "synthetic.azw3"
    make_kf8(azw3_fixture)
    azw8_fixture = tmp_path / "synthetic.azw8"
    make_kf8(azw8_fixture)
    huff_mobi_fixture = tmp_path / "huff.mobi"
    make_huff_mobi(huff_mobi_fixture)
    pdf_file = tmp_path / "selectable-text.pdf"
    pdf_canvas_file = pdf_canvas.Canvas(str(pdf_file))
    pdf_canvas_file.drawString(72, 720, "PDF selectable text fixture.")
    pdf_canvas_file.save()
    markdown_file = tmp_path / "formatting.md"
    markdown_file.write_text("""# Markdown title

A **bold** and *italic* [link](https://example.com).

- first
- second
""", encoding="utf-8")
    nested_inline_html = tmp_path / "nested-inline.html"
    nested_inline_html.write_text('<html><body><p><strong>bold <em>nested italic</em> and <del>nested strike</del></strong></p></body></html>', encoding="utf-8")
    options_html = tmp_path / "preservation-options.html"
    options_html.write_text('<h1>Options</h1><p style="color:red">Styled text.</p><p><a href="#target">Internal</a> <a href="https://example.com">External</a></p><p id="target">Target.</p>', encoding="utf-8")
    rtf_html = tmp_path / "browser-rtf.html"
    rtf_html.write_text(
        '<html><head><title>Browser RTF — Привет</title><meta name="author" content="Browser Author"/></head><body>'
        '<h1>RTF heading</h1><p><strong>Bold text</strong> and <em>italic text</em>. '
        '<a href="https://example.com/reader?q=1">External link</a> '
        '<a href="mailto:reader@example.com">Email link</a> '
        '<a href="#local-target">Internal link</a> '
        '<a href="javascript:alert(1)">Unsafe link</a> '
        '<a href="ftp://example.com/book">FTP link</a> '
        '<a href="file:///etc/passwd">File link</a> '
        '<a href="//evil.example/path">Protocol-relative link</a> '
        '<a href="https://user:pass@example.com/private">Credential URL</a> '
        '<a href="https://example.com/%ZZ">Malformed URL</a>.</p>'
        '<ol start="3"><li>Third item</li><li>Fourth item</li></ol>'
        '<p><img src="missing.png" alt="Cover placeholder"/></p>'
        '</body></html>',
        encoding="utf-8",
    )
    table_structure_html = tmp_path / "table-structure.html"
    table_structure_html.write_text('<html><body><table><tr><th><p>Header cell</p></th><td><p>First paragraph</p><p>Second paragraph</p></td></tr></table></body></html>', encoding="utf-8")
    docx_file = tmp_path / "docx-fixture.docx"
    make_docx(docx_file)
    odt_file = tmp_path / "odt-fixture.odt"
    make_odt(odt_file)
    fb2_image = tmp_path / "image-book.fb2"
    fb2_image.write_text('<?xml version="1.0"?><FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" xmlns:l="http://www.w3.org/1999/xlink"><description><title-info><coverpage><image l:href="#cover"/></coverpage><book-title>Image fixture</book-title><lang>en</lang></title-info></description><body><section><title><p>Chapter</p></title><p>Image follows <image l:href="#cover"/></p></section></body><binary id="cover" content-type="image/png">iVBORw0KGgo=</binary></FictionBook>', encoding="utf-8")
    cover_epub_fixture = tmp_path / "cover-meta.epub"
    make_cover_epub(cover_epub_fixture)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [os.environ.get("PYTHON", "python"), "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(WEB)],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("Static test server exited before becoming ready.")
            try:
                with urllib.request.urlopen(base_url, timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Static test server did not become ready.")

        with sync_playwright() as playwright:
            options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
            if chromium_path:
                options["executable_path"] = chromium_path
            browser = playwright.chromium.launch(**options)
            try:
                page = browser.new_page(accept_downloads=True)
                page.set_viewport_size({"width": 375, "height": 812})
                errors: list[str] = []
                api_requests: list[str] = []
                external_requests: list[str] = []
                page.on("request", lambda request: api_requests.append(request.url) if "/api/" in request.url else None)
                page.on(
                    "request",
                    lambda request: external_requests.append(request.url)
                    if request.url.startswith(("http://", "https://"))
                    and request.url != base_url
                    and not request.url.startswith(base_url + "/")
                    else None,
                )
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("requestfailed", lambda request: errors.append(f"Request failed: {request.url} ({request.failure})"))
                page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
                # GitHub Pages has no API route. Return an explicit unavailable status
                # for capability detection so the browser does not log an expected 404.
                page.route(
                    "**/api/health",
                    lambda route: route.fulfill(
                        status=200,
                        content_type="application/json",
                        body='{"status":"unavailable"}',
                    ),
                )
                page.goto(base_url, wait_until="networkidle")
                try:
                    page.wait_for_function("document.querySelector('#api-status').textContent.includes('ready')")
                except Exception as error:
                    pytest.fail(f"Browser did not initialize: {error}; browser errors: {errors}")
                for wrong in (False, True):
                    encoded = base64.b64encode(cross_spine_notes(wrong_backlink=wrong)).decode()
                    navigation = page.evaluate("""async data => {
                        const {auditEpub} = await import(new URL('local-converter.js', location.href).href);
                        const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0));
                        return (await auditEpub(new File([bytes], 'notes.epub'))).navigation;
                    }""", encoded)
                    assert navigation["footnotes"] == 2
                    assert navigation["note_backlinks"] == 2
                    assert not navigation["duplicate_ids"]
                    assert bool(navigation["missing_backlinks"]) == wrong
                    assert bool(navigation["broken_backlinks"]) == wrong
                    assert bool(navigation["issues"]) == wrong
                # XHTML export must serialize HTML void elements, entities and EPUB attributes as XML.
                encoded = base64.b64encode(cross_spine_notes()).decode()
                roundtrip = page.evaluate("""async data => {
                    const {auditEpub, convertBook} = await import(new URL('local-converter.js', location.href).href);
                    const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0));
                    const input = new File([bytes], 'notes.epub');
                    const results = [];
                    for (const format of ['epub3', 'fb2', 'fb3zip']) {
                        const output = await convertBook(input, format, {});
                        const epub = format === 'epub3' ? output :
                            await convertBook(new File([output.blob], output.filename), 'epub3', {});
                        const epubFile = new File([epub.blob], epub.filename);
                        if (format !== 'epub3') {
                            const html = await convertBook(epubFile, 'html', {});
                            const doc = new DOMParser().parseFromString(await html.blob.text(), 'text/html');
                            const links = [...doc.querySelectorAll('a[href^="chapter"]')];
                            if (links.length < 6) throw Error('Cross-document links were lost: ' + links.length);
                        }
                        results.push((await auditEpub(epubFile)).navigation);
                    }
                    return results;
                }""", encoded)
                for navigation in roundtrip:
                    assert navigation["footnotes"] == 2
                    assert navigation["note_backlinks"] == 2
                    assert not navigation["issues"]
                # Browser FictionBook output must also be readable by the native engine.
                from einkxt_book_converter.engine.native import import_native_book
                from einkxt_book_converter.engine.footnote_semantics import inspect_footnotes
                from einkxt_book_converter.engine.scoped_links import audit_scoped_links
                for format in ("fb2", "fb3zip"):
                    encoded_output = page.evaluate("""async ({data, format}) => {
                        const {convertBook} = await import(new URL('local-converter.js', location.href).href);
                        const input = new File([Uint8Array.from(atob(data), c => c.charCodeAt(0))], 'notes.epub');
                        const output = await convertBook(input, format, {});
                        const bytes = new Uint8Array(await output.blob.arrayBuffer());
                        let text = '';
                        for (let i = 0; i < bytes.length; i += 8192) text += String.fromCharCode(...bytes.slice(i, i + 8192));
                        return btoa(text);
                    }""", {"data": encoded, "format": format})
                    path = tmp_path / ("browser-notes.fb2" if format == "fb2" else "browser-notes.fb3.zip")
                    path.write_bytes(base64.b64decode(encoded_output))
                    book = import_native_book(path)
                    notes = inspect_footnotes(book)
                    assert len(notes.note_ids) == 2
                    assert len(notes.noteref_ids) == 2
                    assert not notes.notes_without_backlinks
                    assert not notes.noterefs_without_targets
                    assert not audit_scoped_links(book).missing
                page.evaluate("""async () => {
                    const {auditEpub, convertBook} = await import(new URL('local-converter.js', location.href).href);
                    const input = new File(['<html><body><p>First<br>Second&nbsp;line</p></body></html>'], 'book.html');
                    const output = await convertBook(input, 'epub3', {});
                    await auditEpub(new File([output.blob], output.filename));
                }""")
                page.locator("details.settings > summary").click()
                # Settings are grouped in collapsible sections; expand the
                # available groups before exercising their individual controls.
                for group in page.locator("details.setting-group:visible").all():
                    group.locator("summary").click()
                assert page.locator("#image-dither").is_disabled()
                page.locator("#gray").check()
                page.locator("#image-gray-levels").select_option("4")
                page.locator("#image-dither").select_option("floyd-steinberg")
                dither_levels = page.evaluate("""async () => {
                    const { optimizeBrowserImage } = await import(new URL('local-converter.js', location.href).href);
                    const canvas = document.createElement('canvas');
                    canvas.width = 64; canvas.height = 32;
                    const context = canvas.getContext('2d');
                    const pixels = context.createImageData(64, 32);
                    for (let y = 0; y < 32; y++) for (let x = 0; x < 64; x++) {
                        const offset = (y * 64 + x) * 4, value = x * 4;
                        pixels.data[offset] = pixels.data[offset + 1] = pixels.data[offset + 2] = value;
                        pixels.data[offset + 3] = 255;
                    }
                    context.putImageData(pixels, 0, 0);
                    const source = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
                    const input = new Uint8Array(await source.arrayBuffer());
                    async function readLevels(options) {
                        const converted = await optimizeBrowserImage(input, 'image/png', options);
                        const bitmap = await createImageBitmap(new Blob([converted.data], { type: converted.media }));
                        context.drawImage(bitmap, 0, 0);
                        bitmap.close();
                        const data = context.getImageData(0, 0, canvas.width, canvas.height).data;
                        const levels = new Set();
                        for (let i = 0; i < data.length; i += 4) levels.add(data[i]);
                        return Array.from(levels).sort((a, b) => a - b);
                    }
                    const legacy = await readLevels({ image_grayscale: true, atkinson_dither: true });
                    const explicit = await readLevels({
                        image_grayscale: true,
                        image_gray_levels: Number(document.querySelector('#image-gray-levels').value),
                        image_dither: document.querySelector('#image-dither').value,
                        image_brightness: 1.15,
                        image_whiten_background: 50
                    });
                    return { legacy, explicit };
                }""")
                assert dither_levels["explicit"] == [0, 85, 170, 255]
                assert dither_levels["legacy"] == list(range(0, 256, 17))
                page.locator("#image-gray-levels").select_option("256")
                assert page.locator("#image-dither").is_disabled()
                page.locator("#gray").uncheck()
                assert page.locator("#image-dither").is_disabled()
                page.locator("#image-preset").select_option("engraving")
                page.locator("#profile").select_option("xteink_x3")
                assert page.locator("#image-preset").input_value() == "engraving"
                assert page.locator("#profile").input_value() == "xteink_x3"
                assert page.locator("#image-gray-levels").input_value() == "2"
                assert page.locator("#image-dither").input_value() == "floyd-steinberg"
                assert page.locator("#image-contrast").input_value() == "1.15"
                assert page.locator("#max-side").input_value() == "792"
                page.locator("#image-preset").select_option("original")
                assert not page.locator("#optimize").is_checked()
                page.locator("#reset-settings").click()
                page.locator("details.settings > summary").click()
                page.locator("#files").set_input_files({"name": "unsupported.kfx", "mimeType": "application/octet-stream", "buffer": b"not a KFX fixture"})
                assert page.locator("#convert-books").is_disabled()
                assert ".kfx" not in (page.locator("#files").get_attribute("accept") or "")
                assert page.locator('#output-format option[value="kfx"]').is_disabled()
                page.locator("#files").set_input_files(str(text_file))
                assert not page.locator("#convert-books").is_disabled()
                page.locator("details.settings > summary").click()
                assert not page.locator("#cleanup").is_disabled()
                assert not page.locator("#output-compression").is_disabled()

                # Browser-local cleanup mirrors the native cleaner's safe removal
                # of empty attribute-free inline span/style nodes only.
                page.locator("#output-format").select_option("epub3")
                page.locator("#cleanup").check()
                page.locator("#files").set_input_files(str(cleanup_html))
                cleaned_bytes = capture_local_download(page)
                with zipfile.ZipFile(io.BytesIO(cleaned_bytes)) as archive:
                    cleaned_chapter = archive.read("OEBPS/text/chapter0.xhtml").decode("utf-8")
                    assert "<span></span>" not in cleaned_chapter
                    assert "Text survives." in cleaned_chapter

                page.locator("#cleanup").uncheck()
                uncleaned_bytes = capture_local_download(page)
                with zipfile.ZipFile(io.BytesIO(uncleaned_bytes)) as archive:
                    uncleaned_chapter = archive.read("OEBPS/text/chapter0.xhtml").decode("utf-8")
                    assert "<span></span>" in uncleaned_chapter

                # Fast mode stores text ZIP members; maximum mode deflates every
                # eligible member when the browser CompressionStream is available.
                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-compression").select_option("fast")
                fast_bytes = capture_local_download(page)
                with zipfile.ZipFile(io.BytesIO(fast_bytes)) as archive:
                    assert archive.getinfo("OEBPS/content.opf").compress_type == zipfile.ZIP_STORED
                page.locator("#output-compression").select_option("maximum")
                maximum_bytes = capture_local_download(page)
                with zipfile.ZipFile(io.BytesIO(maximum_bytes)) as archive:
                    assert archive.getinfo("OEBPS/content.opf").compress_type == zipfile.ZIP_DEFLATED

                page.locator("#cleanup").check()
                page.locator("#output-compression").select_option("standard")

                page.locator("#files").set_input_files(str(markdown_file))
                page.locator("#preview-split").click()
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Chapter split preview')")
                assert "Chapters:" in page.locator("#convert-report").inner_text()
                page.locator("#files").set_input_files(str(text_file))
                page.locator("#preview-split").click()
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Structure warnings:')")
                structure_report = page.locator("#convert-report").inner_text()
                assert "Top-level headings: 0" in structure_report
                assert "Structure nodes: 2" in structure_report
                assert "missing-heading" in structure_report
                assert "Chapter outline:" in structure_report
                page.locator("#files").set_input_files(str(long_structure_html))
                page.locator("#preview-split").click()
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Long-section split proposals:')")
                long_structure_report = page.locator("#convert-report").inner_text()
                assert "Section B" in long_structure_report
                assert "Section C" in long_structure_report
                page.evaluate("""() => {
                    const control = document.querySelector('#split-enabled');
                    control.checked = true;
                    control.dispatchEvent(new Event('change', { bubbles: true }));
                }""")
                page.locator("#files").set_input_files(str(split_html))
                split_bytes = capture_local_download(page)
                with zipfile.ZipFile(io.BytesIO(split_bytes)) as archive:
                    opf = archive.read("OEBPS/content.opf").decode("utf-8")
                    assert "chapter0.xhtml" in opf and "chapter1.xhtml" in opf
                page.evaluate("""() => {
                    const control = document.querySelector('#split-enabled');
                    control.checked = false;
                    control.dispatchEvent(new Event('change', { bubbles: true }));
                }""")
                page.locator("#files").set_input_files(str(text_file))
                # Switching from a reader profile back to Universal must restore
                # every generic image default rather than retaining reader values.
                page.locator("#profile").select_option("x4")
                assert page.locator("#max-side").input_value() == "800"
                assert page.locator("#quality").input_value() == "88"
                assert page.locator("#optimize").is_checked()
                page.locator("#profile").select_option("generic")
                assert page.locator("#max-side").input_value() == "1200"
                assert page.locator("#quality").input_value() == "84"
                assert not page.locator("#optimize").is_checked()
                assert not page.locator("#gray").is_checked()
                assert page.locator("#preserve-metadata").is_checked()
                assert page.locator("#preserve-styles").is_checked()
                assert page.locator("#preserve-links").is_checked()
                assert page.locator("#preserve-footnotes").is_checked()
                assert page.locator("#preserve-cover").is_checked()
                assert not page.locator("#embed-fonts").is_checked()
                assert page.locator("#rebuild-toc").is_checked()
                page.locator("details.settings > summary").click()
                # A new picker selection replaces the previous batch; rows can be
                # removed individually and the FileList used for conversion stays in sync.
                with page.expect_file_chooser() as chooser_info:
                    page.locator("#dropzone").click()
                chooser_info.value.set_files(str(text_file))
                assert page.locator("#filelist .file-item").count() == 1
                with page.expect_file_chooser() as replacement_chooser:
                    page.locator("#dropzone").click()
                replacement_chooser.value.set_files(str(other_text_file))
                assert page.locator("#filelist .file-item span").all_inner_texts() == ["replacement.txt"]
                assert page.locator("#files").evaluate("(e) => e.files.length") == 1
                page.locator("#files").set_input_files([str(text_file), str(other_text_file)])
                assert page.locator("#filelist .file-item").count() == 2
                page.locator("#filelist .file-remove").first.click()
                assert page.locator("#filelist .file-item span").all_inner_texts() == ["replacement.txt"]
                assert page.locator("#files").evaluate("(e) => e.files.length") == 1
                assert page.locator("#filelist .file-remove").evaluate("(e) => document.activeElement === e")
                page.locator("#filelist .file-remove").click()
                assert page.locator("#filelist .file-item").count() == 0
                assert page.locator("#files").evaluate("(e) => e.files.length") == 0
                assert page.locator("#dropzone").evaluate("(e) => document.activeElement === e")
                assert page.locator("#convert-books").is_disabled()
                with page.expect_file_chooser() as reselect_chooser:
                    page.locator("#dropzone").click()
                reselect_chooser.value.set_files(str(text_file))
                assert page.locator("#filelist .file-item span").all_inner_texts() == ["ordinary.txt"]
                assert page.locator("#files").evaluate("(e) => e.files.length") == 1
                assert page.locator("#epub-tools").is_hidden()
                page.locator("#files").set_input_files(str(malformed_extra_fixture))
                assert page.locator("#epub-tools").is_visible()
                assert page.locator("#audit-epub").is_enabled()
                page.locator("#audit-epub").click()
                page.wait_for_function("document.querySelector('#audit-report').textContent.includes('EPUB audit failed')")
                assert "Malformed ZIP extra field" in page.locator("#audit-report").inner_text()
                page.locator("#files").set_input_files(str(eocd_comment_fixture))
                page.locator("#audit-epub").click()
                page.wait_for_function("""() => {
                    const report = document.querySelector('#audit-report').textContent;
                    return report.includes('EPUB resource audit completed') || report.includes('EPUB audit failed');
                }""")
                comment_report = page.locator("#audit-report").inner_text()
                assert "EPUB resource audit completed" in comment_report, comment_report
                page.locator("#files").set_input_files(str(trailing_data_fixture))
                page.locator("#audit-epub").click()
                page.wait_for_function("document.querySelector('#audit-report').textContent.includes('EPUB audit failed')")
                assert "end directory not found" in page.locator("#audit-report").inner_text()
                for width in (320, 414, 375):
                    page.set_viewport_size({"width": width, "height": 812})
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                assert not page.locator("details.settings").evaluate("(e) => e.open")
                page.locator("details.settings").evaluate("(e) => { e.open = true; }")
                page.locator("#language-button").click()
                page.locator('[data-language="ru"]').click()
                assert page.locator('#profile option[value="generic"]').count() == 1
                assert page.locator('#profile option[value="generic"]').evaluate("e => e.textContent") == "Универсальный"
                assert page.locator('#profile option[value="x4"]').evaluate("e => e.textContent") == "Xteink X4/X4C/X4 Pro"
                assert page.locator('#profile option[value="xteink_x3"]').evaluate("e => e.textContent") == "Xteink X3"
                assert page.locator('#profile option[value="kobo_clara_bw"]').evaluate("e => e.textContent") == "Kobo Clara BW"
                assert page.locator('#profile option[value="pocketbook_era"]').evaluate("e => e.textContent") == "PocketBook Era"
                assert page.locator('#profile option[value="kindle_paperwhite"]').evaluate("e => e.textContent") == "Kindle Paperwhite"
                # Runtime status and layout must update immediately, without a reload.
                page.locator("#files").set_input_files(str(text_file))
                assert "ordinary.txt" in page.locator("#filelist").inner_text()
                assert "Локальный движок конвертации готов" in page.locator("#api-status").inner_text()
                assert page.locator(".notice").evaluate("(e) => getComputedStyle(e).textAlign") == "center"
                panel = page.locator(".convert-panel")
                assert panel.evaluate("(e) => getComputedStyle(e).display === 'flex' && getComputedStyle(e).flexDirection === 'column'")
                select_width = page.locator("#output-format").evaluate("(e) => e.getBoundingClientRect().width")
                button_width = page.locator("#convert-books").evaluate("(e) => e.getBoundingClientRect().width")
                panel_width = panel.evaluate("(e) => e.getBoundingClientRect().width")
                assert select_width > panel_width * 0.75
                assert abs(select_width - button_width) < 2
                assert "ordinary.txt" in page.locator("#filelist").inner_text()
                page.locator("#language-button").click()
                page.locator('[data-language="en"]').click()
                assert "Local conversion engine is ready" in page.locator("#api-status").inner_text()
                assert "ordinary.txt" in page.locator("#filelist").inner_text()

                page.locator("#pdf-page-size").select_option("A5")
                assert page.evaluate("JSON.parse(localStorage.getItem('einkxt-conversion-settings'))['pdf-page-size']") == "A5"
                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("pdf")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                browser_pdf = capture_local_download(page)
                assert re.search(rb"/MediaBox\s*\[\s*0\s+0\s+420\s+595\s*\]", browser_pdf)
                long_text = tmp_path / "long-chapter.txt"
                long_text.write_text(" ".join(["word"] * 125), encoding="utf-8")
                page.locator("#files").set_input_files(str(long_text))
                page.locator("#long-section-threshold").fill("100")
                page.locator("#suggest-chapter-splits").check()
                page.locator("#output-format").select_option("txt")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                capture_local_download(page)
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Long chapters')")
                assert "Long chapters" in page.locator("#convert-report").text_content()
                assert "125 words" in page.locator("#convert-report").text_content()
                page.locator("#language-button").click()
                page.locator('[data-language="ru"]').click()
                long_russian = tmp_path / "long-chapter-russian.txt"
                long_russian.write_text(" ".join(["книга"] * 125), encoding="utf-8")
                page.locator("#files").set_input_files(str(long_russian))
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                capture_local_download(page)
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Длинные главы')")
                assert "125 слов" in page.locator("#convert-report").text_content()
                page.locator("#language-button").click()
                page.locator('[data-language="en"]').click()
                long_markdown = tmp_path / "long-with-boundary.md"
                long_markdown.write_text("# Main chapter\n\n" + " ".join(["word"] * 110) + "\n\n## Suggested boundary\n\nText.", encoding="utf-8")
                page.locator("#files").set_input_files(str(long_markdown))
                page.locator("#output-format").select_option("txt")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                capture_local_download(page)
                page.wait_for_function("document.querySelector('#convert-report').textContent.includes('Suggested boundary')")
                assert "Suggested boundary" in page.locator("#convert-report").text_content()

                markdown_split = tmp_path / "chapter-split.md"
                markdown_split.write_text("# Book\n\n" + ("Preface " * 180) + "\n\n## First chapter\n\n" + ("First body " * 180) + "\n\n## Second chapter\n\nSecond body.", encoding="utf-8")
                page.locator("#files").set_input_files(str(markdown_split))
                page.locator("#split-enabled").check()
                page.locator("#split").fill("1")
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                split_epub = tmp_path / "chapter-split.epub"
                split_epub.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(split_epub) as archive:
                    chapter_files = [name for name in archive.namelist() if name.startswith("OEBPS/text/chapter") and name.endswith(".xhtml")]
                assert len(chapter_files) == 3
                page.locator("#split-enabled").uncheck()
                page.locator("#rebuild-toc").uncheck()
                page.locator("#files").set_input_files(str(fixture))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                preserved_toc_epub = tmp_path / "preserved-toc.epub"
                preserved_toc_epub.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(preserved_toc_epub) as archive:
                    preserved_nav = archive.read("OEBPS/nav.xhtml")
                    assert archive.namelist()[0] == "mimetype"
                    assert archive.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
                    assert archive.getinfo("OEBPS/nav.xhtml").compress_type == zipfile.ZIP_DEFLATED
                assert b"NCX editorial label" in preserved_nav
                assert b"Start of book" not in preserved_nav
                assert b"Page 1" not in preserved_nav
                page.evaluate("""() => {
                    window.__savedCompressionStreamDescriptor = Object.getOwnPropertyDescriptor(window, "CompressionStream");
                    Object.defineProperty(window, "CompressionStream", {configurable: true, writable: true, value: undefined});
                }""")
                page.locator("#files").set_input_files(str(fixture))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                stored_fallback_epub = tmp_path / "stored-fallback.epub"
                stored_fallback_epub.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(stored_fallback_epub) as archive:
                    assert archive.testzip() is None
                    assert archive.namelist()[0] == "mimetype"
                    assert archive.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
                    assert archive.getinfo("OEBPS/nav.xhtml").compress_type == zipfile.ZIP_STORED
                page.evaluate("""() => {
                    const descriptor = window.__savedCompressionStreamDescriptor;
                    if (descriptor) Object.defineProperty(window, "CompressionStream", descriptor);
                    else delete window.CompressionStream;
                    delete window.__savedCompressionStreamDescriptor;
                }""")
                page.locator("#rebuild-toc").check()
                page.locator("#files").set_input_files(str(fixture))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                rebuilt_toc_epub = tmp_path / "rebuilt-toc.epub"
                rebuilt_toc_epub.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(rebuilt_toc_epub) as archive:
                    rebuilt_nav = archive.read("OEBPS/nav.xhtml")
                assert b">Chapter<" in rebuilt_nav
                page.locator("#preserve-metadata").uncheck()
                page.locator("#preserve-cover").uncheck()
                page.locator("#files").set_input_files(str(fb2_image))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                stripped_metadata_fb2 = capture_local_download(page)
                assert b"<author>" not in stripped_metadata_fb2
                assert b"<coverpage>" not in stripped_metadata_fb2
                page.locator("#preserve-metadata").check()
                page.locator("#preserve-cover").check()
                page.locator("#files").set_input_files(str(cover_epub_fixture))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                page.locator("#gray").check()
                page.get_by_role("button", name="Preview images · cover-meta.epub", exact=True).click()
                page.locator("#image-preview-processed").wait_for(state="visible")
                assert page.locator("#image-preview-name").inner_text() == "1 / 1 · Cover"
                assert "80 × 60" in page.locator("#image-preview-original-size").inner_text()
                assert page.locator("#image-preview-next").is_disabled()
                preview_png = base64.b64decode(page.eval_on_selector("#image-preview-processed", """async image => {
                    const bytes = new Uint8Array(await (await fetch(image.src)).arrayBuffer());
                    return btoa(String.fromCharCode(...bytes));
                }"""))
                page.locator("#image-preview").get_by_role("button", name="Close", exact=True).click()
                assert page.locator("#image-preview").is_hidden()
                cover_preserved_epub = tmp_path / "cover-preserved.epub"
                cover_preserved_epub.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(cover_preserved_epub) as archive:
                    assert b'properties="cover-image"' in archive.read("OEBPS/content.opf")
                    exported_cover = next(name for name in archive.namelist() if name.endswith("/cover.png"))
                    assert archive.read(exported_cover) == preview_png
                page.locator("#output-format").select_option("epub2")
                with zipfile.ZipFile(io.BytesIO(capture_local_download(page))) as archive:
                    opf = ET.fromstring(archive.read("OEBPS/content.opf"))
                    cover_meta = opf.find(".//{*}meta[@name='cover']")
                    assert cover_meta is not None
                    cover = opf.find(f".//{{*}}item[@id='{cover_meta.get('content')}']")
                    assert cover is not None
                    assert archive.read("OEBPS/" + cover.get("href")) == preview_png
                page.locator("#output-format").select_option("epub3")
                page.get_by_role("button", name="Edit metadata · cover-meta.epub", exact=True).click()
                metadata = page.locator("#metadata-editor")
                metadata.get_by_role("checkbox", name="Title", exact=True).check()
                metadata.get_by_role("textbox", name="Title", exact=True).fill("Edited offline title")
                metadata.get_by_role("checkbox", name="Authors", exact=True).check()
                metadata.get_by_role("textbox", name="Authors", exact=True).fill("")
                metadata.get_by_role("checkbox", name="Series", exact=True).check()
                metadata.get_by_role("textbox", name="Series", exact=True).fill("Offline series")
                metadata.get_by_role("checkbox", name="Series index", exact=True).check()
                metadata.get_by_role("textbox", name="Series index", exact=True).fill("2.5")
                metadata.get_by_role("button", name="Apply", exact=True).click()
                assert metadata.is_hidden()
                with zipfile.ZipFile(io.BytesIO(capture_local_download(page))) as archive:
                    opf = archive.read("OEBPS/content.opf")
                assert b"Edited offline title" in opf
                assert b"Offline series" in opf and b'property="group-position">2.5' in opf
                assert b"Unrelated rights note" in opf and b"urn:uuid:cover-fixture" in opf
                assert b"Legacy author" not in opf and b'refines="#author"' not in opf
                page.locator("#gray").uncheck()
                page.locator("#optimize").uncheck()
                page.locator("#preserve-cover").uncheck()
                page.locator("#files").set_input_files(str(cover_epub_fixture))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                cover_removed_epub = tmp_path / "cover-removed.epub"
                cover_removed_epub.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(cover_removed_epub) as archive:
                    assert b"cover-image" not in archive.read("OEBPS/content.opf")
                page.locator("#preserve-cover").check()

                assert page.locator('#profile option[value="x4"]').count() == 1
                assert page.locator('#profile option[value="xteink_x3"]').count() == 1
                assert page.locator('#profile option[value="crosspoint"]').count() == 0
                page.locator("#profile").select_option("xteink_x3")
                assert page.evaluate("JSON.parse(localStorage.getItem('einkxt-conversion-settings')).profile") == "xteink_x3"
                page.locator("#preserve-styles").uncheck()
                page.locator("#preserve-links").uncheck()
                page.locator("#files").set_input_files(str(options_html))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                preserved_options_epub = tmp_path / "preservation-options.epub"
                preserved_options_epub.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(preserved_options_epub) as archive:
                    option_chapter = archive.read("OEBPS/text/chapter0.xhtml")
                assert b"style=" not in option_chapter
                assert b'href="#target"' not in option_chapter
                assert b'href="https://example.com"' in option_chapter
                page.locator("#preserve-styles").check()
                page.locator("#preserve-links").check()
                page.locator("#files").set_input_files(str(options_html))
                page.locator("#output-format").select_option("docx")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                linked_docx = tmp_path / "linked-options.docx"
                linked_docx.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(linked_docx) as archive:
                    linked_document = archive.read("word/document.xml")
                    linked_rels = archive.read("word/_rels/document.xml.rels")
                    assert b'Target="https://example.com"' in linked_rels
                    assert b'<w:hyperlink r:id=' in linked_document
                    assert b'w:anchor="target"' in linked_document
                    assert b'w:name="target"' in linked_document
                    assert b"<w:p><w:bookmarkStart" in linked_document
                page.locator("#files").set_input_files(str(fixture))
                page.locator("#output-format").select_option("docx")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                cross_chapter_docx = tmp_path / "cross-chapter.docx"
                cross_chapter_docx.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(cross_chapter_docx) as archive:
                    cross_document = archive.read("word/document.xml")
                    assert b"Jump to section" in cross_document
                    assert b'w:anchor="section_target"' in cross_document
                    assert b'w:name="section_target"' in cross_document
                    root = ET.fromstring(cross_document)
                    namespaces = {
                        "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
                        "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
                        "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
                    }
                    extent = root.find(".//wp:extent", namespaces)
                    assert extent is not None
                    assert int(extent.get("cx")) == 2 * int(extent.get("cy"))
                    drawing_ids = [node.get("id") for node in root.findall(".//wp:docPr", namespaces)]
                    picture_ids = [node.get("id") for node in root.findall(".//pic:cNvPr", namespaces)]
                    assert len(drawing_ids) == 2 and len(set(drawing_ids)) == 2
                    assert len(picture_ids) == 2 and len(set(picture_ids)) == 2

                page.locator("#files").set_input_files(str(table_structure_html))
                page.locator("#output-format").select_option("docx")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                table_docx = tmp_path / "table-structure.docx"
                table_docx.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(table_docx) as archive:
                    root = ET.fromstring(archive.read("word/document.xml"))
                    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                    cells = root.findall(".//w:tc", ns)
                    assert len(cells) == 2
                    assert len(cells[0].findall("w:p", ns)) == 1
                    assert len(cells[1].findall("w:p", ns)) == 2
                    assert not root.findall(".//w:p/w:p", ns)
                    header_run = cells[0].find(".//w:r", ns)
                    assert header_run is not None and header_run.find("w:rPr/w:b", ns) is not None
                page.locator("#profile").select_option("generic")

                page.locator("#repair-resources").check()
                page.locator("#files").set_input_files(str(fixture))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                repaired_conversion = tmp_path / "repaired-during-conversion.epub"
                repaired_conversion.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(repaired_conversion) as archive:
                    repaired_chapter = archive.read("OEBPS/text/chapter0.xhtml")
                assert b"../assets/missing.png" in repaired_chapter
                assert b"../images/ambiguous.png" in repaired_chapter
                page.locator("#repair-resources").uncheck()

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                fb2_path = tmp_path / "ordinary.fb2"
                fb2_path.write_bytes(capture_local_download(page))
                fb2_text = fb2_path.read_text(encoding="utf-8")
                assert fb2_path.suffix == ".fb2"
                assert "A regular text file." in fb2_text and "Second paragraph." in fb2_text

                page.locator("#output-format").select_option("mobi")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                mobi_bytes = capture_local_download(page)
                assert mobi_bytes[60:68] == b"BOOKMOBI"
                mobi_path = tmp_path / "ordinary.mobi"
                mobi_path.write_bytes(mobi_bytes)
                page.locator("#files").set_input_files(str(mobi_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                mobi_to_fb2 = capture_local_download(page).decode("utf-8")
                assert "A regular text file." in mobi_to_fb2 and "Second paragraph." in mobi_to_fb2

                page.locator("#files").set_input_files(str(mobi_fixture))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                synthetic_mobi_to_fb2 = capture_local_download(page).decode("utf-8")
                assert "Synthetic MOBI6 import fixture." in synthetic_mobi_to_fb2

                page.locator("#files").set_input_files(str(huff_mobi_fixture))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                huff_mobi_to_fb2 = capture_local_download(page).decode("utf-8")
                assert ">A<" in huff_mobi_to_fb2

                page.locator("#files").set_input_files(str(mobi_fixture))
                page.locator("#output-format").select_option("azw")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                azw_bytes = capture_local_download(page)
                assert azw_bytes[60:68] == b"BOOKMOBI"
                azw_path = tmp_path / "compatible.azw"
                azw_path.write_bytes(azw_bytes)
                page.locator("#files").set_input_files(str(azw_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                azw_to_fb2 = capture_local_download(page).decode("utf-8")
                assert "Synthetic MOBI6 import fixture." in azw_to_fb2

                page.locator("#files").set_input_files(str(azw_fixture))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                synthetic_azw_to_fb2 = capture_local_download(page).decode("utf-8")
                assert "Synthetic MOBI6 import fixture." in synthetic_azw_to_fb2

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("azw3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                azw3_bytes = capture_local_download(page)
                first_record = struct.unpack_from(">I", azw3_bytes, 78)[0]
                assert struct.unpack_from(">I", azw3_bytes, first_record + 36)[0] == 8
                azw3_path = tmp_path / "ordinary.azw3"
                azw3_path.write_bytes(azw3_bytes)
                page.locator("#files").set_input_files(str(azw3_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                azw3_roundtrip = capture_local_download(page).decode("utf-8")
                assert "A regular text file." in azw3_roundtrip and "Second paragraph." in azw3_roundtrip

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("azw8")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                azw8_bytes = capture_local_download(page)
                assert azw8_bytes[60:68] == b"BOOKMOBI"
                azw8_path = tmp_path / "ordinary.azw8"
                azw8_path.write_bytes(azw8_bytes)
                page.locator("#files").set_input_files(str(azw8_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                azw8_roundtrip = capture_local_download(page).decode("utf-8")
                assert "A regular text file." in azw8_roundtrip and "Second paragraph." in azw8_roundtrip


                page.locator("#files").set_input_files(str(azw3_fixture))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                azw3_to_fb2 = capture_local_download(page).decode("utf-8")
                assert "KF8 native" in azw3_to_fb2
                assert '<binary id="img1" content-type="image/png">' in azw3_to_fb2
                assert 'l:href="#img1"' in azw3_to_fb2

                page.locator("#files").set_input_files(str(azw8_fixture))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                azw8_to_fb2 = capture_local_download(page).decode("utf-8")
                assert "KF8 native" in azw8_to_fb2

                page.locator("#files").set_input_files(str(pdf_file))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                page.evaluate("""() => {
                    window.__pdfFileArrayBufferCalls = 0;
                    const original = File.prototype.arrayBuffer;
                    File.prototype.arrayBuffer = function () {
                        window.__pdfFileArrayBufferCalls += 1;
                        return original.call(this);
                    };
                }""")
                pdf_to_fb2 = capture_local_download(page).decode("utf-8")
                assert "PDF selectable text fixture." in pdf_to_fb2
                assert page.evaluate("window.__pdfFileArrayBufferCalls") == 1

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("pdf")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                pdf_bytes = capture_local_download(page)
                assert re.match(rb"%PDF-1\.\d", pdf_bytes)
                assert b"/Subtype /Image" in pdf_bytes
                assert pdf_bytes.rstrip().endswith(b"%%EOF")

                page.locator("#files").set_input_files(str(markdown_file))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                markdown_fb2_text = capture_local_download(page).decode("utf-8")
                assert "<strong>bold</strong>" in markdown_fb2_text
                assert "<emphasis>italic</emphasis>" in markdown_fb2_text

                page.locator("#files").set_input_files(str(markdown_file))
                page.locator("#output-format").select_option("md")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                markdown_text = capture_local_download(page).decode("utf-8")
                assert "**bold**" in markdown_text and "*italic*" in markdown_text
                assert "[link](https://example.com)" in markdown_text

                page.locator("#files").set_input_files(str(markdown_file))
                page.locator("#output-format").select_option("html")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                html_path = tmp_path / "formatting.html"
                html_path.write_bytes(capture_local_download(page))
                html_text = html_path.read_text(encoding="utf-8")
                assert "<strong>bold</strong>" in html_text
                assert '<a href="https://example.com">link</a>' in html_text

                page.locator("#files").set_input_files(str(html_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                html_fb2_text = capture_local_download(page).decode("utf-8")
                assert "bold" in html_fb2_text

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("rtf")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                rtf_text = capture_local_download(page).decode("utf-8")
                assert rtf_text.startswith("{\\rtf1")
                rtf_path = tmp_path / "ordinary.rtf"
                rtf_path.write_text(rtf_text, encoding="utf-8")
                page.locator("#files").set_input_files(str(rtf_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                rtf_fb2_text = capture_local_download(page).decode("utf-8")
                assert "A regular text file." in rtf_fb2_text and "Second paragraph." in rtf_fb2_text

                page.locator("#files").set_input_files(str(odt_file))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                odt_fb2_text = capture_local_download(page).decode("utf-8")
                assert "ODT local conversion paragraph." in odt_fb2_text

                page.locator("#files").set_input_files(str(odt_file))
                page.locator("#output-format").select_option("html")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                odt_html = capture_local_download(page).decode("utf-8")
                assert 'href="#odt_target"' in odt_html
                assert 'id="odt_target"' in odt_html
                assert "<strong>" in odt_html and "<em>" in odt_html
                assert "<del>" in odt_html and "<sup>" in odt_html

                page.locator("#files").set_input_files(str(odt_file))
                page.locator("#output-format").select_option("odt")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                odt_roundtrip = tmp_path / "odt-bookmark-roundtrip.odt"
                odt_roundtrip.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(odt_roundtrip) as archive:
                    odt_xml = archive.read("content.xml").decode("utf-8")
                    assert 'xlink:href="#odt_target"' in odt_xml
                    assert 'text:name="odt_target"' in odt_xml
                    assert 'text:style-name="Strong"' in odt_xml
                    assert 'text:style-name="Emphasis"' in odt_xml
                    assert 'text:style-name="Strike"' in odt_xml
                    assert 'text:style-name="Superscript"' in odt_xml

                page.locator("#files").set_input_files(str(rtf_html))
                page.locator("#output-format").select_option("rtf")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                browser_rtf = capture_local_download(page)
                assert browser_rtf.startswith(b"{\\rtf1")
                assert b"Browser RTF" in browser_rtf
                assert b"Browser Author" in browser_rtf
                assert b"\\b " in browser_rtf and b"\\i " in browser_rtf
                assert b'HYPERLINK "https://example.com/reader?q=1"' in browser_rtf
                assert b'HYPERLINK "mailto:reader@example.com"' in browser_rtf
                assert b'HYPERLINK \\l "local-target"' in browser_rtf
                assert b"ftp://" not in browser_rtf and b"file:///" not in browser_rtf
                assert b"//evil.example" not in browser_rtf and b"user:pass@" not in browser_rtf
                assert b"%ZZ" not in browser_rtf
                assert b"javascript:" not in browser_rtf and b"alert(1)" not in browser_rtf
                assert b"\\u" in browser_rtf
                assert b"3.\\tab " in browser_rtf and b"4.\\tab " in browser_rtf
                assert b"Cover placeholder" in browser_rtf

                browser_rtf_path = tmp_path / "browser-export.rtf"
                browser_rtf_path.write_bytes(browser_rtf)
                page.locator("#files").set_input_files(str(browser_rtf_path))
                page.locator("#output-format").select_option("txt")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                browser_rtf_text = capture_local_download(page).decode("utf-8")
                assert "RTF heading" in browser_rtf_text
                assert "Bold text" in browser_rtf_text
                assert "Third item" in browser_rtf_text
                assert "Cover placeholder" in browser_rtf_text

                page.locator("#files").set_input_files(str(docx_file))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                docx_fb2_text = capture_local_download(page).decode("utf-8")
                assert "DOCX local conversion paragraph." in docx_fb2_text

                page.locator("#files").set_input_files(str(docx_file))
                page.locator("#output-format").select_option("html")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                docx_html = capture_local_download(page).decode("utf-8")
                assert 'href="#docx_target"' in docx_html
                assert 'id="docx_target"' in docx_html
                assert 'epub:type="noteref"' in docx_html
                assert 'epub:type="footnote"' in docx_html
                assert 'epub:type="endnote"' in docx_html
                assert 'href="#docx-endnote-3"' in docx_html
                assert 'href="#docx-endnote-ref-3-1"' in docx_html
                assert docx_html.count('href="#docx-footnote-7"') == 2
                assert 'href="#docx-footnote-ref-7-1"' in docx_html
                assert 'href="#docx-footnote-ref-7-2"' in docx_html
                assert "Browser footnote body." in docx_html
                assert "Browser endnote body." in docx_html

                page.locator("#files").set_input_files(str(docx_file))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                docx_epub_path = tmp_path / "docx-notes.epub"
                docx_epub_path.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(docx_epub_path) as archive:
                    xhtml = "\n".join(archive.read(name).decode("utf-8") for name in archive.namelist() if name.endswith((".xhtml", ".html")))
                    assert 'epub:type="noteref"' in xhtml
                    assert 'epub:type="footnote"' in xhtml
                    assert 'epub:type="endnote"' in xhtml
                    assert 'href="#docx-endnote-3"' in xhtml
                    assert 'href="#docx-endnote-ref-3-1"' in xhtml
                    assert xhtml.count('href="#docx-footnote-7"') == 2
                    assert 'href="#docx-footnote-ref-7-1"' in xhtml
                    assert 'href="#docx-footnote-ref-7-2"' in xhtml
                    assert "Browser footnote body." in xhtml
                    assert "Browser endnote body." in xhtml

                page.locator("#files").set_input_files(str(docx_file))
                page.locator("#output-format").select_option("docx")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                docx_roundtrip = tmp_path / "docx-bookmark-roundtrip.docx"
                docx_roundtrip.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(docx_roundtrip) as archive:
                    roundtrip_xml = archive.read("word/document.xml").decode("utf-8")
                    assert 'w:anchor="docx_target"' in roundtrip_xml
                    assert 'w:name="docx_target"' in roundtrip_xml

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("docx")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                docx_path = tmp_path / "created.docx"
                docx_path.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(docx_path) as archive:
                    assert archive.testzip() is None
                    assert archive.getinfo("word/document.xml").compress_type == zipfile.ZIP_DEFLATED
                    assert "A regular text file." in archive.read("word/document.xml").decode("utf-8")

                page.locator("#files").set_input_files(str(docx_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                docx_roundtrip_text = capture_local_download(page).decode("utf-8")
                assert "A regular text file." in docx_roundtrip_text and "Second paragraph." in docx_roundtrip_text

                page.locator("#files").set_input_files(str(nested_inline_html))
                page.locator("#output-format").select_option("docx")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                nested_docx = tmp_path / "nested-inline.docx"
                nested_docx.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(nested_docx) as archive:
                    xml_text = archive.read("word/document.xml").decode("utf-8")
                    root = ET.fromstring(xml_text)
                    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                    styles_by_text = {}
                    for run in root.findall(".//w:r", ns):
                        text = "".join(node.text or "" for node in run.findall(".//w:t", ns))
                        if text not in {"nested italic", "nested strike"}:
                            continue
                        props = run.find("w:rPr", ns)
                        styles_by_text[text] = {
                            "bold": props is not None and props.find("w:b", ns) is not None,
                            "italic": props is not None and props.find("w:i", ns) is not None,
                            "strike": props is not None and props.find("w:strike", ns) is not None,
                        }
                    assert styles_by_text["nested italic"] == {"bold": True, "italic": True, "strike": False}
                    assert styles_by_text["nested strike"] == {"bold": True, "italic": False, "strike": True}

                page.locator("#files").set_input_files(str(odt_file))
                page.locator("#output-format").select_option("odt")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                odt_roundtrip_path = tmp_path / "odt-roundtrip.odt"
                odt_roundtrip_path.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(odt_roundtrip_path) as archive:
                    assert archive.testzip() is None
                    assert archive.namelist()[0] == "mimetype"
                    assert archive.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
                    assert archive.getinfo("content.xml").compress_type == zipfile.ZIP_DEFLATED
                    assert archive.read("mimetype") == b"application/vnd.oasis.opendocument.text"
                    assert "ODT local conversion paragraph." in archive.read("content.xml").decode("utf-8")

                page.locator("#files").set_input_files(str(text_file))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                epub_created_path = tmp_path / "created.epub"
                epub_created_path.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(epub_created_path) as archive:
                    assert archive.testzip() is None
                    assert archive.namelist()[0] == "mimetype"
                    assert "OEBPS/nav.xhtml" in archive.namelist()

                page.locator("#files").set_input_files(str(epub_created_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                epub_fb2_text = capture_local_download(page).decode("utf-8")
                assert "A regular text file." in epub_fb2_text

                # Compound FB2 ZIP and native FB3/FB3.zip browser paths.
                fb2_zip_path = tmp_path / "image-book.fb2.zip"
                with zipfile.ZipFile(fb2_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    archive.write(fb2_image, "nested/image-book.fb2")
                page.locator("#files").set_input_files(str(fb2_zip_path))
                page.locator("#output-format").select_option("fb2zip")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                fb2_zip_bytes = capture_local_download(page)
                with zipfile.ZipFile(__import__("io").BytesIO(fb2_zip_bytes)) as archive:
                    assert archive.namelist() == ["book.fb2"]
                    assert b"Image fixture" in archive.read("book.fb2")

                page.locator("#files").set_input_files(str(fb2_zip_path))
                page.locator("#output-format").select_option("fb3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                fb3_bytes = capture_local_download(page)
                fb3_path = tmp_path / "image-book.fb3"
                fb3_path.write_bytes(fb3_bytes)
                with zipfile.ZipFile(fb3_path) as archive:
                    assert archive.testzip() is None
                    assert "fb3/body.xml" in archive.namelist()
                    assert "fb3/description.xml" in archive.namelist()
                    assert "fb3/_rels/body.xml.rels" in archive.namelist()
                    assert b"Image fixture" in archive.read("fb3/description.xml")
                    assert b"image_1" in archive.read("fb3/body.xml")

                page.locator("#files").set_input_files(str(fb3_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                fb3_fb2_text = capture_local_download(page).decode("utf-8")
                assert "Image fixture" in fb3_fb2_text
                assert "Image follows" in fb3_fb2_text
                assert '<binary id="img1" content-type="image/png">' in fb3_fb2_text
                assert '<coverpage><image l:href="#img1"/></coverpage>' in fb3_fb2_text

                # Import an OPC FB3 package whose image target is relative to body.xml.rels.
                opc_fb3_path = tmp_path / "opc-relative.fb3"
                opc_description = '''<?xml version="1.0" encoding="UTF-8"?>
                <fb3-description xmlns="http://www.fictionbook.org/FictionBook3/description" version="1.0">
                  <title><main>OPC FB3 fixture</main></title>
                  <fb3-relations>
                    <subject id="author-1" link="author"><first-name>OPC</first-name><last-name>Author</last-name></subject>
                    <object id="coverRel" link="cover"/>
                  </fb3-relations>
                  <fb3-classification><class contents="standalone">novel</class><subject>e-books</subject></fb3-classification>
                  <lang>ru</lang><annotation><p>OPC description text.</p></annotation>
                  <written><date value="2024-05-06">2024-05-06</date></written>
                  <paper-publish-info><title>OPC Publisher</title></paper-publish-info>
                  <document-info id="opc-book-id"/>
                </fb3-description>'''
                opc_body = '''<?xml version="1.0" encoding="UTF-8"?>
                <fb3-body xmlns="http://www.fictionbook.org/FictionBook3/body">
                  <section><title>Relationship chapter</title><p>Image follows.</p><img src="coverRel" alt="Relationship image"/></section>
                </fb3-body>'''
                opc_root_rels = '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
                  <Relationship Id="book" Type="http://www.fictionbook.org/FictionBook3/relationships/Book" Target="fb3/description.xml"/>
                </Relationships>'''
                opc_description_rels = '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
                  <Relationship Id="body" Type="http://www.fictionbook.org/FictionBook3/relationships/body" Target="body.xml"/>
                </Relationships>'''
                opc_body_rels = '''<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
                  <Relationship Id="coverRel" Type="http://www.fictionbook.org/FictionBook3/relationships/image" Target="img/cover.png"/>
                </Relationships>'''
                opc_types = '''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
                  <Default Extension="xml" ContentType="application/xml"/>
                  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
                  <Default Extension="png" ContentType="image/png"/>
                  <Override PartName="/fb3/description.xml" ContentType="application/fb3-description+xml"/>
                  <Override PartName="/fb3/body.xml" ContentType="application/fb3-body+xml"/>
                </Types>'''
                with zipfile.ZipFile(opc_fb3_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("[Content_Types].xml", opc_types)
                    archive.writestr("_rels/.rels", opc_root_rels)
                    archive.writestr("fb3/description.xml", opc_description)
                    archive.writestr("fb3/body.xml", opc_body)
                    archive.writestr("fb3/_rels/description.xml.rels", opc_description_rels)
                    archive.writestr("fb3/_rels/body.xml.rels", opc_body_rels)
                    archive.writestr("fb3/img/cover.png", png_rgb(2, 2))

                page.locator("#files").set_input_files(str(opc_fb3_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                opc_fb2_text = capture_local_download(page).decode("utf-8")
                assert "OPC FB3 fixture" in opc_fb2_text
                assert "OPC Author" in opc_fb2_text
                assert '<binary id="img1" content-type="image/png">' in opc_fb2_text

                page.locator("#files").set_input_files(str(opc_fb3_path))
                page.locator("#output-format").select_option("fb3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                opc_roundtrip = tmp_path / "opc-roundtrip.fb3"
                opc_roundtrip.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(opc_roundtrip) as archive:
                    description_xml = ET.fromstring(archive.read("fb3/description.xml"))
                    ns = {"fb3": "http://www.fictionbook.org/FictionBook3/description"}
                    assert description_xml.findtext(".//fb3:title/fb3:main", namespaces=ns) == "OPC FB3 fixture"
                    assert description_xml.findtext(".//fb3:paper-publish-info/fb3:title", namespaces=ns) == "OPC Publisher"
                    assert description_xml.findtext(".//fb3:written/fb3:date", namespaces=ns) == "2024-05-06"
                    assert description_xml.find(".//fb3:document-info", ns).get("id") == "opc-book-id"
                    assert description_xml.findtext(".//fb3:annotation/fb3:p", namespaces=ns) == "OPC description text."
                    assert description_xml.findtext(".//fb3:fb3-classification/fb3:subject", namespaces=ns) == "e-books"
                    author_subject = description_xml.find(".//fb3:subject[@link='author']", ns)
                    assert author_subject is not None
                    assert author_subject.findtext("fb3:first-name", namespaces=ns) == "OPC"
                    assert author_subject.findtext("fb3:last-name", namespaces=ns) == "Author"
                    cover_object = description_xml.find(".//fb3:object[@link='cover']", ns)
                    assert cover_object is not None and cover_object.get("id")
                    body_relationships = ET.fromstring(archive.read("fb3/_rels/body.xml.rels"))
                    assert any(rel.get("Id") == cover_object.get("id") for rel in body_relationships)

                # FB3.zip may wrap the package under an arbitrary nested path.
                opc_wrapper = tmp_path / "opc-wrapper.fb3.zip"
                with zipfile.ZipFile(opc_wrapper, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("nested/book.fb3", opc_fb3_path.read_bytes())
                page.locator("#files").set_input_files(str(opc_wrapper))
                page.locator("#output-format").select_option("txt")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                wrapped_fb3_text = capture_local_download(page).decode("utf-8")
                assert "Relationship chapter" in wrapped_fb3_text
                assert "Image follows." in wrapped_fb3_text

                # OPC relationships can point to nonstandard package part names.
                custom_fb3 = tmp_path / "custom.fb3.zip"
                with zipfile.ZipFile(custom_fb3, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("_rels/.rels", '<Relationships><Relationship Id="book" Type="urn:test/book" Target="parts/info.xml"/></Relationships>')
                    archive.writestr("parts/_rels/info.xml.rels", '<Relationships><Relationship Id="body" Type="urn:test/body" Target="text.xml"/></Relationships>')
                    archive.writestr("parts/info.xml", '<fb3-description><title><main>Custom parts</main></title><lang>ru</lang></fb3-description>')
                    archive.writestr("parts/text.xml", '<fb3-body><section><p>Проверка связей</p></section></fb3-body>')
                page.locator("#files").set_input_files(str(custom_fb3))
                page.locator("#output-format").select_option("txt")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                assert "Проверка связей" in capture_local_download(page).decode("utf-8")

                # Archived FB2 may use the XML's legacy Windows-1251 encoding.
                legacy_fb2 = tmp_path / "legacy.fb2.zip"
                legacy_xml = '<?xml version="1.0" encoding="windows-1251"?><FictionBook><description><title-info><book-title>Проверка</book-title></title-info></description><body><section><p>Русский текст</p></section></body></FictionBook>'
                with zipfile.ZipFile(legacy_fb2, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("nested/book.fb2", legacy_xml.encode("cp1251"))
                page.locator("#files").set_input_files(str(legacy_fb2))
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                assert "Русский текст" in capture_local_download(page).decode("utf-8")

                # Optional FB3 bibliographic blocks must not make a valid minimal package fail.
                minimal_fb3_path = tmp_path / "minimal.fb3"
                minimal_description = '''<?xml version="1.0" encoding="UTF-8"?>
                <fb3-description xmlns="http://www.fictionbook.org/FictionBook3/description" version="1.0">
                  <title><main>Minimal FB3</main></title><lang>en</lang>
                </fb3-description>'''
                minimal_body = '''<?xml version="1.0" encoding="UTF-8"?>
                <fb3-body xmlns="http://www.fictionbook.org/FictionBook3/body">
                  <section><p>Minimal package without optional metadata.</p></section>
                </fb3-body>'''
                with zipfile.ZipFile(minimal_fb3_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                    archive.writestr("fb3/description.xml", minimal_description)
                    archive.writestr("fb3/body.xml", minimal_body)
                page.locator("#files").set_input_files(str(minimal_fb3_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                minimal_fb3_text = capture_local_download(page).decode("utf-8")
                assert "Minimal FB3" in minimal_fb3_text
                assert "Minimal package without optional metadata." in minimal_fb3_text

                page.locator("#files").set_input_files(str(fb3_path))
                page.locator("#output-format").select_option("fb3zip")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                fb3_zip_bytes = capture_local_download(page)
                with zipfile.ZipFile(__import__("io").BytesIO(fb3_zip_bytes)) as archive:
                    nested_fb3 = archive.read("book.fb3")
                with zipfile.ZipFile(__import__("io").BytesIO(nested_fb3)) as archive:
                    assert archive.testzip() is None
                    assert "fb3/body.xml" in archive.namelist()

                page.locator("#files").set_input_files(str(fb2_image))
                page.locator("#output-format").select_option("mobi")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                image_mobi_path = tmp_path / "image-book.mobi"
                image_mobi_path.write_bytes(capture_local_download(page))
                page.locator("#files").set_input_files(str(image_mobi_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                mobi_image_fb2 = capture_local_download(page).decode("utf-8")
                assert '<binary id="img1" content-type="image/png">' in mobi_image_fb2
                assert '<coverpage><image l:href="#img1"/></coverpage>' in mobi_image_fb2
                assert 'l:href="#img1"' in mobi_image_fb2

                page.locator("#files").set_input_files(str(fb2_image))
                page.locator("#output-format").select_option("azw3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                azw3_image_path = tmp_path / "image-book.azw3"
                azw3_image_path.write_bytes(capture_local_download(page))
                page.locator("#files").set_input_files(str(azw3_image_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                azw3_image_fb2 = capture_local_download(page).decode("utf-8")
                assert '<binary id="img1" content-type="image/png">' in azw3_image_fb2
                assert '<coverpage><image l:href="#img1"/></coverpage>' in azw3_image_fb2
                assert 'l:href="#img1"' in azw3_image_fb2

                page.locator("#files").set_input_files(str(cover_epub_fixture))
                page.locator("#output-format").select_option("azw3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                cover_azw3_path = tmp_path / "cover-meta.azw3"
                cover_azw3_path.write_bytes(capture_local_download(page))
                page.locator("#files").set_input_files(str(cover_azw3_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                cover_fb2 = capture_local_download(page).decode("utf-8")
                assert '<coverpage><image l:href="#img1"/></coverpage>' in cover_fb2
                assert '<binary id="img1" content-type="image/png">' in cover_fb2

                page.locator("#files").set_input_files(str(cover_epub_fixture))
                page.locator("#output-format").select_option("azw8")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                cover_azw8_path = tmp_path / "cover-meta.azw8"
                cover_azw8_path.write_bytes(capture_local_download(page))
                assert cover_azw8_path.read_bytes()[60:68] == b"BOOKMOBI"
                page.locator("#files").set_input_files(str(cover_azw8_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                cover_azw8_fb2 = capture_local_download(page).decode("utf-8")
                assert '<coverpage><image l:href="#img1"/></coverpage>' in cover_azw8_fb2
                assert '<binary id="img1" content-type="image/png">' in cover_azw8_fb2


                page.locator("#files").set_input_files(str(fb2_image))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                fb2_epub_path = tmp_path / "image-book.epub"
                fb2_epub_path.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(fb2_epub_path) as archive:
                    assert archive.read("OEBPS/images/cover.png") == bytes([137, 80, 78, 71, 13, 10, 26, 10])
                    assert "../images/cover.png" in archive.read("OEBPS/text/chapter0.xhtml").decode("utf-8")
                page.locator("#files").set_input_files(str(fb2_epub_path))
                page.locator("#output-format").select_option("fb2")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                image_fb2_text = capture_local_download(page).decode("utf-8")
                assert '<binary id="img1" content-type="image/png">' in image_fb2_text
                assert 'l:href="#img1"' in image_fb2_text

                page.locator("#files").set_input_files(str(fixture))
                assert page.locator("#epub-tools").is_visible()
                page.locator("#audit-epub").click()
                page.wait_for_function("document.querySelector('#audit-report').textContent.includes('Unique repair suggestions')")
                report = page.locator("#audit-report").inner_text()
                assert "EPUB resource audit completed" in report
                assert "Missing: 6" in report
                assert "Unique repair suggestions: 5" in report
                assert "Ambiguous repair suggestions: 1" in report
                assert "Footnotes: 3" in report
                assert "Orphan footnotes: 1" in report
                assert "Missing backlinks: 1" in report
                assert "Broken backlinks: 1" in report
                assert "orphan-footnote" in report
                assert "missing-backlink" in report
                assert "broken-backlink" in report
                ambiguous_choice = page.locator("#repair-choices select")
                assert ambiguous_choice.count() == 1
                ambiguous_choice.select_option("OEBPS/assets/one/ambiguous.png")
                assert not page.locator("#repair-epub").is_disabled()
                epub_path = tmp_path / "repaired.epub"
                epub_path.write_bytes(capture_local_download(
                    page, button_selector="#repair-epub", report_selector="#audit-report",
                    wait_for="window.__lastLocalDownloadBlob !== null",
                ))
                assert epub_path.is_file() and epub_path.stat().st_size > 0
                page.locator("#verify-epub").click()
                page.wait_for_function("document.querySelector('#audit-report').textContent.includes('ZIP CRC: OK')")
                assert "ZIP CRC: OK" in page.locator("#audit-report").inner_text()
                unexpected_api_requests = [
                    url for url in api_requests
                    if not url.endswith(("/api/health", "/api/formats"))
                ]
                assert not unexpected_api_requests, (
                    "Browser conversion must not call conversion API endpoints; "
                    f"unexpected requests: {unexpected_api_requests}"
                )
                assert not external_requests, (
                    "GitHub Pages conversion must not contact external servers: "
                    f"{external_requests}"
                )
                assert errors == [], f"Browser console errors: {errors}"
                with zipfile.ZipFile(epub_path) as archive:
                    assert archive.testzip() is None
                    assert archive.namelist()[0] == "mimetype"
                    assert archive.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
                    assert archive.read("mimetype") == b"application/epub+zip"
                    repaired_xhtml = archive.read("OEBPS/text/chapter.xhtml").decode("utf-8")
                    assert "../assets/missing.png" in repaired_xhtml
                    repaired_document = ET.fromstring(repaired_xhtml)
                    image_sources = [element.attrib.get("src") for element in repaired_document.iter() if element.tag.rsplit("}", 1)[-1] == "img"]
                    assert " ../assets/missing.png " in image_sources
                    assert "../assets/one/ambiguous.png" in repaired_xhtml
                    assert "Literal path: ../images/missing.png" in repaired_xhtml
                    assert "data:image/png;base64,AAAA 1x" in repaired_xhtml
                    assert "../assets/missing.png 2x" in repaired_xhtml
                    assert "background-image: url('../assets/missing.png')" in repaired_xhtml
                    repaired_css = archive.read("OEBPS/styles/book.css").decode("utf-8")
                    assert '@import "../assets/theme.css";' in repaired_css
                    assert 'url("../assets/missing.png")' in repaired_css

                # Round-trip the repaired EPUB locally and verify its image package resources.
                page.locator("#files").set_input_files(str(epub_path))
                page.locator("#output-format").select_option("epub3")
                page.wait_for_function("!document.querySelector('#convert-books').disabled")
                roundtrip_path = tmp_path / "repaired-roundtrip.epub"
                roundtrip_path.write_bytes(capture_local_download(page))
                with zipfile.ZipFile(roundtrip_path) as archive:
                    assert archive.testzip() is None
                    assert archive.read("OEBPS/assets/missing.png") == bytes([137, 80, 78, 71, 13, 10, 26, 10])
                    assert "../assets/missing.png" in archive.read("OEBPS/text/chapter0.xhtml").decode("utf-8")
            finally:
                browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=5)


def test_browser_batch_conversion_writes_to_selected_directory(tmp_path: Path):
    import urllib.request

    if sync_playwright is None:
        pytest.skip("Install the optional browser-test extra to run Playwright integration tests")
    chromium_path = os.environ.get("CHROMIUM_PATH")
    if chromium_path is None and Path("/usr/bin/chromium").exists():
        chromium_path = "/usr/bin/chromium"

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [os.environ.get("PYTHON", "python"), "-m", "http.server", str(port),
         "--bind", "127.0.0.1", "--directory", str(WEB)],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("Static test server exited before becoming ready.")
            try:
                with urllib.request.urlopen(base_url, timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Static test server did not become ready.")

        with sync_playwright() as playwright:
            options = {"headless": True, "args": ["--no-sandbox", "--disable-dev-shm-usage"]}
            if chromium_path:
                options["executable_path"] = chromium_path
            browser = playwright.chromium.launch(**options)
            try:
                page = browser.new_page()
                errors: list[str] = []
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("console", lambda message: errors.append(message.text) if message.type == "error" else None)
                page.on("requestfailed", lambda request: errors.append(f"Request failed: {request.url} ({request.failure})"))
                page.add_init_script("""(() => {
                    window.__testOutputFiles = {};
                    window.showDirectoryPicker = async () => ({
                        async getFileHandle(name, options = {}) {
                            if (!options.create && !Object.prototype.hasOwnProperty.call(window.__testOutputFiles, name)) {
                                throw new DOMException('File not found', 'NotFoundError');
                            }
                            return {
                                async createWritable() {
                                    let pending;
                                    return {
                                        async write(blob) { pending = blob; },
                                        async close() { window.__testOutputFiles[name] = pending; },
                                        async abort() { pending = null; }
                                    };
                                }
                            };
                        }
                    });
                })();""")
                page.route(
                    "**/api/health",
                    lambda route: route.fulfill(
                        status=200, content_type="application/json",
                        body='{"status":"unavailable"}',
                    ),
                )
                page.goto(base_url, wait_until="networkidle")
                try:
                    page.wait_for_function(
                        "['ready', 'готов'].some(word => document.querySelector('#api-status').textContent.toLowerCase().includes(word))",
                        timeout=30000,
                    )
                except Exception as error:
                    pytest.fail(f"Browser did not initialize: {error}; browser errors: {errors}")
                assert page.locator("#choose-output-folder").is_visible()
                page.locator("#choose-output-folder").click()
                assert page.locator("#output-folder-status").inner_text() in {
                    "Output folder selected", "Папка сохранения выбрана"
                }
                page.locator("#output-format").select_option("fb2")
                page.locator("#files").set_input_files([
                    {
                        "name": "folder-output.txt",
                        "mimeType": "text/plain",
                        "buffer": b"Folder output fixture.\\n\\nSecond paragraph.",
                    },
                    {
                        "name": "folder-output.txt",
                        "mimeType": "text/plain",
                        "buffer": b"Second input with the same filename but different content.",
                    },
                ])
                page.locator("#convert-books").click()
                page.wait_for_function(
                    "document.querySelector('#convert-report').textContent.includes('Conversion finished') "
                    "|| document.querySelector('#convert-report').textContent.includes('Конвертация завершена')",
                    timeout=60000,
                )
                saved = page.evaluate("Object.keys(window.__testOutputFiles)")
                assert saved == ["folder-output.fb2", "folder-output (2).fb2"]
                assert "Saved to the selected folder" in page.locator("#convert-report").inner_text() or "Сохранено в выбранную папку" in page.locator("#convert-report").inner_text()
            finally:
                browser.close()
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
