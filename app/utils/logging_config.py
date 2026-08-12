"""
Logging setup.

The GUI never shows raw tracebacks to the user, but we still want
full details captured somewhere for debugging. This module wires up
a rotating log file plus console output.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

_LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"


def configure_logging(log_dir: Path | None = None, level: int = logging.INFO) -> None:
    """Configure root logging once, at application startup.

    Args:
        log_dir: Directory to write ``result_analyzer.log`` into. Defaults to
            a ``logs`` folder next to the executed script.
        level: Logging level for the console handler.
    """
    if log_dir is None:
        log_dir = Path.cwd() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "result_analyzer.log"

    root_logger = logging.getLogger()
    if root_logger.handlers:
        # Already configured (e.g. re-entrant call, or tests) - don't duplicate.
        return

    root_logger.setLevel(logging.DEBUG)

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter(_LOG_FORMAT))

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(logging.Formatter(_LOG_FORMAT))

    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
