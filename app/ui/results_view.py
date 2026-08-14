"""Results display widget: a read-only table bound to an AnalysisResult."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor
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
    
    Supports both single-table format (rows/columns) and multi-section format.
    For multi-section results, displays sections with titled headers.
    """

    def __init__(self, result: AnalysisResult | None = None) -> None:
        super().__init__()
        self._result = result
        self._display_rows: list[list[Any]] = []
        self._display_columns: list[str] = []
        self._section_title_rows: set[int] = set()  # Track which rows are section titles
        self._update_display()

    def _update_display(self) -> None:
        """Update display data from result (handles both single-table and multi-section formats)."""
        self._display_rows = []
        self._display_columns = []
        self._section_title_rows = set()
        
        if self._result is None:
            return
        
        if self._result.sections:
            # Multi-section format: insert section titles as separators
            if self._result.sections:
                first_section = self._result.sections[0]
                self._display_columns = first_section.columns
                
                for section in self._result.sections:
                    # Add section title row (bold, spanning all columns)
                    title_row = [section.title] + [""] * (len(self._display_columns) - 1)
                    self._section_title_rows.add(len(self._display_rows))
                    self._display_rows.append(title_row)
                    
                    # Add section data rows
                    self._display_rows.extend(section.rows)
                    
                    # Add empty separator row (except after the last section)
                    if section != self._result.sections[-1]:
                        self._display_rows.append([""] * len(self._display_columns))
        elif self._result.rows is not None and self._result.columns is not None:
            # Single-table format
            self._display_columns = self._result.columns
            self._display_rows = self._result.rows

    def set_result(self, result: AnalysisResult | None) -> None:
        self.beginResetModel()
        self._result = result
        self._update_display()
        self.endResetModel()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        if self._result is None:
            return 0
        return len(self._display_rows)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        if self._result is None:
            return 0
        return len(self._display_columns)

    def data(self, index: QModelIndex, role: int = Qt.DisplayRole) -> Any:
        if self._result is None or not index.isValid():
            return None
        
        row_idx = index.row()
        col_idx = index.column()
        
        # Check if this is a section title row
        if row_idx in self._section_title_rows:
            if role == Qt.DisplayRole:
                return self._display_rows[row_idx][col_idx]
            if role == Qt.BackgroundRole:
                return QColor(200, 200, 200)  # Light gray background
            if role == Qt.TextAlignmentRole:
                return Qt.AlignLeft | Qt.AlignVCenter
            return None
        
        # Check if this is an empty separator row
        if all(cell == "" for cell in self._display_rows[row_idx]):
            return None
        
        # Regular data row
        if role in (Qt.DisplayRole, Qt.ToolTipRole):
            value = self._display_rows[row_idx][col_idx]
            column_name = self._display_columns[col_idx]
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
        if orientation == Qt.Horizontal and self._display_columns:
            return self._display_columns[section]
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
