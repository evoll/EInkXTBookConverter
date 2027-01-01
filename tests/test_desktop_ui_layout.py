"""Regression tests for the desktop window's resizable and scrollable layout."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6", reason="Qt UI tests run in the desktop smoke job")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QScrollArea, QSizePolicy

from einkxt_book_converter.ui.app import MainWindow, _is_supported_input


@pytest.fixture
def desktop_window():
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.settings.clear()
    window.show()
    app.processEvents()
    yield window
    window.close()
    window.settings.clear()
    app.processEvents()


def test_desktop_book_queue_and_settings_are_resizable(desktop_window):
    window = desktop_window

    assert window.main_splitter.count() == 2
    assert window.main_splitter.widget(0) is window.list
    assert window.main_splitter.widget(1) is window.settings_container
    sizes = window.main_splitter.sizes()
    assert sizes[0] > 0
    assert sizes[1] > 0
    # Small offscreen CI displays may be dominated by Qt's settings size hint;
    # at reference-sized heights the initial panes should be approximately equal.
    if window.main_splitter.height() >= 600:
        assert 1.15 <= (sizes[0] / sizes[1]) <= 1.5
    assert window.settings_container.minimumHeight() <= 220
    assert window.settings_container.sizePolicy().verticalPolicy() == QSizePolicy.Policy.Ignored

    initial_settings_height = sizes[1]
    window.main_splitter.moveSplitter(sizes[0] - 60, 1)
    QApplication.processEvents()
    expanded_settings_height = window.main_splitter.sizes()[1]
    assert expanded_settings_height > initial_settings_height

    expanded_sizes = window.main_splitter.sizes()
    window.main_splitter.moveSplitter(expanded_sizes[0] + 60, 1)
    QApplication.processEvents()
    reduced_settings_height = window.main_splitter.sizes()[1]
    assert reduced_settings_height < expanded_settings_height
    assert reduced_settings_height >= window.settings_container.minimumHeight()
    assert window.list.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded
    assert window.list.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded


def test_desktop_advanced_settings_have_vertical_scroll_area(desktop_window):
    window = desktop_window

    assert isinstance(window.advanced_scroll, QScrollArea)
    assert window.advanced_scroll.widget() is window.advanced_panel
    assert window.advanced_scroll.widgetResizable()
    assert window.advanced_scroll.sizePolicy().verticalPolicy() == QSizePolicy.Policy.Ignored
    assert window.advanced_scroll.verticalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded
    assert not window.advanced_scroll.isVisible()

    window.advanced_toggle.setChecked(True)
    QApplication.processEvents()
    assert window.advanced_scroll.isVisible()
    assert window.advanced_scroll.height() > 0
    expanded_height = window.advanced_scroll.height()
    assert window.output_label.isVisible()
    assert window.advanced_toggle.isVisible()
    assert window.convert_button.isVisible()
    assert window.convert_button.parentWidget() is window.settings_container

    window.advanced_toggle.setChecked(False)
    QApplication.processEvents()
    assert not window.advanced_scroll.isVisible()
    assert window.advanced_scroll.height() == expanded_height
    assert window.output_label.isVisible()
    assert window.advanced_toggle.isVisible()
    assert window.convert_button.isVisible()


def test_desktop_starts_maximized_and_keeps_footer_outside_scroll_area(desktop_window):
    window = desktop_window
    assert window.isMaximized()
    assert window.advanced_scroll.parentWidget() is window.settings_container
    assert window.status.parentWidget() is window.settings_container
    assert window.convert_button.parentWidget() is window.settings_container


@pytest.mark.parametrize(
    ("language", "label", "automatic"),
    [("ru", "Язык:", "Авто"), ("en", "Language:", "Auto")],
)
def test_desktop_language_selector_uses_single_localized_label(
    desktop_window, language, label, automatic
):
    window = desktop_window
    window.language.setCurrentIndex(window.language.findData(language))
    QApplication.processEvents()

    assert window.language_label.text() == label
    assert window.language.itemText(0) == automatic
    assert "/" not in window.language_label.text()
    assert "/" not in window.language.itemText(0)
    assert "/" not in window.preset_label.text()
    assert "/" not in window.image_profile_label.text()
    assert "/" not in window.image_max_side_label.text()
    assert "/" not in window.jpeg_quality_label.text()
    assert "/" not in window.optimize_images.text()
    assert "/" not in window.grayscale.text()



def test_desktop_restores_image_controls_and_applies_them_on_conversion(desktop_window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QMessageBox
    from einkxt_book_converter.ui import app as desktop

    settings = desktop_window.settings
    settings.setValue("conversion/optimize_images", True)
    settings.setValue("conversion/image_grayscale", True)
    settings.setValue("conversion/atkinson_dither", True)
    settings.setValue("conversion/image_brightness", 1.25)
    settings.setValue("conversion/image_contrast", 0.8)
    settings.setValue("conversion/image_whiten_background", 30)
    settings.setValue("conversion/image_gray_levels", 4)
    settings.sync()
    observed = []
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
    monkeypatch.setattr(QMessageBox, "information", lambda *args: None)
    monkeypatch.setattr(desktop, "convert_file", lambda *args, **kwargs: observed.append(kwargs["options"]))
    restored = MainWindow()
    try:
        assert restored.image_dither.currentData() == "atkinson"
        restored.files.append(tmp_path / "source.txt")
        restored.convert()
        options, = observed
        assert options.optimize_images and options.image_grayscale
        assert options.image_dither == "atkinson"
        assert options.image_gray_levels == 4
        assert options.image_brightness == 1.25
        assert options.image_contrast == 0.8
        assert options.image_whiten_background == 30
        assert settings.value("conversion/image_dither") == "atkinson"
    finally:
        restored.close()


def test_desktop_image_presets_are_independent_of_device_profiles(desktop_window):
    window = desktop_window
    window.image_preset.setCurrentIndex(window.image_preset.findData("document"))
    window.image_profile.setCurrentIndex(window.image_profile.findData("xteink_x3"))
    options = window._conversion_options()
    assert window.image_preset.currentData() == "document"
    assert options.image_grayscale and options.image_gray_levels == 2
    assert options.image_whiten_background == 65 and options.image_contrast == 1.2
    assert options.image_dither == "none"
    assert options.image_max_side == 792 and options.jpeg_quality == 86
    window.image_contrast.setValue(1.3)
    assert window.image_preset.currentData() == "custom"
    window.image_preset.setCurrentIndex(window.image_preset.findData("original"))
    assert not window._conversion_options().optimize_images


def test_desktop_image_preview_uses_the_export_transform(desktop_window, tmp_path, monkeypatch):
    from io import BytesIO
    from zipfile import ZipFile

    from PIL import Image
    from PySide6.QtWidgets import QMessageBox

    from einkxt_book_converter.conversion.dispatcher import convert_file
    from einkxt_book_converter.exporters.epub import export_epub
    from einkxt_book_converter.importers.text import import_txt
    from einkxt_book_converter.ui.image_preview import ImagePreviewDialog

    text = tmp_path / "source.txt"
    text.write_text("Cover preview", encoding="utf-8")
    book = import_txt(text)
    buffer = BytesIO()
    Image.new("RGB", (100, 80), (80, 120, 160)).save(buffer, format="PNG")
    original = buffer.getvalue()
    book.cover_bytes = original
    book.cover_media_type = "image/png"
    book.resources["images/cover.png"] = ("image/png", original)
    source = tmp_path / "source.epub"
    export_epub(book, source, version="3.0")

    window = desktop_window
    window._add_paths([source])
    assert not window.image_preview_button.isEnabled()
    window.list.setCurrentRow(0)
    assert window.image_preview_button.isEnabled()
    window.grayscale.setChecked(True)
    window.image_max_side.setValue(64)
    rendered = []
    display = ImagePreviewDialog._display

    def observe_display(dialog, pane, data, image_format):
        display(dialog, pane, data, image_format)
        rendered.append(data)

    monkeypatch.setattr(ImagePreviewDialog, "_display", observe_display)
    monkeypatch.setattr(ImagePreviewDialog, "exec", lambda dialog: 0)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: pytest.fail(str(args[-1])))
    window.image_preview_button.click()
    source_bytes, preview = rendered
    assert source_bytes == original
    destination = tmp_path / "processed.epub"
    convert_file(source, destination, options=window._conversion_options("epub3"))
    with ZipFile(destination) as archive:
        image_path = next(name for name in archive.namelist() if name.endswith("/cover.png"))
        assert archive.read(image_path) == preview


def test_desktop_metadata_edits_are_applied_to_the_selected_book_only(desktop_window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    from einkxt_book_converter.ui import app as desktop
    from einkxt_book_converter.ui.metadata_editor import MetadataEditor

    window = desktop_window
    paths = [tmp_path / "first.txt", tmp_path / "second.txt"]
    for path in paths:
        path.write_text(f"Contents of {path.name}.", encoding="utf-8")
    window._add_paths(paths)
    window.list.setCurrentRow(0)
    assert window.metadata_button.isEnabled()

    def edit(dialog):
        chosen, editor = dialog._rows["title"]
        chosen.setChecked(True)
        editor.setText("Edited title")
        dialog.accept()
        return dialog.result()

    observed = {}
    monkeypatch.setattr(MetadataEditor, "exec", edit)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *args: str(tmp_path))
    monkeypatch.setattr(QMessageBox, "information", lambda *args: None)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: pytest.fail(str(args[-1])))
    monkeypatch.setattr(desktop, "convert_file", lambda source, *args, **kwargs: observed.update(
        {source.name: kwargs["options"].metadata_overrides}
    ))
    window.metadata_button.click()
    window.convert()
    assert observed == {"first.txt": {"title": "Edited title"}, "second.txt": {}}
    assert "Contents of first.txt." == paths[0].read_text(encoding="utf-8")


def test_desktop_file_queue_rejects_unsupported_extensions(desktop_window, tmp_path):
    supported = tmp_path / "book.EPUB"
    unsupported = tmp_path / "video.mp4"
    supported.write_bytes(b"epub")
    unsupported.write_bytes(b"video")

    assert _is_supported_input(supported)
    assert not _is_supported_input(unsupported)

    desktop_window._add_paths([supported, unsupported])

    assert desktop_window.files == [supported]
    assert desktop_window.list.count() == 1
    assert "skipped unsupported: 1" in desktop_window.status.text()


@pytest.mark.parametrize(
    ("width", "height"),
    [(800, 600), (1024, 768), (1366, 768), (1920, 1080)],
)
def test_desktop_splitter_remains_usable_at_common_window_sizes(
    desktop_window, width, height
):
    window = desktop_window
    window.showNormal()
    window.resize(width, height)
    QApplication.processEvents()

    sizes = window.main_splitter.sizes()
    assert window.main_splitter.height() > 0
    assert sizes[0] >= 120
    assert sizes[1] >= window.settings_container.minimumHeight()
    assert window.settings_container.minimumHeight() >= 190
    assert 1.15 <= (sizes[0] / sizes[1]) <= 1.5
    assert not window.main_splitter.childrenCollapsible()

    initial_settings_height = sizes[1]
    window.main_splitter.moveSplitter(sizes[0] - 40, 1)
    QApplication.processEvents()
    assert window.main_splitter.sizes()[1] > initial_settings_height

    expanded_sizes = window.main_splitter.sizes()
    window.main_splitter.moveSplitter(expanded_sizes[0] + 40, 1)
    QApplication.processEvents()
    reduced_sizes = window.main_splitter.sizes()
    assert reduced_sizes[1] < expanded_sizes[1]
    assert reduced_sizes[1] >= window.settings_container.minimumHeight()
    assert reduced_sizes[0] >= 120


def test_desktop_library_dialog_import_and_queue(tmp_path, desktop_window):
    from einkxt_book_converter.library import BookLibrary
    from einkxt_book_converter.ui.library_dialog import LibraryDialog

    source = tmp_path / "book.txt"
    source.write_text("A small book.", encoding="utf-8")
    library = BookLibrary(tmp_path / "library")
    queued = []
    dialog = LibraryDialog(desktop_window, library, english=True, queued=queued,
                           on_queue=queued.append, allowed=_is_supported_input,
                           file_filter="", auto_save=False, on_auto_save=lambda _: None)
    dialog.import_paths([source])
    assert dialog.list.count() == 1
    dialog.search.setText("missing")
    assert dialog.list.count() == 0
    dialog.search.clear()
    dialog.list.setCurrentRow(0)
    dialog.queue_selected()
    assert len(queued) == 1
    assert queued[0].read_text(encoding="utf-8") == "A small book."


def test_desktop_reader_jump_and_font_size(tmp_path, desktop_window):
    from einkxt_book_converter.library import BookLibrary
    from einkxt_book_converter.ui.library_dialog import ReaderDialog
    source = tmp_path / "long.txt"
    source.write_text("word " * 2500, encoding="utf-8")
    library = BookLibrary(tmp_path / "library")
    book = library.add(source)
    reader = ReaderDialog(desktop_window, library, book, True)
    reader.section.setValue(3)
    reader.go(reader.section.value() - 1)
    assert reader.position == 2
    assert library.list()[0].position == 2
    assert reader.progress.text().startswith("3 /")
    reader.font_size.setValue(24)
    assert reader.text.font().pointSize() == 24


def test_desktop_reader_search_and_navigate(tmp_path, desktop_window):
    from einkxt_book_converter.library import BookLibrary
    from einkxt_book_converter.ui.library_dialog import ReaderDialog, ReaderSearchDialog
    source = tmp_path / "long.txt"
    source.write_text("word " * 900 + "NEEDLE [sample]", encoding="utf-8")
    library = BookLibrary(tmp_path / "library")
    reader = ReaderDialog(desktop_window, library, library.add(source), True)
    search = ReaderSearchDialog(reader, reader.parts, True)
    search.query.setText("needle [sample]")
    search.search()
    assert search.results.count() == 1
    assert "NEEDLE [sample]" in search.results.item(0).text()
    search.choose()
    assert search.selected_section == 1
    reader.go(search.selected_section)
    assert library.list()[0].position == 1


def test_desktop_reader_bookmarks_and_navigation(tmp_path, desktop_window):
    from einkxt_book_converter.library import BookLibrary
    from einkxt_book_converter.ui.library_dialog import ReaderBookmarksDialog, ReaderDialog
    source = tmp_path / "long.txt"
    source.write_text("word " * 2500, encoding="utf-8")
    library = BookLibrary(tmp_path / "library")
    book = library.add(source)
    reader = ReaderDialog(desktop_window, library, book, True)
    reader.update_bookmark(0)
    reader.go(2)
    reader.update_bookmark(2)
    assert library.read_bookmarks(book) == [0, 2]
    dialog = ReaderBookmarksDialog(reader, reader.parts, reader.position, reader.bookmarks, True)
    assert dialog.results.count() == 2
    dialog.results.setCurrentRow(0)
    dialog.choose("go")
    assert dialog.action == ("go", 0)
    reader.go(dialog.action[1])
    reader.update_bookmark(2, remove=True)
    assert library.read_bookmarks(book) == [0]
    assert library.list()[0].position == 0


def test_desktop_pdf_reader_page_navigation(tmp_path, desktop_window):
    from reportlab.pdfgen import canvas
    from einkxt_book_converter.library import BookLibrary
    from einkxt_book_converter.pdf_reader import PdfPageReader
    from einkxt_book_converter.ui.library_dialog import PdfReaderDialog
    source = tmp_path / "pages.pdf"
    pdf = canvas.Canvas(str(source), pagesize=(300, 400))
    pdf.drawString(30, 100, "First page")
    pdf.showPage()
    pdf.drawString(40, 100, "Second page")
    pdf.showPage()
    pdf.save()
    library = BookLibrary(tmp_path / "library")
    book = library.add(source)
    with PdfPageReader(library.path(book)) as renderer:
        dialog = PdfReaderDialog(desktop_window, library, book, renderer, True)
        assert not dialog.pixmap.isNull()
        assert dialog.page.value() == 1
        dialog.go(1)
        assert dialog.page.value() == 2
        assert dialog.next.isEnabled() is False
        assert library.read_pdf_position(book) == 1
        dialog.zoom.setValue(200)
        assert not dialog.pixmap.isNull()
        dialog.close()


def test_desktop_library_favorite_filter_and_toggle(tmp_path, desktop_window):
    from einkxt_book_converter.library import BookLibrary
    from einkxt_book_converter.ui.library_dialog import LibraryDialog
    source = tmp_path / "book.txt"
    source.write_text("Test book", encoding="utf-8")
    library = BookLibrary(tmp_path / "library")
    book = library.add(source)
    dialog = LibraryDialog(desktop_window, library, english=True, queued=[],
                           on_queue=lambda _: None, allowed=lambda _: True, file_filter="",
                           auto_save=False, on_auto_save=lambda _: None)
    dialog.favorites.setChecked(True)
    assert dialog.list.count() == 0
    dialog.favorites.setChecked(False)
    dialog.list.setCurrentRow(0)
    dialog.toggle_favorite()
    assert library.list()[0].favorite
    dialog.favorites.setChecked(True)
    assert dialog.list.count() == 1
    assert dialog.list.item(0).text().startswith("★ ")
    dialog.list.setCurrentRow(0)
    dialog.toggle_favorite()
    assert not library.list()[0].favorite
    assert dialog.list.count() == 0


def test_reader_keyboard_crosses_section_boundaries(desktop_window, tmp_path):
    from PySide6.QtTest import QTest
    from einkxt_book_converter.library import BookLibrary
    from einkxt_book_converter.ui.library_dialog import ReaderDialog

    source = tmp_path / "long.txt"
    source.write_text("A long test paragraph. " * 400, encoding="utf-8")
    library = BookLibrary(tmp_path / "reader-library")
    book = library.add(source)
    reader = ReaderDialog(desktop_window, library, book, True)
    try:
        reader.show()
        reader.text.setFocus()
        QApplication.processEvents()
        scroll = reader.text.verticalScrollBar()
        scroll.setValue(scroll.maximum())
        QTest.keyClick(reader.text, Qt.Key.Key_PageDown)
        assert reader.position == 1
        assert library.list()[0].position == 1
        scroll.setValue(scroll.minimum())
        QTest.keyClick(reader.text, Qt.Key.Key_PageUp)
        assert reader.position == 0
        assert library.list()[0].position == 0
    finally:
        reader.close()
