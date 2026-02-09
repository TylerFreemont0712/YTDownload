"""Download queue manager that orchestrates multiple concurrent downloads."""

import os
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal, QTimer

from .download_engine import (
    DownloadTask,
    DownloadFormat,
    DownloadStatus,
    start_download_thread,
)


class DownloadManager(QObject):
    """Manages a queue of download tasks with configurable concurrency."""

    task_added = pyqtSignal(str)          # task.id
    task_updated = pyqtSignal(str)        # task.id
    task_completed = pyqtSignal(str)      # task.id
    task_error = pyqtSignal(str, str)     # task.id, error_message
    queue_empty = pyqtSignal()

    def __init__(self, output_dir: str = "", max_concurrent: int = 3, parent=None):
        super().__init__(parent)
        self.output_dir = output_dir or os.path.join(os.path.expanduser("~"), "YTDownloads")
        self.max_concurrent = max_concurrent
        self._tasks: dict[str, DownloadTask] = {}
        self._queue: list[str] = []
        self._active: set[str] = set()

        self._poll_timer = QTimer(self)
        self._poll_timer.timeout.connect(self._process_queue)
        self._poll_timer.start(500)

    @property
    def tasks(self) -> dict[str, DownloadTask]:
        return self._tasks

    def add_download(
        self,
        url: str,
        title: str = "",
        fmt: DownloadFormat = DownloadFormat.AUDIO_MP3,
        quality: str = "best",
        bitrate: str = "192",
        noplaylist: bool = True,
    ) -> str:
        """Add a download to the queue. Returns the task ID."""
        task = DownloadTask(
            url=url,
            title=title or url,
            format=fmt,
            quality=quality,
            bitrate=bitrate,
            output_dir=self.output_dir,
            noplaylist=noplaylist,
        )
        self._tasks[task.id] = task
        self._queue.append(task.id)
        self.task_added.emit(task.id)
        self._process_queue()
        return task.id

    def add_batch(
        self,
        urls: list[dict],
        fmt: DownloadFormat = DownloadFormat.AUDIO_MP3,
        quality: str = "best",
        bitrate: str = "192",
        noplaylist: bool = True,
    ) -> list[str]:
        """Add multiple downloads. Each entry: {'url': ..., 'title': ...}."""
        ids = []
        for entry in urls:
            tid = self.add_download(
                url=entry["url"],
                title=entry.get("title", ""),
                fmt=fmt,
                quality=quality,
                bitrate=bitrate,
                noplaylist=noplaylist,
            )
            ids.append(tid)
        return ids

    def has_url(self, url: str) -> bool:
        """Check if a URL is already in the queue (not completed/cancelled)."""
        active_statuses = {
            DownloadStatus.QUEUED,
            DownloadStatus.FETCHING_INFO,
            DownloadStatus.DOWNLOADING,
            DownloadStatus.CONVERTING,
        }
        for task in self._tasks.values():
            if task.url == url and task.progress.status in active_statuses:
                return True
        return False

    def get_duplicate_urls(self, urls: list[str]) -> list[str]:
        """Return which of the given URLs are already in the active queue."""
        return [u for u in urls if self.has_url(u)]

    def cancel_task(self, task_id: str):
        """Cancel a specific task."""
        task = self._tasks.get(task_id)
        if not task:
            return

        task.cancelled = True

        if task_id in self._queue:
            self._queue.remove(task_id)
            task.progress.status = DownloadStatus.CANCELLED
            self.task_updated.emit(task_id)
        elif task_id in self._active:
            task.progress.status = DownloadStatus.CANCELLED
            self._active.discard(task_id)
            self.task_updated.emit(task_id)

    def cancel_all(self):
        """Cancel all pending and active tasks."""
        for tid in list(self._queue):
            self.cancel_task(tid)
        for tid in list(self._active):
            self.cancel_task(tid)

    def remove_completed(self):
        """Remove all completed/error/cancelled tasks from the list."""
        done_statuses = {
            DownloadStatus.COMPLETED,
            DownloadStatus.ERROR,
            DownloadStatus.CANCELLED,
        }
        to_remove = [
            tid for tid, t in self._tasks.items()
            if t.progress.status in done_statuses
        ]
        for tid in to_remove:
            del self._tasks[tid]
            if tid in self._queue:
                self._queue.remove(tid)
            self._active.discard(tid)

    def get_task(self, task_id: str) -> Optional[DownloadTask]:
        return self._tasks.get(task_id)

    def get_all_task_ids(self) -> list[str]:
        """Return task IDs in insertion order."""
        return list(self._tasks.keys())

    def active_count(self) -> int:
        return len(self._active)

    def queued_count(self) -> int:
        return len(self._queue)

    def set_output_dir(self, path: str):
        self.output_dir = path

    def set_max_concurrent(self, n: int):
        self.max_concurrent = max(1, min(n, 10))

    def _process_queue(self):
        """Start queued tasks up to the concurrency limit."""
        # Clean up finished active tasks
        finished = set()
        for tid in self._active:
            task = self._tasks.get(tid)
            if task and task.progress.status in (
                DownloadStatus.COMPLETED,
                DownloadStatus.ERROR,
                DownloadStatus.CANCELLED,
            ):
                finished.add(tid)

        for tid in finished:
            self._active.discard(tid)
            task = self._tasks.get(tid)
            if task:
                if task.progress.status == DownloadStatus.COMPLETED:
                    self.task_completed.emit(tid)
                elif task.progress.status == DownloadStatus.ERROR:
                    self.task_error.emit(tid, task.progress.error_message)

        # Start new tasks
        while self._queue and len(self._active) < self.max_concurrent:
            tid = self._queue.pop(0)
            task = self._tasks.get(tid)
            if not task or task.cancelled:
                continue

            self._active.add(tid)
            start_download_thread(task, callback=self._on_task_progress)

        # Emit updates for active tasks
        for tid in self._active:
            self.task_updated.emit(tid)

        if not self._queue and not self._active and self._tasks:
            all_done = all(
                t.progress.status in (
                    DownloadStatus.COMPLETED,
                    DownloadStatus.ERROR,
                    DownloadStatus.CANCELLED,
                )
                for t in self._tasks.values()
            )
            if all_done:
                self.queue_empty.emit()

    def _on_task_progress(self, task: DownloadTask):
        """Callback from download thread - just marks for update on next poll."""
        pass
