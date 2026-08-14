"""
Department-wise Result analysis.

For a selected department (BR_NAME), aggregates pass/fail counts
and pass percentage per subject (found in SUB1...SUB15 columns).
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from app.utils.constants import COL_BR_NAME, MAX_SUBJECT_SLOTS
from app.utils.errors import AnalysisError
from app.analysis.base import Analysis, AnalysisResult, register_analysis

COLUMN_SUBJECT_NAME = "Subject Name"
COLUMN_SUBJECT_CODE = "Subject Code"
COLUMN_TOTAL_STUDENTS = "Total Students"
COLUMN_PASS = "Pass"
COLUMN_FAIL = "Fail"
COLUMN_PASS_PERCENTAGE = "Pass Percentage"

_OUTPUT_COLUMNS = [
    COLUMN_SUBJECT_NAME,
    COLUMN_SUBJECT_CODE,
    COLUMN_TOTAL_STUDENTS,
    COLUMN_PASS,
    COLUMN_FAIL,
    COLUMN_PASS_PERCENTAGE,
]

PASSING_GRADES = {"AA", "AB", "BB", "BC", "CC", "CD", "DD"}
FAILING_GRADES = {"FF"}


@register_analysis
class DepartmentResultAnalysis(Analysis):
    """Aggregates PASS/FAIL counts and pass percentage per subject for a selected department."""

    name = "Department-wise Result"
    required_columns = [COL_BR_NAME]
    requires_department = True

    def run(self, data: pd.DataFrame, options: dict[str, Any] | None = None) -> AnalysisResult:
        if data.empty:
            raise AnalysisError("Cannot run Department-wise Result on an empty dataset.")
        for col in self.required_columns:
            if col not in data.columns:
                raise AnalysisError(f"Required column '{col}' is missing from the dataset.")

        if not options or "department" not in options:
            raise AnalysisError("Department-wise Result requires a department selection.")

        selected_dept = options["department"]
        if not selected_dept:
            raise AnalysisError("No department was selected.")

        # Clean selected department
        selected_dept = str(selected_dept).strip()

        # Filter dataset for the selected department
        dept_data = data[data[COL_BR_NAME].astype(str).str.strip() == selected_dept]
        if dept_data.empty:
            raise AnalysisError(f"No records found for department '{selected_dept}'.")

        # Dynamically determine which subject slots exist in the dataset
        available_slots = []
        for i in range(1, MAX_SUBJECT_SLOTS + 1):
            code_col = f"SUB{i}"
            name_col = f"SUB{i}NA"
            grade_col = f"SUB{i}GR"
            if (
                code_col in data.columns
                and name_col in data.columns
                and grade_col in data.columns
            ):
                available_slots.append((code_col, name_col, grade_col))

        if not available_slots:
            raise AnalysisError("No subject columns (SUB1, SUB1NA, SUB1GR, etc.) found in the dataset.")

        # Map: subject_code -> {"name": name, "pass": count, "fail": count}
        subject_map: dict[str, dict[str, Any]] = {}

        for _, row in dept_data.iterrows():
            for code_col, name_col, grade_col in available_slots:
                code_val = row[code_col]
                if pd.notna(code_val):
                    code_str = str(code_val).strip()
                    # Skip empty/nan values
                    if code_str == "" or code_str.lower() == "nan":
                        continue

                    # Clean float codes (e.g. 3161613.0 -> 3161613)
                    if code_str.endswith(".0"):
                        code_str = code_str[:-2]

                    name_str = str(row[name_col]).strip() if pd.notna(row[name_col]) else ""
                    if name_str.lower() == "nan":
                        name_str = ""

                    grade_str = str(row[grade_col]).strip().upper() if pd.notna(row[grade_col]) else ""

                    if code_str not in subject_map:
                        subject_map[code_str] = {"name": name_str, "pass": 0, "fail": 0}
                    else:
                        # Update name if previously empty
                        if not subject_map[code_str]["name"] and name_str:
                            subject_map[code_str]["name"] = name_str

                    if grade_str in PASSING_GRADES:
                        subject_map[code_str]["pass"] += 1
                    elif grade_str in FAILING_GRADES:
                        subject_map[code_str]["fail"] += 1

        rows: list[list[Any]] = []
        for code, stats in sorted(
            subject_map.items(),
            key=lambda item: (
                -(
                    item[1]["pass"]
                    / (item[1]["pass"] + item[1]["fail"])
                    * 100
                )
                if (item[1]["pass"] + item[1]["fail"])
                else 0
            ),
        ):
            total = stats["pass"] + stats["fail"]
            pass_percentage = (stats["pass"] / total * 100) if total else 0.0
            subject_display_name = f"{stats['name']} ({code})" if stats["name"] else code
            rows.append(
                [
                    subject_display_name,
                    code,
                    total,
                    stats["pass"],
                    stats["fail"],
                    round(pass_percentage, 2),
                ]
            )

        return AnalysisResult(
            columns=list(_OUTPUT_COLUMNS),
            rows=rows,
            title=f"{self.name} - {selected_dept}",
        )
