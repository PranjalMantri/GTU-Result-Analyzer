"""
Institute-wise Result analysis.

For every department (BR_NAME) present in the data, computes total
students, pass count, fail count, and pass percentage, based on the
official RESULT field.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from app.utils.constants import COL_BR_NAME, COL_RESULT, RESULT_FAIL, RESULT_PASS
from app.utils.errors import AnalysisError
from app.analysis.base import Analysis, AnalysisResult, register_analysis

COLUMN_DEPARTMENT_NAME = "Department Name"
COLUMN_TOTAL_STUDENTS = "Total Students"
COLUMN_PASS = "Pass"
COLUMN_FAIL = "Fail"
COLUMN_PASS_PERCENTAGE = "Pass Percentage"

_OUTPUT_COLUMNS = [
    COLUMN_DEPARTMENT_NAME,
    COLUMN_TOTAL_STUDENTS,
    COLUMN_PASS,
    COLUMN_FAIL,
    COLUMN_PASS_PERCENTAGE,
]


@register_analysis
class InstituteResultAnalysis(Analysis):
    """Aggregates PASS/FAIL counts and pass percentage per department."""

    name = "Institute-wise Result"
    required_columns = [COL_BR_NAME, COL_RESULT]
    requires_department = False

    def run(self, data: pd.DataFrame, options: dict[str, Any] | None = None) -> AnalysisResult:
        if data.empty:
            raise AnalysisError("Cannot run Institute-wise Result on an empty dataset.")
        for col in self.required_columns:
            if col not in data.columns:
                raise AnalysisError(f"Required column '{col}' is missing from the dataset.")

        working = data[[COL_BR_NAME, COL_RESULT]].copy()
        working[COL_BR_NAME] = working[COL_BR_NAME].astype(str).str.strip()
        working[COL_RESULT] = working[COL_RESULT].astype(str).str.strip()

        rows: list[list[Any]] = []
        # Preserve a deterministic alphabetical order for department rows.
        for department_name, group in sorted(
            working.groupby(COL_BR_NAME),
            key=lambda item: item[0],
        ):
            total_students = len(group)
            pass_count = int((group[COL_RESULT] == RESULT_PASS).sum())
            fail_count = int((group[COL_RESULT] == RESULT_FAIL).sum())
            pass_percentage = (pass_count / total_students * 100) if total_students else 0.0

            rows.append(
                [
                    department_name,
                    total_students,
                    pass_count,
                    fail_count,
                    round(pass_percentage, 2),
                ]
            )

        return AnalysisResult(
            columns=list(_OUTPUT_COLUMNS),
            rows=rows,
            title=self.name,
        )
