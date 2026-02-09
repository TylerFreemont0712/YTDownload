"""Main application window for YTDownload."""

import os
import threading

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QComboBox, QRadioButton, QButtonGroup,
    QScrollArea, QFrame, QFileDialog, QTabWidget, QTextEdit,
    QGroupBox, QSpinBox, QSizePolicy, QApplication, QMessageBox,
    QCheckBox,
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread, QSize
from PyQt6.QtGui import QFont, QIcon

from .download_engine import (
    DownloadFormat, DownloadStatus, VideoQuality, AUDIO_BITRATES,
    fetch_media_info, MediaInfo,
)
from .download_manager import DownloadManager
from .widgets import (
    DownloadItemWidget, SeparatorLine, StatsBar,
    format_duration, format_bytes,
)
from .theme import COLORS


class FetchInfoWorker(QThread):
    """Worker thread to fetch video/playlist info without blocking the GUI."""
    finished = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, url: str, force_single: bool = False, parent=None):
        super().__init__(parent)
        self.url = url
        self.force_single = force_single

    def run(self):
        try:
            info = fetch_media_info(self.url, force_single=self.force_single)
            self.finished.emit(info)
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("YTDownload // Terminal")
        self.setMinimumSize(920, 700)
        self.resize(1000, 780)

        self._download_widgets: dict[str, DownloadItemWidget] = {}
        self._current_info: MediaInfo | None = None
        self._fetch_worker: FetchInfoWorker | None = None

        # Download manager
        default_dir = os.path.join(os.path.expanduser("~"), "YTDownloads")
        self.manager = DownloadManager(output_dir=default_dir, max_concurrent=3)
        self.manager.task_added.connect(self._on_task_added)
        self.manager.task_updated.connect(self._on_task_updated)
        self.manager.task_completed.connect(self._on_task_completed)
        self.manager.task_error.connect(self._on_task_error)

        self._build_ui()
        self._setup_refresh_timer()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header
        root.addWidget(self._build_header())

        # Main content with tabs
        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(16, 12, 16, 0)
        content_layout.setSpacing(12)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_download_tab(), "\u25b6  DOWNLOAD")
        self.tabs.addTab(self._build_queue_tab(), "\u2630  QUEUE")
        self.tabs.addTab(self._build_settings_tab(), "\u2699  SETTINGS")
        content_layout.addWidget(self.tabs)

        root.addWidget(content, 1)

        # Stats bar
        self.stats_bar = StatsBar()
        root.addWidget(self.stats_bar)

    def _build_header(self) -> QWidget:
        header = QFrame()
        header.setStyleSheet(
            f"background-color: {COLORS['bg_dark']}; "
            f"border-bottom: 1px solid {COLORS['border_bright']};"
        )
        layout = QHBoxLayout(header)
        layout.setContentsMargins(20, 12, 20, 12)

        # Title section
        title_col = QVBoxLayout()
        title_col.setSpacing(2)

        title = QLabel("YTDownload")
        title.setFont(QFont("Consolas", 20, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {COLORS['accent']}; background: transparent;")
        title_col.addWidget(title)

        subtitle = QLabel(">> media extraction terminal v2.0")
        subtitle.setFont(QFont("Consolas", 10))
        subtitle.setStyleSheet(f"color: {COLORS['text_dim']}; background: transparent;")
        title_col.addWidget(subtitle)

        layout.addLayout(title_col)
        layout.addStretch()

        # ASCII art accent
        ascii_label = QLabel("[\u2588\u2593\u2592\u2591 READY \u2591\u2592\u2593\u2588]")
        ascii_label.setFont(QFont("Consolas", 12, QFont.Weight.Bold))
        ascii_label.setStyleSheet(f"color: {COLORS['text_muted']}; background: transparent;")
        self._header_status = ascii_label
        layout.addWidget(ascii_label)

        return header

    # ---- DOWNLOAD TAB ----

    def _build_download_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 12, 8, 8)
        layout.setSpacing(12)

        # URL input section
        url_group = QGroupBox("TARGET URL")
        url_layout = QVBoxLayout(url_group)
        url_layout.setSpacing(8)

        url_row = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("paste youtube URL here... (video or playlist)")
        self.url_input.returnPressed.connect(self._on_fetch_info)
        url_row.addWidget(self.url_input, 1)

        self.fetch_btn = QPushButton("SCAN")
        self.fetch_btn.setProperty("class", "primary")
        self.fetch_btn.setFixedWidth(100)
        self.fetch_btn.clicked.connect(self._on_fetch_info)
        url_row.addWidget(self.fetch_btn)

        url_layout.addLayout(url_row)

        # Options row: batch toggle, playlist checkbox, paste
        options_row = QHBoxLayout()
        options_row.setSpacing(12)

        self.batch_toggle = QPushButton("+ BATCH MODE")
        self.batch_toggle.setProperty("class", "small")
        self.batch_toggle.setCheckable(True)
        self.batch_toggle.clicked.connect(self._toggle_batch_mode)
        options_row.addWidget(self.batch_toggle)

        self.playlist_checkbox = QCheckBox("INCLUDE FULL PLAYLIST")
        self.playlist_checkbox.setChecked(False)
        self.playlist_checkbox.setToolTip(
            "When OFF: each URL downloads only the single video it points to.\n"
            "When ON: if the URL is a playlist, all videos in the playlist will be downloaded."
        )
        self.playlist_checkbox.toggled.connect(self._on_playlist_toggle_changed)
        options_row.addWidget(self.playlist_checkbox)

        options_row.addStretch()

        self.paste_btn = QPushButton("PASTE CLIPBOARD")
        self.paste_btn.setProperty("class", "small")
        self.paste_btn.clicked.connect(self._paste_from_clipboard)
        options_row.addWidget(self.paste_btn)

        url_layout.addLayout(options_row)

        self.batch_input = QTextEdit()
        self.batch_input.setPlaceholderText(
            "one URL per line...\n"
            "each URL downloads only its single video (playlist links are NOT expanded)"
        )
        self.batch_input.setFixedHeight(100)
        self.batch_input.setVisible(False)
        url_layout.addWidget(self.batch_input)

        layout.addWidget(url_group)

        # Info display (scan result)
        self.info_panel = QFrame()
        self.info_panel.setProperty("class", "panel")
        self.info_panel.setVisible(False)
        info_layout = QVBoxLayout(self.info_panel)
        info_layout.setContentsMargins(12, 12, 12, 12)
        info_layout.setSpacing(6)

        self.info_title = QLabel("")
        self.info_title.setFont(QFont("Consolas", 14, QFont.Weight.Bold))
        self.info_title.setStyleSheet(f"color: {COLORS['text_white']};")
        self.info_title.setWordWrap(True)
        info_layout.addWidget(self.info_title)

        self.info_details = QLabel("")
        self.info_details.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 12px;")
        info_layout.addWidget(self.info_details)

        self.info_playlist = QLabel("")
        self.info_playlist.setStyleSheet(f"color: {COLORS['orange']}; font-size: 12px;")
        self.info_playlist.setVisible(False)
        info_layout.addWidget(self.info_playlist)

        layout.addWidget(self.info_panel)

        # Preview panel (what will be downloaded)
        self.preview_panel = QFrame()
        self.preview_panel.setProperty("class", "panel-accent")
        self.preview_panel.setVisible(False)
        preview_layout = QVBoxLayout(self.preview_panel)
        preview_layout.setContentsMargins(12, 10, 12, 10)
        preview_layout.setSpacing(4)

        preview_header = QLabel("\u25b8 DOWNLOAD PREVIEW")
        preview_header.setFont(QFont("Consolas", 11, QFont.Weight.Bold))
        preview_header.setStyleSheet(f"color: {COLORS['cyan']}; font-size: 12px;")
        preview_layout.addWidget(preview_header)

        self.preview_summary = QLabel("")
        self.preview_summary.setStyleSheet(f"color: {COLORS['text_white']}; font-size: 12px;")
        self.preview_summary.setWordWrap(True)
        preview_layout.addWidget(self.preview_summary)

        self.preview_items = QLabel("")
        self.preview_items.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 11px;")
        self.preview_items.setWordWrap(True)
        self.preview_items.setVisible(False)
        preview_layout.addWidget(self.preview_items)

        self.preview_warning = QLabel("")
        self.preview_warning.setStyleSheet(f"color: {COLORS['orange']}; font-size: 11px;")
        self.preview_warning.setVisible(False)
        preview_layout.addWidget(self.preview_warning)

        layout.addWidget(self.preview_panel)

        # Error display
        self.error_label = QLabel("")
        self.error_label.setStyleSheet(
            f"color: {COLORS['red']}; background-color: {COLORS['red_dim']}; "
            "padding: 8px 12px; border-radius: 4px; font-size: 12px;"
        )
        self.error_label.setVisible(False)
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)

        # Format selection
        format_group = QGroupBox("OUTPUT FORMAT")
        format_layout = QVBoxLayout(format_group)
        format_layout.setSpacing(10)

        # Mode: Audio / Video
        mode_row = QHBoxLayout()
        self.mode_group = QButtonGroup(self)

        self.audio_radio = QRadioButton("AUDIO (Music)")
        self.audio_radio.setChecked(True)
        self.audio_radio.toggled.connect(self._on_mode_changed)
        self.mode_group.addButton(self.audio_radio)
        mode_row.addWidget(self.audio_radio)

        self.video_radio = QRadioButton("VIDEO")
        self.mode_group.addButton(self.video_radio)
        mode_row.addWidget(self.video_radio)

        mode_row.addStretch()
        format_layout.addLayout(mode_row)

        # Audio options
        self.audio_options = QWidget()
        audio_layout = QHBoxLayout(self.audio_options)
        audio_layout.setContentsMargins(0, 0, 0, 0)
        audio_layout.setSpacing(16)

        audio_layout.addWidget(QLabel("Format:"))
        self.audio_format_combo = QComboBox()
        self.audio_format_combo.addItem("MP3", DownloadFormat.AUDIO_MP3.value)
        self.audio_format_combo.addItem("FLAC (Lossless)", DownloadFormat.AUDIO_FLAC.value)
        self.audio_format_combo.addItem("WAV", DownloadFormat.AUDIO_WAV.value)
        self.audio_format_combo.addItem("OGG", DownloadFormat.AUDIO_OGG.value)
        self.audio_format_combo.addItem("M4A", DownloadFormat.AUDIO_M4A.value)
        self.audio_format_combo.setMinimumWidth(180)
        audio_layout.addWidget(self.audio_format_combo)

        audio_layout.addWidget(QLabel("Bitrate:"))
        self.bitrate_combo = QComboBox()
        for val, label in AUDIO_BITRATES.items():
            self.bitrate_combo.addItem(label, val)
        self.bitrate_combo.setCurrentIndex(0)  # Default: 320kbps
        self.bitrate_combo.setMinimumWidth(180)
        audio_layout.addWidget(self.bitrate_combo)

        audio_layout.addStretch()
        format_layout.addWidget(self.audio_options)

        # Video options
        self.video_options = QWidget()
        video_layout = QHBoxLayout(self.video_options)
        video_layout.setContentsMargins(0, 0, 0, 0)
        video_layout.setSpacing(16)

        video_layout.addWidget(QLabel("Quality:"))
        self.quality_combo = QComboBox()
        for q in VideoQuality:
            self.quality_combo.addItem(q.label, q.value)
        self.quality_combo.setMinimumWidth(200)
        video_layout.addWidget(self.quality_combo)

        video_layout.addStretch()
        self.video_options.setVisible(False)
        format_layout.addWidget(self.video_options)

        layout.addWidget(format_group)

        # Download button
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.download_btn = QPushButton("\u25b6  START DOWNLOAD")
        self.download_btn.setProperty("class", "primary")
        self.download_btn.setFont(QFont("Consolas", 14, QFont.Weight.Bold))
        self.download_btn.setFixedHeight(48)
        self.download_btn.setMinimumWidth(280)
        self.download_btn.clicked.connect(self._on_start_download)
        btn_row.addWidget(self.download_btn)

        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addStretch()
        return tab

    # ---- QUEUE TAB ----

    def _build_queue_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 12, 8, 8)
        layout.setSpacing(8)

        # Queue controls
        ctrl_row = QHBoxLayout()

        self.clear_done_btn = QPushButton("CLEAR DONE")
        self.clear_done_btn.setProperty("class", "small")
        self.clear_done_btn.clicked.connect(self._on_clear_completed)
        ctrl_row.addWidget(self.clear_done_btn)

        self.cancel_all_btn = QPushButton("CANCEL ALL")
        self.cancel_all_btn.setProperty("class", "danger")
        self.cancel_all_btn.clicked.connect(self._on_cancel_all)
        ctrl_row.addWidget(self.cancel_all_btn)

        ctrl_row.addStretch()

        self.queue_count_label = QLabel("0 items")
        self.queue_count_label.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 12px;")
        ctrl_row.addWidget(self.queue_count_label)

        layout.addLayout(ctrl_row)

        # Scroll area for download items
        self.queue_scroll = QScrollArea()
        self.queue_scroll.setWidgetResizable(True)
        self.queue_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self.queue_container = QWidget()
        self.queue_layout = QVBoxLayout(self.queue_container)
        self.queue_layout.setContentsMargins(0, 0, 0, 0)
        self.queue_layout.setSpacing(2)
        self.queue_layout.addStretch()

        # Empty state
        self.empty_label = QLabel(
            ">> no downloads in queue\n"
            ">> go to DOWNLOAD tab to add items"
        )
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet(
            f"color: {COLORS['text_muted']}; font-size: 14px; padding: 60px;"
        )
        self.queue_layout.insertWidget(0, self.empty_label)

        self.queue_scroll.setWidget(self.queue_container)
        layout.addWidget(self.queue_scroll, 1)

        return tab

    # ---- SETTINGS TAB ----

    def _build_settings_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(8, 12, 8, 8)
        layout.setSpacing(16)

        # Output directory
        dir_group = QGroupBox("OUTPUT DIRECTORY")
        dir_layout = QHBoxLayout(dir_group)

        self.dir_input = QLineEdit(self.manager.output_dir)
        self.dir_input.setReadOnly(True)
        dir_layout.addWidget(self.dir_input, 1)

        browse_btn = QPushButton("BROWSE")
        browse_btn.clicked.connect(self._on_browse_dir)
        dir_layout.addWidget(browse_btn)

        open_btn = QPushButton("OPEN")
        open_btn.clicked.connect(self._on_open_dir)
        dir_layout.addWidget(open_btn)

        layout.addWidget(dir_group)

        # Concurrency
        conc_group = QGroupBox("CONCURRENCY")
        conc_layout = QHBoxLayout(conc_group)

        conc_layout.addWidget(QLabel("Max simultaneous downloads:"))
        self.conc_spin = QSpinBox()
        self.conc_spin.setRange(1, 10)
        self.conc_spin.setValue(3)
        self.conc_spin.valueChanged.connect(self._on_concurrency_changed)
        conc_layout.addWidget(self.conc_spin)
        conc_layout.addStretch()

        layout.addWidget(conc_group)

        # Info
        info_group = QGroupBox("ABOUT")
        info_layout = QVBoxLayout(info_group)

        about_text = QLabel(
            "YTDownload v2.0 - Media Extraction Terminal\n\n"
            "Built with PyQt6 + yt-dlp\n"
            "Supports: YouTube, SoundCloud, Bandcamp, and 1000+ sites\n\n"
            "Audio formats: MP3, FLAC, WAV, OGG, M4A\n"
            "Video formats: MP4 (up to 4K)\n\n"
            "Keyboard shortcuts:\n"
            "  Ctrl+V    Paste URL and auto-scan\n"
            "  Ctrl+D    Start download\n"
            "  Ctrl+Q    Quit application"
        )
        about_text.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 12px;")
        about_text.setWordWrap(True)
        info_layout.addWidget(about_text)

        layout.addWidget(info_group)

        layout.addStretch()
        return tab

    # ---- REFRESH TIMER ----

    def _setup_refresh_timer(self):
        self._refresh_timer = QTimer(self)
        self._refresh_timer.timeout.connect(self._refresh_queue_display)
        self._refresh_timer.start(500)

    def _refresh_queue_display(self):
        """Periodically refresh all download widgets and stats."""
        active = 0
        queued = 0
        done = 0

        for tid in self.manager.get_all_task_ids():
            task = self.manager.get_task(tid)
            if not task:
                continue

            widget = self._download_widgets.get(tid)
            if widget:
                widget.update_from_task(task)

            status = task.progress.status
            if status in (DownloadStatus.DOWNLOADING, DownloadStatus.CONVERTING, DownloadStatus.FETCHING_INFO):
                active += 1
            elif status == DownloadStatus.QUEUED:
                queued += 1
            elif status in (DownloadStatus.COMPLETED, DownloadStatus.ERROR, DownloadStatus.CANCELLED):
                done += 1

        self.stats_bar.update_stats(active, queued, done, self.manager.output_dir)
        self.queue_count_label.setText(f"{len(self.manager.tasks)} items")

        # Header status animation
        if active > 0:
            self._header_status.setText(f"[\u2588\u2593\u2592\u2591 ACTIVE: {active} \u2591\u2592\u2593\u2588]")
            self._header_status.setStyleSheet(f"color: {COLORS['accent']}; background: transparent;")
        else:
            self._header_status.setText("[\u2588\u2593\u2592\u2591 READY \u2591\u2592\u2593\u2588]")
            self._header_status.setStyleSheet(f"color: {COLORS['text_muted']}; background: transparent;")

    # ---- EVENT HANDLERS ----

    def _on_fetch_info(self):
        url = self.url_input.text().strip()
        if not url:
            self._show_error("Enter a URL to scan.")
            return

        self.fetch_btn.setEnabled(False)
        self.fetch_btn.setText("...")
        self.error_label.setVisible(False)
        self.info_panel.setVisible(False)
        self.preview_panel.setVisible(False)
        self._current_info = None

        # If playlist checkbox is OFF, force single-video scan
        force_single = not self.playlist_checkbox.isChecked()
        self._fetch_worker = FetchInfoWorker(url, force_single=force_single)
        self._fetch_worker.finished.connect(self._on_info_fetched)
        self._fetch_worker.error.connect(self._on_info_error)
        self._fetch_worker.start()

    def _on_info_fetched(self, info: MediaInfo):
        self.fetch_btn.setEnabled(True)
        self.fetch_btn.setText("SCAN")
        self._current_info = info

        if info.is_playlist:
            self.info_title.setText(info.playlist_title)
            self.info_details.setText("PLAYLIST")
            self.info_playlist.setText(
                f"\u25b8 {info.playlist_count} videos in playlist"
            )
            self.info_playlist.setVisible(True)
        else:
            self.info_title.setText(info.title)
            details = []
            if info.uploader:
                details.append(info.uploader)
            if info.duration:
                details.append(format_duration(info.duration))
            if info.view_count:
                details.append(f"{info.view_count:,} views")
            self.info_details.setText("  |  ".join(details))
            self.info_playlist.setVisible(False)

        self.info_panel.setVisible(True)
        self._update_preview()

    def _on_info_error(self, error_msg: str):
        self.fetch_btn.setEnabled(True)
        self.fetch_btn.setText("SCAN")
        self._show_error(f"Scan failed: {error_msg}")

    def _on_mode_changed(self):
        is_audio = self.audio_radio.isChecked()
        self.audio_options.setVisible(is_audio)
        self.video_options.setVisible(not is_audio)
        self._update_preview()

    def _on_playlist_toggle_changed(self):
        """Re-scan when playlist checkbox changes if we already have info."""
        self._update_preview()
        # If we have a current URL, re-scan with the new setting
        url = self.url_input.text().strip()
        if url and self._current_info:
            self._on_fetch_info()

    def _toggle_batch_mode(self):
        visible = self.batch_toggle.isChecked()
        self.batch_input.setVisible(visible)
        if visible:
            self.batch_toggle.setText("- BATCH MODE")
        else:
            self.batch_toggle.setText("+ BATCH MODE")
        self._update_preview()

    def _paste_from_clipboard(self):
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        if text:
            if self.batch_toggle.isChecked():
                self.batch_input.setPlainText(text)
            else:
                self.url_input.setText(text.strip().split("\n")[0])

    def _update_preview(self):
        """Update the preview panel based on current state."""
        # Batch mode preview
        if self.batch_toggle.isChecked():
            text = self.batch_input.toPlainText().strip()
            urls = [u.strip() for u in text.split("\n") if u.strip()] if text else []
            if urls:
                fmt_label = self._get_format_label()
                self.preview_summary.setText(
                    f"{len(urls)} individual video(s) will be queued as {fmt_label}"
                )
                # Show first few URLs
                shown = urls[:5]
                lines = [f"  {i+1}. {u}" for i, u in enumerate(shown)]
                if len(urls) > 5:
                    lines.append(f"  ... and {len(urls) - 5} more")
                self.preview_items.setText("\n".join(lines))
                self.preview_items.setVisible(True)

                # Duplicate check
                dupes = self.manager.get_duplicate_urls(urls)
                if dupes:
                    self.preview_warning.setText(
                        f"\u26a0 {len(dupes)} URL(s) already in queue (will be skipped)"
                    )
                    self.preview_warning.setVisible(True)
                else:
                    self.preview_warning.setVisible(False)

                self.preview_panel.setVisible(True)
            else:
                self.preview_panel.setVisible(False)
            return

        # Single URL / scanned info preview
        if not self._current_info:
            self.preview_panel.setVisible(False)
            return

        info = self._current_info
        fmt_label = self._get_format_label()
        include_playlist = self.playlist_checkbox.isChecked()

        if info.is_playlist and include_playlist:
            count = len(info.playlist_entries)
            self.preview_summary.setText(
                f"PLAYLIST: {count} video(s) will be queued as {fmt_label}"
            )
            shown = info.playlist_entries[:5]
            lines = [f"  {i+1}. {e.get('title', 'Unknown')}" for i, e in enumerate(shown)]
            if count > 5:
                lines.append(f"  ... and {count - 5} more")
            self.preview_items.setText("\n".join(lines))
            self.preview_items.setVisible(True)
            self.preview_warning.setVisible(False)
        else:
            title = info.title or info.url
            self.preview_summary.setText(
                f"1 video will be queued: \"{title}\" as {fmt_label}"
            )
            self.preview_items.setVisible(False)

            # Duplicate check
            url = self.url_input.text().strip()
            if url and self.manager.has_url(url):
                self.preview_warning.setText(
                    "\u26a0 This URL is already in the queue"
                )
                self.preview_warning.setVisible(True)
            else:
                self.preview_warning.setVisible(False)

        self.preview_panel.setVisible(True)

    def _get_format_label(self) -> str:
        """Get a human-readable label for the currently selected format."""
        if self.audio_radio.isChecked():
            fmt_text = self.audio_format_combo.currentText()
            br_text = self.bitrate_combo.currentText().split(" (")[0]
            return f"{fmt_text} @ {br_text}"
        else:
            return f"Video ({self.quality_combo.currentText()})"

    def _on_start_download(self):
        # Determine format
        if self.audio_radio.isChecked():
            fmt_value = self.audio_format_combo.currentData()
            fmt = DownloadFormat(fmt_value)
            quality = "best"
            bitrate = self.bitrate_combo.currentData()
        else:
            fmt = DownloadFormat.VIDEO
            quality = self.quality_combo.currentData()
            bitrate = "192"

        include_playlist = self.playlist_checkbox.isChecked()

        # Batch mode: always treat each URL as a single video
        if self.batch_toggle.isChecked():
            text = self.batch_input.toPlainText().strip()
            if not text:
                self._show_error("Enter at least one URL in batch mode.")
                return
            urls = [u.strip() for u in text.split("\n") if u.strip()]

            # Filter out duplicates
            dupes = self.manager.get_duplicate_urls(urls)
            new_urls = [u for u in urls if u not in dupes]

            if not new_urls:
                self._show_error("All URLs are already in the queue.")
                return

            entries = [{"url": u, "title": ""} for u in new_urls]
            # Batch always uses noplaylist=True (each URL = single video)
            self.manager.add_batch(
                entries, fmt=fmt, quality=quality, bitrate=bitrate, noplaylist=True
            )
            self.batch_input.clear()
            self.preview_panel.setVisible(False)
            self.tabs.setCurrentIndex(1)
            return

        # Playlist from scan (only if checkbox is checked)
        if (
            self._current_info
            and self._current_info.is_playlist
            and include_playlist
        ):
            entries = []
            for e in self._current_info.playlist_entries:
                entries.append({"url": e["url"], "title": e.get("title", "")})
            if entries:
                # Playlist items: each individual item uses noplaylist=True
                self.manager.add_batch(
                    entries, fmt=fmt, quality=quality, bitrate=bitrate, noplaylist=True
                )
                self.preview_panel.setVisible(False)
                self.tabs.setCurrentIndex(1)
                return

        # Single URL
        url = self.url_input.text().strip()
        if not url:
            self._show_error("Enter a URL first.")
            return

        # Duplicate check
        if self.manager.has_url(url):
            self._show_error("This URL is already in the queue.")
            return

        title = ""
        if self._current_info and not self._current_info.is_playlist:
            title = self._current_info.title

        # noplaylist=True ensures even a playlist URL downloads only the specific video
        self.manager.add_download(
            url, title=title, fmt=fmt, quality=quality, bitrate=bitrate, noplaylist=True
        )
        self.preview_panel.setVisible(False)
        self.tabs.setCurrentIndex(1)

    def _on_browse_dir(self):
        path = QFileDialog.getExistingDirectory(
            self, "Select Output Directory", self.manager.output_dir
        )
        if path:
            self.manager.set_output_dir(path)
            self.dir_input.setText(path)

    def _on_open_dir(self):
        path = self.manager.output_dir
        os.makedirs(path, exist_ok=True)
        import subprocess
        try:
            if os.name == "nt":
                subprocess.Popen(["explorer", path])
            elif os.name == "posix":
                subprocess.Popen(["xdg-open", path])
        except Exception:
            pass

    def _on_concurrency_changed(self, value):
        self.manager.set_max_concurrent(value)

    def _on_clear_completed(self):
        # Remove widgets for completed tasks
        done_statuses = {DownloadStatus.COMPLETED, DownloadStatus.ERROR, DownloadStatus.CANCELLED}
        to_remove = []
        for tid, task in self.manager.tasks.items():
            if task.progress.status in done_statuses:
                to_remove.append(tid)

        for tid in to_remove:
            widget = self._download_widgets.pop(tid, None)
            if widget:
                self.queue_layout.removeWidget(widget)
                widget.deleteLater()

        self.manager.remove_completed()
        self._update_empty_state()

    def _on_cancel_all(self):
        self.manager.cancel_all()

    # ---- MANAGER SIGNALS ----

    def _on_task_added(self, task_id: str):
        task = self.manager.get_task(task_id)
        if not task:
            return

        widget = DownloadItemWidget(task)
        widget.cancel_requested.connect(self._on_cancel_task)
        self._download_widgets[task_id] = widget

        # Insert before the stretch
        count = self.queue_layout.count()
        self.queue_layout.insertWidget(count - 1, widget)
        self.queue_layout.insertWidget(count, SeparatorLine())

        self._update_empty_state()

    def _on_task_updated(self, task_id: str):
        pass  # Handled by refresh timer

    def _on_task_completed(self, task_id: str):
        pass  # Visual update handled by refresh timer

    def _on_task_error(self, task_id: str, error_msg: str):
        pass  # Visual update handled by refresh timer

    def _on_cancel_task(self, task_id: str):
        self.manager.cancel_task(task_id)

    # ---- HELPERS ----

    def _show_error(self, msg: str):
        self.error_label.setText(f">> ERROR: {msg}")
        self.error_label.setVisible(True)

    def _update_empty_state(self):
        has_items = len(self._download_widgets) > 0
        self.empty_label.setVisible(not has_items)

    def keyPressEvent(self, event):
        """Handle keyboard shortcuts."""
        if event.modifiers() == Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_D:
                self._on_start_download()
            elif event.key() == Qt.Key.Key_Q:
                self.close()
            elif event.key() == Qt.Key.Key_V:
                self._paste_from_clipboard()
                if not self.batch_toggle.isChecked():
                    self._on_fetch_info()
        super().keyPressEvent(event)
