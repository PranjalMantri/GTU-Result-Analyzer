"""
Tests for DepartmentResultAnalysis.

All tests run without launching the GUI - they operate directly on
the analysis class and a pandas DataFrame.
"""

from __future__ import annotations

import pytest
import pandas as pd

from app.analysis.department_result import DepartmentResultAnalysis
from app.analysis.base import AnalysisResult
from app.utils.errors import AnalysisError


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_df(rows: list[dict]) -> pd.DataFrame:
    """Convenience factory for test DataFrames."""
    return pd.DataFrame(rows)


def _run(rows: list[dict]) -> AnalysisResult:
    """Shortcut: build DataFrame, run analysis, return result."""
    return DepartmentResultAnalysis().run(_make_df(rows))


def _result_row(result: AnalysisResult, department: str) -> list:
    """Find the result row for a given department name."""
    for row in result.rows:
        if row[0] == department:
            return row
    raise KeyError(f"Department '{department}' not found in result rows")


# ---------------------------------------------------------------------------
# Test: Normal department-wise result
# ---------------------------------------------------------------------------

def test_normal_department_result() -> None:
    """Standard case: two departments with mixed PASS/FAIL results."""
    rows = [
        {"BR_NAME": "CS", "RESULT": "PASS"},
        {"BR_NAME": "CS", "RESULT": "PASS"},
        {"BR_NAME": "CS", "RESULT": "FAIL"},
        {"BR_NAME": "IT", "RESULT": "PASS"},
        {"BR_NAME": "IT", "RESULT": "FAIL"},
    ]
    result = _run(rows)

    assert len(result.rows) == 2
    assert result.columns == [
        "Department Name", "Total Students", "Pass", "Fail", "Pass Percentage"
    ]

    cs = _result_row(result, "CS")
    assert cs[1] == 3   # total
    assert cs[2] == 2   # pass
    assert cs[3] == 1   # fail
    assert cs[4] == pytest.approx(66.67, abs=0.01)

    it = _result_row(result, "IT")
    assert it[1] == 2
    assert it[2] == 1
    assert it[3] == 1
    assert it[4] == pytest.approx(50.00, abs=0.01)


# ---------------------------------------------------------------------------
# Test: Department with only PASS students
# ---------------------------------------------------------------------------

def test_all_pass_department() -> None:
    """All students pass → pass percentage = 100.00, fail = 0."""
    rows = [
        {"BR_NAME": "MECH", "RESULT": "PASS"},
        {"BR_NAME": "MECH", "RESULT": "PASS"},
        {"BR_NAME": "MECH", "RESULT": "PASS"},
    ]
    result = _run(rows)

    row = _result_row(result, "MECH")
    assert row[1] == 3
    assert row[2] == 3
    assert row[3] == 0
    assert row[4] == pytest.approx(100.00)


# ---------------------------------------------------------------------------
# Test: Department with only FAIL students
# ---------------------------------------------------------------------------

def test_all_fail_department() -> None:
    """All students fail → pass percentage = 0.00, pass = 0."""
    rows = [
        {"BR_NAME": "CIVIL", "RESULT": "FAIL"},
        {"BR_NAME": "CIVIL", "RESULT": "FAIL"},
    ]
    result = _run(rows)

    row = _result_row(result, "CIVIL")
    assert row[1] == 2
    assert row[2] == 0
    assert row[3] == 2
    assert row[4] == pytest.approx(0.00)


# ---------------------------------------------------------------------------
# Test: Multiple departments
# ---------------------------------------------------------------------------

def test_multiple_departments_sorted() -> None:
    """Results must be sorted alphabetically by department name."""
    rows = [
        {"BR_NAME": "MECH", "RESULT": "PASS"},
        {"BR_NAME": "CS",   "RESULT": "FAIL"},
        {"BR_NAME": "IT",   "RESULT": "PASS"},
        {"BR_NAME": "EC",   "RESULT": "FAIL"},
    ]
    result = _run(rows)

    dept_names = [row[0] for row in result.rows]
    assert dept_names == sorted(dept_names), "Departments must be sorted A→Z"
    assert len(result.rows) == 4


