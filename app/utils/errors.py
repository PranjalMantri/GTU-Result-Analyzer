"""
Application-specific exceptions.

The GUI layer catches these (and only these) to show friendly dialogs.
Anything else (a genuine bug) is allowed to surface as a logged
traceback rather than being silently swallowed.
"""

from __future__ import annotations


class ResultAnalyzerError(Exception):
    """Base class for all application-raised errors."""


class FileLoadError(ResultAnalyzerError):
    """Raised when the input file cannot be read or parsed."""


class ValidationError(ResultAnalyzerError):
    """Raised when a dataset fails validation for a chosen analysis."""


class AnalysisError(ResultAnalyzerError):
    """Raised when an analysis fails to run against otherwise-valid data."""


class ExportError(ResultAnalyzerError):
    """Raised when exporting a result to Excel (or another format) fails."""
