"""Tests for the main application window."""

import pytest
from unittest.mock import patch, MagicMock

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from src.main_window import MainWindow, FetchInfoWorker
from src.download_engine import (
    DownloadFormat,
    DownloadStatus,
    MediaInfo,
)


@pytest.fixture
def window(qtbot):
    """Create the main window for testing."""
    w = MainWindow()
    qtbot.addWidget(w)
    w.show()
    yield w


class TestMainWindowInit:
    def test_window_title(self, window):
        assert "YTDownload" in window.windowTitle()

    def test_minimum_size(self, window):
        assert window.minimumWidth() >= 920
        assert window.minimumHeight() >= 700

    def test_has_tabs(self, window):
        assert window.tabs.count() == 3

    def test_tab_names(self, window):
        tab_texts = [window.tabs.tabText(i) for i in range(3)]
        assert any("DOWNLOAD" in t for t in tab_texts)
        assert any("QUEUE" in t for t in tab_texts)
        assert any("SETTINGS" in t for t in tab_texts)

    def test_download_tab_is_default(self, window):
        assert window.tabs.currentIndex() == 0


class TestURLInput:
    def test_url_input_exists(self, window):
        assert window.url_input is not None
        assert window.url_input.placeholderText() != ""

    def test_fetch_button_exists(self, window):
        assert window.fetch_btn is not None
        assert window.fetch_btn.text() == "SCAN"

    def test_empty_url_shows_error(self, window, qtbot):
        window.url_input.clear()
        window._on_fetch_info()
        assert window.error_label.isVisible()

    def test_batch_mode_toggle(self, window, qtbot):
        assert not window.batch_input.isVisible()

        window.batch_toggle.setChecked(True)
        window._toggle_batch_mode()
        assert window.batch_input.isVisible()

        window.batch_toggle.setChecked(False)
        window._toggle_batch_mode()
        assert not window.batch_input.isVisible()


class TestFormatSelection:
    def test_audio_mode_default(self, window):
        assert window.audio_radio.isChecked()
        assert not window.video_radio.isChecked()

    def test_audio_options_visible_by_default(self, window):
        assert window.audio_options.isVisible()
        assert not window.video_options.isVisible()

    def test_switch_to_video_mode(self, window, qtbot):
        window.video_radio.setChecked(True)
        assert window.video_options.isVisible()
        assert not window.audio_options.isVisible()

    def test_switch_back_to_audio(self, window, qtbot):
        window.video_radio.setChecked(True)
        window.audio_radio.setChecked(True)
        assert window.audio_options.isVisible()
        assert not window.video_options.isVisible()

    def test_audio_format_combo_options(self, window):
        combo = window.audio_format_combo
        formats = [combo.itemData(i) for i in range(combo.count())]
        assert "mp3" in formats
        assert "flac" in formats
        assert "wav" in formats
        assert "ogg" in formats
        assert "m4a" in formats

    def test_bitrate_combo_options(self, window):
        combo = window.bitrate_combo
        bitrates = [combo.itemData(i) for i in range(combo.count())]
        assert "320" in bitrates
        assert "256" in bitrates
        assert "192" in bitrates
        assert "128" in bitrates

    def test_quality_combo_options(self, window):
        combo = window.quality_combo
        qualities = [combo.itemData(i) for i in range(combo.count())]
        assert "best" in qualities
        assert "1080" in qualities
        assert "720" in qualities
        assert "480" in qualities
        assert "360" in qualities


