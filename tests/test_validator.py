"""
Tests for the data validation layer.
"""

from __future__ import annotations

import pandas as pd
import pytest

from app.data.validator import (
    find_unexpected_result_values,
    format_unexpected_values_message,
    validate_required_columns,
)


def test_validate_all_present() -> None:
    df = pd.DataFrame({"A": [1], "B": [2]})
    result = validate_required_columns(df, ["A", "B"])
    assert result.is_valid


def test_validate_missing_column() -> None:
    df = pd.DataFrame({"A": [1]})
    result = validate_required_columns(df, ["A", "MISSING"])
    assert not result.is_valid
    assert "MISSING" in result.missing_columns


def test_validate_empty_dataframe() -> None:
    df = pd.DataFrame()
    result = validate_required_columns(df, ["BR_NAME"])
    assert not result.is_valid
    assert result.warnings


def test_find_unexpected_values_all_known() -> None:
    df = pd.DataFrame({"RESULT": ["PASS", "FAIL", "PASS"]})
    assert find_unexpected_result_values(df) == {}


def test_find_unexpected_values_mixed() -> None:
    df = pd.DataFrame({"RESULT": ["PASS", "WITHHELD", "UFM", "WITHHELD"]})
    unexpected = find_unexpected_result_values(df)
    assert "WITHHELD" in unexpected
    assert unexpected["WITHHELD"] == 2
    assert "UFM" in unexpected
    assert "PASS" not in unexpected


def test_format_unexpected_message_empty() -> None:
    assert format_unexpected_values_message({}) == ""


def test_format_unexpected_message_nonempty() -> None:
    msg = format_unexpected_values_message({"WITHHELD": 2, "UFM": 1})
    assert "Unexpected result statuses found:" in msg
    assert "WITHHELD" in msg
    assert "2" in msg
