import zipfile

from einkxt_book_converter.importers.office import import_docx


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def test_custom_inherited_and_direct_outline_levels(tmp_path):
    source = tmp_path / "styles.docx"
    styles = f'''<w:styles xmlns:w="{W}">
      <w:style w:type="paragraph" w:styleId="Base"><w:pPr><w:outlineLvl w:val="2"/></w:pPr></w:style>
      <w:style w:type="paragraph" w:styleId="Custom"><w:basedOn w:val="Base"/></w:style>
      <w:style w:type="paragraph" w:styleId="CycleA"><w:basedOn w:val="CycleB"/></w:style>
      <w:style w:type="paragraph" w:styleId="CycleB"><w:basedOn w:val="CycleA"/></w:style>
    </w:styles>'''
    document = f'''<w:document xmlns:w="{W}"><w:body>
      <w:p><w:pPr><w:pStyle w:val="Custom"/></w:pPr><w:r><w:t>Inherited</w:t></w:r></w:p>
      <w:p><w:pPr><w:pStyle w:val="Custom"/><w:outlineLvl w:val="0"/></w:pPr><w:r><w:t>Direct</w:t></w:r></w:p>
      <w:p><w:pPr><w:pStyle w:val="Custom"/><w:outlineLvl w:val="9"/></w:pPr><w:r><w:t>Body</w:t></w:r></w:p>
      <w:p><w:pPr><w:pStyle w:val="CycleA"/></w:pPr><w:r><w:t>Cycle</w:t></w:r></w:p>
    </w:body></w:document>'''
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("word/styles.xml", styles)
        archive.writestr("word/document.xml", document)
    book = import_docx(source)
    assert [node.tag for node in book.bodies[0].children] == ["h3", "h1", "p", "p"]
