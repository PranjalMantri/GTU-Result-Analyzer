"""Analysis selection widget: a dropdown populated from the analysis registry."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QComboBox, QGroupBox, QVBoxLayout, QWidget


class AnalysisSelector(QGroupBox):
    """Groupbox containing the analysis-choice dropdown.

    Populated dynamically from ``app.analysis.get_available_analyses()`` -
    it never hardcodes analysis names, so adding a new registered analysis
    automatically makes it appear here with no UI code changes.
    """

    selection_changed = Signal(str)

    def __init__(self, analysis_names: list[str], parent: QWidget | None = None) -> None:
        super().__init__("Analysis", parent)

        self._combo = QComboBox()
        self._combo.addItems(analysis_names)
        self._combo.currentTextChanged.connect(self.selection_changed.emit)

        layout = QVBoxLayout()
        layout.addWidget(self._combo)
        self.setLayout(layout)

    @property
    def selected_analysis(self) -> str | None:
        return self._combo.currentText() or None
