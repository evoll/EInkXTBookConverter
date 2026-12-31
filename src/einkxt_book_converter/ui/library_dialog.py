"""Desktop library and local text reader, using the existing native importers."""
from __future__ import annotations

from pathlib import Path
from typing import Callable

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QIcon, QKeySequence, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QListView, QMessageBox, QPushButton, QPlainTextEdit, QSpinBox, QScrollArea, QVBoxLayout,
)

from ..library import BookLibrary, LibraryBook, split_reader_text, search_reader_sections


def _reader_shortcuts(dialog, previous, following):
    # Explicit section or PDF page shortcuts do not steal ordinary text
    # selection and scrolling from the focused content widget.
    for sequence, callback in (("Alt+Left", previous), ("Alt+Right", following)):
        shortcut = QShortcut(QKeySequence(sequence), dialog)
        shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        shortcut.activated.connect(callback)


class ReaderDialog(QDialog):
    def __init__(self, parent, library: BookLibrary, book: LibraryBook, english: bool):
        super().__init__(parent)
        self.library, self.book = library, book
        self.english = english
        self.setWindowTitle(book.title)
        self.resize(800, 700)
        self.parts = split_reader_text(library.read_text(book))
        self.position = min(book.position, len(self.parts) - 1)
        self.bookmarks = {i for i in library.read_bookmarks(book) if 0 <= i < len(self.parts)}
        layout = QVBoxLayout(self)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.installEventFilter(self)
        font = self.text.font()
        font.setPointSize(16)
        self.text.setFont(font)
        layout.addWidget(self.text)
        reader_controls = QHBoxLayout()
        self.font_size = QSpinBox()
        self.font_size.setRange(12, 32)
        self.font_size.setValue(16)
        self.font_size.valueChanged.connect(self.change_font)
        reader_controls.addWidget(QLabel("Font size" if english else "Размер шрифта"))
        reader_controls.addWidget(self.font_size)
        search = QPushButton("Search book" if english else "Поиск по книге")
        search.clicked.connect(self.open_search)
        reader_controls.addWidget(search)
        self.bookmark_button = QPushButton()
        self.bookmark_button.clicked.connect(self.open_bookmarks)
        reader_controls.addWidget(self.bookmark_button)
        reader_controls.addStretch()
        self.section = QSpinBox()
        self.section.setRange(1, len(self.parts))
        self.section.setValue(self.position + 1)
        reader_controls.addWidget(QLabel("Section" if english else "Раздел"))
        reader_controls.addWidget(self.section)
        jump = QPushButton("Go" if english else "Перейти")
        jump.clicked.connect(lambda: self.go(self.section.value() - 1))
        reader_controls.addWidget(jump)
        layout.addLayout(reader_controls)
        bar = QHBoxLayout()
        self.previous = QPushButton("Previous" if english else "Назад")
        self.next = QPushButton("Next" if english else "Далее")
        self.progress = QLabel()
        self.previous.clicked.connect(lambda: self.move(-1))
        self.next.clicked.connect(lambda: self.move(1))
        bar.addWidget(self.previous)
        bar.addStretch()
        bar.addWidget(self.progress)
        bar.addStretch()
        bar.addWidget(self.next)
        layout.addLayout(bar)
        _reader_shortcuts(self, lambda: self.move(-1), lambda: self.move(1))
        self.show_part()

    def eventFilter(self, watched, event):
        if watched is self.text and event.type() == QEvent.Type.KeyPress and event.modifiers() == Qt.KeyboardModifier.NoModifier:
            bar = self.text.verticalScrollBar()
            if event.key() == Qt.Key.Key_PageDown and bar.value() >= bar.maximum() and self.position + 1 < len(self.parts):
                self.move(1)
                return True
            if event.key() == Qt.Key.Key_PageUp and bar.value() <= bar.minimum() and self.position > 0:
                self.move(-1)
                bar.setValue(bar.maximum())
                return True
        return super().eventFilter(watched, event)

    def _refresh_bookmark_label(self):
        marked = self.position in self.bookmarks
        label = "Bookmarks" if self.english else "Закладки"
        self.bookmark_button.setText(("★ " if marked else "") + label)

    def update_bookmark(self, section: int, remove: bool = False):
        if not 0 <= section < len(self.parts):
            return
        updated = set(self.bookmarks)
        if remove or section in updated:
            updated.discard(section)
        else:
            updated.add(section)
        try:
            self.library.save_bookmarks(self.book, sorted(updated))
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, self.windowTitle(), str(error))
            return
        self.bookmarks = updated
        self._refresh_bookmark_label()

    def open_bookmarks(self):
        dialog = ReaderBookmarksDialog(self, self.parts, self.position, self.bookmarks, self.english)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.action is not None:
            action, section = dialog.action
            if action == "go":
                self.go(section)
            else:
                self.update_bookmark(section, remove=action == "remove")

    def open_search(self):
        dialog = ReaderSearchDialog(self, self.parts, self.english)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected_section is not None:
            self.go(dialog.selected_section)

    def show_part(self):
        self.text.setPlainText(self.parts[self.position])
        self._refresh_bookmark_label()
        self.section.setValue(self.position + 1)
        self.progress.setText(f"{self.position + 1} / {len(self.parts)}")
        self.previous.setEnabled(self.position > 0)
        self.next.setEnabled(self.position + 1 < len(self.parts))

    def change_font(self, size: int):
        font = self.text.font()
        font.setPointSize(size)
        self.text.setFont(font)

    def move(self, delta: int):
        self.go(self.position + delta)

    def go(self, position: int):
        if position == self.position or not 0 <= position < len(self.parts):
            return
        try:
            self.book = self.library.save_position(self.book, position)
        except OSError as error:
            QMessageBox.warning(self, self.windowTitle(), str(error))
            return
        self.position = position
        self.show_part()


