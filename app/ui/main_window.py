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
from app.utils.errors import AnalysisError, ExportError, FileLoadError

from .analysis_selector import AnalysisSelector
from .file_selector import FileSelector
from .results_view import ResultsView

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Stylesheet for the entire application window
# ---------------------------------------------------------------------------
_APP_STYLE = """
QMainWindow, QWidget#centralWidget {
    background-color: #1a1a2e;
}

/* Group boxes */
QGroupBox {
    background-color: #16213e;
    border: 1px solid #0f3460;
    border-radius: 8px;
    margin-top: 14px;
    padding: 12px 10px 10px 10px;
    color: #e0e0e0;
    font-size: 11px;
    font-weight: bold;
    letter-spacing: 1px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    top: -2px;
    padding: 0 6px;
    color: #e94560;
    font-size: 11px;
    font-weight: bold;
}

/* Labels inside group boxes */
QLabel {
    color: #c0c0c0;
    font-size: 12px;
}

/* Combo box */
QComboBox {
    background-color: #0f3460;
    color: #e0e0e0;
    border: 1px solid #e94560;
    border-radius: 5px;
    padding: 6px 10px;
    font-size: 12px;
    min-height: 28px;
}
QComboBox:hover {
    border-color: #ff6b6b;
}
QComboBox::drop-down {
    border: none;
    width: 24px;
}
QComboBox QAbstractItemView {
    background-color: #16213e;
    color: #e0e0e0;
    border: 1px solid #0f3460;
    selection-background-color: #e94560;
}

/* Primary buttons (Run Analysis) */
QPushButton#runButton {
    background-color: #e94560;
    color: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 9px 28px;
    font-size: 13px;
    font-weight: bold;
    min-width: 140px;
}
QPushButton#runButton:hover {
    background-color: #ff6b6b;
}
QPushButton#runButton:pressed {
    background-color: #c73652;
}
QPushButton#runButton:disabled {
    background-color: #4a4a6a;
    color: #888;
}

/* Secondary button (Download Excel) */
QPushButton#exportButton {
    background-color: #0f3460;
    color: #e0e0e0;
    border: 1px solid #e94560;
    border-radius: 6px;
    padding: 8px 24px;
    font-size: 13px;
    font-weight: bold;
    min-width: 140px;
}
QPushButton#exportButton:hover {
    background-color: #1a4a80;
    color: #ffffff;
}
QPushButton#exportButton:pressed {
    background-color: #0a2540;
}
QPushButton#exportButton:disabled {
    background-color: #1a1a2e;
    color: #555;
    border-color: #333;
}

/* Browse button inside FileSelector */
QPushButton {
    background-color: #0f3460;
    color: #e0e0e0;
    border: 1px solid #e94560;
    border-radius: 5px;
    padding: 6px 16px;
    font-size: 12px;
}
QPushButton:hover {
    background-color: #1a4a80;
    color: #ffffff;
}
QPushButton:pressed {
    background-color: #0a2540;
}

/* Table */
QTableView {
    background-color: #0d1b2a;
    color: #e0e0e0;
    gridline-color: #1e3a5f;
    border: none;
    border-radius: 4px;
    selection-background-color: #e94560;
    selection-color: #ffffff;
    alternate-background-color: #121f30;
    font-size: 12px;
}
QHeaderView::section {
    background-color: #0f3460;
    color: #ffffff;
    padding: 8px 4px;
    border: none;
    border-right: 1px solid #1e3a5f;
    font-weight: bold;
    font-size: 12px;
}
QHeaderView::section:last {
    border-right: none;
}

/* Scroll bars */
QScrollBar:vertical {
    background: #16213e;
    width: 8px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #0f3460;
    border-radius: 4px;
    min-height: 20px;
}
QScrollBar::handle:vertical:hover {
    background: #e94560;
}
QScrollBar:horizontal {
    background: #16213e;
    height: 8px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background: #0f3460;
    border-radius: 4px;
    min-width: 20px;
}
QScrollBar::handle:horizontal:hover {
    background: #e94560;
}
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }

/* Status / info bar */
QLabel#statusLabel {
    color: #888;
    font-size: 11px;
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
        top_row = QHBoxLayout()
        top_row.setSpacing(14)
        top_row.addWidget(self._file_selector, stretch=2)
        top_row.addWidget(self._analysis_selector, stretch=1)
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
        """Build the dark title bar at the top."""
        header = QWidget()
        header.setFixedHeight(56)
        header.setStyleSheet(
            "background: qlineargradient(x1:0, y1:0, x2:1, y2:0,"
            " stop:0 #0f3460, stop:1 #1a1a2e);"
            " border-bottom: 2px solid #e94560;"
        )
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 0, 20, 0)

        title = QLabel("🎓  Student Result Analyzer")
        font = QFont()
        font.setPointSize(15)
        font.setBold(True)
        title.setFont(font)
        title.setStyleSheet("color: #ffffff; letter-spacing: 1px;")

        subtitle = QLabel("Department-wise Analysis Platform")
        subtitle.setStyleSheet("color: #aaa; font-size: 11px;")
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
            self._show_error("Could Not Load File", str(exc))
            self._run_button.setEnabled(False)
            self._set_status("File could not be loaded.")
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
        self._set_status(
            f"Loaded: {Path(path).name}  ·  {lr.row_count:,} rows  ·  "
            f"{lr.column_count:,} columns  ·  format: {lr.detected_format}"
        )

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
            self._show_error("Missing Required Columns", validation.error_message())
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

        self._set_status("Running analysis…")
        try:
            result = analysis.run(df, options={})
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
        self._set_status(
            f"Analysis complete: {result.title}  ·  {len(result.rows)} department(s)"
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
        safe_name = analysis_name.lower().replace(" ", "_").replace("-", "_")
        return str(Path.cwd() / f"{safe_name}.xlsx")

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