class TestInfoFetching:
    def test_fetch_disables_button(self, window, qtbot):
        window.url_input.setText("https://youtube.com/watch?v=test")

        with patch.object(FetchInfoWorker, "start"):
            window._on_fetch_info()

        assert not window.fetch_btn.isEnabled()

    def test_info_fetched_single_video(self, window, qtbot):
        info = MediaInfo(
            title="Test Video",
            uploader="TestUser",
            duration=180,
            view_count=50000,
        )

        window._on_info_fetched(info)

        assert window.info_panel.isVisible()
        assert "Test Video" in window.info_title.text()
        assert "TestUser" in window.info_details.text()
        assert not window.info_playlist.isVisible()

    def test_info_fetched_playlist(self, window, qtbot):
        info = MediaInfo(
            is_playlist=True,
            playlist_title="My Playlist",
            playlist_count=25,
            playlist_entries=[
                {"url": "https://youtube.com/watch?v=1", "title": "Song 1"},
            ],
        )

        window._on_info_fetched(info)

        assert window.info_panel.isVisible()
        assert "My Playlist" in window.info_title.text()
        assert window.info_playlist.isVisible()
        assert "25" in window.info_playlist.text()

    def test_info_error(self, window, qtbot):
        window._on_info_error("Connection failed")

        assert window.fetch_btn.isEnabled()
        assert window.error_label.isVisible()
        assert "Connection failed" in window.error_label.text()


class TestStartDownload:
    def test_empty_url_shows_error(self, window, qtbot):
        window.url_input.clear()
        window._on_start_download()
        assert window.error_label.isVisible()

    def test_single_url_audio_download(self, window, qtbot):
        window.url_input.setText("https://youtube.com/watch?v=test")
        window.audio_radio.setChecked(True)

        initial_count = len(window.manager.tasks)
        window._on_start_download()

        assert len(window.manager.tasks) == initial_count + 1
        # Should switch to queue tab
        assert window.tabs.currentIndex() == 1

    def test_single_url_video_download(self, window, qtbot):
        window.url_input.setText("https://youtube.com/watch?v=test")
        window.video_radio.setChecked(True)

        window._on_start_download()

        tasks = list(window.manager.tasks.values())
        assert len(tasks) >= 1
        latest = tasks[-1]
        assert latest.format == DownloadFormat.VIDEO

    def test_batch_download(self, window, qtbot):
        window.batch_toggle.setChecked(True)
        window._toggle_batch_mode()
        window.batch_input.setPlainText(
            "https://youtube.com/watch?v=1\n"
            "https://youtube.com/watch?v=2\n"
            "https://youtube.com/watch?v=3\n"
        )

        window._on_start_download()

        assert len(window.manager.tasks) == 3

    def test_batch_empty_shows_error(self, window, qtbot):
        window.batch_toggle.setChecked(True)
        window._toggle_batch_mode()
        window.batch_input.clear()

        window._on_start_download()
        assert window.error_label.isVisible()

    def test_playlist_download(self, window, qtbot):
        # Must check the playlist checkbox to expand playlists
        window.playlist_checkbox.setChecked(True)
        window._current_info = MediaInfo(
            is_playlist=True,
            playlist_title="Test Playlist",
            playlist_count=3,
            playlist_entries=[
                {"url": "https://youtube.com/watch?v=1", "title": "Song 1"},
                {"url": "https://youtube.com/watch?v=2", "title": "Song 2"},
                {"url": "https://youtube.com/watch?v=3", "title": "Song 3"},
            ],
        )

        window._on_start_download()

        assert len(window.manager.tasks) == 3

    def test_download_with_scanned_title(self, window, qtbot):
        window.url_input.setText("https://youtube.com/watch?v=test")
        window._current_info = MediaInfo(
            title="Known Song Title",
            uploader="Artist",
        )

        window._on_start_download()

        tasks = list(window.manager.tasks.values())
        latest = tasks[-1]
        assert latest.title == "Known Song Title"


class TestQueueTab:
    def test_empty_state_visible(self, window):
        window.tabs.setCurrentIndex(1)  # Switch to queue tab
        assert window.empty_label.isVisible()

    def test_task_adds_widget(self, window, qtbot):
        window.url_input.setText("https://example.com")
        window._on_start_download()

        assert len(window._download_widgets) == 1

    def test_clear_completed(self, window, qtbot):
        tid = window.manager.add_download(url="https://example.com")
        task = window.manager.get_task(tid)
        task.progress.status = DownloadStatus.COMPLETED

        # Let the widget be created
        qtbot.wait(100)

        window._on_clear_completed()
        assert tid not in window.manager.tasks

    def test_cancel_all(self, window, qtbot):
        window.manager.add_download(url="https://example.com/1")
        window.manager.add_download(url="https://example.com/2")

        window._on_cancel_all()

        for task in window.manager.tasks.values():
            assert task.cancelled is True