class PdfReaderDialog(QDialog):
    def __init__(self, parent, library: BookLibrary, book: LibraryBook, renderer, english: bool):
        super().__init__(parent)
        self.library, self.book, self.renderer = library, book, renderer
        self.t = lambda ru, en: en if english else ru
        self.position = min(library.read_pdf_position(book), renderer.page_count - 1)
        self.setWindowTitle(book.title)
        self.resize(850, 730)
        layout = QVBoxLayout(self)
        self.scroll = QScrollArea()
        self.scroll.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image = QLabel()
        self.scroll.setWidget(self.image)
        layout.addWidget(self.scroll, 1)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        bar = QHBoxLayout()
        self.previous = QPushButton(self.t("Назад", "Previous"))
        self.previous.clicked.connect(lambda: self.go(self.position - 1))
        self.next = QPushButton(self.t("Далее", "Next"))
        self.next.clicked.connect(lambda: self.go(self.position + 1))
        self.page = QSpinBox()
        self.page.setRange(1, renderer.page_count)
        self.progress = QLabel()
        jump = QPushButton(self.t("Перейти", "Go"))
        jump.clicked.connect(lambda: self.go(self.page.value() - 1))
        self.zoom = QSpinBox()
        self.zoom.setRange(50, 300)
        self.zoom.setValue(100)
        self.zoom.setSuffix("%")
        self.zoom.valueChanged.connect(self.fit_page)
        for widget in (self.previous, self.page, self.progress, jump, self.next):
            bar.addWidget(widget)
        bar.addStretch()
        bar.addWidget(QLabel(self.t("Масштаб", "Zoom")))
        bar.addWidget(self.zoom)
        layout.addLayout(bar)
        self.pixmap = QPixmap()
        _reader_shortcuts(self, lambda: self.go(self.position - 1), lambda: self.go(self.position + 1))
        self.go(self.position)

    def go(self, page: int):
        if not 0 <= page < self.renderer.page_count:
            return
        try:
            pixmap = QPixmap()
            if not pixmap.loadFromData(self.renderer.render(page)):
                raise ValueError(self.t("Не удалось открыть страницу", "Could not open page"))
        except Exception as error:
            self.status.setText(str(error))
            return
        self.position = page
        self.pixmap = pixmap
        self.status.clear()
        try:
            self.library.save_pdf_position(self.book, page)
        except (OSError, ValueError) as error:
            self.status.setText(str(error))
        self.page.setValue(page + 1)
        self.progress.setText(f"/ {self.renderer.page_count}")
        self.previous.setEnabled(page > 0)
        self.next.setEnabled(page + 1 < self.renderer.page_count)
        self.fit_page()
        self.scroll.horizontalScrollBar().setValue(0)
        self.scroll.verticalScrollBar().setValue(0)

    def fit_page(self, *_):
        if not hasattr(self, "pixmap") or self.pixmap.isNull():
            return
        # The zoom value is relative to fitting the page in the viewport.
        viewport = self.scroll.viewport().size()
        factor = self.zoom.value() / 100
        size = QSize(max(1, int(viewport.width() * factor)), max(1, int(viewport.height() * factor)))
        scaled = self.pixmap.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation)
        self.image.setPixmap(scaled)
        self.image.resize(scaled.size())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_page()


