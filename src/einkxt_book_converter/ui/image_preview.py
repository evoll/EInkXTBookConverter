from __future__ import annotations

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QSize, Qt
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from ..book_model import BookDocument
from ..conversion_options import ConversionOptions
from ..engine.book_images import book_images
from ..engine.eink_optimize import image_optimization_settings, optimize_image


_FORMATS = {"image/png": b"png", "image/jpeg": b"jpeg"}


def _thumbnail(data: bytes, image_format: bytes) -> tuple[QPixmap, QSize]:
    buffer = QBuffer()
    buffer.setData(QByteArray(data))
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer, image_format)
    size = reader.size()
    bounds = QSize(320, 260)
    if size.width() > bounds.width() or size.height() > bounds.height():
        reader.setScaledSize(size.scaled(bounds, Qt.AspectRatioMode.KeepAspectRatio))
    image = reader.read()
    if image.isNull():
        raise ValueError(reader.errorString())
    return QPixmap.fromImage(image), size


class ImagePreviewDialog(QDialog):
    def __init__(
        self, parent: QWidget, book: BookDocument, options: ConversionOptions, *, russian: bool,
        cover_override: dict[str, str] | None = None,
        optimization_exclusions: list[str] | None = None,
    ) -> None:
        super().__init__(parent)
        self._russian = russian
        self._options = options
        self._index = 0
        self._images = book_images(book)
        self.cover_override = dict(cover_override or {})
        self.optimization_exclusions = set(optimization_exclusions or [])

        self.setWindowTitle(self._label("Изображения книги", "Book images"))
        layout = QVBoxLayout(self)
        self._name = QLabel()
        self._name.setTextFormat(Qt.TextFormat.PlainText)
        self._name.setWordWrap(True)
        layout.addWidget(self._name)
        panes = QHBoxLayout()
        self._original = self._add_pane(panes, self._label("Оригинал", "Original"))
        self._processed = self._add_pane(panes, self._label("После обработки", "Processed"))
        layout.addLayout(panes)
        self._status = QLabel()
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._status.setWordWrap(True)
        layout.addWidget(self._status)
        self._optimize_this_image = QCheckBox(self._label(
            "Оптимизировать это изображение при экспорте",
            "Optimize this image on export",
        ))
        self._optimize_this_image.toggled.connect(self._set_optimization_exclusion)
        layout.addWidget(self._optimize_this_image)
        cover_actions = QHBoxLayout()
        self._use_cover = QPushButton(self._label("Использовать как обложку", "Use as cover"))
        self._remove_cover = QPushButton(self._label("Удалить обложку", "Remove cover"))
        self._reset_cover = QPushButton(self._label("Оставить исходную", "Keep original"))
        self._cover_status = QLabel()
        self._cover_status.setWordWrap(True)
        self._use_cover.clicked.connect(self._select_cover)
        self._remove_cover.clicked.connect(self._clear_cover)
        self._reset_cover.clicked.connect(self._reset_cover_override)
        cover_actions.addWidget(self._use_cover)
        cover_actions.addWidget(self._remove_cover)
        cover_actions.addWidget(self._reset_cover)
        cover_actions.addWidget(self._cover_status, 1)
        layout.addLayout(cover_actions)
        if self.cover_override.get("action") == "remove":
            self._cover_status.setText(self._label("Обложка будет удалена при экспорте.", "The cover will be removed on export."))
        elif self.cover_override.get("action") == "set":
            self._cover_status.setText(self._label("Обложка будет заменена при экспорте.", "The cover will be replaced on export."))
        navigation = QHBoxLayout()
        self._previous = QPushButton(self._label("Предыдущее", "Previous"))
        self._next = QPushButton(self._label("Следующее", "Next"))
        self._previous.clicked.connect(lambda: self._move(-1))
        self._next.clicked.connect(lambda: self._move(1))
        navigation.addWidget(self._previous)
        navigation.addWidget(self._next)
        navigation.addStretch()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(self._label("Закрыть", "Close"))
        buttons.rejected.connect(self.reject)
        navigation.addWidget(buttons)
        layout.addLayout(navigation)
        self._refresh()

    def _select_cover(self) -> None:
        asset = self._images[self._index]
        if not asset.path:
            return
        self.cover_override = {"action": "set", "path": asset.path}
        self._cover_status.setText(self._label("Обложка будет заменена при экспорте.", "The cover will be replaced on export."))
        self._reset_cover.setEnabled(True)

    def _clear_cover(self) -> None:
        self.cover_override = {"action": "remove"}
        self._cover_status.setText(self._label("Обложка будет удалена при экспорте.", "The cover will be removed on export."))
        self._reset_cover.setEnabled(True)

    def _reset_cover_override(self) -> None:
        self.cover_override = {}
        self._cover_status.setText(self._label("Будет применена настройка исходной обложки.", "The source cover setting will be used."))
        self._reset_cover.setEnabled(False)

    def _set_optimization_exclusion(self, enabled: bool) -> None:
        if not self._images:
            return
        asset = self._images[self._index]
        key = asset.path or "@cover"
        if enabled:
            self.optimization_exclusions.discard(key)
        else:
            self.optimization_exclusions.add(key)

    def _label(self, ru: str, en: str) -> str:
        return ru if self._russian else en

    @staticmethod
    def _add_pane(parent: QHBoxLayout, title: str) -> tuple[QLabel, QLabel]:
        column = QVBoxLayout()
        column.addWidget(QLabel(title))
        thumbnail = QLabel()
        thumbnail.setAccessibleName(title)
        thumbnail.setFixedSize(320, 260)
        thumbnail.setAlignment(Qt.AlignmentFlag.AlignCenter)
        column.addWidget(thumbnail)
        details = QLabel()
        column.addWidget(details)
        parent.addLayout(column)
        return thumbnail, details

    def _move(self, offset: int) -> None:
        self._index += offset
        self._refresh()

    def _display(self, pane: tuple[QLabel, QLabel], data: bytes, image_format: bytes) -> None:
        thumbnail, details = pane
        pixmap, size = _thumbnail(data, image_format)
        thumbnail.setPixmap(pixmap)
        unit = self._label("байт", "bytes")
        details.setText(f"{size.width()} × {size.height()} · {len(data):,} {unit}")

    def _refresh(self) -> None:
        for thumbnail, details in (self._original, self._processed):
            thumbnail.clear()
            details.clear()
        self._status.clear()
        self._previous.setEnabled(self._index > 0)
        self._next.setEnabled(self._index + 1 < len(self._images))
        can_edit = self._options.backend != "calibre"
        self._use_cover.setEnabled(can_edit and bool(self._images) and bool(self._images[self._index].path))
        self._remove_cover.setEnabled(can_edit and bool(self._images))
        self._reset_cover.setEnabled(can_edit and bool(self.cover_override))
        if not can_edit:
            self._cover_status.setText(self._label(
                "Изменение обложки требует встроенного движка.",
                "Cover edits require the native conversion engine.",
            ))
        if not self._images:
            self._name.setText(self._label("В книге нет встроенных изображений.", "This book has no embedded images."))
            return
        asset = self._images[self._index]
        key = asset.path or "@cover"
        self._optimize_this_image.blockSignals(True)
        self._optimize_this_image.setChecked(key not in self.optimization_exclusions)
        scope_enabled = self._options.optimize_cover_images if asset.cover else self._options.optimize_interior_images
        self._optimize_this_image.setEnabled(bool(self._options.optimize_images and scope_enabled))
        self._optimize_this_image.blockSignals(False)
        path = self._label("Обложка", "Cover") if asset.cover else asset.path
        media, data = asset.media_type, asset.data
        self._name.setText(f"{self._index + 1} / {len(self._images)} · {path}")
        image_format = _FORMATS.get(media.lower().split(";", 1)[0].strip())
        if image_format is None:
            self._status.setText(self._label(
                f"Предпросмотр недоступен. {media} · {len(data):,} байт",
                f"Preview unavailable. {media} · {len(data):,} bytes",
            ))
            return
        try:
            self._display(self._original, data, image_format)
            if self._options.backend == "calibre":
                self._status.setText(self._label(
                    "Обработка изображений доступна во встроенном движке.",
                    "Image processing is available in the native engine.",
                ))
            elif self._options.optimize_images and scope_enabled and key not in self.optimization_exclusions:
                result, output_media = optimize_image(data, media, **image_optimization_settings(self._options))
                self._display(self._processed, result, _FORMATS[output_media.split(";", 1)[0].strip().lower()])
            elif self._options.optimize_images:
                self._status.setText(self._label(
                    "Для этого изображения оптимизация отключена.",
                    "Image optimization is disabled for this image.",
                ))
            else:
                self._status.setText(self._label(
                    "Включите оптимизацию изображений, чтобы увидеть результат.",
                    "Enable image optimization to preview the processed image.",
                ))
        except (OSError, ValueError, RuntimeError) as error:
            self._status.setText(self._label(f"Ошибка предпросмотра: {error}", f"Preview failed: {error}"))
