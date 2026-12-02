from einkxt_book_converter.book_model import BookDocument, ContentNode
from einkxt_book_converter.engine.resource_audit import analyze_resource_usage, apply_resource_pruning


def _resource_book():
    return BookDocument(
        source_format="epub",
        bodies=[ContentNode("body", children=[
            ContentNode("link", attributes={"href": "../Styles/main.css"}),
            ContentNode("img", attributes={"src": "../Images/bg.png"}),
        ])],
        resources={
            "Styles/main.css": ("text/css", b'@import "theme.css"; .hero { background: url(../Images/bg.png) }'),
            "Styles/theme.css": ("text/css", b'@font-face { src: url(../Fonts/book.woff2) }'),
            "Images/bg.png": ("image/png", b"background"),
            "Images/unused resource.png": ("image/png", b"unused"),
            "Images/cover.png": ("image/png", b"cover-payload"),
            "Fonts/book.woff2": ("font/woff2", b"font"),
            "Text/nav.xhtml": ("application/xhtml+xml", b"<html/>"),
        },
        cover_bytes=b"cover-payload",
        properties={
            "epub_spine_files": ["Text/chapter.xhtml"],
            "epub_manifest": [
                {"id": f"item-{index}", "href": resource.replace(" ", "%20"), "media_type": media}
                for index, (resource, (media, _data)) in enumerate({
                    "Styles/main.css": ("text/css", b""),
                    "Styles/theme.css": ("text/css", b""),
                    "Images/bg.png": ("image/png", b""),
                    "Images/unused resource.png": ("image/png", b""),
                    "Images/cover.png": ("image/png", b""),
                    "Fonts/book.woff2": ("font/woff2", b""),
                    "Text/nav.xhtml": ("application/xhtml+xml", b""),
                }.items())
            ],
        },
    )


def test_resource_usage_follows_css_imports_and_urls_transitively():
    book = _resource_book()
    before = dict(book.resources)
    report = analyze_resource_usage(book)
    assert set(report.referenced_resources) >= {
        "Styles/main.css", "Styles/theme.css", "Images/bg.png", "Fonts/book.woff2",
        "Images/cover.png", "Text/nav.xhtml",
    }
    assert report.reference_graph["Styles/main.css"] == ["Images/bg.png", "Styles/theme.css"]
    assert report.reference_graph["Styles/theme.css"] == ["Fonts/book.woff2"]
    assert report.prune_candidates == ["Images/unused resource.png"]
    assert book.resources == before


def test_resource_pruning_requires_explicit_approval_and_rejects_referenced_paths():
    book = _resource_book()
    assert apply_resource_pruning(book, []) == []
    try:
        apply_resource_pruning(book, ["Images/bg.png"])
    except ValueError as exc:
        assert "referenced, protected, or absent" in str(exc)
    else:
        raise AssertionError("referenced resource must not be pruned")
    assert "Images/unused resource.png" in book.resources
    assert apply_resource_pruning(book, ["Images/unused resource.png"]) == ["Images/unused resource.png"]
    assert "Images/unused resource.png" not in book.resources
    assert all(item.get("href") != "Images/unused%20resource.png" for item in book.properties["epub_manifest"])


def test_resource_pruning_rejects_duplicate_approvals():
    book = _resource_book()
    try:
        apply_resource_pruning(book, ["Images/unused resource.png", "Images/unused resource.png"])
    except ValueError as exc:
        assert "Duplicate" in str(exc)
    else:
        raise AssertionError("duplicate approval must be rejected")


def test_cleanup_exposes_resource_usage_in_analysis_properties():
    from einkxt_book_converter.engine.cleanup import clean_book

    book = _resource_book()
    before = dict(book.resources)
    clean_book(book)
    usage = book.properties["resource_usage"]
    assert usage["prune_candidates"] == ["Images/unused resource.png"]
    assert usage["reference_graph"]["Styles/main.css"] == ["Images/bg.png", "Styles/theme.css"]
    assert book.resources == before
    assert analyze_resource_usage(book).prune_candidates == ["Images/unused resource.png"]
    assert apply_resource_pruning(book, ["Images/unused resource.png"]) == ["Images/unused resource.png"]
    assert book.properties["resource_usage"]["prune_candidates"] == []


