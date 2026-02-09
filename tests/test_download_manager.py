"""Tests for the download queue manager."""

import os
from unittest.mock import patch, MagicMock

import pytest

from src.download_engine import (
    DownloadFormat,
    DownloadStatus,
    DownloadTask,
)
from src.download_manager import DownloadManager


@pytest.fixture
def manager(qtbot):
    """Create a DownloadManager for testing."""
    mgr = DownloadManager(output_dir="/tmp/ytdl_test", max_concurrent=2)
    # Stop the poll timer to avoid interference in tests
    mgr._poll_timer.stop()
    yield mgr


class TestDownloadManagerInit:
    def test_default_output_dir(self, qtbot):
        mgr = DownloadManager()
        mgr._poll_timer.stop()
        expected = os.path.join(os.path.expanduser("~"), "YTDownloads")
        assert mgr.output_dir == expected

    def test_custom_output_dir(self, manager):
        assert manager.output_dir == "/tmp/ytdl_test"

    def test_max_concurrent(self, manager):
        assert manager.max_concurrent == 2

    def test_empty_initial_state(self, manager):
        assert len(manager.tasks) == 0
        assert manager.active_count() == 0
        assert manager.queued_count() == 0


class TestAddDownload:
    def test_add_single(self, manager, qtbot):
        with qtbot.waitSignal(manager.task_added, timeout=1000):
            tid = manager.add_download(
                url="https://youtube.com/watch?v=test1",
                title="Test Song",
                fmt=DownloadFormat.AUDIO_MP3,
            )

        assert tid in manager.tasks
        task = manager.get_task(tid)
        assert task.url == "https://youtube.com/watch?v=test1"
        assert task.title == "Test Song"
        assert task.format == DownloadFormat.AUDIO_MP3

    def test_add_sets_output_dir(self, manager):
        tid = manager.add_download(url="https://example.com", title="Test")
        task = manager.get_task(tid)
        assert task.output_dir == "/tmp/ytdl_test"

    def test_add_with_defaults(self, manager):
        tid = manager.add_download(url="https://example.com")
        task = manager.get_task(tid)
        assert task.format == DownloadFormat.AUDIO_MP3
        assert task.quality == "best"
        assert task.bitrate == "192"

    def test_add_video_format(self, manager):
        tid = manager.add_download(
            url="https://example.com",
            fmt=DownloadFormat.VIDEO,
            quality="1080",
        )
        task = manager.get_task(tid)
        assert task.format == DownloadFormat.VIDEO
        assert task.quality == "1080"

    def test_add_flac_format(self, manager):
        tid = manager.add_download(
            url="https://example.com",
            fmt=DownloadFormat.AUDIO_FLAC,
            bitrate="320",
        )
        task = manager.get_task(tid)
        assert task.format == DownloadFormat.AUDIO_FLAC
        assert task.bitrate == "320"

    def test_add_emits_signal(self, manager, qtbot):
        with qtbot.waitSignal(manager.task_added, timeout=1000) as blocker:
            tid = manager.add_download(url="https://example.com")
        assert blocker.args == [tid]

    def test_url_used_as_title_fallback(self, manager):
        tid = manager.add_download(url="https://example.com/video")
        task = manager.get_task(tid)
        assert task.title == "https://example.com/video"


class TestAddBatch:
    def test_add_batch(self, manager):
        entries = [
            {"url": "https://youtube.com/watch?v=1", "title": "Song 1"},
            {"url": "https://youtube.com/watch?v=2", "title": "Song 2"},
            {"url": "https://youtube.com/watch?v=3", "title": "Song 3"},
        ]
        ids = manager.add_batch(entries, fmt=DownloadFormat.AUDIO_MP3)
        assert len(ids) == 3
        assert len(manager.tasks) == 3

        for tid in ids:
            task = manager.get_task(tid)
            assert task is not None
            assert task.format == DownloadFormat.AUDIO_MP3

    def test_batch_preserves_titles(self, manager):
        entries = [
            {"url": "https://example.com/1", "title": "My Song"},
            {"url": "https://example.com/2"},  # no title
        ]
        ids = manager.add_batch(entries)
        assert manager.get_task(ids[0]).title == "My Song"
        assert manager.get_task(ids[1]).title == "https://example.com/2"

    def test_batch_with_video_format(self, manager):
        entries = [
            {"url": "https://example.com/1", "title": "Video 1"},
        ]
        ids = manager.add_batch(entries, fmt=DownloadFormat.VIDEO, quality="720")
        task = manager.get_task(ids[0])
        assert task.format == DownloadFormat.VIDEO
        assert task.quality == "720"

    def test_batch_empty(self, manager):
        ids = manager.add_batch([])
        assert ids == []


