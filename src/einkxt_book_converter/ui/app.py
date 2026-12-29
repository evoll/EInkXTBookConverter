from __future__ import annotations

import os
import sys
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import replace
from math import isfinite
from pathlib import Path

from PySide6.QtCore import Qt, QSettings, QLocale, QTimer, QStandardPaths
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel, QListWidget, QMainWindow,
    QMessageBox, QInputDialog, QPushButton, QComboBox, QCheckBox, QVBoxLayout, QWidget, QSpinBox, QFormLayout, QToolButton,
    QScrollArea, QSplitter, QSizePolicy, QLayout, QDoubleSpinBox,
)

from ..conversion.dispatcher import convert_file
from ..conversion_options import ConversionOptions
from ..engine.metadata_edit import supports_metadata_overrides
from ..engine.book_images import supports_cover_override
from .format_options import output_spec
from .image_preview import ImagePreviewDialog
from .metadata_editor import MetadataEditor
from ..library import BookLibrary
from .library_dialog import LibraryDialog

SUPPORTED_OUTPUTS = ["EPUB 3", "EPUB 2", "KEPUB", "FB2", "FB2.zip", "FB3", "FB3.zip", "TXT", "Markdown", "AZW3 (Native)", "AZW8 (Native)", "MOBI (Native)", "AZW (Native MOBI6-compatible)", "PDF (Native)", "RTF (Native)", "ODT (Native)", "DOCX (Native)", "KFX (Native)"]

SUPPORTED_INPUT_SUFFIXES = (
    ".fb2.zip", ".fb3.zip", ".kepub.epub", ".fbz",
    ".fb2", ".fb3", ".epub", ".kepub", ".azw3", ".azw8", ".azw",
    ".mobi", ".pdf", ".txt", ".md", ".markdown", ".html", ".htm",
    ".xhtml", ".docx", ".odt", ".rtf",
)
IMAGE_PRESETS = {
    # Each preset applies only to tonal processing. Device profiles set size and JPEG quality.
    "original": (False, 1.0, 1.0, 0, None, "none"),
    "photo": (True, 1.0, 1.0, 0, None, "none"),
    "gray4": (True, 1.0, 1.0, 0, 4, "atkinson"),
    "gray16": (True, 1.0, 1.0, 0, 16, "atkinson"),
    "engraving": (True, 1.0, 1.15, 0, 2, "floyd-steinberg"),
    "document": (True, 1.0, 1.2, 65, 2, "none"),
}
IMAGE_PRESET_LABELS = {
    "custom": ("Пользовательский", "Custom"),
    "original": ("Оригинал", "Original"),
    "photo": ("Фото", "Photo"),
    "gray4": ("4 уровня серого", "4 gray levels"),
    "gray16": ("16 уровней серого", "16 gray levels"),
    "engraving": ("Монохромная гравюра", "Monochrome engraving"),
    "document": ("Документ", "Document"),
}
if os.environ.get("EINKXT_ENABLE_KFX", "").strip().lower() in {"1", "true", "yes", "on"}:
    SUPPORTED_INPUT_SUFFIXES = (*SUPPORTED_INPUT_SUFFIXES, ".kfx")


def _supported_input_filter() -> str:
    patterns = " ".join(f"*{suffix}" for suffix in SUPPORTED_INPUT_SUFFIXES)
    return f"Supported ebooks ({patterns})"


def _is_supported_input(path: Path) -> bool:
    name = path.name.lower()
    return any(name.endswith(suffix) for suffix in SUPPORTED_INPUT_SUFFIXES)



