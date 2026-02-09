"""Reusable custom widgets for the YTDownload GUI."""

from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QProgressBar,
    QPushButton, QFrame, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QFont

from .download_engine import DownloadTask, DownloadStatus, DownloadFormat
from .theme import COLORS


def format_bytes(b: int) -> str:
    if b <= 0:
        return "0 B"
    units = ["B", "KB", "MB", "GB"]
    i = 0
    size = float(b)
    while size >= 1024 and i < len(units) - 1:
        size /= 1024
        i += 1
    return f"{size:.1f} {units[i]}"


def format_speed(bps: float) -> str:
    if bps <= 0:
        return "--"
    return f"{format_bytes(int(bps))}/s"


def format_duration(seconds: int) -> str:
    if seconds <= 0:
        return "0:00"
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"


def format_eta(seconds: int) -> str:
    if seconds <= 0:
        return "--"
    return format_duration(seconds)


class DownloadItemWidget(QWidget):
    """Widget representing a single download in the queue."""

    cancel_requested = pyqtSignal(str)

    def __init__(self, task: DownloadTask, parent=None):
        super().__init__(parent)
        self.task_id = task.id
        self._build_ui(task)

    def _build_ui(self, task: DownloadTask):
        self.setFixedHeight(90)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(12, 8, 12, 8)
        main_layout.setSpacing(4)

        # Row 1: Title + format badge + cancel button
        row1 = QHBoxLayout()
        row1.setSpacing(8)

        # Format badge
        badge = QLabel(self._format_badge_text(task))
        badge.setFixedWidth(56)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(self._badge_style(task))
        badge.setFont(QFont("Consolas", 9, QFont.Weight.Bold))
        row1.addWidget(badge)

        # Title
        self.title_label = QLabel(task.title or task.url)
        self.title_label.setStyleSheet(f"color: {COLORS['text_white']}; font-size: 13px;")
        self.title_label.setMinimumWidth(100)
        self.title_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        row1.addWidget(self.title_label, 1)

        # Status label
        self.status_label = QLabel("QUEUED")
        self.status_label.setFixedWidth(110)
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.status_label.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        row1.addWidget(self.status_label)

        # Cancel button
        self.cancel_btn = QPushButton("\u2715")
        self.cancel_btn.setFixedSize(28, 28)
        self.cancel_btn.setProperty("class", "danger")
        self.cancel_btn.setStyleSheet(
            self.cancel_btn.styleSheet()
            + "QPushButton { padding: 0; font-size: 14px; border-radius: 14px; }"
        )
        self.cancel_btn.setToolTip("Cancel download")
        self.cancel_btn.clicked.connect(lambda: self.cancel_requested.emit(self.task_id))
        row1.addWidget(self.cancel_btn)

        main_layout.addLayout(row1)

        # Row 2: Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(14)
        main_layout.addWidget(self.progress_bar)

        # Row 3: Stats line
        row3 = QHBoxLayout()
        row3.setSpacing(16)

        self.percent_label = QLabel("0%")
        self.percent_label.setStyleSheet(f"color: {COLORS['accent']}; font-size: 11px; font-weight: bold;")
        self.percent_label.setFixedWidth(45)
        row3.addWidget(self.percent_label)

        self.size_label = QLabel("")
        self.size_label.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 11px;")
        row3.addWidget(self.size_label)

        row3.addStretch()

        self.speed_label = QLabel("")
        self.speed_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 11px;")
        row3.addWidget(self.speed_label)

        self.eta_label = QLabel("")
        self.eta_label.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 11px;")
        row3.addWidget(self.eta_label)

        main_layout.addLayout(row3)

    def update_from_task(self, task: DownloadTask):
        """Update the widget with current task state."""
        p = task.progress
        status = p.status

        # Progress
        pct = int(p.percent)
        self.progress_bar.setValue(pct)
        self.percent_label.setText(f"{pct}%")

        # Size
        if p.total_bytes > 0:
            self.size_label.setText(
                f"{format_bytes(p.downloaded_bytes)} / {format_bytes(p.total_bytes)}"
            )
        elif p.downloaded_bytes > 0:
            self.size_label.setText(format_bytes(p.downloaded_bytes))

        # Speed + ETA
        if status == DownloadStatus.DOWNLOADING:
            self.speed_label.setText(format_speed(p.speed))
            self.eta_label.setText(f"ETA: {format_eta(p.eta)}")
        else:
            self.speed_label.setText("")
            self.eta_label.setText("")

        # Status label
        status_text, status_color = self._status_display(status)
        self.status_label.setText(status_text)
        self.status_label.setStyleSheet(
            f"color: {status_color}; font-size: 10px; font-weight: bold;"
        )

        # Progress bar color based on status
        if status == DownloadStatus.COMPLETED:
            self.progress_bar.setStyleSheet(
                f"QProgressBar::chunk {{ background-color: {COLORS['accent']}; border-radius: 3px; }}"
            )
            self.cancel_btn.setEnabled(False)
        elif status == DownloadStatus.ERROR:
            self.progress_bar.setStyleSheet(
                f"QProgressBar::chunk {{ background-color: {COLORS['red']}; border-radius: 3px; }}"
            )
            self.cancel_btn.setEnabled(False)
        elif status == DownloadStatus.CANCELLED:
            self.cancel_btn.setEnabled(False)

        # Title update
        if task.title and task.title != task.url:
            self.title_label.setText(task.title)

    def _format_badge_text(self, task: DownloadTask) -> str:
        if task.format == DownloadFormat.VIDEO:
            return "VIDEO"
        return task.format.value.upper()

    def _badge_style(self, task: DownloadTask) -> str:
        if task.format == DownloadFormat.VIDEO:
            bg = COLORS["blue_dim"]
            fg = COLORS["blue"]
        else:
            bg = COLORS["purple_dim"]
            fg = COLORS["purple"]
        return (
            f"background-color: {bg}; color: {fg}; "
            "border-radius: 4px; padding: 2px 6px; font-size: 9px;"
        )

    def _status_display(self, status: DownloadStatus) -> tuple[str, str]:
        mapping = {
            DownloadStatus.QUEUED: ("[ QUEUED ]", COLORS["text_muted"]),
            DownloadStatus.FETCHING_INFO: ("[ FETCH ]", COLORS["orange"]),
            DownloadStatus.DOWNLOADING: ("[ ACTIVE ]", COLORS["accent"]),
            DownloadStatus.CONVERTING: ("[ CONVERT ]", COLORS["cyan"]),
            DownloadStatus.COMPLETED: ("[ DONE ]", COLORS["accent"]),
            DownloadStatus.ERROR: ("[ ERROR ]", COLORS["red"]),
            DownloadStatus.CANCELLED: ("[ CANCEL ]", COLORS["text_muted"]),
        }
        return mapping.get(status, ("[ ??? ]", COLORS["text_dim"]))


