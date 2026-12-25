from __future__ import annotations
from pathlib import Path
from ..book_model import BookDocument
from ..importers.fb2 import import_fb2
from ..importers.fb2_archive import import_fb2_zip
from ..importers.fb3 import import_fb3
from ..exporters.fb3 import export_fb3
from ..importers.epub import import_epub
from ..importers.mobi import import_mobi
from ..importers.kfx import import_kfx, import_azw8
from ..importers.kf8 import import_kf8
from ..importers.pdf import import_pdf
from ..importers.text import import_txt, import_markdown, import_html
from ..importers.office import import_docx, import_odt, import_rtf
from ..exporters.fb2 import export_fb2
from ..exporters.epub import export_epub
from ..exporters.pdf import export_pdf
from ..exporters.text import export_txt, export_markdown, render_text
from ..exporters.rtf import export_rtf
from ..exporters.odt import export_odt
from ..exporters.docx import export_docx
from ..exporters.kf8 import export_kf8
from ..exporters.mobi import export_mobi
from ..exporters.kfx import export_kfx
from .cleanup import clean_book

NATIVE_SUPPORTED = {"fb2", "fb2.zip", "fb3", "fb3.zip", "epub", "kepub", "epub2", "epub3", "mobi", "azw3", "azw8", "kfx", "pdf", "txt", "md", "markdown", "html", "htm", "xhtml", "docx", "odt", "rtf"}


def _body_text_signature(book) -> list[str]:
    """Return body-wise text including node tails for round-trip integrity checks."""
    def collect(node):
        pieces = [node.text or ""]
        for child in node.children:
            pieces.append(collect(child))
            pieces.append(child.tail or "")
        return "".join(pieces)

    return [collect(body) for body in book.bodies]


def _normalized_text_signature(book) -> str:
    """Normalize layout whitespace for formats such as reflowed PDF."""
    return " ".join(" ".join(_body_text_signature(book)).split())


def _text_tokens_preserved(source, exported, minimum_retention: float = 0.7) -> bool:
    """Reject substantial text loss while tolerating reflow and metadata."""
    import re
    from collections import Counter

    source_tokens = Counter(re.findall(r"\w+", _semantic_text_signature(source).casefold()))
    exported_tokens = Counter(re.findall(r"\w+", _semantic_text_signature(exported).casefold()))
    total = sum(source_tokens.values())
    if not total:
        return True
    retained = sum(min(count, exported_tokens[token]) for token, count in source_tokens.items())
    # Reflow exporters can normalize punctuation and headings; the caller
    # selects a format-appropriate threshold to catch truncation without
    # rejecting legitimate layout changes.
    return retained / total >= minimum_retention


def _semantic_text_signature(book) -> str:
    """Separate block boundaries without inserting spaces inside inline words."""
    blocks = {"body", "section", "div", "article", "p", "title", "subtitle",
              "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr", "td", "th",
              "table", "blockquote", "pre", "v", "br", "aside", "text-author"}

    def collect(node):
        boundary = " " if node.tag.rsplit("}", 1)[-1].lower() in blocks else ""
        return boundary + (node.text or "") + "".join(
            collect(child) + (child.tail or "") for child in node.children
        ) + boundary

    return " ".join(" ".join(collect(body) for body in book.bodies).split())


def _serialized_text_preserved(expected_text: str, destination: Path, minimum_retention: float = 0.9) -> bool:
    """Verify the serialized UTF-8 text survives writing without token loss."""
    import re
    from collections import Counter

    actual_text = destination.read_text(encoding="utf-8")
    expected = Counter(re.findall(r"\w+", expected_text.casefold()))
    actual = Counter(re.findall(r"\w+", actual_text.casefold()))
    total = sum(expected.values())
    if not total:
        return not actual
    retained = sum(min(count, actual[token]) for token, count in expected.items())
    return retained / total >= minimum_retention

