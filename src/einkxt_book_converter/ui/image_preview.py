from __future__ import annotations

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QSize, Qt
from PySide6.QtGui import QImageReader, QPixmap
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from ..book_model import BookDocument
from ..conversion_options import ConversionOptions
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
    ) -> None:
        super().__init__(parent)
        self._russian = russian
        self._options = options
        self._index = 0
        self._images = [
            (path, media, payload)
            for path, (media, payload) in book.resources.items()
            if media.lower().startswith("image/")
        ]
        if book.cover_bytes is not None:
            cover = next((entry for entry in self._images if entry[2] is book.cover_bytes), None)
            if cover is not None:
                self._images.remove(cover)
            else:
                cover = ("", book.cover_media_type or "application/octet-stream", book.cover_bytes)
            self._images.insert(0, (self._label("Обложка", "Cover"), cover[1], cover[2]))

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
        if not self._images:
            self._name.setText(self._label("В книге нет встроенных изображений.", "This book has no embedded images."))
            return
        path, media, data = self._images[self._index]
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
            elif self._options.optimize_images:
                result, output_media = optimize_image(data, media, **image_optimization_settings(self._options))
                self._display(self._processed, result, _FORMATS[output_media.split(";", 1)[0].strip().lower()])
            else:
                self._status.setText(self._label(
                    "Включите оптимизацию изображений, чтобы увидеть результат.",
                    "Enable image optimization to preview the processed image.",
                ))
        except (OSError, ValueError, RuntimeError) as error:
            self._status.setText(self._label(f"Ошибка предпросмотра: {error}", f"Preview failed: {error}"))
