import hashlib
import uuid
import zipfile

import pytest

from einkxt_book_converter.importers.epub import EPUBImportError, import_epub


def make_epub(path, algorithm, identifier, key, limit):
    font = b'OTTO' + bytes(range(256)) * 6
    encoded = bytes(b ^ key[i % len(key)] for i, b in enumerate(font[:limit])) + font[limit:]
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('mimetype', 'application/epub+zip')
        z.writestr('META-INF/container.xml', '<container><rootfiles><rootfile full-path="OEBPS/book.opf"/></rootfiles></container>')
        z.writestr('OEBPS/book.opf', f'''<package unique-identifier="uid"><metadata><identifier id="uid">{identifier}</identifier></metadata>
          <manifest><item id="c" href="c.xhtml" media-type="application/xhtml+xml"/>
          <item id="f" href="font.otf" media-type="font/otf"/></manifest><spine><itemref idref="c"/></spine></package>''')
        z.writestr('OEBPS/c.xhtml', '<html><body><p>Text</p></body></html>')
        z.writestr('OEBPS/font.otf', encoded)
        z.writestr('META-INF/encryption.xml', f'''<encryption><EncryptedData><EncryptionMethod Algorithm="{algorithm}"/>
          <CipherData><CipherReference URI="OEBPS/font.otf"/></CipherData></EncryptedData></encryption>''')
    return font


@pytest.mark.parametrize('adobe', [False, True])
def test_font_obfuscation_is_removed(tmp_path, adobe):
    identifier = 'urn:uuid:00112233-4455-6677-8899-aabbccddeeff'
    key = uuid.UUID(identifier[9:]).bytes if adobe else hashlib.sha1(identifier.encode()).digest()
    algorithm = 'http://ns.adobe.com/pdf/enc#RC' if adobe else 'http://www.idpf.org/2008/embedding'
    source = tmp_path / 'font.epub'
    font = make_epub(source, algorithm, identifier, key, 1024 if adobe else 1040)
    assert import_epub(source).resources['font.otf'][1] == font


def test_unknown_encryption_is_rejected(tmp_path):
    source = tmp_path / 'drm.epub'
    make_epub(source, 'urn:unknown:drm', 'id', b'x', 10)
    with pytest.raises(EPUBImportError, match='Unsupported EPUB encryption'):
        import_epub(source)
