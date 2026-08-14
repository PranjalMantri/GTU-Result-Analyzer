"""
Analysis plugin package.

Importing this package imports every concrete analysis module below,
which causes each one to register itself via the ``@register_analysis``
decorator in :mod:`app.analysis.base`. This is the ONLY place that needs
to be touched (one new import line) when a future analysis module is
added - nothing else in the app needs to know about it.
"""

from app.analysis.base import (
    Analysis,
    AnalysisResult,
    AnalysisSection,
    get_analysis,
    get_available_analyses,
    register_analysis,
)

# Import concrete analyses so they register themselves on package import.
from app.analysis import institute_result  # noqa: F401
from app.analysis import institute_top  # noqa: F401
from app.analysis import department_result  # noqa: F401
from app.analysis import department_subject_wise_grade_count  # noqa: F401
from app.analysis import department_grade_count # noqa F401
from app.analysis import department_top # noqa F401

__all__ = [
    "Analysis",
    "AnalysisResult",
    "AnalysisSection",
    "get_analysis",
    "get_available_analyses",
    "register_analysis",
]
