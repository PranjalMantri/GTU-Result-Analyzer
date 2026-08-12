"""
Main application window.

Orchestrates the pipeline: file -> loader -> validator -> analysis ->
results view -> excel export. This module is intentionally the "glue" -
it delegates every non-GUI concern to the app.data / app.analysis /
app.export layers and never contains pandas parsing or aggregation logic
itself.
"""

from __future__ import annotations

import logging
from pathlib import Path
import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.analysis import Analysis, AnalysisResult, get_analysis, get_available_analyses
from app.data.loader import load_result_file
from app.data.models import LoadResult
from app.data.validator import (
    find_unexpected_result_values,
    format_unexpected_values_message,
    validate_required_columns,
)
from app.export.excel import export_to_excel
from app.utils.constants import COL_BR_NAME
from app.utils.errors import AnalysisError, ExportError, FileLoadError

from .analysis_selector import AnalysisSelector
from .department_selector import DepartmentSelector
from .file_selector import FileSelector
from .results_view import ResultsView

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Stylesheet for the entire application window
# ---------------------------------------------------------------------------
_APP_STYLE = """
QMainWindow, QWidget#centralWidget {
    background-color: #f8fafc;
}

/* Group boxes */
QGroupBox {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    margin-top: 14px;
    padding: 16px 12px 12px 12px;
    color: #475569;
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 0.5px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    top: -4px;
    padding: 0 6px;
    color: #0f172a;
    font-size: 11px;
    font-weight: bold;
}

/* Labels inside group boxes */
QLabel {
    color: #334155;
    font-size: 13px;
}

/* Combo box */
QComboBox {
    background-color: #ffffff;
    color: #1e293b;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 12px;
    font-size: 13px;
    min-height: 32px;
}
QComboBox:hover {
    border-color: #94a3b8;
}
QComboBox:focus {
    border-color: #2563eb;
}
QComboBox::drop-down {
    border: none;
    width: 28px;
}
QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #1e293b;
    border: 1px solid #e2e8f0;
    selection-background-color: #eff6ff;
    selection-color: #2563eb;
}

/* Primary buttons (Run Analysis) */
QPushButton#runButton {
    background-color: #2563eb;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 10px 28px;
    font-size: 13px;
    font-weight: bold;
    min-width: 140px;
}
QPushButton#runButton:hover {
    background-color: #1d4ed8;
}
QPushButton#runButton:pressed {
    background-color: #1e40af;
}
QPushButton#runButton:disabled {
    background-color: #e2e8f0;
    color: #94a3b8;
}

/* Secondary button (Download Excel) */
QPushButton#exportButton {
    background-color: #ffffff;
    color: #334155;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 9px 24px;
    font-size: 13px;
    font-weight: bold;
    min-width: 140px;
}
QPushButton#exportButton:hover {
    background-color: #f8fafc;
    color: #0f172a;
    border-color: #94a3b8;
}
QPushButton#exportButton:pressed {
    background-color: #f1f5f9;
}
QPushButton#exportButton:disabled {
    background-color: #ffffff;
    color: #cbd5e1;
    border-color: #f1f5f9;
}

/* Browse button inside FileSelector */
QPushButton {
    background-color: #ffffff;
    color: #334155;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 16px;
    font-size: 13px;
}
QPushButton:hover {
    background-color: #f8fafc;
    color: #0f172a;
    border-color: #94a3b8;
}
QPushButton:pressed {
    background-color: #f1f5f9;
}

/* Table */
QTableView {
    background-color: #ffffff;
    color: #334155;
    gridline-color: #e2e8f0;
    border: 1px solid #e2e8f0;
    border-radius: 6px;
    selection-background-color: #eff6ff;
    selection-color: #2563eb;
    alternate-background-color: #f8fafc;
    font-size: 13px;
}
QHeaderView::section {
    background-color: #f1f5f9;
    color: #475569;
    padding: 10px 6px;
    border: none;
    border-bottom: 1px solid #e2e8f0;
    border-right: 1px solid #e2e8f0;
    font-weight: bold;
    font-size: 12px;
}
QHeaderView::section:last {
    border-right: none;
}

/* Scroll bars */
QScrollBar:vertical {
    background: #f1f5f9;
    width: 8px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #cbd5e1;
    border-radius: 4px;
    min-height: 20px;
}
QScrollBar::handle:vertical:hover {
    background: #94a3b8;
}
QScrollBar:horizontal {
    background: #f1f5f9;
    height: 8px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background: #cbd5e1;
    border-radius: 4px;
    min-width: 20px;
}
QScrollBar::handle:horizontal:hover {
    background: #94a3b8;
}
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }

/* QMessageBox / Error & Dialog Dialogs */
QMessageBox {
    background-color: #ffffff;
}
QMessageBox QLabel {
    color: #1e293b;
    font-size: 13px;
}
QMessageBox QPushButton {
    background-color: #ffffff;
    color: #334155;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 18px;
    font-size: 13px;
    font-weight: 500;
    min-width: 80px;
}
QMessageBox QPushButton:hover {
    background-color: #f8fafc;
    color: #0f172a;
    border-color: #94a3b8;
}
QMessageBox QPushButton:pressed {
    background-color: #f1f5f9;
}

/* Status / info bar */
QLabel#statusLabel {
    color: #64748b;
    font-size: 12px;
    padding: 2px 4px;
}
"""


