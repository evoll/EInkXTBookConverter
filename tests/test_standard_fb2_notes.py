from einkxt_book_converter.importers.fb2 import import_fb2


def test_standard_fictionbook_note_links_promote_referenced_sections(tmp_path):
    source = tmp_path / "notes.fb2"
    source.write_text('''<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"
      xmlns:l="http://www.w3.org/1999/xlink">
      <body><section id="chapter"><p>Text <a type="note" l:href="#n1">[1]</a>
      <a type="note" l:href="#n2">[2]</a>.</p></section></body>
      <body name="notes"><section id="n1"><title><p>1</p></title><p>Note text.</p></section>
      <section id="unused"><p id="n2">Second note. <a type="back" l:href="#r1">↩</a></p></section></body></FictionBook>''', encoding="utf-8")
    book = import_fb2(source)
    nodes = list(book.walk())
    ref = next(n for n in nodes if n.attributes.get("role") == "doc-noteref")
    note = next(n for n in nodes if n.attributes.get("role") == "doc-footnote")
    assert ref.attributes["href"] == "#n1"
    assert note.tag == "aside" and note.attributes["id"] == "n1"
    second = next(n for n in nodes if n.attributes.get("id") == "n2")
    assert second.tag == "aside" and second.children[0].text.strip() == "Second note."
    assert second.children[0].children[0].attributes["role"] == "doc-backlink"
    assert any(n.attributes.get("id") == "unused" and n.tag.endswith("section") for n in nodes)