def can_convert_native(source: Path, destination: Path) -> bool:
    source_name = source.name.lower()
    destination_name = destination.name.lower()
    src = source.suffix.lower().lstrip(".")
    dst = destination.suffix.lower().lstrip(".")
    source_fb2zip = source_name.endswith((".fb2.zip", ".fbz"))
    source_fb3zip = source_name.endswith(".fb3.zip")
    destination_fb2zip = destination_name.endswith(".fb2.zip")
    destination_fb3zip = destination_name.endswith(".fb3.zip")
    source_supported = (
        src in {"fb2", "fb3", "mobi", "azw", "txt", "md", "markdown", "pdf", "html", "htm", "xhtml", "docx", "odt", "rtf"}
        or source_fb2zip or source_fb3zip
        or src in {"azw3", "azw8", "kfx"}
        or src in {"epub", "epub2", "epub3", "kepub"}
        or source.name.lower().endswith(".kepub.epub")
    )
    destination_supported = (
        dst in {"fb2", "fb3", "mobi", "azw", "txt", "md", "markdown", "pdf", "rtf", "odt", "docx"}
        or destination_fb2zip or destination_fb3zip
        or dst in {"azw3", "azw8", "kfx"}
        or dst in {"epub", "epub2", "epub3", "kepub"}
        or destination.name.lower().endswith(".kepub.epub")
    )
    return source_supported and destination_supported


def _apply_unique_resource_repairs(book) -> int:
    """Apply only unambiguous resource basename matches when explicitly requested."""
    from .resource_audit import (
        suggest_resource_repairs, apply_css_resource_repairs,
        apply_content_resource_repairs,
    )
    suggestions = suggest_resource_repairs(book)
    css: dict[tuple[str, str], str] = {}
    content: dict[tuple[int, str, str], str] = {}
    ambiguous = 0
    for item in suggestions:
        if not item.replacement:
            ambiguous += 1
            continue
        if item.body_index is None or item.attribute is None:
            css[(item.source, item.target)] = item.replacement
        else:
            content[(item.body_index, item.attribute, item.target)] = item.replacement
    repaired = apply_css_resource_repairs(book, css)
    repaired += apply_content_resource_repairs(book, content)
    if ambiguous:
        book.diagnostics.append(
            f"Skipped {ambiguous} ambiguous or unresolved resource repair suggestion(s)."
        )
    return repaired


def import_native_book(source: Path, options=None) -> BookDocument:
    src = source.suffix.lower()
    source_name = source.name.lower()
    if source_name.endswith((".fb2.zip", ".fbz")):
        book = import_fb2_zip(source)
    elif source_name.endswith(".fb3.zip") or src == ".fb3":
        book = import_fb3(source)
    elif src == ".fb2":
        book = import_fb2(source)
    elif src == ".pdf":
        book = import_pdf(source, options)
    elif src in {".html", ".htm", ".xhtml"}:
        book = import_html(source)
    elif src == ".docx":
        book = import_docx(source)
    elif src == ".odt":
        book = import_odt(source)
    elif src == ".rtf":
        book = import_rtf(source)
    elif src == ".txt":
        book = import_txt(source, encoding=getattr(options, "txt_encoding", "auto"),
                          line_mode=getattr(options, "txt_line_mode", "paragraphs"),
                          paragraph_detection=getattr(options, "paragraph_detection", "auto"))
    elif src in {".md", ".markdown"}:
        book = import_markdown(source, encoding=getattr(options, "txt_encoding", "auto"))
    elif src in {".mobi", ".azw"}:
        book = import_mobi(source)
    elif src == ".kfx":
        book = import_kfx(source)
    elif src in {".azw3", ".azw8"}:
        book = import_azw8(source) if src == ".azw8" else import_kf8(source)
    elif src in {".epub", ".epub2", ".epub3", ".kepub"} or source.name.lower().endswith(".kepub.epub"):
        book = import_epub(source)
    else:
        raise NotImplementedError(f"Native importer for {source.suffix} is not available.")
    return book


