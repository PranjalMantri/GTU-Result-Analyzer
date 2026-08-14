from __future__ import annotations

from typing import Any

import pandas as pd

from app.utils.constants import COL_BR_NAME, MAX_SUBJECT_SLOTS
from app.utils.errors import AnalysisError
from app.analysis.base import Analysis, AnalysisResult, register_analysis

COLUMN_ASSESSMENT_TYPE = "Assessment Type"
COLUMN_TOTAL = "Total"

# Display name -> column suffix. Order here also defines row order in the
# output table. SUBxGR (overall subject grade) is deliberately omitted.
ASSESSMENT_COMPONENTS: list[tuple[str, str]] = [
    ("Internal (GRI)", "GRI"),
    ("Theory (GRTH)", "GRTH"),
    ("External (GRE)", "GRE"),
    ("Mid (GRM)", "GRM"),
    ("Practical (GRPR)", "GRPR"),
    ("Viva (GRV)", "GRV"),
]

# Preferred ordering for the well-known grades; anything else is appended
# afterwards, sorted alphabetically, so unexpected/new grade values never
# cause a crash.
STANDARD_GRADE_ORDER = ["AA", "AB", "BB", "BC", "CC", "CD", "DD", "FF"]


def _grade_sort_key(grade: str) -> tuple[int, Any]:
    if grade in STANDARD_GRADE_ORDER:
        return (0, STANDARD_GRADE_ORDER.index(grade))
    return (1, grade)


def _clean_grade(value: Any) -> str:
    if pd.isna(value):
        return ""
    grade = str(value).strip().upper()
    return "" if grade == "" or grade.lower() == "nan" else grade


@register_analysis
class DepartmentGradeAnalysis(Analysis):
    """Overall, per-assessment-component grade counts for a selected department.

    Unlike DepartmentSubjectGradeAnalysis, this does NOT break results down
    per subject. Every occurrence of every subject's assessment-component
    grade, for every student in the selected department, is pooled into a
    single set of counts per component. The result is one flat table:

        Assessment Type | AA | AB | BB | BC | CC | CD | DD | FF
        Internal (GRI)   | .. | .. | .. | .. | .. | .. | .. | ..
        Theory (GRTH)    | .. | .. | .. | .. | .. | .. | .. | ..
        ...
    """

    name = "Department-wise Grade Analysis"
    required_columns = [COL_BR_NAME]
    requires_department = True

    def run(self, data: pd.DataFrame, options: dict[str, Any] | None = None) -> AnalysisResult:
        if data.empty:
            raise AnalysisError("Cannot run Department-wise Grade Analysis on an empty dataset.")
        for col in self.required_columns:
            if col not in data.columns:
                raise AnalysisError(f"Required column '{col}' is missing from the dataset.")

        if not options or "department" not in options:
            raise AnalysisError("Department-wise Grade Analysis requires a department selection.")

        selected_dept = options["department"]
        if not selected_dept:
            raise AnalysisError("No department was selected.")
        selected_dept = str(selected_dept).strip()

        dept_data = data[data[COL_BR_NAME].astype(str).str.strip() == selected_dept]
        if dept_data.empty:
            raise AnalysisError(f"No records found for department '{selected_dept}'.")

        # Discover which assessment-component columns exist for each subject
        # slot. Purely data-driven: nothing hardcoded.
        comp_columns: dict[str, list[str]] = {display: [] for display, _ in ASSESSMENT_COMPONENTS}
        for i in range(1, MAX_SUBJECT_SLOTS + 1):
            for display, suffix in ASSESSMENT_COMPONENTS:
                col = f"SUB{i}{suffix}"
                if col in data.columns:
                    comp_columns[display].append(col)

        if not any(comp_columns.values()):
            raise AnalysisError(
                "No assessment-component columns (SUB1GRI, SUB1GRTH, etc.) found in the dataset."
            )

        # display -> {grade: count}
        component_counts: dict[str, dict[str, int]] = {}
        grades_seen: set[str] = set()

        for display, cols in comp_columns.items():
            if not cols:
                continue
            counts: dict[str, int] = {}
            for col in cols:
                for value in dept_data[col]:
                    grade_str = _clean_grade(value)
                    if not grade_str:
                        continue
                    grades_seen.add(grade_str)
                    counts[grade_str] = counts.get(grade_str, 0) + 1
            if counts:
                component_counts[display] = counts

        if not component_counts:
            raise AnalysisError(f"No assessment-grade data found for department '{selected_dept}'.")

        ordered_grades = sorted(grades_seen, key=_grade_sort_key)

        columns = [COLUMN_ASSESSMENT_TYPE] + ordered_grades + [COLUMN_TOTAL]
        rows: list[list[Any]] = []
        for display, _suffix in ASSESSMENT_COMPONENTS:
            if display not in component_counts:
                # Component not applicable/present for this department.
                continue
            counts = component_counts[display]
            grade_counts = [counts.get(g, 0) for g in ordered_grades]
            rows.append([display] + grade_counts + [sum(grade_counts)])

        return AnalysisResult(
            title=f"{self.name} - {selected_dept}",
            columns=columns,
            rows=rows,
        )