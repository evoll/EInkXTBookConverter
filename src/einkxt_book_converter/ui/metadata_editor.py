from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit,
    QMessageBox, QPlainTextEdit, QScrollArea, QVBoxLayout, QWidget,
)

from ..book_model import BookMetadata
from ..engine.metadata_edit import LIST_FIELDS, validate_metadata_overrides


_FIELDS = {
    "title": ("Название", "Title"),
    "authors": ("Авторы", "Authors"),
    "language": ("Язык", "Language"),
    "series": ("Серия", "Series"),
    "series_index": ("Номер в серии", "Series index"),
    "subjects": ("Темы", "Subjects"),
    "description": ("Описание", "Description"),
    "publisher": ("Издатель", "Publisher"),
    "date": ("Дата", "Date"),
    "identifiers": ("Идентификаторы", "Identifiers"),
}


class MetadataEditor(QDialog):
    def __init__(
        self, parent: QWidget, source: BookMetadata, overrides: dict, *, russian: bool,
    ) -> None:
        super().__init__(parent)
        self._russian = russian
        self._source = source
        self._rows = {}
        self.edits = dict(overrides)
        self.setWindowTitle(self._label("Метаданные книги", "Book metadata"))
        self.resize(540, 620)
        layout = QVBoxLayout(self)
        help_label = QLabel(self._label(
            "Изменения применяются при экспорте EPUB, FB2, FB3, MOBI или AZW3 во встроенном движке. "
            "Отметьте нужные поля. FB3, MOBI и AZW3 не поддерживают поля серии.",
            "Edits apply to native EPUB, FB2, FB3, MOBI or AZW3 export. Select the fields to change. "
            "FB3, MOBI and AZW3 do not support series fields.",
        ))
        help_label.setWordWrap(True)
        layout.addWidget(help_label)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        panel = QWidget()
        form = QFormLayout(panel)
        for field, labels in _FIELDS.items():
            label = self._label(*labels)
            override = QCheckBox(label)
            value = overrides.get(field, getattr(source, field))
            if field in LIST_FIELDS or field == "description":
                editor = QPlainTextEdit()
                editor.setPlainText("\n".join(value) if field in LIST_FIELDS else value)
                editor.setFixedHeight(72 if field == "description" else 54)
                if field in LIST_FIELDS:
                    editor.setPlaceholderText(self._label("По одному значению на строку", "One value per line"))
            else:
                editor = QLineEdit(value)
            editor.setAccessibleName(label)
            override.setChecked(field in overrides)
            editor.setEnabled(override.isChecked())
            override.toggled.connect(editor.setEnabled)
            self._rows[field] = (override, editor)
            form.addRow(override, editor)
        scroll.setWidget(panel)
        layout.addWidget(scroll)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(self._label("Применить", "Apply"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(self._label("Отмена", "Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _label(self, ru: str, en: str) -> str:
        return ru if self._russian else en

    def accept(self) -> None:
        values = {}
        for field, (override, editor) in self._rows.items():
            if override.isChecked():
                value = editor.toPlainText() if isinstance(editor, QPlainTextEdit) else editor.text()
                values[field] = value.splitlines() if field in LIST_FIELDS else value
        try:
            edits = validate_metadata_overrides(values)
            if edits.get("series_index") and not edits.get("series", self._source.series):
                raise ValueError(self._label("Укажите название серии.", "Enter a series name."))
        except ValueError as error:
            QMessageBox.warning(self, self.windowTitle(), str(error))
            return
        self.edits = edits
        super().accept()
