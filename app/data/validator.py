"""
Validation layer.

Pure functions operating on a DataFrame. No file I/O, no GUI, no
analysis math - just answering "is this data usable, and what should
the user be warned about?".
"""

from __future__ import annotations

from collections import Counter

import pandas as pd

from app.utils.constants import COL_RESULT, KNOWN_RESULT_VALUES
from app.data.models import ValidationResult


def validate_required_columns(
    df: pd.DataFrame, required_columns: list[str]
) -> ValidationResult:
    """Check that every column in ``required_columns`` is present in ``df``.

    Args:
        df: The loaded dataset.
        required_columns: Column names an analysis needs to run.

    Returns:
        A :class:`ValidationResult`. ``is_valid`` is False if any required
        column is missing, listing all missing columns (not just the first).
    """
    if df.empty:
        return ValidationResult(
            is_valid=False,
            missing_columns=[],
            warnings=["The dataset is empty (no rows)."],
        )

    missing = [col for col in required_columns if col not in df.columns]
    return ValidationResult(is_valid=not missing, missing_columns=missing)


def find_unexpected_result_values(
    df: pd.DataFrame, result_column: str = COL_RESULT
) -> dict[str, int]:
    """Find values in the RESULT column that are neither PASS nor FAIL.

    Args:
        df: The loaded dataset. Assumed to already contain ``result_column``
            (call :func:`validate_required_columns` first).
        result_column: Name of the column holding the overall result.

    Returns:
        A mapping of unexpected value -> occurrence count, e.g.
        ``{"WITHHELD": 2, "UFM": 1}``. Empty if every value is known.
    """
    if result_column not in df.columns:
        return {}

    values = df[result_column].astype(str).str.strip()
    unexpected = values[~values.isin(KNOWN_RESULT_VALUES)]
    if unexpected.empty:
        return {}

    counts = Counter(unexpected)
    # Sort by descending frequency, then alphabetically, for stable/readable output.
    return dict(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])))


def format_unexpected_values_message(unexpected: dict[str, int]) -> str:
    """Render an unexpected-values dict into the user-facing message format."""
    if not unexpected:
        return ""
    lines = ["Unexpected result statuses found:"]
    lines.extend(f"  {value}: {count}" for value, count in unexpected.items())
    return "\n".join(lines)
