"""
Central place for constant values shared across the application.

Keeping these here (instead of scattering literal strings through the
codebase) means that if a future result file uses slightly different
column names, only this file needs to change.
"""

from __future__ import annotations

# --- Core student-level columns -------------------------------------------------

COL_STUDENT_ID = "St_Id"
COL_STUDENT_NAME = "name"
COL_BR_CODE = "BR_CODE"
COL_BR_NAME = "BR_NAME"
COL_RESULT = "RESULT"
COL_SPI = "SPI"
COL_CPI = "CPI"
COL_CGPA = "CGPA"
COL_TOTBACKL = "TOTBACKL"
COL_CURBACKL = "CURBACKL"
COL_TOTSUBCOUNT = "TOTSUBCOUNT"

# --- Result status values --------------------------------------------------------

RESULT_PASS = "PASS"
RESULT_FAIL = "FAIL"

# The set of result values that are currently understood by the application.
# Anything outside this set is reported to the user rather than silently
# counted as a pass or a fail.
KNOWN_RESULT_VALUES = {RESULT_PASS, RESULT_FAIL}

# --- Subject-field naming pattern (for future analyses) -------------------------

MAX_SUBJECT_SLOTS = 15
SUBJECT_FIELD_SUFFIXES = (
    "",      # SUBn        - subject code
    "NA",    # SUBnNA      - subject name
    "CR",    # SUBnCR      - credits
    "GR",    # SUBnGR      - overall grade
    "GRI",   # SUBnGRI     - internal
    "GRTH",  # SUBnGRTH    - theory
    "GRE",   # SUBnGRE     - external
    "GRM",   # SUBnGRM     - mid-semester
    "GRPR",  # SUBnGRPR    - practical
    "GRV",   # SUBnGRV     - viva
)

MAX_BACKLOG_SEMESTERS = 11
BACKLOG_FIELD_PREFIX = "BCK"  # BCK1 ... BCK11

# --- Excel export ------------------------------------------------------------

DEFAULT_EXCEL_SHEET_NAME = "Analysis Result"
