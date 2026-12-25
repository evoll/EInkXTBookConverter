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


def test_run_style_inheritance_toggles_and_direct_off(tmp_path):
    source = tmp_path / "runs.docx"
    styles = f'''<w:styles xmlns:w="{W}">
      <w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:rPr><w:b/></w:rPr></w:style>
      <w:style w:type="paragraph" w:styleId="Body"><w:basedOn w:val="Normal"/><w:rPr><w:i/></w:rPr></w:style>
      <w:style w:type="character" w:styleId="Emphasis"><w:rPr><w:i/></w:rPr></w:style>
      <w:style w:type="character" w:styleId="More"><w:basedOn w:val="Emphasis"/><w:rPr><w:vertAlign w:val="superscript"/></w:rPr></w:style>
    </w:styles>'''
    document = f'''<w:document xmlns:w="{W}"><w:body><w:p>
      <w:pPr><w:pStyle w:val="Body"/></w:pPr>
      <w:r><w:t>Inherited</w:t></w:r>
      <w:r><w:rPr><w:rStyle w:val="More"/><w:b w:val="0"/></w:rPr><w:t>Raised</w:t></w:r>
      <w:r><w:rPr><w:b w:val="false"/><w:i w:val="off"/><w:vertAlign w:val="baseline"/></w:rPr><w:t>Plain</w:t></w:r>
    </w:p></w:body></w:document>'''
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("word/styles.xml", styles)
        archive.writestr("word/document.xml", document)
    runs = import_docx(source).bodies[0].children[0].children
    def tags(node):
        return [node.tag] + [tag for child in node.children for tag in tags(child)]
    assert tags(runs[0]) == ["em", "strong", "span"]
    assert tags(runs[1]) == ["sup", "span"]
    assert tags(runs[2]) == ["span"]


def test_cyclic_run_styles_terminate(tmp_path):
    source = tmp_path / "cycle.docx"
    styles = f'''<w:styles xmlns:w="{W}">
      <w:style w:type="character" w:styleId="A"><w:basedOn w:val="B"/></w:style>
      <w:style w:type="character" w:styleId="B"><w:basedOn w:val="A"/></w:style>
    </w:styles>'''
    document = f'''<w:document xmlns:w="{W}"><w:body><w:p>
      <w:r><w:rPr><w:rStyle w:val="A"/></w:rPr><w:t>Text</w:t></w:r>
    </w:p></w:body></w:document>'''
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("word/styles.xml", styles)
        archive.writestr("word/document.xml", document)
    assert import_docx(source).bodies[0].children[0].children[0].text == "Text"