class TestSettingsTab:
    def test_output_dir_displayed(self, window):
        assert window.dir_input.text() != ""

    def test_concurrency_spinner(self, window, qtbot):
        window.conc_spin.setValue(5)
        assert window.manager.max_concurrent == 5


class TestKeyboardShortcuts:
    def test_ctrl_d_starts_download(self, window, qtbot):
        window.url_input.setText("https://youtube.com/watch?v=test")
        window.tabs.setCurrentIndex(0)

        qtbot.keyClick(window, Qt.Key.Key_D, Qt.KeyboardModifier.ControlModifier)

        assert len(window.manager.tasks) >= 1


class TestFetchInfoWorker:
    @patch("src.main_window.fetch_media_info")
    def test_worker_success(self, mock_fetch, qtbot):
        info = MediaInfo(title="Test")
        mock_fetch.return_value = info

        worker = FetchInfoWorker("https://example.com")

        with qtbot.waitSignal(worker.finished, timeout=5000):
            worker.start()

    @patch("src.main_window.fetch_media_info")
    def test_worker_error(self, mock_fetch, qtbot):
        mock_fetch.side_effect = Exception("Failed")

        worker = FetchInfoWorker("https://bad.com")

        with qtbot.waitSignal(worker.error, timeout=5000):
            worker.start()

    @patch("src.main_window.fetch_media_info")
    def test_worker_force_single(self, mock_fetch, qtbot):
        info = MediaInfo(title="Single")
        mock_fetch.return_value = info

        worker = FetchInfoWorker("https://example.com", force_single=True)
        with qtbot.waitSignal(worker.finished, timeout=5000):
            worker.start()

        mock_fetch.assert_called_once_with("https://example.com", force_single=True)


class TestPlaylistCheckbox:
    def test_playlist_checkbox_exists(self, window):
        assert window.playlist_checkbox is not None

    def test_playlist_checkbox_default_off(self, window):
        assert window.playlist_checkbox.isChecked() is False

    def test_playlist_off_forces_single_scan(self, window, qtbot):
        """When playlist checkbox is OFF, scan should use force_single=True."""
        window.url_input.setText("https://youtube.com/watch?v=test")
        window.playlist_checkbox.setChecked(False)

        with patch.object(FetchInfoWorker, "start"):
            window._on_fetch_info()

        # The worker should be created with force_single=True
        assert window._fetch_worker.force_single is True

    def test_playlist_on_allows_playlist_scan(self, window, qtbot):
        """When playlist checkbox is ON, scan should use force_single=False."""
        window.url_input.setText("https://youtube.com/playlist?list=test")
        window.playlist_checkbox.setChecked(True)

        with patch.object(FetchInfoWorker, "start"):
            window._on_fetch_info()

        assert window._fetch_worker.force_single is False

    def test_playlist_off_single_url_download(self, window, qtbot):
        """When playlist is OFF, downloading adds single task with noplaylist=True."""
        window.url_input.setText("https://youtube.com/watch?v=test")
        window.playlist_checkbox.setChecked(False)

        window._on_start_download()

        tasks = list(window.manager.tasks.values())
        assert len(tasks) == 1
        assert tasks[0].noplaylist is True

    def test_playlist_off_ignores_scanned_playlist(self, window, qtbot):
        """When playlist is OFF and scan found a playlist, download only the URL as single."""
        window.url_input.setText("https://youtube.com/watch?v=test&list=PLtest")
        window.playlist_checkbox.setChecked(False)
        window._current_info = MediaInfo(
            is_playlist=True,
            playlist_title="Test Playlist",
            playlist_count=10,
            playlist_entries=[{"url": f"https://youtube.com/watch?v={i}", "title": f"Song {i}"} for i in range(10)],
        )

        window._on_start_download()

        # Should NOT expand the playlist, just download the single URL
        tasks = list(window.manager.tasks.values())
        assert len(tasks) == 1
        assert tasks[0].noplaylist is True

    def test_playlist_on_expands_playlist(self, window, qtbot):
        """When playlist is ON and scan found a playlist, download expands all entries."""
        window.url_input.setText("https://youtube.com/playlist?list=PLtest")
        window.playlist_checkbox.setChecked(True)
        window._current_info = MediaInfo(
            is_playlist=True,
            playlist_title="Test Playlist",
            playlist_count=3,
            playlist_entries=[
                {"url": "https://youtube.com/watch?v=1", "title": "Song 1"},
                {"url": "https://youtube.com/watch?v=2", "title": "Song 2"},
                {"url": "https://youtube.com/watch?v=3", "title": "Song 3"},
            ],
        )

        window._on_start_download()

        assert len(window.manager.tasks) == 3