# ---------------------------------------------------------------------------
# Test: Unexpected RESULT values are not counted as pass or fail
# ---------------------------------------------------------------------------

def test_unexpected_result_values_not_counted() -> None:
    """WITHHELD / UFM rows must not be counted as PASS or FAIL."""
    rows = [
        {"BR_NAME": "CS", "RESULT": "PASS"},
        {"BR_NAME": "CS", "RESULT": "WITHHELD"},
        {"BR_NAME": "CS", "RESULT": "UFM"},
    ]
    result = _run(rows)

    row = _result_row(result, "CS")
    assert row[1] == 3    # 3 students total
    assert row[2] == 1    # 1 PASS
    assert row[3] == 0    # 0 FAIL  (WITHHELD / UFM are neither)
    # Pass percentage is based on total students in the department
    assert row[4] == pytest.approx(1 / 3 * 100, abs=0.01)


# ---------------------------------------------------------------------------
# Test: Missing required columns raise AnalysisError
# ---------------------------------------------------------------------------

def test_missing_br_name_column() -> None:
    """Missing BR_NAME → AnalysisError."""
    df = pd.DataFrame([{"RESULT": "PASS"}])
    with pytest.raises(AnalysisError, match="BR_NAME"):
        DepartmentResultAnalysis().run(df)


def test_missing_result_column() -> None:
    """Missing RESULT → AnalysisError."""
    df = pd.DataFrame([{"BR_NAME": "CS"}])
    with pytest.raises(AnalysisError, match="RESULT"):
        DepartmentResultAnalysis().run(df)


# ---------------------------------------------------------------------------
# Test: Empty DataFrame raises AnalysisError
# ---------------------------------------------------------------------------

def test_empty_dataframe() -> None:
    """Empty DataFrame → AnalysisError."""
    df = pd.DataFrame(columns=["BR_NAME", "RESULT"])
    with pytest.raises(AnalysisError, match="empty"):
        DepartmentResultAnalysis().run(df)


# ---------------------------------------------------------------------------
# Test: Result contains AnalysisResult with correct schema
# ---------------------------------------------------------------------------

def test_result_schema() -> None:
    """AnalysisResult must have the correct columns and a non-empty title."""
    rows = [{"BR_NAME": "CS", "RESULT": "PASS"}]
    result = _run(rows)

    assert isinstance(result, AnalysisResult)
    assert result.title == "Department-wise Result"
    assert len(result.columns) == 5
    assert not result.is_empty()


# ---------------------------------------------------------------------------
# Test: Whitespace is stripped from BR_NAME and RESULT
# ---------------------------------------------------------------------------

def test_whitespace_stripping() -> None:
    """Leading/trailing whitespace in BR_NAME and RESULT must be stripped."""
    rows = [
        {"BR_NAME": "  CS  ", "RESULT": "  PASS  "},
        {"BR_NAME": "CS",     "RESULT": "FAIL"},
    ]
    result = _run(rows)

    # Both rows belong to the same department after stripping
    assert len(result.rows) == 1
    row = result.rows[0]
    assert row[0] == "CS"
    assert row[2] == 1  # 1 PASS
    assert row[3] == 1  # 1 FAIL


# ---------------------------------------------------------------------------
# Test: to_dataframe() conversion
# ---------------------------------------------------------------------------

def test_to_dataframe() -> None:
    """AnalysisResult.to_dataframe() must produce a valid DataFrame."""
    rows = [{"BR_NAME": "CS", "RESULT": "PASS"}]
    result = _run(rows)
    df = result.to_dataframe()

    assert isinstance(df, pd.DataFrame)
    assert list(df.columns) == result.columns
    assert len(df) == len(result.rows)
