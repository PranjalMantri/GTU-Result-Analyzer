"""
Shared data-transfer objects passed between the loader, validator,
analysis, and UI layers.

Keeping these as plain dataclasses (no pandas or PySide6 types beyond
DataFrame itself) keeps the boundary between layers explicit.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class LoadResult:
    """Outcome of loading an input file into a DataFrame."""

    dataframe: pd.DataFrame
    source_path: str
    detected_format: str  # e.g. "html-table" or "binary-xls" / "xlsx" / "csv"
    row_count: int = field(init=False)
    column_count: int = field(init=False)

    def __post_init__(self) -> None:
        self.row_count = len(self.dataframe)
        self.column_count = len(self.dataframe.columns)


@dataclass
class ValidationResult:
    """Outcome of validating a DataFrame against an analysis' requirements."""

    is_valid: bool
    missing_columns: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error_message(self) -> str:
        """Human-readable summary of why validation failed."""
        if self.is_valid:
            return ""
        if self.warnings and not self.missing_columns:
            return "\n".join(self.warnings)
        cols = ", ".join(self.missing_columns)
        base = f"Missing required column(s): {cols}"
        if self.warnings:
            base += "\n" + "\n".join(self.warnings)
        return base
