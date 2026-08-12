"""File selection widget: label showing chosen file + Browse button."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

_FILE_FILTER = "Result Files (*.xls *.xlsx *.htm *.html *.csv);;All Files (*)"
_PLACEHOLDER_TEXT = "No file selected"


class FileSelector(QGroupBox):
    """Groupbox containing a read-only path label and a Browse button."""

    file_selected = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Input File", parent)
        self._selected_path: str | None = None

        self._path_label = QLabel(_PLACEHOLDER_TEXT)
        self._path_label.setStyleSheet("color: #888; padding: 4px;")
        self._path_label.setWordWrap(True)

        self._browse_button = QPushButton("Browse")
        self._browse_button.clicked.connect(self._on_browse_clicked)

        layout = QHBoxLayout()
        layout.addWidget(self._path_label, stretch=1)
        layout.addWidget(self._browse_button)
        self.setLayout(layout)

    def _on_browse_clicked(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Select Result File", "", _FILE_FILTER
        )
        if not path:
            return
        self._selected_path = path
        self._path_label.setText(Path(path).name)
        self._path_label.setStyleSheet("color: #e0e0e0; padding: 4px; font-weight: bold;")
        self.file_selected.emit(path)

    @property
    def selected_path(self) -> str | None:
        return self._selected_path