class ReaderBookmarksDialog(QDialog):
    def __init__(self, parent, parts: list[str], position: int, bookmarks: set[int], english: bool):
        super().__init__(parent)
        self.position = position
        self.ordered = sorted(bookmarks)
        self.action: tuple[str, int] | None = None
        self.t = lambda ru, en: en if english else ru
        self.setWindowTitle(self.t("Закладки", "Bookmarks"))
        self.resize(540, 430)
        layout = QVBoxLayout(self)
        toggle = QPushButton(self.t("Убрать текущую закладку", "Remove current bookmark")
                             if position in bookmarks else self.t("Добавить текущий раздел", "Bookmark current section"))
        toggle.clicked.connect(lambda: self.finish("toggle", position))
        layout.addWidget(toggle)
        self.results = QListWidget()
        self.results.setWordWrap(True)
        for index in self.ordered:
            excerpt = " ".join(parts[index].strip()[:90].split())
            self.results.addItem(f'{self.t("Раздел", "Section")} {index + 1} · {excerpt}')
        self.results.itemActivated.connect(lambda _: self.choose("go"))
        layout.addWidget(self.results, 1)
        controls = QHBoxLayout()
        go = QPushButton(self.t("Перейти", "Go"))
        go.clicked.connect(lambda: self.choose("go"))
        remove = QPushButton(self.t("Удалить закладку", "Remove bookmark"))
        remove.clicked.connect(lambda: self.choose("remove"))
        close = QPushButton(self.t("Закрыть", "Close"))
        close.clicked.connect(self.reject)
        for button in (go, remove, close):
            controls.addWidget(button)
        layout.addLayout(controls)
        if self.ordered:
            self.results.setCurrentRow(0)
        else:
            go.setEnabled(False)
            remove.setEnabled(False)
            layout.insertWidget(1, QLabel(self.t("Нет закладок", "No bookmarks")))

    def finish(self, action: str, position: int):
        self.action = (action, position)
        self.accept()

    def choose(self, action: str):
        row = self.results.currentRow()
        if 0 <= row < len(self.ordered):
            self.finish(action, self.ordered[row])


