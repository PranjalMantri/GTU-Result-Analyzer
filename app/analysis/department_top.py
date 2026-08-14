from __future__ import annotations

from typing import Any

import pandas as pd

from app.utils.constants import COL_BR_NAME
from app.utils.errors import AnalysisError
from app.analysis.base import Analysis, AnalysisResult, AnalysisSection, register_analysis

COLUMN_RANK = "Rank"
COLUMN_ENROLL_NUMBER = "Enroll Number"
COLUMN_STUDENT_NAME = "Student Name"

COL_ENROLL_NUMBER = "EXAMNUMBER"
COL_STUDENT_NAME = "name"

TOP_N = 10


def _clean_text(value: Any) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


class DepartmentTopNAnalysis(Analysis):
    """Top N students for one selected department, ranked by a numeric metric.

    To add a new "Department-wise Top 10 (<METRIC>)" analysis, subclass this
    and set only `name` and `metric_column` — everything else (filtering,
    ranking, missing-value handling) is shared.
    """

    metric_column: str = "CPI"
    required_columns = [COL_BR_NAME]
    requires_department = True
    top_n = TOP_N

    def run(self, data: pd.DataFrame, options: dict[str, Any] | None = None) -> AnalysisResult:
        if data.empty:
            raise AnalysisError(f"Cannot run {self.name} on an empty dataset.")
        for col in self.required_columns:
            if col not in data.columns:
                raise AnalysisError(f"Required column '{col}' is missing from the dataset.")
        if self.metric_column not in data.columns:
            raise AnalysisError(f"Required column '{self.metric_column}' is missing from the dataset.")
        if not options or "department" not in options:
            raise AnalysisError(f"{self.name} requires a department selection.")

        selected_dept = _clean_text(options["department"])
        if not selected_dept:
            raise AnalysisError("No department was selected.")

        working = data.copy()

        # Coerce the metric to numeric; non-numeric/blank values drop out
        # rather than crashing or being treated as 0.
        working[self.metric_column] = pd.to_numeric(working[self.metric_column], errors="coerce")
        working = working.dropna(subset=[self.metric_column])

        working[COL_BR_NAME] = working[COL_BR_NAME].map(_clean_text)
        working = working[working[COL_BR_NAME] != ""]
        working = working[working[COL_BR_NAME] == selected_dept]

        if working.empty:
            raise AnalysisError(
                f"No valid '{self.metric_column}' data found for department '{selected_dept}'."
            )

        columns = [COLUMN_RANK, COLUMN_ENROLL_NUMBER, COLUMN_STUDENT_NAME, self.metric_column]

        top = working.sort_values(self.metric_column, ascending=False).head(self.top_n)

        rows: list[list[Any]] = []
        for rank, (_, row) in enumerate(top.iterrows(), start=1):
            enroll_number = _clean_text(row[COL_ENROLL_NUMBER]) if COL_ENROLL_NUMBER in data.columns else ""
            student_name = _clean_text(row[COL_STUDENT_NAME]) if COL_STUDENT_NAME in data.columns else ""
            rows.append([rank, enroll_number, student_name, round(float(row[self.metric_column]), 2)])

        if not rows:
            raise AnalysisError(
                f"No valid '{self.metric_column}' rows found for department '{selected_dept}'."
            )

        sections = [AnalysisSection(title=selected_dept, columns=columns, rows=rows)]

        return AnalysisResult(
            title=f"{self.name} - {selected_dept}",
            sections=sections,
        )


@register_analysis
class DepartmentTopCPIAnalysis(DepartmentTopNAnalysis):
    name = "Department-wise Top 10 (CPI)"
    metric_column = "CPI"


@register_analysis
class DepartmentTopSPIAnalysis(DepartmentTopNAnalysis):
    name = "Department-wise Top 10 (SPI)"
    metric_column = "SPI"


@register_analysis
class DepartmentTopCGPAAnalysis(DepartmentTopNAnalysis):
    name = "Department-wise Top 10 (CGPA)"
    metric_column = "CGPA"