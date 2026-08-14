from __future__ import annotations

import pandas as pd

from app.analysis.department_grade_count import DepartmentGradeAnalysis as DepartmentOverallGradeAnalysis
from app.analysis.department_subject_wise_grade_count import DepartmentGradeAnalysis as DepartmentSubjectGradeAnalysis
from app.analysis.department_top import DepartmentTopCPIAnalysis
from app.analysis.institute_top import InstituteTopCPIAnalysis


def test_institute_top_uses_enroll_number_from_exam_number() -> None:
    data = pd.DataFrame(
        [
            {"instName": "A", "exam_number": "ENR-2", "St_Id": "SID-2", "name": "B", "CPI": 9.7},
            {"instName": "A", "exam_number": "ENR-1", "St_Id": "SID-1", "name": "A", "CPI": 8.5},
        ]
    )

    result = InstituteTopCPIAnalysis().run(data)
    section = result.sections[0]

    assert section.columns == ["Rank", "Enroll Number", "Student Name", "CPI"]
    assert section.rows[0][1] == "ENR-2"
    assert section.rows[1][1] == "ENR-1"


def test_department_top_uses_enroll_number_header() -> None:
    data = pd.DataFrame(
        [
            {"BR_NAME": "CS", "exam_number": "ENR-9", "name": "Topper", "CPI": 9.9},
            {"BR_NAME": "CS", "exam_number": "ENR-8", "name": "Runner", "CPI": 9.1},
        ]
    )

    result = DepartmentTopCPIAnalysis().run(data, options={"department": "CS"})
    section = result.sections[0]

    assert section.columns == ["Rank", "Enroll Number", "Student Name", "CPI"]
    assert section.rows[0][1] == "ENR-9"


def test_department_overall_grade_count_has_total_column() -> None:
    data = pd.DataFrame(
        [
            {"BR_NAME": "CS", "SUB1GRI": "AA", "SUB1GRTH": "BB"},
            {"BR_NAME": "CS", "SUB1GRI": "AA", "SUB1GRTH": "FF"},
        ]
    )

    result = DepartmentOverallGradeAnalysis().run(data, options={"department": "CS"})

    assert result.columns[-1] == "Total"
    for row in result.rows:
        grade_counts = row[1:-1]
        assert row[-1] == sum(grade_counts)


def test_department_subject_wise_grade_count_shows_code_and_total() -> None:
    data = pd.DataFrame(
        [
            {
                "BR_NAME": "CS",
                "SUB1": "3160701",
                "SUB1NA": "DSA",
                "SUB1GRI": "AA",
                "SUB1GRTH": "AB",
            },
            {
                "BR_NAME": "CS",
                "SUB1": "3160701",
                "SUB1NA": "DSA",
                "SUB1GRI": "BB",
                "SUB1GRTH": "AB",
            },
        ]
    )

    result = DepartmentSubjectGradeAnalysis().run(data, options={"department": "CS"})
    section = result.sections[0]

    assert section.title == "DSA (3160701)"
    assert section.columns[-1] == "Total"
    for row in section.rows:
        grade_counts = row[1:-1]
        assert row[-1] == sum(grade_counts)