class MainWindow(QMainWindow):
    """Top-level window for the Result Analyzer application."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Student Result Analyzer")
        self.resize(1050, 680)
        self.setMinimumSize(760, 500)

        self._load_result: LoadResult | None = None
        self._current_analysis_result: AnalysisResult | None = None

        # Apply dark theme
        self.setStyleSheet(_APP_STYLE)

        # Sub-widgets
        self._file_selector = FileSelector()
        self._file_selector.file_selected.connect(self._on_file_selected)

        available_analyses = get_available_analyses()
        self._analysis_selector = AnalysisSelector(available_analyses)
        self._analysis_selector.selection_changed.connect(self._on_analysis_changed)

        self._department_selector = DepartmentSelector()
        if available_analyses:
            self._on_analysis_changed(available_analyses[0])

        self._run_button = QPushButton("▶  Run Analysis")
        self._run_button.setObjectName("runButton")
        self._run_button.clicked.connect(self._on_run_clicked)
        self._run_button.setEnabled(False)

        self._results_view = ResultsView()

        self._export_button = QPushButton("⬇  Download Excel")
        self._export_button.setObjectName("exportButton")
        self._export_button.clicked.connect(self._on_export_clicked)
        self._export_button.setEnabled(False)

        self._status_label = QLabel("Load a result file to begin.")
        self._status_label.setObjectName("statusLabel")

        self._build_layout()

    # --- Layout ---------------------------------------------------------------

    def _build_layout(self) -> None:
        central = QWidget()
        central.setObjectName("centralWidget")
        outer = QVBoxLayout()
        outer.setSpacing(0)
        outer.setContentsMargins(0, 0, 0, 0)

        # Header bar
        header = self._build_header()
        outer.addWidget(header)

        # Main content
        content = QVBoxLayout()
        content.setSpacing(14)
        content.setContentsMargins(20, 16, 20, 16)

        # Top row: file + analysis side by side
        # Top row: file + analysis / department selectors side by side
        top_row = QHBoxLayout()
        top_row.setSpacing(14)
        top_row.addWidget(self._file_selector, stretch=2)

        selectors_layout = QVBoxLayout()
        selectors_layout.setSpacing(10)
        selectors_layout.addWidget(self._analysis_selector)
        selectors_layout.addWidget(self._department_selector)
        selectors_layout.addStretch()

        top_row.addLayout(selectors_layout, stretch=1)
        content.addLayout(top_row)

        # Run button row
        run_row = QHBoxLayout()
        run_row.addStretch(1)
        run_row.addWidget(self._run_button)
        content.addLayout(run_row)

        # Results table
        content.addWidget(self._results_view, stretch=1)

        # Bottom: status + export button
        bottom_row = QHBoxLayout()
        bottom_row.addWidget(self._status_label, stretch=1)
        bottom_row.addWidget(self._export_button)
        content.addLayout(bottom_row)

        outer.addLayout(content)
        central.setLayout(outer)
        self.setCentralWidget(central)

    def _build_header(self) -> QWidget:
        """Build the clean light title bar at the top."""
        header = QWidget()
        header.setFixedHeight(56)
        header.setStyleSheet(
            "background-color: #ffffff;"
            " border-bottom: 1px solid #e2e8f0;"
        )
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 0, 20, 0)

        title = QLabel("🎓  Student Result Analyzer")
        font = QFont()
        font.setPointSize(14)
        font.setBold(True)
        title.setFont(font)
        title.setStyleSheet("color: #0f172a; letter-spacing: 0.5px;")

        subtitle = QLabel("Result Analysis Platform")
        subtitle.setStyleSheet("color: #64748b; font-size: 11px;")
        subtitle.setAlignment(Qt.AlignRight | Qt.AlignVCenter)

        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(subtitle)
        return header

    # --- Event handlers -------------------------------------------------------

    def _on_file_selected(self, path: str) -> None:
        self._set_status("Loading file…")
        try:
            self._load_result = load_result_file(path)
        except FileLoadError as exc:
            self._load_result = None
            self._show_error(
                "Could Not Load File",
                f"{exc}\n\nPlease select the correct file and try again.",
            )
            self._run_button.setEnabled(False)
            self._set_status("File could not be loaded. Please upload the correct file.")
            return
        except Exception:  # noqa: BLE001 - unexpected bug, log full details
            logger.exception("Unexpected error loading file '%s'", path)
            self._load_result = None
            self._show_error(
                "Unexpected Error",
                "An unexpected error occurred while loading the file. "
                "Details have been logged.",
            )
            self._run_button.setEnabled(False)
            self._set_status("File could not be loaded.")
            return

        lr = self._load_result
        logger.info(
            "Loaded '%s': %d rows, %d columns (format=%s)",
            path,
            lr.row_count,
            lr.column_count,
            lr.detected_format,
        )
        self._run_button.setEnabled(True)
        self._results_view.clear()
        self._export_button.setEnabled(False)
        self._current_analysis_result = None

        df = lr.dataframe
        if COL_BR_NAME in df.columns:
            depts = sorted(df[COL_BR_NAME].dropna().astype(str).str.strip().unique())
            self._department_selector.set_departments(depts)
        else:
            self._department_selector.set_departments([])

        self._set_status(
            f"Loaded: {Path(path).name}  ·  {lr.row_count:,} rows  ·  "
            f"{lr.column_count:,} columns  ·  format: {lr.detected_format}"
        )

    def _on_analysis_changed(self, analysis_name: str) -> None:
        try:
            analysis = get_analysis(analysis_name)
            requires_dept = analysis.requires_department
        except Exception:
            requires_dept = False

        self._department_selector.setVisible(requires_dept)

    def _on_run_clicked(self) -> None:
        if self._load_result is None:
            self._show_error("No File Selected", "Please select a result file first.")
            return

        analysis_name = self._analysis_selector.selected_analysis
        if not analysis_name:
            self._show_error("No Analysis Selected", "Please select an analysis to run.")
            return

        try:
            analysis = get_analysis(analysis_name)
        except AnalysisError as exc:
            self._show_error("Analysis Unavailable", str(exc))
            return

        df = self._load_result.dataframe

        validation = validate_required_columns(df, analysis.required_columns)
        if not validation.is_valid:
            self._show_error(
                "Missing Required Columns",
                f"{validation.error_message()}\n\nPlease upload the correct file containing the required columns.",
            )
            return

        # Result-status sanity check is specific to analyses that use RESULT,
        # but is generically useful to surface whenever the column is present.
        if "RESULT" in analysis.required_columns:
            unexpected = find_unexpected_result_values(df)
            if unexpected:
                message = format_unexpected_values_message(unexpected)
                proceed = self._confirm(
                    "Unexpected Result Values",
                    f"{message}\n\nThese rows will be excluded from Pass/Fail "
                    f"counts. Do you want to continue?",
                )
                if not proceed:
                    return

        options = {}
        if analysis.requires_department:
            dept = self._department_selector.selected_department
            if not dept:
                self._show_error(
                    "No Department Selected",
                    "Please select a department from the dropdown before running this analysis."
                )
                return
            options["department"] = dept

        self._set_status("Running analysis…")
        try:
            result = analysis.run(df, options=options)
        except AnalysisError as exc:
            self._show_error("Analysis Failed", str(exc))
            self._set_status("Analysis failed.")
            return
        except Exception:  # noqa: BLE001
            logger.exception("Unexpected error running analysis '%s'", analysis_name)
            self._show_error(
                "Unexpected Error",
                "An unexpected error occurred while running the analysis. "
                "Details have been logged.",
            )
            self._set_status("Analysis failed.")
            return

        self._current_analysis_result = result
        self._results_view.show_result(result)
        self._export_button.setEnabled(not result.is_empty())
        unit = "subject(s)" if analysis.requires_department else "department(s)"
        self._set_status(
            f"Analysis complete: {result.title}  ·  {len(result.rows)} {unit}"
        )

    def _on_export_clicked(self) -> None:
        if self._current_analysis_result is None:
            self._show_error("Nothing To Export", "Run an analysis before exporting.")
            return

        default_name = self._suggested_export_filename()
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Analysis Result", default_name, "Excel Files (*.xlsx)"
        )
        if not path:
            return

        try:
            written_path = export_to_excel(self._current_analysis_result, path)
        except ExportError as exc:
            self._show_error("Export Failed", str(exc))
            return
        except Exception:  # noqa: BLE001
            logger.exception("Unexpected error exporting to '%s'", path)
            self._show_error(
                "Unexpected Error",
                "An unexpected error occurred while exporting. Details have been logged.",
            )
            return

        QMessageBox.information(
            self, "Export Complete", f"Results exported to:\n{written_path}"
        )
        self._set_status(f"Exported to: {written_path}")

    # --- Helpers --------------------------------------------------------------

    def _suggested_export_filename(self) -> str:
        analysis_name = self._analysis_selector.selected_analysis or "analysis_result"
        
        try:
            analysis = get_analysis(analysis_name)
            requires_dept = analysis.requires_department
        except Exception:
            requires_dept = False

        if requires_dept:
            dept_name = self._department_selector.selected_department or "department"
            clean_dept = re.sub(r"[^a-z0-9]", "_", dept_name.lower())
            clean_dept = re.sub(r"_+", "_", clean_dept).strip("_")
            safe_name = f"{clean_dept}_pass_result"
        else:
            safe_name = re.sub(r"[^a-z0-9]", "_", analysis_name.lower())
            safe_name = re.sub(r"_+", "_", safe_name).strip("_")
        
        downloads_dir = Path.home() / "Downloads"
        if not downloads_dir.exists():
            downloads_dir = Path.home()
            
        return str(downloads_dir / f"{safe_name}.xlsx")

    def _set_status(self, message: str) -> None:
        self._status_label.setText(message)

    def _show_error(self, title: str, message: str) -> None:
        QMessageBox.critical(self, title, message)

    def _confirm(self, title: str, message: str) -> bool:
        response = QMessageBox.question(
            self,
            title,
            message,
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        return response == QMessageBox.Yes