class SeparatorLine(QFrame):
    """Thin horizontal separator line."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.HLine)
        self.setFixedHeight(1)
        self.setStyleSheet(f"background-color: {COLORS['border']}; border: none;")


class GlowLabel(QLabel):
    """Label with a subtle glow animation for the header."""
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self._base_color = COLORS["accent"]

    def set_glow_color(self, color: str):
        self._base_color = color
        self.setStyleSheet(f"color: {color};")


class StatsBar(QWidget):
    """Bottom status bar showing download statistics."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(24)

        self.setStyleSheet(
            f"background-color: {COLORS['bg_dark']}; "
            f"border-top: 1px solid {COLORS['border']};"
        )

        self.active_label = QLabel("\u25b6 Active: 0")
        self.active_label.setStyleSheet(f"color: {COLORS['accent']}; font-size: 12px;")
        layout.addWidget(self.active_label)

        self.queued_label = QLabel("\u23f3 Queued: 0")
        self.queued_label.setStyleSheet(f"color: {COLORS['orange']}; font-size: 12px;")
        layout.addWidget(self.queued_label)

        self.done_label = QLabel("\u2713 Done: 0")
        self.done_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px;")
        layout.addWidget(self.done_label)

        layout.addStretch()

        self.dir_label = QLabel("")
        self.dir_label.setStyleSheet(f"color: {COLORS['text_muted']}; font-size: 11px;")
        layout.addWidget(self.dir_label)

    def update_stats(self, active: int, queued: int, done: int, output_dir: str = ""):
        self.active_label.setText(f"\u25b6 Active: {active}")
        self.queued_label.setText(f"\u23f3 Queued: {queued}")
        self.done_label.setText(f"\u2713 Done: {done}")
        if output_dir:
            short = output_dir if len(output_dir) < 50 else "..." + output_dir[-47:]
            self.dir_label.setText(f"\u25b8 {short}")