class TestCancelTask:
    def test_cancel_queued(self, manager):
        tid = manager.add_download(url="https://example.com")
        manager.cancel_task(tid)
        task = manager.get_task(tid)
        assert task.cancelled is True
        assert task.progress.status == DownloadStatus.CANCELLED

    def test_cancel_nonexistent(self, manager):
        # Should not raise
        manager.cancel_task("nonexistent_id")

    @patch("src.download_manager.start_download_thread")
    def test_cancel_removes_from_queue(self, mock_start, manager):
        tid = manager.add_download(url="https://example.com")
        # Task may have been moved to active by _process_queue; put it back
        manager._active.discard(tid)
        if tid not in manager._queue:
            manager._queue.append(tid)
        manager.get_task(tid).progress.status = DownloadStatus.QUEUED
        manager.cancel_task(tid)
        assert tid not in manager._queue


class TestCancelAll:
    def test_cancel_all_queued(self, manager):
        ids = []
        for i in range(5):
            tid = manager.add_download(url=f"https://example.com/{i}")
            ids.append(tid)

        manager.cancel_all()

        for tid in ids:
            task = manager.get_task(tid)
            assert task.cancelled is True

    def test_cancel_all_empties_queue(self, manager):
        for i in range(3):
            manager.add_download(url=f"https://example.com/{i}")

        manager.cancel_all()
        assert len(manager._queue) == 0


class TestRemoveCompleted:
    def test_remove_completed(self, manager):
        tid = manager.add_download(url="https://example.com")
        task = manager.get_task(tid)
        task.progress.status = DownloadStatus.COMPLETED

        manager.remove_completed()
        assert tid not in manager.tasks

    def test_remove_errors(self, manager):
        tid = manager.add_download(url="https://example.com")
        task = manager.get_task(tid)
        task.progress.status = DownloadStatus.ERROR

        manager.remove_completed()
        assert tid not in manager.tasks

    def test_remove_cancelled(self, manager):
        tid = manager.add_download(url="https://example.com")
        task = manager.get_task(tid)
        task.progress.status = DownloadStatus.CANCELLED

        manager.remove_completed()
        assert tid not in manager.tasks

    def test_keeps_active_and_queued(self, manager):
        tid1 = manager.add_download(url="https://example.com/1")
        tid2 = manager.add_download(url="https://example.com/2")
        tid3 = manager.add_download(url="https://example.com/3")

        manager.get_task(tid1).progress.status = DownloadStatus.COMPLETED
        manager.get_task(tid2).progress.status = DownloadStatus.DOWNLOADING
        # tid3 stays QUEUED

        manager.remove_completed()

        assert tid1 not in manager.tasks
        assert tid2 in manager.tasks
        assert tid3 in manager.tasks


class TestGetters:
    def test_get_task(self, manager):
        tid = manager.add_download(url="https://example.com")
        task = manager.get_task(tid)
        assert task is not None
        assert task.url == "https://example.com"

    def test_get_nonexistent_task(self, manager):
        assert manager.get_task("nope") is None

    def test_get_all_task_ids(self, manager):
        t1 = manager.add_download(url="https://example.com/1")
        t2 = manager.add_download(url="https://example.com/2")
        ids = manager.get_all_task_ids()
        assert t1 in ids
        assert t2 in ids
        assert len(ids) == 2


class TestSettings:
    def test_set_output_dir(self, manager):
        manager.set_output_dir("/new/path")
        assert manager.output_dir == "/new/path"

    def test_set_max_concurrent(self, manager):
        manager.set_max_concurrent(5)
        assert manager.max_concurrent == 5

    def test_max_concurrent_min(self, manager):
        manager.set_max_concurrent(0)
        assert manager.max_concurrent == 1

    def test_max_concurrent_max(self, manager):
        manager.set_max_concurrent(100)
        assert manager.max_concurrent == 10


