"""
Tests for DepartmentResultAnalysis (Department-wise Result).
"""

from __future__ import annotations

import pytest
import pandas as pd

from app.analysis.department_result import DepartmentResultAnalysis
from app.analysis.base import AnalysisResult
from app.utils.errors import AnalysisError


def _make_df(rows: list[dict]) -> pd.DataFrame:
    """Convenience factory for test DataFrames."""
    return pd.DataFrame(rows)


def _run(rows: list[dict], department: str) -> AnalysisResult:
    """Shortcut: build DataFrame, run analysis, return result."""
    return DepartmentResultAnalysis().run(_make_df(rows), options={"department": department})


def _result_row(result: AnalysisResult, subject_code: str) -> list:
    """Find the result row for a given subject code."""
    for row in result.rows:
        if row[1] == subject_code:
            return row
    raise KeyError(f"Subject '{subject_code}' not found in result rows")


# ---------------------------------------------------------------------------
# Test: Normal subject-wise result for selected department
# ---------------------------------------------------------------------------

def test_normal_department_subject_result() -> None:
    """Standard case: computes stats for subjects within selected department."""
    rows = [
        # CS department students
        {
            "BR_NAME": "CS",
            "SUB1": "3160001",
            "SUB1NA": "Subject A",
            "SUB1GR": "AA",
            "SUB2": "3160002",
            "SUB2NA": "Subject B",
            "SUB2GR": "FF",
        },
        {
            "BR_NAME": "CS",
            "SUB1": "3160001",
            "SUB1NA": "Subject A",
            "SUB1GR": "BC",
            "SUB2": "3160002",
            "SUB2NA": "Subject B",
            "SUB2GR": "CD",
        },
        # IT department student (should be excluded)
        {
            "BR_NAME": "IT",
            "SUB1": "3160001",
            "SUB1NA": "Subject A",
            "SUB1GR": "FF",
            "SUB2": "3160002",
            "SUB2NA": "Subject B",
            "SUB2GR": "AA",
        },
    ]

    result = _run(rows, "CS")

    # Only CS department data should be counted
    assert len(result.rows) == 2
    assert result.columns == [
        "Subject Name", "Subject Code", "Total Students", "Pass", "Fail", "Pass Percentage"
    ]

    # Check Subject A (3160001) in CS: 2 students, both passed (AA, BC)
    sub_a = _result_row(result, "3160001")
    assert sub_a[0] == "Subject A (3160001)"
    assert sub_a[2] == 2  # Total
    assert sub_a[3] == 2  # Pass
    assert sub_a[4] == 0  # Fail
    assert sub_a[5] == pytest.approx(100.0)

    # Check Subject B (3160002) in CS: 2 students, 1 pass (CD), 1 fail (FF)
    sub_b = _result_row(result, "3160002")
    assert sub_b[0] == "Subject B (3160002)"
    assert sub_b[2] == 2  # Total
    assert sub_b[3] == 1  # Pass
    assert sub_b[4] == 1  # Fail
    assert sub_b[5] == pytest.approx(50.0)


# ---------------------------------------------------------------------------
# Test: Code cleaning (float string formatting)
# ---------------------------------------------------------------------------

def test_code_cleaning_and_whitespace() -> None:
    """Subject code ending in .0 must be cleaned, whitespace stripped."""
    rows = [
        {
            "BR_NAME": "CS",
            "SUB1": " 3160001.0 ",
            "SUB1NA": " Subject A ",
            "SUB1GR": " AA ",
        }
    ]
    result = _run(rows, "CS")
    assert len(result.rows) == 1
    row = result.rows[0]
    assert row[0] == "Subject A (3160001)"
    assert row[1] == "3160001"
    assert row[3] == 1
    assert row[4] == 0


# ---------------------------------------------------------------------------
# Test: Department not selected raises AnalysisError
# ---------------------------------------------------------------------------

def test_no_department_selected_raises_error() -> None:
    """If department option is missing or empty, raises AnalysisError."""
    df = _make_df([{"BR_NAME": "CS", "SUB1": "123", "SUB1NA": "A", "SUB1GR": "AA"}])
    analysis = DepartmentResultAnalysis()

    with pytest.raises(AnalysisError, match="requires a department selection"):
        analysis.run(df, options=None)

    with pytest.raises(AnalysisError, match="No department was selected"):
        analysis.run(df, options={"department": ""})


# ---------------------------------------------------------------------------
# Test: Missing required columns / Empty DataFrame
# ---------------------------------------------------------------------------

def test_missing_required_columns() -> None:
    """Missing BR_NAME column raises AnalysisError."""
    df = _make_df([{"SUB1": "123", "SUB1NA": "A", "SUB1GR": "AA"}])
    analysis = DepartmentResultAnalysis()

    with pytest.raises(AnalysisError, match="BR_NAME"):
        analysis.run(df, options={"department": "CS"})


def test_empty_dataframe() -> None:
    """Empty DataFrame raises AnalysisError."""
    df = pd.DataFrame(columns=["BR_NAME", "SUB1", "SUB1NA", "SUB1GR"])
    analysis = DepartmentResultAnalysis()

    with pytest.raises(AnalysisError, match="empty"):
        analysis.run(df, options={"department": "CS"})


# ---------------------------------------------------------------------------
# Test: No subject columns found in dataset
# ---------------------------------------------------------------------------

def test_no_subject_columns_raises_error() -> None:
    """If dataset lacks SUBn, SUBnNA, or SUBnGR columns, raises AnalysisError."""
    # Only BR_NAME is present, no subject columns
    df = _make_df([{"BR_NAME": "CS"}])
    analysis = DepartmentResultAnalysis()

    with pytest.raises(AnalysisError, match="No subject columns"):
        analysis.run(df, options={"department": "CS"})
