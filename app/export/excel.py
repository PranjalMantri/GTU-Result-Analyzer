"""
Excel export layer.

Takes a format-agnostic :class:`AnalysisResult` and writes it to a
styled ``.xlsx`` workbook. Knows nothing about pandas DataFrames, the
GUI, or where the analysis result came from.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.analysis.base import AnalysisResult
from app.utils.constants import DEFAULT_EXCEL_SHEET_NAME
from app.utils.errors import ExportError

_HEADER_FILL = PatternFill(start_color="FF2F5597", end_color="FF2F5597", fill_type="solid")
_HEADER_FONT = Font(bold=True, color="FFFFFFFF")
_HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center")
_DATA_ALIGNMENT = Alignment(horizontal="center", vertical="center")
_MIN_COLUMN_WIDTH = 12
_MAX_COLUMN_WIDTH = 40
_PERCENTAGE_COLUMN_HINTS = ("percentage", "percent", "%")


def export_to_excel(
    result: AnalysisResult,
    output_path: str | Path,
    sheet_name: str = DEFAULT_EXCEL_SHEET_NAME,
) -> Path:
    """Write an analysis result to a formatted .xlsx file.

    Args:
        result: The analysis result to export.
        output_path: Destination file path. Parent directories must exist.
        sheet_name: Worksheet name (truncated to Excel's 31-char limit).

    Returns:
        The path the file was written to.

    Raises:
        ExportError: If the result is empty or the file cannot be written.
    """
    if result.is_empty():
        raise ExportError("There is no analysis result to export.")

    output_path = Path(output_path)
    if output_path.suffix.lower() != ".xlsx":
        output_path = output_path.with_suffix(".xlsx")

    try:
        workbook = Workbook()
        
        # Handle both single-table and multi-section formats
        if result.sections:
            # Multi-section: each section in its own worksheet
            for idx, section in enumerate(result.sections):
                if idx == 0:
                    sheet = workbook.active
                else:
                    sheet = workbook.create_sheet()
                sheet.title = (section.title[:31] if section.title else f"Sheet{idx+1}")
                _write_header(sheet, section.columns)
                _write_rows(sheet, section.columns, section.rows)
                _autosize_columns(sheet, section.columns, section.rows)
                sheet.freeze_panes = "A2"
        else:
            # Single-table format: write to default sheet
            sheet = workbook.active
            sheet.title = sheet_name[:31]
            _write_header(sheet, result.columns or [])
            _write_rows(sheet, result.columns or [], result.rows or [])
            _autosize_columns(sheet, result.columns or [], result.rows or [])
            sheet.freeze_panes = "A2"

        output_path.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(output_path)
    except ExportError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ExportError(f"Failed to export Excel file: {exc}") from exc

    return output_path


def _write_header(sheet: Worksheet, columns: list[str]) -> None:
    for col_index, column_name in enumerate(columns, start=1):
        cell = sheet.cell(row=1, column=col_index, value=column_name)
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = _HEADER_ALIGNMENT


def _write_rows(sheet: Worksheet, columns: list[str], rows: list[list]) -> None:
    percentage_columns = {
        idx for idx, name in enumerate(columns) if _looks_like_percentage(name)
    }
    for row_offset, row_values in enumerate(rows, start=2):
        for col_index, value in enumerate(row_values, start=1):
            cell = sheet.cell(row=row_offset, column=col_index, value=value)
            cell.alignment = _DATA_ALIGNMENT
            if (col_index - 1) in percentage_columns and isinstance(value, (int, float)):
                # Values are stored as plain numbers (e.g. 82.35 meaning
                # 82.35%), so use a number format rather than Excel's
                # percentage format (which would expect a fraction).
                cell.number_format = "0.00\"%\""


def _looks_like_percentage(column_name: str) -> bool:
    lowered = column_name.lower()
    return any(hint in lowered for hint in _PERCENTAGE_COLUMN_HINTS)


def _autosize_columns(sheet: Worksheet, columns: list[str], rows: list[list]) -> None:
    for col_index, column_name in enumerate(columns, start=1):
        longest = len(str(column_name))
        for row_values in rows:
            value = row_values[col_index - 1]
            longest = max(longest, len(str(value)))
        width = min(max(longest + 4, _MIN_COLUMN_WIDTH), _MAX_COLUMN_WIDTH)
        sheet.column_dimensions[get_column_letter(col_index)].width = width
