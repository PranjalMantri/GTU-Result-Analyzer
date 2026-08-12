"""Results display widget: a read-only table bound to an AnalysisResult."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtWidgets import (
    QGroupBox,
    QHeaderView,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from app.analysis.base import AnalysisResult


class _AnalysisResultTableModel(QAbstractTableModel):
    """Thin, read-only Qt model wrapping an AnalysisResult's rows/columns.

    This is the only place that touches individual "table cells" - the
    analysis code never iterates a table widget, per the separation-of-
    concerns requirement.
    """

    def __init__(self, result: AnalysisResult | None = None) -> None:
        super().__init__()
        self._result = result

    def set_result(self, result: AnalysisResult | None) -> None:
        self.beginResetModel()
        self._result = result
        self.endResetModel()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        if self._result is None:
            return 0
        return len(self._result.rows)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        if self._result is None:
            return 0
        return len(self._result.columns)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if self._result is None or not index.isValid():
            return None
        if role in (Qt.DisplayRole, Qt.ToolTipRole):
            value = self._result.rows[index.row()][index.column()]
            column_name = self._result.columns[index.column()]
            if isinstance(value, float) and "percentage" in column_name.lower():
                return f"{value:.2f}%"
            return str(value)
        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter
        return None

    def headerData(  # noqa: N802
        self, section: int, orientation: Qt.Orientation, role: int = Qt.DisplayRole
    ) -> Any:
        if role != Qt.DisplayRole:
            return None
        if orientation == Qt.Horizontal and self._result is not None:
            return self._result.columns[section]
        if orientation == Qt.Vertical:
            return str(section + 1)
        return None


class ResultsView(QGroupBox):
    """Groupbox wrapping the results QTableView."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__("Results", parent)

        self._model = _AnalysisResultTableModel()
        self._table = QTableView()
        self._table.setModel(self._model)
        self._table.setEditTriggers(QTableView.NoEditTriggers)
        self._table.setSelectionBehavior(QTableView.SelectRows)
        self._table.setAlternatingRowColors(True)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._table.verticalHeader().setVisible(False)

        layout = QVBoxLayout()
        layout.addWidget(self._table)
        self.setLayout(layout)

    def show_result(self, result: AnalysisResult) -> None:
        self._model.set_result(result)

    def clear(self) -> None:
        self._model.set_result(None)
