from __future__ import annotations

from typing import Any

import pandas as pd

from app.utils.constants import COL_BR_NAME, MAX_SUBJECT_SLOTS
from app.utils.errors import AnalysisError
from app.analysis.base import Analysis, AnalysisResult, AnalysisSection, register_analysis

COLUMN_ASSESSMENT_TYPE = "Assessment Type"
COLUMN_TOTAL = "Total"

# Display name -> column suffix. Order here also defines row order within
# each subject's table. SUBxGR (overall grade) is deliberately omitted.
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


def _clean_code(value: Any) -> str:
    if pd.isna(value):
        return ""
    code = str(value).strip()
    if code == "" or code.lower() == "nan":
        return ""
    if code.endswith(".0"):
        code = code[:-2]
    return code


def _clean_text(value: Any) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


def _clean_grade(value: Any) -> str:
    if pd.isna(value):
        return ""
    grade = str(value).strip().upper()
    return "" if grade == "" or grade.lower() == "nan" else grade


@register_analysis
class DepartmentGradeAnalysis(Analysis):
    """Per-subject, per-assessment-component grade counts for a selected department."""

    name = "Department-Subject-wise Grade Analysis"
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

        # Discover which subject slots exist, and which assessment-component
        # columns exist for each slot. Purely data-driven: nothing hardcoded.
        slots: list[tuple[str, str, dict[str, str]]] = []
        for i in range(1, MAX_SUBJECT_SLOTS + 1):
            code_col = f"SUB{i}"
            name_col = f"SUB{i}NA"
            if code_col not in data.columns or name_col not in data.columns:
                continue
            comp_cols: dict[str, str] = {}
            for display, suffix in ASSESSMENT_COMPONENTS:
                col = f"SUB{i}{suffix}"
                if col in data.columns:
                    comp_cols[display] = col
            slots.append((code_col, name_col, comp_cols))

        if not slots:
            raise AnalysisError("No subject columns (SUB1, SUB1NA, etc.) found in the dataset.")

        # subject_map: code -> {"name": str, "components": {display: {grade: count}}}
        subject_map: dict[str, dict[str, Any]] = {}
        # Grades seen anywhere in this department, used as a consistent
        # column set across every subject's table.
        grades_seen: set[str] = set()

        for _, row in dept_data.iterrows():
            for code_col, name_col, comp_cols in slots:
                code_str = _clean_code(row[code_col])
                if not code_str:
                    continue

                name_str = _clean_text(row[name_col])

                if code_str not in subject_map:
                    subject_map[code_str] = {"name": name_str, "components": {}}
                elif not subject_map[code_str]["name"] and name_str:
                    subject_map[code_str]["name"] = name_str

                components = subject_map[code_str]["components"]
                for display, col in comp_cols.items():
                    grade_str = _clean_grade(row[col])
                    if not grade_str:
                        continue
                    grades_seen.add(grade_str)
                    counts = components.setdefault(display, {})
                    counts[grade_str] = counts.get(grade_str, 0) + 1

        if not subject_map:
            raise AnalysisError(f"No subjects found for department '{selected_dept}'.")

        ordered_grades = sorted(grades_seen, key=_grade_sort_key)

        sections: list[AnalysisSection] = []
        for code, info in sorted(subject_map.items(), key=lambda kv: (kv[1]["name"] or kv[0])):
            components = info["components"]
            if not components:
                # Subject exists for this department but has no assessment
                # grade data at all: don't emit an empty table for it.
                continue

            columns = [COLUMN_ASSESSMENT_TYPE] + ordered_grades + [COLUMN_TOTAL]
            rows: list[list[Any]] = []
            for display, _suffix in ASSESSMENT_COMPONENTS:
                if display not in components:
                    # Component not applicable/present for this subject.
                    continue
                counts = components[display]
                grade_counts = [counts.get(g, 0) for g in ordered_grades]
                rows.append([display] + grade_counts + [sum(grade_counts)])

            if not rows:
                continue

            title = f"{info['name']} ({code})" if info["name"] else code
            sections.append(AnalysisSection(title=title, columns=columns, rows=rows))

        if not sections:
            raise AnalysisError(f"No assessment-grade data found for department '{selected_dept}'.")

        return AnalysisResult(
            title=f"{self.name} - {selected_dept}",
            sections=sections,
        )