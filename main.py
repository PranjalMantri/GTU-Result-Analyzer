"""
Entry point for the Student Result Analyzer desktop application.

Run with:

    python main.py
"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from app.ui.main_window import MainWindow
from app.utils.logging_config import configure_logging


def main() -> int:
    configure_logging()

    app = QApplication(sys.argv)
    app.setApplicationName("Student Result Analyzer")

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())