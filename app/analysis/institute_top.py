from __future__ import annotations

from typing import Any

import pandas as pd

from app.utils.errors import AnalysisError
from app.analysis.base import Analysis, AnalysisResult, AnalysisSection, register_analysis

COLUMN_RANK = "Rank"
COLUMN_ENROLL_NUMBER = "Enroll Number"
COLUMN_STUDENT_NAME = "Student Name"

# Column in the source dataset that identifies the institute.
COL_INST_NAME = "instName"
COL_ENROLL_NUMBER = "EXAMNUMBER"
COL_STUDENT_NAME = "name"

TOP_N = 10


def _clean_text(value: Any) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


class InstituteTopNAnalysis(Analysis):
    """Top N students per institute, ranked by a configurable numeric metric.

    To add a new "Institute-wise Top 10 (<METRIC>)" analysis, subclass this
    and set only `name` and `metric_column` — everything else (grouping,
    ranking, missing-value handling, per-institute sectioning) is shared.
    """

    metric_column: str = "CPI"
    required_columns = [COL_INST_NAME]
    requires_department = False
    top_n = TOP_N

    def run(self, data: pd.DataFrame, options: dict[str, Any] | None = None) -> AnalysisResult:
        if data.empty:
            raise AnalysisError(f"Cannot run {self.name} on an empty dataset.")
        for col in self.required_columns:
            if col not in data.columns:
                raise AnalysisError(f"Required column '{col}' is missing from the dataset.")
        if self.metric_column not in data.columns:
            raise AnalysisError(f"Required column '{self.metric_column}' is missing from the dataset.")

        working = data.copy()

        # Coerce the metric to numeric; non-numeric/blank values drop out
        # rather than crashing or being treated as 0.
        working[self.metric_column] = pd.to_numeric(working[self.metric_column], errors="coerce")
        working = working.dropna(subset=[self.metric_column])

        working[COL_INST_NAME] = working[COL_INST_NAME].map(_clean_text)
        working = working[working[COL_INST_NAME] != ""]

        if working.empty:
            raise AnalysisError(f"No valid '{self.metric_column}' data found in the dataset.")

        columns = [COLUMN_RANK, COLUMN_ENROLL_NUMBER, COLUMN_STUDENT_NAME, self.metric_column]

        sections: list[AnalysisSection] = []
        for institute, group in working.groupby(COL_INST_NAME, sort=True):
            top = group.sort_values(self.metric_column, ascending=False).head(self.top_n)

            rows: list[list[Any]] = []
            for rank, (_, row) in enumerate(top.iterrows(), start=1):
                enroll_number = _clean_text(row[COL_ENROLL_NUMBER]) if COL_ENROLL_NUMBER in data.columns else ""
                student_name = _clean_text(row[COL_STUDENT_NAME]) if COL_STUDENT_NAME in data.columns else ""
                rows.append([rank, enroll_number, student_name, round(float(row[self.metric_column]), 2)])

            if rows:
                sections.append(AnalysisSection(title=institute, columns=columns, rows=rows))

        if not sections:
            raise AnalysisError(f"No institutes with valid '{self.metric_column}' data found.")

        return AnalysisResult(
            title=self.name,
            sections=sections,
        )


@register_analysis
class InstituteTopCPIAnalysis(InstituteTopNAnalysis):
    name = "Institute-wise Top 10 (CPI)"
    metric_column = "CPI"


@register_analysis
class InstituteTopSPIAnalysis(InstituteTopNAnalysis):
    name = "Institute-wise Top 10 (SPI)"
    metric_column = "SPI"


@register_analysis
class InstituteTopCGPAAnalysis(InstituteTopNAnalysis):
    name = "Institute-wise Top 10 (CGPA)"
    metric_column = "CGPA"