class TestProcessQueue:
    @patch("src.download_manager.start_download_thread")
    def test_starts_downloads_up_to_limit(self, mock_start, manager):
        manager.add_download(url="https://example.com/1")
        manager.add_download(url="https://example.com/2")
        manager.add_download(url="https://example.com/3")

        manager._process_queue()

        # Max concurrent is 2, so only 2 should start
        assert mock_start.call_count == 2
        assert len(manager._active) == 2
        assert len(manager._queue) == 1

    @patch("src.download_manager.start_download_thread")
    def test_completed_tasks_free_slots(self, mock_start, manager):
        tid1 = manager.add_download(url="https://example.com/1")
        tid2 = manager.add_download(url="https://example.com/2")
        tid3 = manager.add_download(url="https://example.com/3")

        manager._process_queue()
        assert mock_start.call_count == 2

        # Mark first as completed
        manager.get_task(tid1).progress.status = DownloadStatus.COMPLETED

        manager._process_queue()
        # Should now start the third task
        assert mock_start.call_count == 3

    @patch("src.download_manager.start_download_thread")
    def test_skips_cancelled_tasks_in_queue(self, mock_start, manager):
        # Add task, then cancel, then add another to queue
        tid1 = manager.add_download(url="https://example.com/1")
        # The first task was already started by add_download's _process_queue call
        first_call_count = mock_start.call_count

        # Now manually put a cancelled task on the queue
        task = DownloadTask(url="https://example.com/cancelled", output_dir="/tmp")
        task.cancelled = True
        manager._tasks[task.id] = task
        manager._queue.append(task.id)
        # Clear active so there's room
        manager._active.clear()

        manager._process_queue()
        # The cancelled task should not trigger a new start_download_thread call
        assert mock_start.call_count == first_call_count


class TestDuplicateDetection:
    def test_has_url_empty_queue(self, manager):
        assert manager.has_url("https://example.com") is False

    def test_has_url_found(self, manager):
        manager.add_download(url="https://example.com/video1")
        assert manager.has_url("https://example.com/video1") is True

    def test_has_url_not_found(self, manager):
        manager.add_download(url="https://example.com/video1")
        assert manager.has_url("https://example.com/video2") is False

    def test_has_url_ignores_completed(self, manager):
        tid = manager.add_download(url="https://example.com/done")
        manager.get_task(tid).progress.status = DownloadStatus.COMPLETED
        assert manager.has_url("https://example.com/done") is False

    def test_has_url_ignores_cancelled(self, manager):
        tid = manager.add_download(url="https://example.com/cancelled")
        manager.get_task(tid).progress.status = DownloadStatus.CANCELLED
        assert manager.has_url("https://example.com/cancelled") is False

    def test_has_url_ignores_error(self, manager):
        tid = manager.add_download(url="https://example.com/error")
        manager.get_task(tid).progress.status = DownloadStatus.ERROR
        assert manager.has_url("https://example.com/error") is False

    def test_get_duplicate_urls(self, manager):
        manager.add_download(url="https://example.com/a")
        manager.add_download(url="https://example.com/b")

        dupes = manager.get_duplicate_urls([
            "https://example.com/a",
            "https://example.com/c",
            "https://example.com/b",
        ])
        assert "https://example.com/a" in dupes
        assert "https://example.com/b" in dupes
        assert "https://example.com/c" not in dupes

    def test_get_duplicate_urls_empty(self, manager):
        assert manager.get_duplicate_urls([]) == []

    def test_get_duplicate_urls_none_found(self, manager):
        dupes = manager.get_duplicate_urls(["https://example.com/new"])
        assert dupes == []


class TestNoPlaylistParam:
    def test_add_download_noplaylist_default(self, manager):
        tid = manager.add_download(url="https://example.com")
        task = manager.get_task(tid)
        assert task.noplaylist is True

    def test_add_download_noplaylist_true(self, manager):
        tid = manager.add_download(url="https://example.com", noplaylist=True)
        task = manager.get_task(tid)
        assert task.noplaylist is True

    def test_add_download_noplaylist_false(self, manager):
        tid = manager.add_download(url="https://example.com", noplaylist=False)
        task = manager.get_task(tid)
        assert task.noplaylist is False

    def test_add_batch_noplaylist(self, manager):
        entries = [{"url": "https://example.com/1"}, {"url": "https://example.com/2"}]
        ids = manager.add_batch(entries, noplaylist=True)
        for tid in ids:
            assert manager.get_task(tid).noplaylist is True

    def test_add_batch_noplaylist_false(self, manager):
        entries = [{"url": "https://example.com/1"}]
        ids = manager.add_batch(entries, noplaylist=False)
        assert manager.get_task(ids[0]).noplaylist is False
