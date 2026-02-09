"""Tests for the custom widget components."""

import pytest

from PyQt6.QtCore import Qt

from src.download_engine import DownloadTask, DownloadFormat, DownloadStatus
from src.widgets import (
    format_bytes,
    format_speed,
    format_duration,
    format_eta,
    DownloadItemWidget,
    StatsBar,
    SeparatorLine,
)


# ---- Utility function tests ----

class TestFormatBytes:
    def test_zero(self):
        assert format_bytes(0) == "0 B"

    def test_negative(self):
        assert format_bytes(-100) == "0 B"

    def test_bytes(self):
        assert format_bytes(500) == "500.0 B"

    def test_kilobytes(self):
        assert format_bytes(1024) == "1.0 KB"
        assert format_bytes(1536) == "1.5 KB"

    def test_megabytes(self):
        assert format_bytes(1048576) == "1.0 MB"
        assert format_bytes(5 * 1048576) == "5.0 MB"

    def test_gigabytes(self):
        assert format_bytes(1073741824) == "1.0 GB"


class TestFormatSpeed:
    def test_zero(self):
        assert format_speed(0) == "--"

    def test_negative(self):
        assert format_speed(-100) == "--"

    def test_bytes_per_second(self):
        assert format_speed(500) == "500.0 B/s"

    def test_kb_per_second(self):
        assert format_speed(1024 * 100) == "100.0 KB/s"

    def test_mb_per_second(self):
        result = format_speed(1048576 * 2)
        assert "2.0 MB/s" == result


class TestFormatDuration:
    def test_zero(self):
        assert format_duration(0) == "0:00"

    def test_seconds_only(self):
        assert format_duration(45) == "0:45"

    def test_minutes_and_seconds(self):
        assert format_duration(125) == "2:05"

    def test_hours(self):
        assert format_duration(3661) == "1:01:01"

    def test_negative(self):
        assert format_duration(-5) == "0:00"


class TestFormatEta:
    def test_zero(self):
        assert format_eta(0) == "--"

    def test_negative(self):
        assert format_eta(-1) == "--"

    def test_seconds(self):
        assert format_eta(30) == "0:30"

    def test_minutes(self):
        assert format_eta(90) == "1:30"


# ---- DownloadItemWidget tests ----

class TestDownloadItemWidget:
    def test_creation(self, qtbot):
        task = DownloadTask(
            url="https://example.com",
            title="Test Song",
            format=DownloadFormat.AUDIO_MP3,
        )
        widget = DownloadItemWidget(task)
        qtbot.addWidget(widget)

        assert widget.task_id == task.id
        assert "Test Song" in widget.title_label.text()

    def test_video_badge(self, qtbot):
        task = DownloadTask(
            url="https://example.com",
            title="Test Video",
            format=DownloadFormat.VIDEO,
        )
        widget = DownloadItemWidget(task)
        qtbot.addWidget(widget)
        # The badge text should be "VIDEO"
        assert widget._format_badge_text(task) == "VIDEO"

    def test_audio_badge(self, qtbot):
        task = DownloadTask(
            url="https://example.com",
            title="Test",
            format=DownloadFormat.AUDIO_FLAC,
        )
        widget = DownloadItemWidget(task)
        qtbot.addWidget(widget)
        assert widget._format_badge_text(task) == "FLAC"

    def test_mp3_badge(self, qtbot):
        task = DownloadTask(format=DownloadFormat.AUDIO_MP3)
        widget = DownloadItemWidget(task)
        qtbot.addWidget(widget)
        assert widget._format_badge_text(task) == "MP3"

    def test_update_downloading(self, qtbot):
        task = DownloadTask(title="Test Song")
        widget = DownloadItemWidget(task)
        qtbot.addWidget(widget)

        task.progress.status = DownloadStatus.DOWNLOADING
        task.progress.percent = 45.5
        task.progress.downloaded_bytes = 5000000
        task.progress.total_bytes = 11000000
        task.progress.speed = 500000.0
        task.progress.eta = 12

        widget.update_from_task(task)

        assert widget.progress_bar.value() == 45
        assert "45%" in widget.percent_label.text()
        assert "ACTIVE" in widget.status_label.text()

    def test_update_completed(self, qtbot):
        task = DownloadTask(title="Test Song")
        widget = DownloadItemWidget(task)
        qtbot.addWidget(widget)

        task.progress.status = DownloadStatus.COMPLETED
        task.progress.percent = 100.0

        widget.update_from_task(task)

        assert widget.progress_bar.value() == 100
        assert "DONE" in widget.status_label.text()
        assert not widget.cancel_btn.isEnabled()

    def test_update_error(self, qtbot):
        task = DownloadTask(title="Test Song")
        widget = DownloadItemWidget(task)
        qtbot.addWidget(widget)

        task.progress.status = DownloadStatus.ERROR
        task.progress.error_message = "Network failure"

        widget.update_from_task(task)

        assert "ERROR" in widget.status_label.text()
        assert not widget.cancel_btn.isEnabled()

    def test_cancel_signal(self, qtbot):
        task = DownloadTask(title="Test")
        widget = DownloadItemWidget(task)
        qtbot.addWidget(widget)

        with qtbot.waitSignal(widget.cancel_requested, timeout=1000):
            widget.cancel_btn.click()

    def test_status_display_all_statuses(self, qtbot):
        task = DownloadTask()
        widget = DownloadItemWidget(task)
        qtbot.addWidget(widget)

        for status in DownloadStatus:
            text, color = widget._status_display(status)
            assert isinstance(text, str)
            assert len(text) > 0
            assert color.startswith("#")


# ---- StatsBar tests ----

class TestStatsBar:
    def test_creation(self, qtbot):
        bar = StatsBar()
        qtbot.addWidget(bar)
        assert "Active: 0" in bar.active_label.text()
        assert "Queued: 0" in bar.queued_label.text()
        assert "Done: 0" in bar.done_label.text()

    def test_update_stats(self, qtbot):
        bar = StatsBar()
        qtbot.addWidget(bar)

        bar.update_stats(3, 7, 15, "/home/user/Music")

        assert "3" in bar.active_label.text()
        assert "7" in bar.queued_label.text()
        assert "15" in bar.done_label.text()
        assert "Music" in bar.dir_label.text()

    def test_long_dir_truncated(self, qtbot):
        bar = StatsBar()
        qtbot.addWidget(bar)

        long_path = "/home/user/" + "a" * 100 + "/downloads"
        bar.update_stats(0, 0, 0, long_path)

        # Should be truncated
        assert len(bar.dir_label.text()) < len(long_path) + 10


# ---- SeparatorLine tests ----

class TestSeparatorLine:
    def test_creation(self, qtbot):
        sep = SeparatorLine()
        qtbot.addWidget(sep)
        assert sep.maximumHeight() == 1