def test_explicit_metadata_resource_reference_is_protected_without_cover_payload():
    book = _resource_book()
    book.cover_bytes = None
    book.properties["cover_href"] = "Images/cover.png"
    report = analyze_resource_usage(book)
    assert report.protected_resources["Images/cover.png"] == "referenced by package metadata"
    assert "Images/cover.png" not in report.prune_candidates


def test_css_dependency_cycles_and_external_urls_are_handled_safely():
    book = _resource_book()
    book.resources["Styles/theme.css"] = (
        "text/css",
        b'@import "main.css"; @import url("https://cdn.example/theme.css"); '
        b'.remote { background: url(data:image/png;base64,AAAA) }',
    )
    report = analyze_resource_usage(book)
    assert report.reference_graph["Styles/theme.css"] == ["Styles/main.css"]
    assert "Styles/main.css" in report.referenced_resources
    assert "Styles/theme.css" in report.referenced_resources
    assert report.prune_candidates == ["Images/unused resource.png"]



def test_cleanup_exposes_resource_repair_suggestions_without_applying_them():
    from einkxt_book_converter.engine.cleanup import clean_book

    book = _resource_book()
    book.resources["Other/missing-theme.css"] = ("text/css", b"body { color: black; }")
    book.resources["Other/missing.png"] = ("image/png", b"replacement")
    book.resources["Styles/main.css"] = (
        "text/css",
        b'@import "missing-theme.css"; .hero { background: url(../Images/bg.png) }',
    )
    image = ContentNode("img", attributes={"src": "../Images/missing.png"})
    book.bodies[0].children.append(image)
    before = dict(book.resources)
    clean_book(book)

    suggestions = book.properties["resource_repair_suggestions"]
    css = next(item for item in suggestions if item["target"] == "missing-theme.css")
    content = next(item for item in suggestions if item["target"] == "../Images/missing.png")
    assert css["replacement"] == "Other/missing-theme.css"
    assert content["replacement"] == "Other/missing.png"
    assert content["body_index"] == 0
    assert content["attribute"] == "src"
    assert book.resources == before
    assert image.attributes["src"] == "../Images/missing.png"



def test_resource_repairs_reject_arbitrary_existing_references_and_replacements():
    import pytest
    from einkxt_book_converter.engine.resource_audit import (
        apply_content_resource_repairs,
        apply_css_resource_repairs,
    )

    book = _resource_book()
    with pytest.raises(ValueError, match="not currently audited as missing"):
        apply_css_resource_repairs(book, {
            ("Styles/main.css", "theme.css"): "Images/bg.png",
        })
    with pytest.raises(ValueError, match="not currently audited as missing"):
        apply_content_resource_repairs(book, {
            (0, "src", "../Images/bg.png"): "Images/unused resource.png",
        })


def test_resource_repairs_reject_unproposed_destinations_and_stale_sources():
    import pytest
    from einkxt_book_converter.engine.resource_audit import (
        apply_content_resource_repairs,
        apply_css_resource_repairs,
    )

    book = _resource_book()
    book.resources["Other/missing.css"] = ("text/css", b"body {}")
    book.resources["Other/missing.png"] = ("image/png", b"candidate")
    book.resources["Styles/main.css"] = ("text/css", b'@import "missing.css";')
    with pytest.raises(ValueError, match="Replacement is not an audited candidate"):
        apply_css_resource_repairs(book, {
            ("Styles/main.css", "missing.css"): "Images/bg.png",
        })
    with pytest.raises(ValueError, match="not currently audited as missing"):
        apply_content_resource_repairs(book, {
            (0, "src", "../Images/missing.png"): "Other/missing.png",
        })


def test_resource_repairs_accept_current_unique_candidates():
    from einkxt_book_converter.engine.resource_audit import (
        apply_content_resource_repairs,
        apply_css_resource_repairs,
    )

    book = _resource_book()
    book.resources["Other/missing.css"] = ("text/css", b"body {}")
    book.resources["Other/missing.png"] = ("image/png", b"candidate")
    book.resources["Styles/main.css"] = ("text/css", b'@import "missing.css";')
    assert apply_css_resource_repairs(book, {
        ("Styles/main.css", "missing.css"): "Other/missing.css",
    }) == 1
    book.bodies[0].children.append(ContentNode("img", attributes={"src": "../Images/missing.png"}))
    assert apply_content_resource_repairs(book, {
        (0, "src", "../Images/missing.png"): "Other/missing.png",
    }) == 1