class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("EInkXT Book Converter")
        icon_path = (
            Path(sys._MEIPASS) / "packaging" / "icon.png"
            if getattr(sys, "frozen", False)
            else Path(__file__).with_name("icon.svg")
        )
        self.setWindowIcon(QIcon(str(icon_path)))
        self.resize(1200, 800)
        self.setWindowState(self.windowState() | Qt.WindowState.WindowMaximized)
        self.files: list[Path] = []
        self._folder_relative_paths: dict[Path, Path] = {}
        self._metadata_edits: dict[Path, dict] = {}
        self._cover_edits: dict[Path, dict] = {}
        self._image_optimization_edits: dict[Path, list[str]] = {}
        self.settings = QSettings("EInkXT", "BookConverter")
        self.library = BookLibrary(Path(QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.GenericDataLocation)) / "EInkXT" / "BookConverter" / "library")

        root = QWidget()
        layout = QVBoxLayout(root)
        header = QLabel("EInkXT Book Converter")
        self.header = header
        header.setStyleSheet("font-size: 24px; font-weight: 600; padding: 8px;")
        layout.addWidget(header)

        language_bar = QHBoxLayout()
        self.language_label = QLabel("Language:")
        language_bar.addWidget(self.language_label)
        self.language = QComboBox()
        self.language.addItem("Auto", "auto")
        self.language.addItem("Русский", "ru")
        self.language.addItem("English", "en")
        saved_language = self.settings.value("language", "auto")
        self.language.setCurrentIndex(max(0, self.language.findData(saved_language)))
        language_bar.addWidget(self.language)
        self.library_button = QPushButton("Library")
        self.library_button.clicked.connect(self.open_library)
        language_bar.addWidget(self.library_button)
        language_bar.addStretch(1)
        layout.addLayout(language_bar)

        toolbar = QHBoxLayout()
        add_files = QPushButton("Add books…")
        self.add_files_button = add_files
        add_folder = QPushButton("Add folder…")
        self.add_folder_button = add_folder
        remove = QPushButton("Remove selected")
        self.remove_button = remove
        self.audit_resources_button = QPushButton("Audit EPUB resources…")
        self.image_preview_button = QPushButton("Preview images…")
        self.image_preview_button.setEnabled(False)
        self.metadata_button = QPushButton("Edit metadata…")
        self.metadata_button.setEnabled(False)
        toolbar.addWidget(add_files)
        toolbar.addWidget(add_folder)
        toolbar.addWidget(remove)
        toolbar.addWidget(self.audit_resources_button)
        toolbar.addWidget(self.image_preview_button)
        toolbar.addWidget(self.metadata_button)
        toolbar.addStretch(1)
        layout.addLayout(toolbar)

        self.list = QListWidget()
        self.list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.list.itemSelectionChanged.connect(self._refresh_book_actions)
        self.list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.main_splitter = QSplitter(Qt.Orientation.Vertical)
        self.main_splitter.setChildrenCollapsible(False)
        self.main_splitter.addWidget(self.list)
        layout.addWidget(self.main_splitter, 1)
        settings_container = QWidget()
        settings_layout = QVBoxLayout(settings_container)
        settings_layout.setContentsMargins(0, 0, 0, 0)
        settings_layout.setSizeConstraint(QLayout.SizeConstraint.SetNoConstraint)

        options = QHBoxLayout()
        self.output_label = QLabel("Output format:")
        options.addWidget(self.output_label)
        self.format = QComboBox()
        self.format.addItems(SUPPORTED_OUTPUTS)
        options.addWidget(self.format)
        self.clean = QCheckBox("Normalize during conversion")
        self.clean.setObjectName("normalize")
        self.clean.setChecked(True)
        options.addWidget(self.clean)
        self.engine_label = QLabel("Engine:")
        options.addWidget(self.engine_label)
        self.engine = QComboBox()
        self.engine.addItem("EInkXT Native", "native")
        self.engine.addItem("Calibre (optional)", "calibre")
        self.engine.addItem("Auto (native first)", "auto")
        options.addWidget(self.engine)
        options.addStretch(1)
        settings_layout.addLayout(options)

        self.advanced_toggle = QToolButton()
        self.advanced_toggle.setText("Advanced settings")
        self.advanced_toggle.setCheckable(True)
        self.advanced_toggle.setArrowType(Qt.ArrowType.RightArrow)
        self.advanced_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.advanced_panel = QWidget()
        self.advanced_panel.setVisible(False)
        advanced_form = QFormLayout(self.advanced_panel)
        self.preset = QComboBox()
        for label, key in [("Balanced", "balanced"), ("Xteink X4-X4 Pro", "eink_x4"), ("Xteink X3", "xteink_x3"), ("Archive", "archive"), ("Compact", "compact")]:
            self.preset.addItem(label, key)
        self.preset_label = QLabel("Preset")
        advanced_form.addRow(self.preset_label, self.preset)
        self.advanced_toggle.toggled.connect(self.advanced_panel.setVisible)
        self.advanced_toggle.toggled.connect(
            lambda expanded: self.advanced_toggle.setArrowType(
                Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow
            )
        )
        self.repair_resources = QCheckBox("Repair unique EPUB resource paths / Исправлять однозначные пути ресурсов EPUB")
        advanced_form.addRow(self.repair_resources)
        self.optimize_images = QCheckBox("Optimize images for E-Ink / Оптимизировать изображения")
        self.optimize_cover_images = QCheckBox()
        self.optimize_interior_images = QCheckBox()
        for control in (self.optimize_cover_images, self.optimize_interior_images):
            control.setChecked(True)
            control.setEnabled(False)
            self.optimize_images.toggled.connect(control.setEnabled)
        self.image_preset = QComboBox()
        for key, (_ru, en) in IMAGE_PRESET_LABELS.items():
            self.image_preset.addItem(en, key)
        self.image_preset_label = QLabel("Image processing preset")
        self._applying_image_preset = False
        self._applying_image_profile = False
        self.image_profile = QComboBox()
        for label, key in [("Generic", "generic"), ("Xteink X4/X4C/X4 Pro", "x4"), ("Xteink X3", "xteink_x3"), ("Metalio E-Ink 4", "metalio_eink4"), ("Metalio E-Ink 4 Plus", "metalio_eink4_plus"), ("Kobo Clara BW", "kobo_clara_bw"), ("PocketBook Era", "pocketbook_era"), ("Kindle Paperwhite", "kindle_paperwhite"), ("Custom", "custom")]:
            self.image_profile.addItem(label, key)
        self.image_profile.currentIndexChanged.connect(self.apply_image_profile)
        self.image_max_side = QSpinBox(); self.image_max_side.setRange(64, 10000); self.image_max_side.setValue(1200)
        self.image_max_side.valueChanged.connect(self._image_max_side_changed)
        self.grayscale = QCheckBox("Grayscale")
        self.grayscale.toggled.connect(lambda checked: self.optimize_images.setChecked(True) if checked else None)
        self.image_brightness = QDoubleSpinBox()
        self.image_contrast = QDoubleSpinBox()
        for control in (self.image_brightness, self.image_contrast):
            control.setRange(0, 4)
            control.setSingleStep(0.05)
            control.setValue(1)
            control.setEnabled(False)
            self.optimize_images.toggled.connect(control.setEnabled)
        self.image_whiten_background = QSpinBox()
        self.image_whiten_background.setRange(0, 100)
        self.image_whiten_background.setSuffix(" %")
        self.image_whiten_background.setEnabled(False)
        self.optimize_images.toggled.connect(self.image_whiten_background.setEnabled)
        self.image_gray_levels = QComboBox()
        self.image_gray_levels.addItem("Automatic", None)
        for levels in (2, 4, 16, 256):
            self.image_gray_levels.addItem(str(levels), levels)
        self.image_dither = QComboBox()
        self.image_dither.addItem("None", "none")
        self.image_dither.addItem("Atkinson", "atkinson")
        self.image_dither.addItem("Floyd–Steinberg", "floyd-steinberg")
        self.image_brightness_label = QLabel("Brightness")
        self.image_contrast_label = QLabel("Contrast")
        self.image_whiten_background_label = QLabel("Background whitening")
        self.image_gray_levels_label = QLabel("Gray levels")
        self.image_dither_label = QLabel("Dithering")
        self.grayscale.toggled.connect(self.refresh_grayscale_controls)
        self.image_gray_levels.currentIndexChanged.connect(self.refresh_grayscale_controls)
        self.refresh_grayscale_controls()
        self.jpeg_quality = QSpinBox(); self.jpeg_quality.setRange(1, 100); self.jpeg_quality.setValue(84)
        advanced_form.addRow(self.optimize_images)
        advanced_form.addRow(self.optimize_cover_images)
        advanced_form.addRow(self.optimize_interior_images)
        advanced_form.addRow(self.image_preset_label, self.image_preset)
        self.image_profile_label = QLabel("Image profile")
        advanced_form.addRow(self.image_profile_label, self.image_profile)
        self.image_max_side_label = QLabel("Maximum image side (px)")
        advanced_form.addRow(self.image_max_side_label, self.image_max_side)
        advanced_form.addRow(self.image_brightness_label, self.image_brightness)
        advanced_form.addRow(self.image_contrast_label, self.image_contrast)
        advanced_form.addRow(self.image_whiten_background_label, self.image_whiten_background)
        advanced_form.addRow(self.grayscale)
        advanced_form.addRow(self.image_gray_levels_label, self.image_gray_levels)
        advanced_form.addRow(self.image_dither_label, self.image_dither)
        self.jpeg_quality_label = QLabel("JPEG quality")
        advanced_form.addRow(self.jpeg_quality_label, self.jpeg_quality)
        self.split_chapters = QCheckBox("Split EPUB at existing chapter headings / Разделять EPUB по существующим заголовкам")
        self.split_target_kb = QSpinBox(); self.split_target_kb.setRange(1, 5000); self.split_target_kb.setValue(30)
        self.preview_split_button = QPushButton("Preview chapter split / Предпросмотр разделения")
        advanced_form.addRow(self.split_chapters)
        self.split_target_label = QLabel("Target chapter size (KB)")
        advanced_form.addRow(self.split_target_label, self.split_target_kb)
        advanced_form.addRow(self.preview_split_button)
        self.txt_encoding = QComboBox()
        for label, key in [("Auto detect", "auto"), ("UTF-8", "utf-8"), ("UTF-8 with BOM", "utf-8-sig"),
                            ("Windows-1251 (Cyrillic)", "cp1251"), ("Windows-1252", "cp1252"),
                            ("ISO-8859-1", "latin-1"), ("UTF-16", "utf-16"), ("UTF-16 LE", "utf-16-le"),
                            ("UTF-16 BE", "utf-16-be"), ("UTF-32", "utf-32"), ("UTF-32 LE", "utf-32-le"),
                            ("UTF-32 BE", "utf-32-be")]:
            self.txt_encoding.addItem(label, key)
        self.txt_line_mode = QComboBox()
        self.txt_line_mode.addItem("Join wrapped lines into paragraphs", "paragraphs")
        self.txt_line_mode.addItem("Keep each line as a paragraph", "lines")
        self.txt_encoding_label = QLabel("TXT / Markdown encoding")
        self.txt_line_mode_label = QLabel("TXT line handling")
        advanced_form.addRow(self.txt_encoding_label, self.txt_encoding)
        advanced_form.addRow(self.txt_line_mode_label, self.txt_line_mode)
        self.paragraph_detection = QComboBox()
        for label, key in [("Automatic", "auto"), ("Blank lines", "blank-lines"), ("Every line", "single-line"), ("Whole file as one paragraph", "none")]:
            self.paragraph_detection.addItem(label, key)
        self.paragraph_detection_label = QLabel("Paragraph detection")
        advanced_form.addRow(self.paragraph_detection_label, self.paragraph_detection)
        self.pdf_page_size = QComboBox()
        for label, key in [("A4", "A4"), ("A5", "A5"), ("A6", "A6"), ("US Letter", "LETTER"), ("US Legal", "LEGAL")]:
            self.pdf_page_size.addItem(label, key)
        self.pdf_page_size_label = QLabel("PDF page size")
        advanced_form.addRow(self.pdf_page_size_label, self.pdf_page_size)
        self.pdf_ocr_mode = QComboBox()
        for label, key in [("Off", "off"), ("Scanned pages only", "auto"), ("All pages", "all")]:
            self.pdf_ocr_mode.addItem(label, key)
        self.pdf_ocr_mode.setCurrentIndex(1)
        self.pdf_ocr_mode_label = QLabel("PDF OCR")
        self.pdf_ocr_mode.setToolTip("Scanned-page recognition uses the native engine and needs the Tesseract executable plus selected language models installed. / OCR использует встроенный движок; нужен Tesseract и выбранные языковые модели.")
        advanced_form.addRow(self.pdf_ocr_mode_label, self.pdf_ocr_mode)
        self.pdf_ocr_language = QComboBox()
        self.pdf_ocr_language.setEditable(True)
        for language in ["rus+eng", "eng", "rus", "deu+eng", "fra+eng", "spa+eng"]:
            self.pdf_ocr_language.addItem(language)
        self.pdf_ocr_language_label = QLabel("OCR languages (Tesseract codes)")
        advanced_form.addRow(self.pdf_ocr_language_label, self.pdf_ocr_language)
        self.pdf_ocr_dpi = QSpinBox()
        self.pdf_ocr_dpi.setRange(150, 600)
        self.pdf_ocr_dpi.setValue(300)
        self.pdf_ocr_dpi_label = QLabel("OCR resolution (DPI)")
        advanced_form.addRow(self.pdf_ocr_dpi_label, self.pdf_ocr_dpi)
        self.pdf_searchable_overlay = QCheckBox("Searchable PDF; preserve scanned pages / PDF с текстовым слоем, сохранить скан")
        self.pdf_searchable_overlay.setToolTip("For PDF-to-PDF conversion, preserve the original pages and add invisible selectable OCR text. / При PDF→PDF сохраняет исходные страницы и добавляет невидимый распознанный текст.")
        advanced_form.addRow(self.pdf_searchable_overlay)
        self.preserve_metadata = QCheckBox("Preserve metadata / Сохранять метаданные"); self.preserve_metadata.setChecked(True)
        self.preserve_styles = QCheckBox("Preserve stylesheets / Сохранять стили"); self.preserve_styles.setChecked(True)
        self.preserve_internal_links = QCheckBox("Preserve internal links / Сохранять внутренние ссылки"); self.preserve_internal_links.setChecked(True)
        self.preserve_footnotes = QCheckBox("Preserve footnotes / Сохранять сноски"); self.preserve_footnotes.setChecked(True)
        self.preserve_cover = QCheckBox("Preserve cover / Сохранять обложку"); self.preserve_cover.setChecked(True)
        self.embed_fonts = QCheckBox("Embed source fonts / Встраивать исходные шрифты")
        self.rebuild_toc = QCheckBox("Rebuild TOC from headings / Перестраивать оглавление"); self.rebuild_toc.setChecked(True)
        for control in (self.preserve_metadata, self.preserve_styles, self.preserve_internal_links,
                        self.preserve_footnotes, self.preserve_cover, self.embed_fonts, self.rebuild_toc):
            advanced_form.addRow(control)
        self.output_compression = QComboBox()
        self.output_compression.addItem("Standard", "standard")
        self.output_compression.addItem("Maximum", "maximum")
        self.output_compression.addItem("Fast", "fast")
        self.output_compression_label = QLabel("EPUB compression")
        advanced_form.addRow(self.output_compression_label, self.output_compression)
        self.long_section_threshold_words = QSpinBox(); self.long_section_threshold_words.setRange(100, 100000); self.long_section_threshold_words.setValue(8000)
        self.suggest_chapter_splits = QCheckBox("Suggest chapter splits / Предлагать разделение глав"); self.suggest_chapter_splits.setChecked(True)
        self.concurrent_books = QSpinBox(); self.concurrent_books.setRange(1, 8); self.concurrent_books.setValue(1)
        self.concurrent_books_label = QLabel("Concurrent books")
        advanced_form.addRow(self.concurrent_books_label, self.concurrent_books)
        self.long_section_threshold_label = QLabel("Long section threshold (words)")
        advanced_form.addRow(self.long_section_threshold_label, self.long_section_threshold_words)
        advanced_form.addRow(self.suggest_chapter_splits)
        settings_layout.addWidget(self.advanced_toggle)
        self.advanced_scroll = QScrollArea()
        self.advanced_scroll.setObjectName("advancedSettingsScrollArea")
        self.advanced_scroll.setWidgetResizable(True)
        self.advanced_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.advanced_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.advanced_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.advanced_scroll.setWidget(self.advanced_panel)
        self.advanced_scroll.setVisible(False)
        self.advanced_scroll.setMinimumSize(0, 0)
        self.advanced_panel.setMinimumSize(0, 0)
        # The hidden advanced form must not inflate the collapsed settings pane
        # through QScrollArea's content-derived size hint.
        self.advanced_scroll.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored
        )
        self.advanced_panel.setVisible(False)
        self.advanced_toggle.toggled.connect(self.advanced_scroll.setVisible)
        settings_layout.addWidget(self.advanced_scroll, 1)
        for widget, key in [(self.clean,"cleanup"),(self.engine,"backend"),(self.repair_resources,"repair_resources"),(self.image_profile,"image_profile"),(self.image_max_side,"image_max_side"),(self.grayscale,"image_grayscale"),(self.optimize_images,"optimize_images"),(self.optimize_cover_images,"optimize_cover_images"),(self.optimize_interior_images,"optimize_interior_images"),(self.jpeg_quality,"jpeg_quality"),(self.split_chapters,"split_chapters"),(self.split_target_kb,"split_target_kb"),(self.txt_encoding,"txt_encoding"),(self.txt_line_mode,"txt_line_mode"),(self.paragraph_detection,"paragraph_detection"),(self.pdf_page_size,"pdf_page_size"),(self.pdf_ocr_mode,"pdf_ocr_mode"),(self.pdf_ocr_dpi,"pdf_ocr_dpi"),(self.pdf_searchable_overlay,"pdf_searchable_overlay"),(self.preserve_metadata,"preserve_metadata"),(self.preserve_styles,"preserve_styles"),(self.preserve_internal_links,"preserve_internal_links"),(self.preserve_footnotes,"preserve_footnotes"),(self.preserve_cover,"preserve_cover"),(self.embed_fonts,"embed_fonts"),(self.rebuild_toc,"rebuild_toc"),(self.output_compression,"output_compression"),(self.long_section_threshold_words,"long_section_threshold_words"),(self.suggest_chapter_splits,"suggest_chapter_splits"),(self.concurrent_books,"concurrent_books")]:
            value = self.settings.value("conversion/"+key)
            if key == "image_profile" and value in {"x4_classic", "x4_pro", "crosspoint"}:
                value = "x4"
            if value is not None:
                if isinstance(widget, QCheckBox): widget.setChecked(str(value).lower() in ("true","1"))
                elif isinstance(widget, QComboBox): widget.setCurrentIndex(max(0,widget.findData(value)))
                else: widget.setValue(int(value))
        saved_pdf_ocr_language = self.settings.value("conversion/pdf_ocr_language")
        if saved_pdf_ocr_language is not None:
            self.pdf_ocr_language.setEditText(str(saved_pdf_ocr_language))
        for control, key, default, cast in (
            (self.image_brightness, "image_brightness", 1.0, float),
            (self.image_contrast, "image_contrast", 1.0, float),
            (self.image_whiten_background, "image_whiten_background", 0, int),
        ):
            try:
                value = cast(self.settings.value("conversion/" + key, default))
            except (TypeError, ValueError):
                value = default
            control.setValue(value if isfinite(value) else default)
        levels = self.settings.value("conversion/image_gray_levels")
        for index in range(1, self.image_gray_levels.count()):
            if str(levels) == str(self.image_gray_levels.itemData(index)):
                self.image_gray_levels.setCurrentIndex(index)
                break
        legacy_atkinson = self.settings.value("conversion/atkinson_dither", False, type=bool)
        dither = self.settings.value("conversion/image_dither")
        if dither is None and legacy_atkinson:
            dither = "atkinson"
        self.image_dither.setCurrentIndex(max(0, self.image_dither.findData(dither)))
        self.image_preset.setCurrentIndex(max(0, self.image_preset.findData(
            self.settings.value("conversion/image_processing_preset", "custom")
        )))
        self.apply_image_preset()
        self.image_preset.currentIndexChanged.connect(self.apply_image_preset)
        for signal in (
            self.optimize_images.toggled, self.grayscale.toggled,
            self.image_brightness.valueChanged, self.image_contrast.valueChanged,
            self.image_whiten_background.valueChanged, self.image_gray_levels.currentIndexChanged,
            self.image_dither.currentIndexChanged,
        ):
            signal.connect(self.mark_image_preset_custom)

        saved_preset = self.settings.value("conversion/preset", "balanced")
        if saved_preset in {"eink_x4_classic", "eink_x4_pro", "crosspoint"}:
            saved_preset = "eink_x4"
        self.preset.setCurrentIndex(max(0, self.preset.findData(saved_preset)))
        self.preset.currentIndexChanged.connect(self.apply_preset)

        footer = QHBoxLayout()
        self.status = QLabel("Ready")
        self.convert_button = QPushButton("Convert")
        self.convert_button.setMinimumWidth(140)
        footer.addWidget(self.status, 1)
        footer.addWidget(self.convert_button)
        settings_layout.addLayout(footer)
        self.main_splitter.addWidget(settings_container)
        self.settings_container = settings_container
        self.settings_container.setMinimumHeight(190)
        # Do not let the advanced form's size hint override the splitter ratio.
        self.settings_container.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored
        )
        self.main_splitter.setHandleWidth(8)
        self.main_splitter.setStretchFactor(0, 4)
        self.main_splitter.setStretchFactor(1, 3)
        # Match the reference's roughly 4:3 queue/settings split. Apply sizes
        # after installing the central widget so the splitter has a live layout.
        self.setCentralWidget(root)
        self._initial_splitter_sized = False

        add_files.clicked.connect(self.add_files)
        add_folder.clicked.connect(self.add_folder)
        remove.clicked.connect(self.remove_selected)
        self.audit_resources_button.clicked.connect(self.audit_resources)
        self.image_preview_button.clicked.connect(self.preview_images)
        self.metadata_button.clicked.connect(self.edit_metadata)
        self.convert_button.clicked.connect(self.convert)
        self.preview_split_button.clicked.connect(self.preview_chapter_split)

        self.status.setText("Native conversion engine")
        self.language.currentIndexChanged.connect(self.apply_language)
        self.apply_language()

    def _apply_initial_splitter_sizes(self) -> None:
        available_height = max(0, self.main_splitter.height() - self.main_splitter.handleWidth())
        if available_height <= 0:
            QTimer.singleShot(50, self._apply_initial_splitter_sizes)
            return
        settings_height = max(
            self.settings_container.minimumHeight(),
            round(available_height * 3 / 7),
        )
        queue_height = available_height - settings_height
        if queue_height < 120:
            queue_height = 120
            settings_height = max(
                self.settings_container.minimumHeight(),
                available_height - queue_height,
            )
        self.main_splitter.setSizes([queue_height, settings_height])
        self._initial_splitter_sized = True

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._initial_splitter_sized:
            self._initial_splitter_sized = True
            # Wait until the maximized/restored window has its final geometry.
            QTimer.singleShot(0, self._apply_initial_splitter_sizes)

    def apply_language(self) -> None:
        lang = self.language.currentData()
        if lang in {"system", "auto"}:
            lang = "ru" if QLocale.system().language() == QLocale.Language.Russian else "en"
        self.settings.setValue("language", self.language.currentData())
        ru = lang == "ru"
        self.current_language = lang
        self.setWindowTitle("EInkXT Book Converter")
        self.language_label.setText("Язык:" if ru else "Language:")
        self.library_button.setText("Библиотека" if ru else "Library")
        self.language.setItemText(0, "Авто" if ru else "Auto")
        self.preset_label.setText("Профиль настроек" if ru else "Preset")
        self.image_profile_label.setText("Профиль изображений" if ru else "Image profile")
        self.image_preset_label.setText("Пресет обработки изображений" if ru else "Image processing preset")
        for key, (russian, english) in IMAGE_PRESET_LABELS.items():
            self.image_preset.setItemText(self.image_preset.findData(key), russian if ru else english)
        self.image_max_side_label.setText("Максимальная сторона (пикс.)" if ru else "Maximum image side (px)")
        self.image_brightness_label.setText("Яркость" if ru else "Brightness")
        self.image_contrast_label.setText("Контраст" if ru else "Contrast")
        self.image_whiten_background_label.setText("Осветление фона" if ru else "Background whitening")
        self.image_gray_levels_label.setText("Уровни серого" if ru else "Gray levels")
        self.image_dither_label.setText("Дизеринг" if ru else "Dithering")
        self.image_gray_levels.setItemText(0, "Авто" if ru else "Automatic")
        self.image_dither.setItemText(0, "Нет" if ru else "None")
        self.image_dither.setItemText(1, "Аткинсон" if ru else "Atkinson")
        self.image_dither.setItemText(2, "Флойд — Стейнберг" if ru else "Floyd–Steinberg")
        self.jpeg_quality_label.setText("Качество JPEG" if ru else "JPEG quality")
        self.split_target_label.setText("Размер главы (КБ)" if ru else "Target chapter size (KB)")
        self.output_compression_label.setText("Сжатие EPUB" if ru else "EPUB compression")
        self.long_section_threshold_label.setText("Порог длинной главы (слов)" if ru else "Long section threshold (words)")
        self.concurrent_books_label.setText("Одновременно загружать и конвертировать книг" if ru else "Books loaded and converted simultaneously")
        self.grayscale.setText("Оттенки серого" if ru else "Grayscale")
        self.optimize_images.setText("Оптимизировать изображения для E-Ink" if ru else "Optimize images for E-Ink")
        self.optimize_cover_images.setText("Оптимизировать обложку" if ru else "Optimize cover")
        self.optimize_interior_images.setText("Оптимизировать изображения внутри книги" if ru else "Optimize interior images")
        self.add_files_button.setText("Добавить книги…" if ru else "Add books…")
        self.add_folder_button.setText("Добавить папку…" if ru else "Add folder…")
        self.remove_button.setText("Удалить выбранное" if ru else "Remove selected")
        self.output_label.setText("Формат вывода:" if ru else "Output format:")
        self.clean.setText("Нормализовать при конвертации" if ru else "Normalize during conversion")
        self.repair_resources.setText("Исправлять однозначные пути ресурсов EPUB" if ru else "Repair unique EPUB resource paths")
        self.engine_label.setText("Движок:" if ru else "Engine:")
        self.advanced_toggle.setText("Дополнительные настройки" if ru else "Advanced settings")
        self.convert_button.setText("Конвертировать" if ru else "Convert")
        self.status.setText("Готово" if ru else "Ready")
        self.split_chapters.setText("Разделять EPUB по существующим заголовкам" if ru else "Split EPUB at existing chapter headings")
        self.preview_split_button.setText("Предпросмотр разделения" if ru else "Preview chapter split")
        self.audit_resources_button.setText("Проверить ресурсы EPUB…" if ru else "Audit EPUB resources…")
        self.image_preview_button.setText("Предпросмотр изображений…" if ru else "Preview images…")
        self.metadata_button.setText("Изменить метаданные…" if ru else "Edit metadata…")
        self.txt_encoding_label.setText("Кодировка TXT / Markdown" if ru else "TXT / Markdown encoding")
        self.txt_line_mode_label.setText("Обработка строк TXT" if ru else "TXT line handling")
        self.paragraph_detection_label.setText("Определение абзацев" if ru else "Paragraph detection")
        self.pdf_page_size_label.setText("Размер страницы PDF" if ru else "PDF page size")
        self.pdf_ocr_mode_label.setText("Распознавание PDF" if ru else "PDF OCR")
        self.pdf_ocr_language_label.setText("Языки OCR (коды Tesseract)" if ru else "OCR languages (Tesseract codes)")
        self.pdf_ocr_dpi_label.setText("Разрешение OCR (DPI)" if ru else "OCR resolution (DPI)")
        ocr_modes = (("Отключено", "Только страницы без текста", "Все страницы")
                     if ru else ("Off", "Scanned pages only", "All pages"))
        for index, label in enumerate(ocr_modes):
            self.pdf_ocr_mode.setItemText(index, label)
        self.preserve_metadata.setText("Сохранять метаданные" if ru else "Preserve metadata")
        self.preserve_styles.setText("Сохранять стили" if ru else "Preserve stylesheets")
        self.preserve_internal_links.setText("Сохранять внутренние ссылки" if ru else "Preserve internal links")
        self.preserve_footnotes.setText("Сохранять сноски" if ru else "Preserve footnotes")
        self.preserve_cover.setText("Сохранять обложку" if ru else "Preserve cover")
        self.embed_fonts.setText("Встраивать исходные шрифты" if ru else "Embed source fonts")
        self.rebuild_toc.setText("Перестраивать оглавление по заголовкам" if ru else "Rebuild TOC from headings")
        self.suggest_chapter_splits.setText("Предлагать разделение глав" if ru else "Suggest chapter splits")
        self.paragraph_detection.setItemText(0, "Авто" if ru else "Automatic")
        self.paragraph_detection.setItemText(1, "По пустым строкам" if ru else "Blank lines")
        self.paragraph_detection.setItemText(2, "Каждая строка" if ru else "Every line")
        self.paragraph_detection.setItemText(3, "Весь файл одним абзацем" if ru else "Whole file as one paragraph")
        preset_labels = [("Сбалансированный", "Balanced"), ("Xteink X4–X4 Pro", "Xteink X4-X4 Pro"), ("Xteink X3", "Xteink X3"), ("Архив", "Archive"), ("Компактный", "Compact")]
        for index, (ru_label, en_label) in enumerate(preset_labels):
            self.preset.setItemText(index, ru_label if ru else en_label)
        self.image_profile.setItemText(self.image_profile.findData("generic"), "Универсальный" if ru else "Generic")
        self.image_profile.setItemText(self.image_profile.findData("custom"), "Пользовательский" if ru else "Custom")
        self.txt_encoding.setItemText(0, "Автоопределение" if ru else "Auto detect")
        self.txt_encoding.setItemText(2, "UTF-8 с BOM" if ru else "UTF-8 with BOM")
        self.txt_encoding.setItemText(3, "Windows-1251 (кириллица)" if ru else "Windows-1251 (Cyrillic)")
        self.output_compression.setItemText(0, "Стандартное" if ru else "Standard")
        self.output_compression.setItemText(1, "Максимальное" if ru else "Maximum")
        self.output_compression.setItemText(2, "Быстрое" if ru else "Fast")
        self.engine.setItemText(0, "EInkXT (встроенный)" if ru else "EInkXT Native")
        self.engine.setItemText(1, "Calibre (дополнительно)" if ru else "Calibre (optional)")
        self.engine.setItemText(2, "Авто (сначала встроенный)" if ru else "Auto (native first)")
        self.txt_line_mode.setItemText(0, "Объединять переносы в абзацы" if ru else "Join wrapped lines into paragraphs")
        self.txt_line_mode.setItemText(1, "Каждая строка — отдельный абзац" if ru else "Keep each line as a paragraph")

    def apply_preset(self) -> None:
        name = self.preset.currentData()
        if not name:
            return
        values = ConversionOptions.preset(name).to_dict()
        self.clean.setChecked(values["cleanup"])
        self.repair_resources.setChecked(values["repair_resources"])
        self.image_preset.setCurrentIndex(0)
        self.image_profile.setCurrentIndex(max(0, self.image_profile.findData(values["image_profile"])))
        self.image_max_side.setValue(values["image_max_side"])
        self.grayscale.setChecked(values["image_grayscale"])
        self.image_brightness.setValue(values["image_brightness"])
        self.image_contrast.setValue(values["image_contrast"])
        self.image_whiten_background.setValue(values["image_whiten_background"])
        self.image_gray_levels.setCurrentIndex(max(0, self.image_gray_levels.findData(values["image_gray_levels"])))
        self.image_dither.setCurrentIndex(self.image_dither.findData(values["image_dither"] or "none"))
        self.optimize_images.setChecked(values["optimize_images"])
        self.jpeg_quality.setValue(values["jpeg_quality"])
        self.split_chapters.setChecked(values["split_chapters"])
        self.split_target_kb.setValue(values["split_target_kb"])
        self.txt_encoding.setCurrentIndex(max(0, self.txt_encoding.findData(values["txt_encoding"])))
        self.txt_line_mode.setCurrentIndex(max(0, self.txt_line_mode.findData(values["txt_line_mode"])))
        self.paragraph_detection.setCurrentIndex(max(0, self.paragraph_detection.findData(values["paragraph_detection"])))
        self.preserve_metadata.setChecked(values["preserve_metadata"])
        self.preserve_styles.setChecked(values["preserve_styles"])
        self.preserve_internal_links.setChecked(values["preserve_internal_links"])
        self.preserve_footnotes.setChecked(values["preserve_footnotes"])
        self.preserve_cover.setChecked(values["preserve_cover"])
        self.embed_fonts.setChecked(values["embed_fonts"])
        self.rebuild_toc.setChecked(values["rebuild_toc"])
        self.output_compression.setCurrentIndex(max(0, self.output_compression.findData(values["output_compression"])))
        self.long_section_threshold_words.setValue(values["long_section_threshold_words"])
        self.suggest_chapter_splits.setChecked(values["suggest_chapter_splits"])
        self.settings.setValue("conversion/preset", name)

    def apply_image_profile(self) -> None:
        profile = self.image_profile.currentData()
        if profile == "custom":
            return
        defaults = ConversionOptions.image_profile_defaults(profile)
        self._applying_image_profile = True
        try:
            self.image_max_side.setValue(defaults["image_max_side"])
        finally:
            self._applying_image_profile = False
        self.jpeg_quality.setValue(defaults["jpeg_quality"])
        if self.image_preset.currentData() == "custom":
            self.optimize_images.setChecked(defaults["optimize_images"])
            self.grayscale.setChecked(defaults["image_grayscale"])
            self.image_gray_levels.setCurrentIndex(0)
            self.image_dither.setCurrentIndex(0)

    def _image_max_side_changed(self, _value: int) -> None:
        if self._applying_image_profile or self.image_profile.currentData() == "custom":
            return
        custom_index = self.image_profile.findData("custom")
        if custom_index >= 0:
            self.image_profile.setCurrentIndex(custom_index)

    def apply_image_preset(self) -> None:
        values = IMAGE_PRESETS.get(self.image_preset.currentData())
        if values is None:
            return
        optimize, brightness, contrast, whitening, levels, dither = values
        self._applying_image_preset = True
        try:
            self.grayscale.setChecked(levels is not None)
            self.optimize_images.setChecked(optimize)
            self.image_brightness.setValue(brightness)
            self.image_contrast.setValue(contrast)
            self.image_whiten_background.setValue(whitening)
            self.image_gray_levels.setCurrentIndex(max(0, self.image_gray_levels.findData(levels)))
            self.image_dither.setCurrentIndex(self.image_dither.findData(dither))
        finally:
            self._applying_image_preset = False

    def mark_image_preset_custom(self) -> None:
        if not self._applying_image_preset:
            self.image_preset.setCurrentIndex(0)

    def refresh_grayscale_controls(self) -> None:
        grayscale = self.grayscale.isChecked()
        self.image_gray_levels.setEnabled(grayscale)
        self.image_dither.setEnabled(grayscale and self.image_gray_levels.currentData() != 256)

    def open_library(self) -> None:
        if not self.convert_button.isEnabled():
            return
        try:
            LibraryDialog(self, self.library, english=self.current_language != "ru",
                          queued=self.files, on_queue=lambda path: self._add_paths([path]),
                          allowed=_is_supported_input, file_filter=_supported_input_filter(),
                          auto_save=self.settings.value("library/auto_save", False, type=bool),
                          on_auto_save=lambda value: self.settings.setValue("library/auto_save", value)).exec()
        except OSError as error:
            QMessageBox.warning(self, self.library_button.text(), str(error))

    def add_files(self) -> None:
        names, _ = QFileDialog.getOpenFileNames(
            self, "Add ebooks", "", _supported_input_filter()
        )
        self._add_paths([Path(name) for name in names])

    def add_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Add folder")
        if folder:
            root = Path(folder)
            paths = [p for p in root.rglob("*") if p.is_file() and _is_supported_input(p)]
            self._add_paths(paths, relative_to=root)

    def _add_paths(self, paths: list[Path], *, relative_to: Path | None = None) -> None:
        rejected = 0
        for path in paths:
            if not _is_supported_input(path):
                rejected += 1
                continue
            if path not in self.files:
                self.files.append(path)
                self.list.addItem(str(path))
                if relative_to is not None:
                    try:
                        relative = path.relative_to(relative_to)
                    except ValueError:
                        relative = None
                    if relative is not None and not relative.is_absolute() and ".." not in relative.parts:
                        self._folder_relative_paths[path] = relative
        count_text = f"{len(self.files)} file(s) in queue"
        if rejected:
            count_text += f" · skipped unsupported: {rejected}"
        self.status.setText(count_text)

    def remove_selected(self) -> None:
        rows = sorted((self.list.row(item) for item in self.list.selectedItems()), reverse=True)
        for row in rows:
            self.list.takeItem(row)
            removed = self.files.pop(row)
            self._folder_relative_paths.pop(removed, None)
            self._metadata_edits.pop(removed, None)
            self._cover_edits.pop(removed, None)
            self._image_optimization_edits.pop(removed, None)
        self.status.setText(f"{len(self.files)} file(s) in queue")

    def preview_chapter_split(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(self, "Choose book for chapter preview")
        if not filename:
            return
        source = Path(filename)
        try:
            ext = source.suffix.lower()
            if ext == ".fb2":
                from ..importers.fb2 import import_fb2
                book = import_fb2(source)
            elif ext in {".epub", ".kepub", ".epub2", ".epub3"} or source.name.lower().endswith(".kepub.epub"):
                from ..importers.epub import import_epub
                book = import_epub(source)
            elif ext == ".mobi":
                from ..importers.mobi import import_mobi
                book = import_mobi(source)
            elif ext == ".txt":
                from ..importers.text import import_txt
                book = import_txt(source)
            elif ext in {".md", ".markdown"}:
                from ..importers.text import import_markdown
                book = import_markdown(source)
            else:
                raise ValueError(f"Native structure preview is not available for {ext}")
            from ..engine.chapter_split import preview_chapter_splits
            entries = preview_chapter_splits(book, target_kb=self.split_target_kb.value())
            from ..engine.structure_audit import analyze_book_structure
            audit = analyze_book_structure(book, long_section_words=self.long_section_threshold_words.value())
            lines = [f"{index}. {entry.title} — ~{entry.estimated_text_bytes / 1024:.1f} KB" +
                     (" (over target; no internal cut)" if entry.exceeds_target else "")
                     for index, entry in enumerate(entries, 1)]
            if self.suggest_chapter_splits.isChecked():
                lines.extend(["", "Structure warnings:"])
                lines.extend(f"{issue.location}: {issue.message}" for issue in audit.issues if issue.kind == "long-section")
                lines.extend(f"Suggested split: {proposal.title} (~{proposal.estimated_words} words)" for proposal in audit.split_proposals)
            QMessageBox.information(self, "Chapter split preview", "\n".join(lines) or "No chapter boundaries found.")
        except Exception as exc:
            QMessageBox.warning(self, "Preview failed", str(exc))


    def audit_resources(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Выберите EPUB для проверки" if self.current_language == "ru" else "Choose EPUB to audit",
            filter="EPUB books (*.epub *.kepub *.epub2 *.epub3);;All files (*)")
        if not filename:
            return
        source = Path(filename)
        try:
            from ..engine.resource_audit import (
                audit_epub_file, apply_css_resource_repairs,
                apply_content_resource_repairs,
            )
            book, report, suggestions = audit_epub_file(source)
            from ..engine.navigation_audit import audit_navigation
            navigation = audit_navigation(book)
            unique = [item for item in suggestions if item.replacement]
            ambiguous = [item for item in suggestions if item.candidates and not item.replacement]
            no_match = [item for item in suggestions if not item.candidates]
            ru = self.current_language == "ru"
            heading = (
                f"Проверено ссылок: {report.checked}\n"
                f"Ссылок из содержимого: {report.content_checked}\n"
                f"CSS-ссылок: {report.css_checked}\n"
                f"Отсутствует: {len(report.missing)}\n"
                f"Отсутствуют в manifest: {len(report.missing_manifest_resources)}\n"
                f"Уникальные предложения: {len(unique)}\n"
                f"Неоднозначные предложения: {len(ambiguous)}\n"
                f"Без кандидатов: {len(no_match)}\n"
                f"Сносок: {navigation.footnotes}\n"
                f"Сиротских сносок: {len(navigation.orphan_footnotes)}\n"
                f"Без обратных ссылок: {len(navigation.missing_backlinks)}\n"
                f"Некорректных обратных ссылок: {len(navigation.broken_backlinks)}\n"
                f"Неразрешённых внутренних фрагментов: {len(navigation.missing_fragments)}"
                if ru else
                f"References checked: {report.checked}\n"
                f"Content references: {report.content_checked}\n"
                f"CSS references: {report.css_checked}\n"
                f"Missing references: {len(report.missing)}\n"
                f"Missing manifest resources: {len(report.missing_manifest_resources)}\n"
                f"Unique repair suggestions: {len(unique)}\n"
                f"Ambiguous suggestions: {len(ambiguous)}\n"
                f"No candidates: {len(no_match)}\n"
                f"Footnotes: {navigation.footnotes}\n"
                f"Orphan footnotes: {len(navigation.orphan_footnotes)}\n"
                f"Missing backlinks: {len(navigation.missing_backlinks)}\n"
                f"Broken backlinks: {len(navigation.broken_backlinks)}\n"
                f"Missing internal fragments: {len(navigation.missing_fragments)}"
            )
            details = ["\n--- Missing references ---", *(report.missing or (["None"])),
                       "\n--- Missing manifest resources ---", *(report.missing_manifest_resources or (["None"])),
                       "\n--- Resource repair suggestions ---"]
            for item in suggestions:
                candidate_text = ", ".join(item.candidates) if item.candidates else "no candidate"
                details.append(f"{item.source}: {item.target} -> {item.replacement or candidate_text} [{item.reason}]")
            details.extend([
                "\n--- Navigation integrity issues ---",
                *([f"{issue.kind}: {issue.location}: {issue.message}" for issue in navigation.issues]
                  or ["None"]),
            ])
            box = QMessageBox(self)
            box.setWindowTitle("Аудит EPUB" if ru else "EPUB audit")
            box.setIcon(QMessageBox.Icon.Information if not report.missing and not navigation.issues else QMessageBox.Icon.Warning)
            box.setText(heading)
            box.setDetailedText("\n".join(details))
            repair_button = None
            if unique or ambiguous:
                repair_button = box.addButton(
                    "Выбрать совпадения и сохранить исправленную копию" if ru else
                    "Review matches and save repaired copy", QMessageBox.ButtonRole.AcceptRole)
            box.addButton(QMessageBox.StandardButton.Close)
            box.exec()
            if repair_button is not None and box.clickedButton() is repair_button:
                confirm = QMessageBox.question(
                    self, "Подтверждение" if ru else "Confirm repairs",
                    (f"Однозначные исправления: {len(unique)}. Неоднозначные совпадения можно выбрать вручную.\nИсходный файл не изменится. Продолжить?" if ru else
                     f"Unique repairs: {len(unique)}. Ambiguous matches can be selected manually.\nThe source file will remain unchanged."),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No)
                if confirm != QMessageBox.StandardButton.Yes:
                    return
                css_approved = {}
                content_approved = {}
                approved_items = [(item, item.replacement) for item in unique]
                for item in ambiguous:
                    prompt = (
                        f"Выберите файл для {item.target}" if ru else
                        f"Choose replacement for {item.target}"
                    )
                    selected, ok = QInputDialog.getItem(
                        self, "Выбор ресурса" if ru else "Choose resource",
                        prompt, list(item.candidates), 0, False)
                    if not ok:
                        return
                    approved_items.append((item, selected))
                for item, replacement in approved_items:
                    if item.body_index is None:
                        css_approved[(item.source, item.target)] = replacement
                    elif item.attribute is not None:
                        content_approved[(item.body_index, item.attribute, item.target)] = replacement
                applied = 0
                applied += apply_css_resource_repairs(book, css_approved)
                applied += apply_content_resource_repairs(book, content_approved)
                destination, _ = QFileDialog.getSaveFileName(
                    self, "Сохранить исправленную копию" if ru else "Save repaired copy",
                    str(source.with_name(source.stem + "_repaired.epub")),
                    "EPUB (*.epub)")
                if not destination:
                    return
                from ..exporters.epub import export_epub
                export_epub(book, Path(destination), version="3.0")
                QMessageBox.information(
                    self, "Готово" if ru else "Completed",
                    (f"Применено исправлений: {applied}\nСохранено: {destination}" if ru else
                     f"Repairs applied: {applied}\nSaved: {destination}"))
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка аудита" if self.current_language == "ru" else "Audit failed", str(exc))

    def _selected_book(self) -> Path | None:
        selected = self.list.selectedItems()
        if len(selected) != 1:
            return None
        return self.files[self.list.row(selected[0])]

    def _refresh_book_actions(self) -> None:
        one_selected = len(self.list.selectedItems()) == 1
        self.image_preview_button.setEnabled(one_selected)
        self.metadata_button.setEnabled(one_selected)

    def edit_metadata(self) -> None:
        source = self._selected_book()
        if source is None:
            return
        from ..engine.native import import_native_book

        russian = self.current_language == "ru"
        try:
            metadata = import_native_book(source, self._conversion_options()).metadata
            dialog = MetadataEditor(self, metadata, self._metadata_edits.get(source, {}), russian=russian)
            if dialog.exec():
                if dialog.edits:
                    self._metadata_edits[source] = dialog.edits
                else:
                    self._metadata_edits.pop(source, None)
        except Exception as error:
            QMessageBox.warning(self, "Метаданные книги" if russian else "Book metadata", str(error))

    def preview_images(self) -> None:
        source = self._selected_book()
        if source is None:
            return
        from ..engine.native import import_native_book

        russian = self.current_language == "ru"
        try:
            options = self._conversion_options()
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
            try:
                book = import_native_book(source, options)
                dialog = ImagePreviewDialog(
                    self, book, options, russian=russian,
                    cover_override=self._cover_edits.get(source, {}),
                    optimization_exclusions=self._image_optimization_edits.get(source, []),
                )
            finally:
                QApplication.restoreOverrideCursor()
            dialog.exec()
            if dialog.cover_override:
                self._cover_edits[source] = dialog.cover_override
            else:
                self._cover_edits.pop(source, None)
            if dialog.optimization_exclusions:
                self._image_optimization_edits[source] = sorted(dialog.optimization_exclusions)
            else:
                self._image_optimization_edits.pop(source, None)
        except Exception as error:
            QMessageBox.warning(self, "Предпросмотр изображений" if russian else "Image preview", str(error))

    def _conversion_options(self, epub_version: str = "auto") -> ConversionOptions:
        return ConversionOptions(
            cleanup=self.clean.isChecked(), backend=self.engine.currentData(),
            repair_resources=self.repair_resources.isChecked(), output_version=epub_version,
            optimize_images=self.optimize_images.isChecked(), optimize_cover_images=self.optimize_cover_images.isChecked(),
            optimize_interior_images=self.optimize_interior_images.isChecked(), image_profile=self.image_profile.currentData(),
            image_max_side=self.image_max_side.value(), image_grayscale=self.grayscale.isChecked(),
            jpeg_quality=self.jpeg_quality.value(), image_brightness=self.image_brightness.value(),
            image_contrast=self.image_contrast.value(), image_whiten_background=self.image_whiten_background.value(),
            image_gray_levels=self.image_gray_levels.currentData(), image_dither=self.image_dither.currentData(),
            split_chapters=self.split_chapters.isChecked(), split_target_kb=self.split_target_kb.value(),
            txt_encoding=self.txt_encoding.currentData(), txt_line_mode=self.txt_line_mode.currentData(),
            paragraph_detection=self.paragraph_detection.currentData(), pdf_page_size=self.pdf_page_size.currentData(),
            pdf_ocr_mode=self.pdf_ocr_mode.currentData(),
            pdf_ocr_language=self.pdf_ocr_language.currentText().strip(),
            pdf_ocr_dpi=self.pdf_ocr_dpi.value(), pdf_searchable_overlay=self.pdf_searchable_overlay.isChecked(),
            preserve_metadata=self.preserve_metadata.isChecked(), preserve_styles=self.preserve_styles.isChecked(),
            preserve_internal_links=self.preserve_internal_links.isChecked(), preserve_footnotes=self.preserve_footnotes.isChecked(),
            preserve_cover=self.preserve_cover.isChecked(), embed_fonts=self.embed_fonts.isChecked(),
            rebuild_toc=self.rebuild_toc.isChecked(), output_compression=self.output_compression.currentData(),
            long_section_threshold_words=self.long_section_threshold_words.value(),
            suggest_chapter_splits=self.suggest_chapter_splits.isChecked(),
        ).validate()

    def convert(self) -> None:
        if not self.files:
            QMessageBox.information(self, "No books", "Add one or more books first.")
            return
        extension, epub_version = output_spec(self.format.currentText())
        options = self._conversion_options(epub_version)
        if self._metadata_edits and not supports_metadata_overrides(Path(f"book.{extension}"), options.backend):
            russian = self.current_language == "ru"
            QMessageBox.information(
                self, "Метаданные книги" if russian else "Book metadata",
                "Для применения изменений выберите EPUB, FB2, FB3, MOBI или AZW3 и встроенный движок."
                if russian else "Choose EPUB, FB2, FB3, MOBI or AZW3 and the native engine to apply the metadata edits.",
            )
            return
        if self._cover_edits and (not supports_cover_override(Path(f"book.{extension}")) or options.backend == "calibre"):
            russian = self.current_language == "ru"
            QMessageBox.information(
                self, "Обложка книги" if russian else "Book cover",
                "Для изменения обложки выберите EPUB, FB2, FB3, MOBI или KF8 и встроенный движок."
                if russian else "Choose EPUB, FB2, FB3, MOBI or KF8 and the native engine to edit the cover.",
            )
            return
        if self._image_optimization_edits and options.backend == "calibre":
            russian = self.current_language == "ru"
            QMessageBox.information(
                self, "Изображения книги" if russian else "Book images",
                "Исключения обработки изображений требуют встроенного движка."
                if russian else "Per-image optimization exclusions require the native engine.",
            )
            return
        output_dir = QFileDialog.getExistingDirectory(self, "Choose output folder")
        if not output_dir:
            return

        concurrency = max(1, min(8, self.concurrent_books.value()))
        for key, value in options.to_dict().items():
            if key != "metadata_overrides":
                self.settings.setValue("conversion/" + key, value)
        self.settings.setValue("conversion/concurrent_books", concurrency)
        self.settings.setValue("conversion/image_processing_preset", self.image_preset.currentData())

        # Queue entries remain filesystem paths; each worker opens its own
        # source only when a worker slot becomes available.
        jobs: list[tuple[Path, Path]] = []
        reserved: set[Path] = set()
        for source in self.files:
            source_base = source.name
            for compound in (".fb2.zip", ".fb3.zip", ".fbz"):
                if source_base.lower().endswith(compound):
                    source_base = source_base[:-len(compound)]
                    break
            else:
                source_base = source.stem
            relative = self._folder_relative_paths.get(source)
            relative_parent = relative.parent if relative is not None else Path()
            destination = Path(output_dir) / relative_parent / f"{source_base}.{extension}"
            suffix = 1
            while destination.exists() or destination in reserved:
                suffix += 1
                destination = Path(output_dir) / relative_parent / f"{source_base}_{suffix}.{extension}"
            reserved.add(destination)
            destination.parent.mkdir(parents=True, exist_ok=True)
            jobs.append((source, destination))

        failures: list[str] = []
        library_failures: list[str] = []
        destinations = dict(jobs)
        auto_library = self.settings.value("library/auto_save", False, type=bool)
        completed = 0
        self.convert_button.setEnabled(False)
        self.library_button.setEnabled(False)
        executor = ThreadPoolExecutor(max_workers=concurrency, thread_name_prefix="einkxt-convert")
        pending = {
            executor.submit(convert_file, source, destination,
                            clean=options.cleanup, backend=options.backend,
                            options=replace(options, metadata_overrides=self._metadata_edits.get(source, {}),
                                            cover_override=self._cover_edits.get(source, {}),
                                            image_optimization_exclusions=self._image_optimization_edits.get(source, []))): source
            for source, destination in jobs
        }
        try:
            while pending:
                done, _ = wait(tuple(pending), timeout=0.1, return_when=FIRST_COMPLETED)
                for future in done:
                    source = pending.pop(future)
                    try:
                        future.result()
                        if auto_library:
                            try:
                                self.library.add(destinations[source])
                            except Exception as exc:
                                library_failures.append(f"{source.name}: {exc}")
                    except Exception as exc:
                        failures.append(f"{source.name}: {exc}")
                    completed += 1
                self.status.setText(
                    f"Converting {completed}/{len(jobs)} · {len(pending)} active/queued"
                )
                QApplication.processEvents()
        finally:
            executor.shutdown(wait=True, cancel_futures=False)
            self.convert_button.setEnabled(True)
            self.library_button.setEnabled(True)

        if library_failures:
            QMessageBox.warning(self, self.library_button.text(), "\n".join(library_failures))
        if failures:
            QMessageBox.warning(self, "Conversion completed with errors", "\n\n".join(failures))
            self.status.setText(f"Finished with {len(failures)} error(s)")
        else:
            QMessageBox.information(self, "Finished", "All queued books were converted.")
            self.status.setText("Conversion complete")


def run() -> int:
    app = QApplication(sys.argv)
    window = MainWindow()
    if os.environ.get("EINKXT_SMOKE_TEST") == "1":
        # Verify the packaged Qt application can initialize without opening
        # an interactive window; used by the cross-platform bundle CI.
        assert window.windowTitle() == "EInkXT Book Converter"
        assert window.convert_button is not None
        assert not window.windowIcon().isNull()
        window.close()
        app.quit()
        return 0
    window.show()
    return app.exec()
