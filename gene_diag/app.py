"""Application entry point for the GENE diagnostics GUI.

Creates the QApplication and launches the main window.
"""

from __future__ import annotations

import sys


def run_gui() -> int:
    """Create and run the PyQt6 GUI application.

    Returns
    -------
    Exit code from QApplication.exec().
    """
    from PyQt6.QtWidgets import QApplication

    from gene_diag.gui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("GENE Diagnostics")

    window = MainWindow()
    window.show()

    return app.exec()