def test_ambiguous_css_repair_requires_and_accepts_explicit_candidate():
    from einkxt_book_converter.engine.resource_audit import (
        apply_css_resource_repairs,
        suggest_resource_repairs,
    )

    book = _resource_book()
    book.resources["Styles/main.css"] = ("text/css", b'@import "missing-theme.css";')
    book.resources["Other/a/missing-theme.css"] = ("text/css", b"body { color: red; }")
    book.resources["Other/b/missing-theme.css"] = ("text/css", b"body { color: blue; }")
    suggestion = next(
        item for item in suggest_resource_repairs(book)
        if item.source == "Styles/main.css" and item.target == "missing-theme.css"
    )
    assert suggestion.replacement is None
    assert set(suggestion.candidates) == {
        "Other/a/missing-theme.css", "Other/b/missing-theme.css",
    }
    assert apply_css_resource_repairs(book, {
        ("Styles/main.css", "missing-theme.css"): "Other/a/missing-theme.css",
    }) == 1
    assert b'@import "../Other/a/missing-theme.css";' in book.resources["Styles/main.css"][1]


def test_ambiguous_content_repair_requires_and_accepts_explicit_candidate():
    import pytest
    from einkxt_book_converter.engine.resource_audit import (
        apply_content_resource_repairs,
        suggest_resource_repairs,
    )

    book = _resource_book()
    book.bodies[0].children.append(
        ContentNode("img", attributes={"src": "../Images/missing.png"})
    )
    book.resources["A/missing.png"] = ("image/png", b"a")
    book.resources["B/missing.png"] = ("image/png", b"b")
    suggestion = next(
        item for item in suggest_resource_repairs(book)
        if item.body_index == 0 and item.target == "../Images/missing.png"
    )
    assert suggestion.replacement is None
    assert set(suggestion.candidates) == {"A/missing.png", "B/missing.png"}
    with pytest.raises(ValueError, match="not an audited candidate"):
        apply_content_resource_repairs(book, {
            (0, "src", "../Images/missing.png"): "Images/bg.png",
        })
    assert book.bodies[0].children[-1].attributes["src"] == "../Images/missing.png"
    assert apply_content_resource_repairs(book, {
        (0, "src", "../Images/missing.png"): "A/missing.png",
    }) == 1
    assert book.bodies[0].children[-1].attributes["src"] == "../A/missing.png"



def test_inline_style_resource_repair_uses_the_same_approval_validation():
    from einkxt_book_converter.engine.resource_audit import (
        apply_content_resource_repairs,
        suggest_resource_repairs,
    )

    book = _resource_book()
    style_node = ContentNode(
        "p", attributes={"style": "background-image: url('../Images/missing.png')"}
    )
    book.bodies[0].children.append(style_node)
    book.resources["Other/missing.png"] = ("image/png", b"replacement")
    suggestion = next(
        item for item in suggest_resource_repairs(book)
        if item.body_index == 0 and item.attribute == "style"
        and item.target == "../Images/missing.png"
    )
    assert suggestion.replacement == "Other/missing.png"
    assert apply_content_resource_repairs(book, {
        (0, "style", "../Images/missing.png"): "Other/missing.png",
    }) == 1
    assert style_node.attributes["style"] == "background-image: url('../Other/missing.png')"



def test_srcset_resource_repair_preserves_data_urls_and_descriptors():
    from einkxt_book_converter.engine.resource_audit import (
        apply_content_resource_repairs,
        suggest_resource_repairs,
    )

    book = _resource_book()
    node = ContentNode(
        "img",
        attributes={"srcset": "data:image/png;base64,AAAA 1x, ../Images/missing.png 2x"},
    )
    book.bodies[0].children.append(node)
    book.resources["Other/missing.png"] = ("image/png", b"replacement")
    suggestion = next(
        item for item in suggest_resource_repairs(book)
        if item.body_index == 0 and item.attribute == "srcset"
        and item.target == "../Images/missing.png"
    )
    assert suggestion.replacement == "Other/missing.png"
    assert apply_content_resource_repairs(book, {
        (0, "srcset", "../Images/missing.png"): "Other/missing.png",
    }) == 1
    assert node.attributes["srcset"] == (
        "data:image/png;base64,AAAA 1x, ../Other/missing.png 2x"
    )
