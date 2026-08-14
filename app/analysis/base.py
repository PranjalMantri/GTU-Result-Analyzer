"""
Core analysis abstraction.

Every analysis (current and future) implements the :class:`Analysis`
interface and registers itself with :func:`register_analysis`. The UI
and the rest of the app only ever talk to this interface + registry -
they never import a concrete analysis class directly. This is what
lets a brand-new analysis be added later by creating one file and
adding one decorator, with no changes anywhere else.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import pandas as pd

from app.utils.errors import AnalysisError


@dataclass
class AnalysisSection:
    """A single table section within an analysis result.
    
    Used when an analysis produces multiple tables (e.g., one per subject).
    """
    title: str
    columns: list[str]
    rows: list[list[Any]]

    def to_dataframe(self) -> pd.DataFrame:
        """Convenience conversion, e.g. for the Excel exporter."""
        return pd.DataFrame(self.rows, columns=self.columns)

    def is_empty(self) -> bool:
        return len(self.rows) == 0


@dataclass
class AnalysisResult:
    """Format-agnostic result of running an analysis.

    Deliberately simple (column headers + rows of already-formatted
    values) so that both the GUI table and the Excel exporter can consume
    it without knowing anything about pandas or the analysis internals.
    
    Supports two formats:
    - Single table: columns + rows (backward compatible)
    - Multiple tables: sections (one AnalysisSection per table)
    """

    title: str = ""
    columns: list[str] | None = None
    rows: list[list[Any]] | None = None
    sections: list[AnalysisSection] | None = None

    def to_dataframe(self) -> pd.DataFrame:
        """Convenience conversion, e.g. for the Excel exporter.
        
        For multi-section results, combines all sections into a single DataFrame.
        """
        if self.sections:
            # Combine all sections into one DataFrame
            all_rows: list[list[Any]] = []
            all_columns: list[str] | None = None
            for section in self.sections:
                if all_columns is None:
                    all_columns = section.columns
                all_rows.extend(section.rows)
            return pd.DataFrame(all_rows, columns=all_columns)
        else:
            return pd.DataFrame(self.rows or [], columns=self.columns or [])

    @property
    def row_count(self) -> int:
        if self.sections:
            return sum(len(section.rows or []) for section in self.sections)
        return len(self.rows or [])

    def is_empty(self) -> bool:
        if self.sections:
            return all(section.is_empty() for section in self.sections)
        return self.row_count == 0


class Analysis(ABC):
    """Base class every analysis must implement."""

    #: Human-readable name shown in the analysis dropdown.
    name: str = "Unnamed Analysis"

    #: Columns that must be present in the input DataFrame for this
    #: analysis to run. Used by the validation layer.
    required_columns: list[str] = []

    #: Whether this analysis needs the user to pick a specific department
    #: before running. The current analysis does not; future
    #: department-scoped analyses will set this to True.
    requires_department: bool = False

    @abstractmethod
    def run(self, data: pd.DataFrame, options: dict[str, Any] | None = None) -> AnalysisResult:
        """Run the analysis against ``data`` and return a result.

        Implementations should raise :class:`AnalysisError` (not a bare
        exception) for any analysis-specific failure so the UI can show a
        friendly message.
        """
        raise NotImplementedError


# --- Registry --------------------------------------------------------------------

_REGISTRY: dict[str, type[Analysis]] = {}


def register_analysis(cls: type[Analysis]) -> type[Analysis]:
    """Class decorator that registers an :class:`Analysis` subclass.

    Usage::

        @register_analysis
        class DepartmentResultAnalysis(Analysis):
            name = "Department-wise Result"
            ...
    """
    if not issubclass(cls, Analysis):
        raise TypeError("register_analysis can only be used on Analysis subclasses")
    instance_name = cls.name
    if instance_name in _REGISTRY:
        raise AnalysisError(f"An analysis named '{instance_name}' is already registered.")
    _REGISTRY[instance_name] = cls
    return cls


def get_available_analyses() -> list[str]:
    """Names of all registered analyses, in registration order."""
    return list(_REGISTRY.keys())


def get_analysis(name: str) -> Analysis:
    """Instantiate a registered analysis by name.

    Raises:
        AnalysisError: If no analysis with that name is registered.
    """
    try:
        analysis_cls = _REGISTRY[name]
    except KeyError as exc:
        raise AnalysisError(f"Unknown analysis: '{name}'") from exc
    return analysis_cls()
