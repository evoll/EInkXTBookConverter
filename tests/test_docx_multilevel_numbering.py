import zipfile

from einkxt_book_converter.importers.office import import_docx

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def test_docx_mixed_numbering_and_overrides(tmp_path):
    source = tmp_path / "lists.docx"
    def paragraph(level, text):
        return (f'<w:p><w:pPr><w:numPr><w:ilvl w:val="{level}"/>'
                f'<w:numId w:val="5"/></w:numPr></w:pPr><w:r><w:t>{text}</w:t></w:r></w:p>')
    document = f'<w:document xmlns:w="{W}"><w:body>' + ''.join(
        paragraph(level, text) for level, text in [(0, "One"), (1, "Bullet"), (1, "Next"), (2, "Roman"), (0, "Two")]
    ) + '</w:body></w:document>'
    numbering = f'''<w:numbering xmlns:w="{W}"><w:abstractNum w:abstractNumId="1">
      <w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/></w:lvl>
      <w:lvl w:ilvl="1"><w:numFmt w:val="bullet"/></w:lvl>
      <w:lvl w:ilvl="2"><w:numFmt w:val="lowerRoman"/></w:lvl>
    </w:abstractNum><w:num w:numId="5"><w:abstractNumId w:val="1"/>
    <w:lvlOverride w:ilvl="2"><w:startOverride w:val="4"/></w:lvlOverride>
    </w:num></w:numbering>'''
    with zipfile.ZipFile(source, 'w') as archive:
        archive.writestr('word/document.xml', document)
        archive.writestr('word/numbering.xml', numbering)
    root = import_docx(source).bodies[0].children[0]
    assert root.tag == 'ol'
    assert len(root.children) == 2
    bullets = next(n for n in root.children[0].children if n.tag == 'ul')
    assert len(bullets.children) == 2
    roman = next(n for n in bullets.children[1].children if n.tag == 'ol')
    assert roman.attributes == {'type': 'i', 'start': '4'}
