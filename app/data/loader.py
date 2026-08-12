"""
File loading layer.

Responsible for turning a file on disk into a pandas DataFrame, and
nothing else. No validation, no analysis, no GUI concerns.

University ERP systems frequently export result files with a ``.xls``
extension whose actual content is an HTML table (sometimes even plain
text/CSV). This loader inspects the file's real content rather than
trusting the extension, and picks an appropriate pandas reader.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from app.utils.errors import FileLoadError
from app.data.models import LoadResult

logger = logging.getLogger(__name__)

# Real binary .xls files (OLE2 Compound File) start with this magic number.
_OLE2_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
# .xlsx / .xlsm files are zip archives, which start with "PK".
_ZIP_MAGIC = b"PK\x03\x04"

_SNIFF_BYTES = 2048


def load_result_file(path: str | Path) -> LoadResult:
    """Load a university result file into a DataFrame.

    Args:
        path: Path to the input file (.xls, .xlsx, .htm/.html, or .csv).

    Returns:
        A :class:`LoadResult` wrapping the parsed DataFrame.

    Raises:
        FileLoadError: If the file does not exist, is empty, or cannot be
            parsed by any of the supported readers.
    """
    file_path = Path(path)
    if not file_path.exists():
        raise FileLoadError(f"File not found: {file_path}")
    if file_path.stat().st_size == 0:
        raise FileLoadError(f"File is empty: {file_path}")

    detected_format = _detect_format(file_path)
    logger.info("Loading '%s' as detected format '%s'", file_path, detected_format)

    try:
        if detected_format == "html-table":
            df = _read_html_table(file_path)
        elif detected_format == "binary-xls":
            df = _read_binary_xls(file_path)
        elif detected_format == "xlsx":
            df = pd.read_excel(file_path, engine="openpyxl")
        elif detected_format == "csv":
            df = pd.read_csv(file_path)
        else:  # pragma: no cover - defensive, _detect_format never returns this
            raise FileLoadError(f"Unsupported file format for: {file_path}")
    except FileLoadError:
        raise
    except Exception as exc:  # noqa: BLE001 - convert everything into our error type
        raise FileLoadError(
            f"Could not parse '{file_path.name}'. The file may be corrupted "
            f"or in an unsupported format. Details: {exc}"
        ) from exc

    if df is None or df.empty:
        raise FileLoadError(
            f"'{file_path.name}' was read successfully but contains no data rows."
        )

    df = _normalize_columns(df)

    return LoadResult(
        dataframe=df,
        source_path=str(file_path),
        detected_format=detected_format,
    )


def _detect_format(file_path: Path) -> str:
    """Inspect file content (not just extension) to choose a reader."""
    suffix = file_path.suffix.lower()

    with open(file_path, "rb") as fh:
        header = fh.read(_SNIFF_BYTES)

    if header.startswith(_OLE2_MAGIC):
        return "binary-xls"
    if header.startswith(_ZIP_MAGIC):
        return "xlsx"

    # Not a binary spreadsheet - sniff for HTML/text content, regardless of
    # what the extension claims. This is the common case for ERP "fake .xls"
    # exports.
    text_head = header.decode("utf-8", errors="ignore").lstrip().lower()
    if text_head.startswith(("<html", "<!doctype html", "<table", "<?xml")) or "<table" in text_head:
        return "html-table"

    if suffix in (".csv", ".tsv"):
        return "csv"

    # Fall back: if it merely looks like a text file, try HTML-table parsing
    # first since that is the most common "mislabeled" case for this domain;
    # otherwise attempt the binary xls reader as a last resort.
    if _looks_like_text(header):
        return "html-table"
    return "binary-xls"


def _looks_like_text(header: bytes) -> bool:
    try:
        header.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def _read_html_table(file_path: Path) -> pd.DataFrame:
    """Read an HTML table (possibly saved with a .xls extension)."""
    tables = pd.read_html(file_path)
    if not tables:
        raise FileLoadError(f"No tables found in HTML content of '{file_path.name}'.")
    # Some ERP exports include tiny header/logo tables before the real data
    # table. Prefer the largest table by column count, which is reliably the
    # actual result table for this format.
    return max(tables, key=lambda t: t.shape[1])


def _read_binary_xls(file_path: Path) -> pd.DataFrame:
    """Read a genuine binary .xls file, requiring the xlrd engine."""
    try:
        return pd.read_excel(file_path, engine="xlrd")
    except ImportError as exc:
        raise FileLoadError(
            "Reading legacy .xls files requires the 'xlrd' package, which is "
            "not installed."
        ) from exc


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Strip incidental whitespace from column names only.

    This does not rename, reorder, or reinterpret columns - it only removes
    leading/trailing whitespace that HTML/Excel exports commonly introduce,
    so that column-name lookups (e.g. "BR_NAME ") behave as expected. The
    underlying data values are left untouched.
    """
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    return df
