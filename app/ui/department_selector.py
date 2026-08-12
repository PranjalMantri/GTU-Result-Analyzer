"""Department selection widget: a dropdown populated dynamically from the loaded dataset."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QGroupBox, QVBoxLayout, QWidget


class DepartmentSelector(QGroupBox):
    """Groupbox containing the department-choice dropdown.

    Populated dynamically from the loaded dataset's unique BR_NAME values.
    """

    selection_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Department", parent)

        self._combo = QComboBox()
        self._combo.currentTextChanged.connect(self.selection_changed.emit)

        layout = QVBoxLayout()
        layout.addWidget(self._combo)
        self.setLayout(layout)

    def set_departments(self, departments: list[str]) -> None:
        self._combo.clear()
        if departments:
            self._combo.addItems(departments)

    @property
    def selected_department(self) -> str | None:
        return self._combo.currentText() or None