class TestBatchNoPlaylist:
    def test_batch_forces_noplaylist(self, window, qtbot):
        """Batch mode should always set noplaylist=True on each task."""
        window.batch_toggle.setChecked(True)
        window._toggle_batch_mode()
        window.batch_input.setPlainText(
            "https://youtube.com/watch?v=1\n"
            "https://youtube.com/playlist?list=PLtest\n"
        )

        window._on_start_download()

        for task in window.manager.tasks.values():
            assert task.noplaylist is True

    def test_batch_skips_duplicates(self, window, qtbot):
        """Batch mode should skip URLs already in the queue."""
        window.manager.add_download(url="https://youtube.com/watch?v=existing")

        window.batch_toggle.setChecked(True)
        window._toggle_batch_mode()
        window.batch_input.setPlainText(
            "https://youtube.com/watch?v=existing\n"
            "https://youtube.com/watch?v=new\n"
        )

        window._on_start_download()

        urls = [t.url for t in window.manager.tasks.values()]
        assert urls.count("https://youtube.com/watch?v=existing") == 1
        assert "https://youtube.com/watch?v=new" in urls

    def test_batch_all_duplicates_shows_error(self, window, qtbot):
        """If all batch URLs are duplicates, show error."""
        window.manager.add_download(url="https://youtube.com/watch?v=a")

        window.batch_toggle.setChecked(True)
        window._toggle_batch_mode()
        window.batch_input.setPlainText("https://youtube.com/watch?v=a\n")

        window._on_start_download()

        assert window.error_label.isVisible()
        assert "already" in window.error_label.text().lower()


class TestDuplicateUrlSingleMode:
    def test_duplicate_single_url_blocked(self, window, qtbot):
        """Adding a duplicate URL in single mode shows error."""
        window.manager.add_download(url="https://youtube.com/watch?v=dup")

        window.url_input.setText("https://youtube.com/watch?v=dup")
        window._on_start_download()

        assert window.error_label.isVisible()
        assert "already" in window.error_label.text().lower()


class TestPreviewPanel:
    def test_preview_hidden_initially(self, window):
        assert not window.preview_panel.isVisible()

    def test_preview_shows_after_scan(self, window, qtbot):
        info = MediaInfo(title="Test Video", uploader="User", duration=120)
        window._current_info = info
        window._on_info_fetched(info)

        assert window.preview_panel.isVisible()
        assert "Test Video" in window.preview_summary.text()

    def test_preview_shows_playlist_count(self, window, qtbot):
        window.playlist_checkbox.setChecked(True)
        info = MediaInfo(
            is_playlist=True,
            playlist_title="My Playlist",
            playlist_count=5,
            playlist_entries=[
                {"url": f"https://youtube.com/watch?v={i}", "title": f"Song {i}"}
                for i in range(5)
            ],
        )
        window._current_info = info
        window._on_info_fetched(info)

        assert window.preview_panel.isVisible()
        assert "5" in window.preview_summary.text()

    def test_preview_format_label_audio(self, window, qtbot):
        window.audio_radio.setChecked(True)
        label = window._get_format_label()
        assert "MP3" in label
        assert "320" in label

    def test_preview_format_label_video(self, window, qtbot):
        window.video_radio.setChecked(True)
        label = window._get_format_label()
        assert "Video" in label
