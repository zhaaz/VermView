from PySide6.QtCore import QEvent, QPoint, QSortFilterProxyModel, Qt
from PySide6.QtWidgets import QComboBox, QFrame, QLineEdit, QListView, QVBoxLayout


class SearchCombo(QComboBox):
    """Filter the popup without changing the saved selection until confirmed."""

    def __init__(self):
        super().__init__()
        self.setMinimumContentsLength(12)
        self.setSizeAdjustPolicy(self.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.panel = QFrame(self, Qt.WindowType.Popup)
        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(5, 5, 5, 5)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Suchen …")
        self.search.setClearButtonEnabled(True)
        self.results = QListView()
        self.results.setEditTriggers(QListView.EditTrigger.NoEditTriggers)
        self.results.setUniformItemSizes(True)
        self.results.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.proxy = QSortFilterProxyModel(self)
        self.proxy.setSourceModel(self.model())
        self.proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.results.setModel(self.proxy)
        layout.addWidget(self.search)
        layout.addWidget(self.results)
        self.search.textChanged.connect(self._filter)
        self.search.installEventFilter(self)
        self.results.clicked.connect(self._choose)

    def _filter(self, text):
        self.proxy.setFilterFixedString(text.strip())
        self.results.setCurrentIndex(self.proxy.index(0, 0))

    def _choose(self, index):
        if index.isValid():
            row = self.proxy.mapToSource(index).row()
            self.panel.hide()
            self.setCurrentIndex(row)
            self.setFocus()

    def showPopup(self):
        self.search.clear()
        bounds = self.screen().availableGeometry()
        width = min(bounds.width(), max(260, self.width()))
        row_height = max(38, self.results.sizeHintForRow(0))
        height = min(340, 64 + row_height * max(2, self.count()))
        pos = self.mapToGlobal(QPoint(0, self.height()))
        x = max(bounds.left(), min(pos.x(), bounds.right() - width + 1))
        y = pos.y() if pos.y() + height <= bounds.bottom() else pos.y() - self.height() - height
        self.panel.setGeometry(x, max(bounds.top(), y), width, height)
        self.panel.show()
        self.results.setCurrentIndex(self.proxy.index(max(0, self.currentIndex()), 0))
        self.search.setFocus()

    def keyPressEvent(self, event):
        if event.text().isprintable() and event.text().strip():
            self.showPopup()
            self.search.setText(event.text())
            return
        super().keyPressEvent(event)

    def eventFilter(self, obj, event):
        if obj is self.search and event.type() == QEvent.Type.KeyPress:
            key = event.key()
            if key == Qt.Key.Key_Escape:
                self.panel.hide()
                return True
            if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                self._choose(self.results.currentIndex())
                return True
            if key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
                row = self.results.currentIndex().row() + (1 if key == Qt.Key.Key_Down else -1)
                if 0 <= row < self.proxy.rowCount():
                    self.results.setCurrentIndex(self.proxy.index(row, 0))
                return True
        return super().eventFilter(obj, event)