def convert_native(source: Path, destination: Path, *, clean: bool = True, options=None) -> None:
    if (getattr(options, "pdf_searchable_overlay", False)
            and Path(source).suffix.lower() == ".pdf"
            and Path(destination).suffix.lower() == ".pdf"):
        from ..exporters.searchable_pdf import add_searchable_text_layer
        add_searchable_text_layer(
            source, destination,
            language=getattr(options, "pdf_ocr_language", "rus+eng"),
            dpi=getattr(options, "pdf_ocr_dpi", 300),
            mode=getattr(options, "pdf_ocr_mode", "auto"),
        )
        return
    book = import_native_book(source, options)
    if options is not None:
        from .preservation import apply_preservation_options
        apply_preservation_options(book, options)
    if cover_override := getattr(options, "cover_override", None):
        from .book_images import apply_cover_override
        apply_cover_override(book, cover_override)
    if overrides := getattr(options, "metadata_overrides", None):
        from .metadata_edit import (
            apply_metadata_overrides, supports_metadata_overrides,
            unsupported_metadata_override_fields, validate_metadata_overrides,
        )
        if not supports_metadata_overrides(destination, "native"):
            raise ValueError("Metadata edits require native EPUB, FB2, FB3, MOBI or KF8 conversion.")
        edits = validate_metadata_overrides(overrides)
        if unsupported := unsupported_metadata_override_fields(destination, set(edits)):
            raise ValueError(f"This output format does not support these metadata fields: {', '.join(sorted(unsupported))}.")
        apply_metadata_overrides(book, edits)
    if options is not None and getattr(options, "repair_resources", False):
        repaired = _apply_unique_resource_repairs(book)
        book.diagnostics.append(f"Applied unique resource repairs: {repaired}.")
    if options is not None and getattr(options, "optimize_images", False):
        from .eink_optimize import image_optimization_settings, optimize_document_images
        optimize_document_images(
            book,
            excluded_paths=getattr(options, "image_optimization_exclusions", ()),
            optimize_cover=getattr(options, "optimize_cover_images", True),
            optimize_interior=getattr(options, "optimize_interior_images", True),
            **image_optimization_settings(options),
        )
    if clean:
        report = clean_book(book)
        book.diagnostics.extend(report.changes)
        book.diagnostics.extend(report.warnings)
    dst = destination.suffix.lower()
    destination_name = destination.name.lower()
    if options is not None:
        book.properties["rebuild_toc"] = bool(getattr(options, "rebuild_toc", True))
    if options is not None and getattr(options, "split_chapters", False) and dst in {".epub", ".epub2", ".epub3", ".kepub"}:
        from .chapter_split import apply_chapter_splits
        book = apply_chapter_splits(book, target_kb=options.split_target_kb)
    if destination_name.endswith(".fb2.zip"):
        import tempfile, zipfile
        with tempfile.TemporaryDirectory(prefix="einkxt-fb2zip-") as directory:
            fb2_path = Path(directory) / "book.fb2"
            export_fb2(book, fb2_path)
            with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
                archive.write(fb2_path, "book.fb2")
        verified = import_fb2_zip(destination)
    elif destination_name.endswith(".fb3.zip"):
        export_fb3(book, destination, wrapped_zip=True)
        verified = import_fb3(destination)
    elif dst == ".fb3":
        export_fb3(book, destination)
        verified = import_fb3(destination)
    elif dst == ".fb2":
        export_fb2(book, destination)
        verified = import_fb2(destination)
    elif dst in {".epub", ".kepub", ".epub2", ".epub3"} or destination.name.lower().endswith(".kepub.epub"):
        if dst == ".epub2":
            version = "2.0"
        elif dst in {".epub3", ".kepub"} or destination_name.endswith(".kepub.epub"):
            version = "3.0"
        else:
            version = {"epub2": "2.0", "epub3": "3.0"}.get(getattr(options, "output_version", "auto"))
        export_epub(book, destination, version=version,
                    compression=getattr(options, 'output_compression', 'standard'))
        verified = import_epub(destination)
    elif dst in {".mobi", ".azw"}:
        export_mobi(book, destination)
        verified = import_mobi(destination)
    elif dst == ".kfx":
        export_kfx(book, destination)
        verified = import_kfx(destination)
    elif dst in {".azw3", ".azw8"}:
        export_kf8(book, destination)
        verified = import_kf8(destination)
    elif dst == ".pdf":
        export_pdf(book, destination, page_size=getattr(options, "pdf_page_size", "A4"))
        verified = import_pdf(destination)
    elif dst == ".rtf":
        export_rtf(book, destination)
        verified = import_rtf(destination)
    elif dst == ".odt":
        export_odt(book, destination)
        verified = import_odt(destination)
    elif dst == ".docx":
        export_docx(book, destination)
        verified = import_docx(destination)
    elif dst == ".txt":
        export_txt(book, destination)
        verified = import_txt(destination)
    elif dst in {".md", ".markdown"}:
        export_markdown(book, destination)
        verified = import_markdown(destination)
    else:
        raise NotImplementedError(f"Native exporter for {destination.suffix} is not available.")
    if dst in {".fb2", ".fb3", ".epub", ".kepub", ".epub2", ".epub3", ".azw3", ".azw8"} or destination_name.endswith((".fb2.zip", ".fb3.zip")):
        is_fb3 = dst == ".fb3" or destination_name.endswith(".fb3.zip")
        expected_bodies = 1 if is_fb3 and book.bodies else len(book.bodies)
        if book.bodies and len(verified.bodies) != expected_bodies:
            destination.unlink(missing_ok=True)
            raise RuntimeError("Native export failed structural validation: body count changed.")
    if dst in {".fb2", ".fb3", ".epub", ".kepub", ".epub2", ".epub3"} or destination_name.endswith((".fb2.zip", ".fb3.zip")):
        if book.bodies and not verified.bodies:
            destination.unlink(missing_ok=True)
            raise RuntimeError("Native FictionBook export failed structure validation.")
    if (dst in {".fb2", ".fb3", ".epub", ".kepub", ".epub2", ".epub3"} or destination_name.endswith((".fb2.zip", ".fb3.zip"))) and book.bodies:
        original_text = _body_text_signature(book)
        verified_text = _body_text_signature(verified)
        if book.source_format in {"epub", "epub2", "epub3", "kepub", "azw3", "azw8"} and (dst in {".fb2", ".fb3"} or destination_name.endswith((".fb2.zip", ".fb3.zip"))):
            # HTML block boundaries become FB sections and may move whitespace
            # between XML text/tail nodes. Compare every non-whitespace character.
            text_matches = "".join("".join(original_text).split()) == "".join("".join(verified_text).split())
        elif dst in {".epub", ".kepub", ".epub2", ".epub3"} and len(original_text) == len(verified_text):
            text_matches = [" ".join(t.split()) for t in original_text] == [" ".join(t.split()) for t in verified_text]
        elif len(original_text) != len(verified_text) or book.source_format in {"epub", "epub2", "epub3", "kepub"} or (options is not None and getattr(options, "split_chapters", False)):
            # EPUB markup may normalize inter-block whitespace during serialization.
            text_matches = " ".join("".join(original_text).split()) == " ".join("".join(verified_text).split())
        else:
            text_matches = original_text == verified_text
        if not text_matches:
            destination.unlink(missing_ok=True)
            raise RuntimeError("Native export failed text validation: body text changed.")

    if dst in {".mobi", ".azw", ".kfx"} and book.bodies and not verified.bodies:
        destination.unlink(missing_ok=True)
        raise RuntimeError("Native MOBI export failed text validation.")
    if dst == ".kfx" and book.bodies and not _text_tokens_preserved(book, verified, minimum_retention=0.9):
        destination.unlink(missing_ok=True)
        raise RuntimeError("Native KFX export failed text validation: extracted text changed.")
    if dst == ".txt" and book.bodies:
        expected_text = render_text(book, markdown=False)
        if not verified.bodies or not _serialized_text_preserved(expected_text, destination):
            destination.unlink(missing_ok=True)
            raise RuntimeError("Native TXT export failed text validation: serialized text changed.")
    if dst in {".md", ".markdown"} and book.bodies:
        if not verified.bodies or not _text_tokens_preserved(book, verified):
            destination.unlink(missing_ok=True)
            raise RuntimeError("Native Markdown export failed text validation: extracted text changed.")
    if dst == ".pdf" and book.bodies:
        if not verified.bodies or not _text_tokens_preserved(book, verified):
            destination.unlink(missing_ok=True)
            raise RuntimeError("Native PDF export failed text validation: extracted text changed.")
    if dst == ".rtf" and book.bodies:
        if not verified.bodies or not _text_tokens_preserved(book, verified):
            destination.unlink(missing_ok=True)
            raise RuntimeError("Native RTF export failed text validation: extracted text changed.")
    if dst == ".odt" and book.bodies:
        if not verified.bodies or not _text_tokens_preserved(book, verified):
            destination.unlink(missing_ok=True)
            raise RuntimeError("Native ODT export failed text validation: extracted text changed.")
    if dst == ".docx" and book.bodies:
        if not verified.bodies or not _text_tokens_preserved(book, verified, minimum_retention=0.9):
            destination.unlink(missing_ok=True)
            raise RuntimeError("Native DOCX export failed text validation: extracted text changed.")
