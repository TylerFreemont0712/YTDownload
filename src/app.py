"""Application entry point for YTDownload."""

import sys
import os

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from .theme import get_stylesheet
from .main_window import MainWindow


def main():
    # High DPI support
    os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")

    app = QApplication(sys.argv)
    app.setApplicationName("YTDownload")
    app.setApplicationVersion("2.0.0")

    # Apply theme
    app.setStyleSheet(get_stylesheet())

    # Set default font
    font = QFont("Consolas", 11)
    font.setStyleHint(QFont.StyleHint.Monospace)
    app.setFont(font)

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