class ReaderSearchDialog(QDialog):
    def __init__(self, parent, parts: list[str], english: bool):
        super().__init__(parent)
        self.parts = parts
        self.selected_section: int | None = None
        self.hits: list[tuple[int, str]] = []
        self.t = lambda ru, en: en if english else ru
        self.setWindowTitle(self.t("Поиск по книге", "Search book"))
        self.resize(540, 430)
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.query = QLineEdit()
        self.query.setPlaceholderText(self.t("Слово или фраза", "Word or phrase"))
        self.query.setAccessibleName(self.query.placeholderText())
        self.query.returnPressed.connect(self.search)
        controls.addWidget(self.query, 1)
        find = QPushButton(self.t("Найти", "Find"))
        find.clicked.connect(self.search)
        controls.addWidget(find)
        layout.addLayout(controls)
        self.count = QLabel()
        layout.addWidget(self.count)
        self.results = QListWidget()
        self.results.setWordWrap(True)
        self.results.itemActivated.connect(lambda _: self.choose())
        layout.addWidget(self.results, 1)
        go = QPushButton(self.t("Перейти", "Go"))
        go.clicked.connect(self.choose)
        layout.addWidget(go)

    def search(self):
        self.hits = search_reader_sections(self.parts, self.query.text())
        self.results.clear()
        for index, excerpt in self.hits:
            self.results.addItem(f'{self.t("Раздел", "Section")} {index + 1} · {excerpt}')
        self.count.setText(self.t("Разделов: ", "Sections: ") + str(len(self.hits)))
        if self.hits:
            self.results.setCurrentRow(0)

    def choose(self):
        row = self.results.currentRow()
        if 0 <= row < len(self.hits):
            self.selected_section = self.hits[row][0]
            self.accept()


