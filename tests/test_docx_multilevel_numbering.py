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


def test_custom_composite_docx_markers_are_visible(tmp_path):
    source = tmp_path / "legal.docx"
    def p(level, text):
        return (f'<w:p><w:pPr><w:numPr><w:ilvl w:val="{level}"/><w:numId w:val="1"/>'
                f'</w:numPr></w:pPr><w:r><w:t>{text}</w:t></w:r></w:p>')
    with zipfile.ZipFile(source, 'w') as archive:
        archive.writestr('word/document.xml', f'<w:document xmlns:w="{W}"><w:body>'
                         + p(0, 'Chapter') + p(1, 'Clause') + p(1, 'Clause two') + '</w:body></w:document>')
        archive.writestr('word/numbering.xml', f'''<w:numbering xmlns:w="{W}">
          <w:abstractNum w:abstractNumId="0">
          <w:lvl w:ilvl="0"><w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/></w:lvl>
          <w:lvl w:ilvl="1"><w:numFmt w:val="lowerLetter"/><w:lvlText w:val="%1.%2)"/></w:lvl>
          </w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>''')
    text = " ".join(node.text or "" for node in import_docx(source).walk())
    assert "1.a)" in text and "1.b)" in text


def test_legal_numbering_uses_decimal_for_all_levels(tmp_path):
    source = tmp_path / "legal.docx"
    def p(level):
        return (f'<w:p><w:pPr><w:numPr><w:ilvl w:val="{level}"/><w:numId w:val="1"/>'
                '</w:numPr></w:pPr><w:r><w:t>Text</w:t></w:r></w:p>')
    with zipfile.ZipFile(source, 'w') as archive:
        archive.writestr('word/document.xml', f'<w:document xmlns:w="{W}"><w:body>'
                         + p(0) + p(1) + '</w:body></w:document>')
        archive.writestr('word/numbering.xml', f'''<w:numbering xmlns:w="{W}">
          <w:abstractNum w:abstractNumId="0">
          <w:lvl w:ilvl="0"><w:numFmt w:val="upperRoman"/></w:lvl>
          <w:lvl w:ilvl="1"><w:numFmt w:val="lowerLetter"/><w:lvlText w:val="%1.%2."/><w:isLgl/></w:lvl>
          </w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>''')
    assert "1.1." in " ".join(n.text or "" for n in import_docx(source).walk())


def test_decimal_zero_marker_is_preserved(tmp_path):
    source = tmp_path / "zero.docx"
    with zipfile.ZipFile(source, 'w') as archive:
        archive.writestr('word/document.xml', f'<w:document xmlns:w="{W}"><w:body>'
                         '<w:p><w:pPr><w:numPr><w:numId w:val="1"/></w:numPr></w:pPr>'
                         '<w:r><w:t>Chapter</w:t></w:r></w:p></w:body></w:document>')
        archive.writestr('word/numbering.xml', f'<w:numbering xmlns:w="{W}">'
                         '<w:abstractNum w:abstractNumId="0"><w:lvl w:ilvl="0">'
                         '<w:numFmt w:val="decimalZero"/><w:lvlText w:val="%1."/></w:lvl></w:abstractNum>'
                         '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>')
    assert "01." in " ".join(n.text or "" for n in import_docx(source).walk())