class LibraryDialog(QDialog):
    def __init__(self, parent, library: BookLibrary, *, english: bool,
                 queued: list[Path], on_queue: Callable[[Path], None],
                 allowed: Callable[[Path], bool], file_filter: str,
                 auto_save: bool, on_auto_save: Callable[[bool], None]):
        super().__init__(parent)
        self.library, self.queued, self.on_queue = library, queued, on_queue
        self.allowed, self.file_filter = allowed, file_filter
        self.t = lambda ru, en: en if english else ru
        self.english = english
        self.setWindowTitle(self.t("Библиотека", "Library"))
        self.resize(850, 600)
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(self.t("Название или автор", "Title or author"))
        self.search.textChanged.connect(self.refresh)
        self.sort = QComboBox()
        for ru, en, key in [("Недавние", "Recent", "recent"), ("Название", "Title", "title"), ("Автор", "Author", "author")]:
            self.sort.addItem(self.t(ru, en), key)
        self.sort.currentIndexChanged.connect(self.refresh)
        controls.addWidget(self.search, 1)
        controls.addWidget(self.sort)
        grid = QCheckBox(self.t("Сетка", "Grid"))
        grid.toggled.connect(self.toggle_grid)
        controls.addWidget(grid)
        self.favorites = QCheckBox(self.t("Избранное", "Favorites"))
        self.favorites.toggled.connect(self.refresh)
        controls.addWidget(self.favorites)
        layout.addLayout(controls)
        self.list = QListWidget()
        self.list.setIconSize(QSize(48, 72))
        self.list.itemDoubleClicked.connect(lambda _: self.read_selected())
        layout.addWidget(self.list, 1)
        buttons = QHBoxLayout()
        for ru, en, fn in [
            ("Добавить книги", "Import books", self.pick),
            ("Из очереди", "From queue", lambda: self.import_paths(list(self.queued))),
            ("Читать", "Read", self.read_selected),
            ("Конвертировать", "Convert", self.queue_selected),
            ("Удалить копию", "Remove copy", self.remove_selected),
        ]:
            button = QPushButton(self.t(ru, en))
            button.clicked.connect(fn)
            buttons.addWidget(button)
        self.favorite_button = QPushButton()
        self.favorite_button.clicked.connect(self.toggle_favorite)
        self.list.currentRowChanged.connect(self.update_favorite_button)
        buttons.addWidget(self.favorite_button)
        layout.addLayout(buttons)
        save = QCheckBox(self.t("Добавлять результаты в библиотеку", "Add conversion results to library"))
        save.setChecked(auto_save)
        save.toggled.connect(on_auto_save)
        layout.addWidget(save)
        self.books: list[LibraryBook] = []
        self.refresh()

    def refresh(self):
        query = self.search.text().strip().casefold()
        sort = self.sort.currentData()
        selected = self.selected()
        self.books = [book for book in self.library.list()
                      if (not self.favorites.isChecked() or book.favorite)
                      and query in f"{book.title} {book.author} {book.name}".casefold()]
        if sort in {"title", "author"}:
            self.books.sort(key=lambda book: getattr(book, sort).casefold())
        self.list.clear()
        for book in self.books:
            progress = self.t(" · Продолжить чтение", " · Continue reading") if book.reading_position else ""
            item = QListWidgetItem(f"{'★ ' if book.favorite else ''}{book.title} · {book.author} · {book.name}{progress}")
            cover = self.library.cover_path(book)
            if cover:
                item.setIcon(QIcon(str(cover)))
            self.list.addItem(item)
        if selected:
            row = next((index for index, book in enumerate(self.books) if book.id == selected.id), -1)
            self.list.setCurrentRow(row)
        self.update_favorite_button()

    def update_favorite_button(self, *_):
        book = self.selected()
        self.favorite_button.setEnabled(book is not None)
        self.favorite_button.setText(self.t("Убрать из избранного", "Remove favorite")
                                     if book and book.favorite else self.t("В избранное", "Add favorite"))

    def toggle_favorite(self):
        book = self.selected()
        if book is None:
            return
        try:
            self.library.set_favorite(book, not book.favorite)
            self.refresh()
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, self.windowTitle(), str(error))

    def toggle_grid(self, enabled: bool):
        self.list.setViewMode(QListView.ViewMode.IconMode if enabled else QListView.ViewMode.ListMode)
        self.list.setIconSize(QSize(100, 150) if enabled else QSize(48, 72))
        self.list.setGridSize(QSize(180, 210) if enabled else QSize())
        self.list.setWordWrap(enabled)


    def selected(self):
        row = self.list.currentRow()
        return self.books[row] if 0 <= row < len(self.books) else None

    def pick(self):
        paths, _ = QFileDialog.getOpenFileNames(self, self.windowTitle(), "", self.file_filter)
        self.import_paths([Path(path) for path in paths])

    def import_paths(self, paths):
        errors = []
        for path in paths:
            try:
                if not self.allowed(path):
                    raise ValueError(self.t("Неподдерживаемый формат", "Unsupported format"))
                self.library.add(path)
            except Exception as error:
                errors.append(f"{path.name}: {error}")
        self.refresh()
        if errors:
            QMessageBox.warning(self, self.windowTitle(), "\n".join(errors))

    def read_selected(self):
        book = self.selected()
        if book:
            try:
                if book.name.lower().endswith(".pdf"):
                    from ..pdf_reader import PdfPageReader
                    with PdfPageReader(self.library.path(book)) as renderer:
                        PdfReaderDialog(self, self.library, book, renderer, self.english).exec()
                else:
                    ReaderDialog(self, self.library, book, self.english).exec()
                self.refresh()
            except Exception as error:
                QMessageBox.warning(self, self.windowTitle(), str(error))

    def queue_selected(self):
        book = self.selected()
        if book:
            self.on_queue(self.library.path(book))
            self.accept()

    def remove_selected(self):
        book = self.selected()
        if not book:
            return
        if self.library.path(book) in self.queued:
            QMessageBox.information(self, self.windowTitle(), self.t(
                "Сначала удалите книгу из очереди конвертации.", "Remove the book from the conversion queue first."))
            return
        if QMessageBox.question(self, self.windowTitle(), self.t(
                "Удалить копию из библиотеки?", "Remove the library copy?")) == QMessageBox.StandardButton.Yes:
            try:
                self.library.remove(book)
                self.refresh()
            except OSError as error:
                QMessageBox.warning(self, self.windowTitle(), str(error))
