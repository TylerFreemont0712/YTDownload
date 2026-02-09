"""Tests for the core download engine."""

import os
import uuid
import threading
from unittest.mock import patch, MagicMock, call

import pytest

from src.download_engine import (
    DownloadFormat,
    DownloadStatus,
    VideoQuality,
    DownloadProgress,
    MediaInfo,
    DownloadTask,
    AUDIO_BITRATES,
    fetch_media_info,
    execute_download,
    start_download_thread,
    _build_yt_dlp_opts,
    _build_download_opts,
    _extract_format_list,
    _make_progress_hook,
)


# ---- Data model tests ----

class TestDownloadFormat:
    def test_audio_formats_exist(self):
        assert DownloadFormat.AUDIO_MP3.value == "mp3"
        assert DownloadFormat.AUDIO_FLAC.value == "flac"
        assert DownloadFormat.AUDIO_WAV.value == "wav"
        assert DownloadFormat.AUDIO_OGG.value == "ogg"
        assert DownloadFormat.AUDIO_M4A.value == "m4a"

    def test_video_format_exists(self):
        assert DownloadFormat.VIDEO.value == "video"

    def test_all_audio_formats_are_distinct(self):
        audio_formats = [
            DownloadFormat.AUDIO_MP3,
            DownloadFormat.AUDIO_FLAC,
            DownloadFormat.AUDIO_WAV,
            DownloadFormat.AUDIO_OGG,
            DownloadFormat.AUDIO_M4A,
        ]
        values = [f.value for f in audio_formats]
        assert len(values) == len(set(values))


class TestDownloadStatus:
    def test_all_statuses_exist(self):
        assert DownloadStatus.QUEUED.value == "queued"
        assert DownloadStatus.FETCHING_INFO.value == "fetching_info"
        assert DownloadStatus.DOWNLOADING.value == "downloading"
        assert DownloadStatus.CONVERTING.value == "converting"
        assert DownloadStatus.COMPLETED.value == "completed"
        assert DownloadStatus.ERROR.value == "error"
        assert DownloadStatus.CANCELLED.value == "cancelled"

    def test_status_count(self):
        assert len(DownloadStatus) == 7


class TestVideoQuality:
    def test_quality_labels(self):
        assert VideoQuality.BEST.label == "Best Available"
        assert VideoQuality.Q1080P.label == "Full HD (1080p)"
        assert VideoQuality.Q720P.label == "HD (720p)"
        assert VideoQuality.Q480P.label == "SD (480p)"
        assert VideoQuality.Q360P.label == "Low (360p)"
        assert VideoQuality.Q2160P.label == "4K (2160p)"
        assert VideoQuality.Q1440P.label == "QHD (1440p)"

    def test_quality_values(self):
        assert VideoQuality.BEST.value == "best"
        assert VideoQuality.Q1080P.value == "1080"
        assert VideoQuality.Q720P.value == "720"


class TestAudioBitrates:
    def test_bitrates_defined(self):
        assert "320" in AUDIO_BITRATES
        assert "256" in AUDIO_BITRATES
        assert "192" in AUDIO_BITRATES
        assert "128" in AUDIO_BITRATES

    def test_bitrate_labels(self):
        assert "Best" in AUDIO_BITRATES["320"]
        assert "Low" in AUDIO_BITRATES["128"]


class TestDownloadProgress:
    def test_default_values(self):
        p = DownloadProgress()
        assert p.status == DownloadStatus.QUEUED
        assert p.percent == 0.0
        assert p.downloaded_bytes == 0
        assert p.total_bytes == 0
        assert p.speed == 0.0
        assert p.eta == 0
        assert p.filename == ""
        assert p.error_message == ""


class TestMediaInfo:
    def test_default_values(self):
        info = MediaInfo()
        assert info.url == ""
        assert info.title == ""
        assert info.is_playlist is False
        assert info.playlist_entries == []
        assert info.formats == []

    def test_playlist_fields(self):
        info = MediaInfo(is_playlist=True, playlist_title="My Playlist", playlist_count=10)
        assert info.is_playlist is True
        assert info.playlist_title == "My Playlist"
        assert info.playlist_count == 10


class TestDownloadTask:
    def test_default_values(self):
        task = DownloadTask()
        assert len(task.id) == 8
        assert task.url == ""
        assert task.format == DownloadFormat.AUDIO_MP3
        assert task.quality == "best"
        assert task.bitrate == "192"
        assert task.cancelled is False
        assert task.thread is None
        assert task.progress.status == DownloadStatus.QUEUED

    def test_unique_ids(self):
        tasks = [DownloadTask() for _ in range(100)]
        ids = [t.id for t in tasks]
        assert len(set(ids)) == 100

    def test_custom_values(self):
        task = DownloadTask(
            url="https://youtube.com/watch?v=test",
            title="Test Song",
            format=DownloadFormat.AUDIO_FLAC,
            quality="1080",
            bitrate="320",
            output_dir="/tmp/test",
        )
        assert task.url == "https://youtube.com/watch?v=test"
        assert task.title == "Test Song"
        assert task.format == DownloadFormat.AUDIO_FLAC
        assert task.bitrate == "320"
        assert task.output_dir == "/tmp/test"


# ---- yt-dlp options builder tests ----

class TestBuildYtDlpOpts:
    def test_base_opts_structure(self):
        opts = _build_yt_dlp_opts()
        assert opts["quiet"] is True
        assert opts["no_warnings"] is True
        assert "extractor_args" in opts
        assert "http_headers" in opts

    def test_has_user_agent(self):
        opts = _build_yt_dlp_opts()
        assert "User-Agent" in opts["http_headers"]
        assert "Mozilla" in opts["http_headers"]["User-Agent"]

    def test_has_player_client(self):
        opts = _build_yt_dlp_opts()
        assert "youtube" in opts["extractor_args"]
        assert "player_client" in opts["extractor_args"]["youtube"]


class TestBuildDownloadOpts:
    def test_audio_mp3_options(self):
        task = DownloadTask(
            url="https://example.com",
            format=DownloadFormat.AUDIO_MP3,
            bitrate="192",
            output_dir="/tmp/test",
        )
        opts = _build_download_opts(task, callback=None)
        assert opts["format"] == "bestaudio/best"
        assert len(opts["postprocessors"]) == 1
        pp = opts["postprocessors"][0]
        assert pp["key"] == "FFmpegExtractAudio"
        assert pp["preferredcodec"] == "mp3"
        assert pp["preferredquality"] == "192"

    def test_audio_flac_options(self):
        task = DownloadTask(
            format=DownloadFormat.AUDIO_FLAC,
            bitrate="320",
            output_dir="/tmp/test",
        )
        opts = _build_download_opts(task, callback=None)
        pp = opts["postprocessors"][0]
        assert pp["preferredcodec"] == "flac"
        assert pp["preferredquality"] == "320"

    def test_audio_wav_options(self):
        task = DownloadTask(
            format=DownloadFormat.AUDIO_WAV,
            output_dir="/tmp/test",
        )
        opts = _build_download_opts(task, callback=None)
        pp = opts["postprocessors"][0]
        assert pp["preferredcodec"] == "wav"

    def test_audio_ogg_options(self):
        task = DownloadTask(
            format=DownloadFormat.AUDIO_OGG,
            output_dir="/tmp/test",
        )
        opts = _build_download_opts(task, callback=None)
        pp = opts["postprocessors"][0]
        assert pp["preferredcodec"] == "ogg"

    def test_audio_m4a_options(self):
        task = DownloadTask(
            format=DownloadFormat.AUDIO_M4A,
            output_dir="/tmp/test",
        )
        opts = _build_download_opts(task, callback=None)
        pp = opts["postprocessors"][0]
        assert pp["preferredcodec"] == "m4a"

    def test_video_best_quality(self):
        task = DownloadTask(
            format=DownloadFormat.VIDEO,
            quality="best",
            output_dir="/tmp/test",
        )
        opts = _build_download_opts(task, callback=None)
        assert opts["format"] == "bestvideo+bestaudio/best"
        assert opts["merge_output_format"] == "mp4"
        assert "postprocessors" not in opts

    def test_video_720p_quality(self):
        task = DownloadTask(
            format=DownloadFormat.VIDEO,
            quality="720",
            output_dir="/tmp/test",
        )
        opts = _build_download_opts(task, callback=None)
        assert "720" in opts["format"]
        assert "bestvideo" in opts["format"]
        assert opts["merge_output_format"] == "mp4"

    def test_video_1080p_quality(self):
        task = DownloadTask(
            format=DownloadFormat.VIDEO,
            quality="1080",
            output_dir="/tmp/test",
        )
        opts = _build_download_opts(task, callback=None)
        assert "1080" in opts["format"]

    def test_video_4k_quality(self):
        task = DownloadTask(
            format=DownloadFormat.VIDEO,
            quality="2160",
            output_dir="/tmp/test",
        )
        opts = _build_download_opts(task, callback=None)
        assert "2160" in opts["format"]

    def test_output_template(self):
        task = DownloadTask(
            format=DownloadFormat.AUDIO_MP3,
            output_dir="/tmp/my_music",
        )
        opts = _build_download_opts(task, callback=None)
        assert "/tmp/my_music" in opts["outtmpl"]
        assert "%(title)s" in opts["outtmpl"]

    def test_has_progress_hook(self):
        task = DownloadTask(output_dir="/tmp/test")
        callback = MagicMock()
        opts = _build_download_opts(task, callback=callback)
        assert len(opts["progress_hooks"]) == 1
        assert callable(opts["progress_hooks"][0])


class TestExtractFormatList:
    def test_empty_formats(self):
        result = _extract_format_list({})
        assert result == []

    def test_formats_with_heights(self):
        data = {
            "formats": [
                {"height": 720, "ext": "mp4", "format_note": "720p"},
                {"height": 1080, "ext": "mp4", "format_note": "1080p"},
                {"height": 480, "ext": "mp4", "format_note": "480p"},
            ]
        }
        result = _extract_format_list(data)
        assert len(result) == 3
        assert result[0]["height"] == 1080  # Sorted descending
        assert result[1]["height"] == 720
        assert result[2]["height"] == 480

    def test_deduplicates_heights(self):
        data = {
            "formats": [
                {"height": 720, "ext": "mp4", "format_note": "720p"},
                {"height": 720, "ext": "webm", "format_note": "720p webm"},
            ]
        }
        result = _extract_format_list(data)
        assert len(result) == 1

    def test_skips_audio_only_formats(self):
        data = {
            "formats": [
                {"height": None, "ext": "m4a", "format_note": "audio"},
                {"height": 720, "ext": "mp4", "format_note": "720p"},
            ]
        }
        result = _extract_format_list(data)
        assert len(result) == 1
        assert result[0]["height"] == 720


# ---- Progress hook tests ----

class TestProgressHook:
    def test_downloading_status(self):
        task = DownloadTask()
        callback = MagicMock()
        hook = _make_progress_hook(task, callback)

        hook({
            "status": "downloading",
            "total_bytes": 10000,
            "downloaded_bytes": 5000,
            "speed": 1000.0,
            "eta": 5,
            "filename": "test.mp3",
        })

        assert task.progress.status == DownloadStatus.DOWNLOADING
        assert task.progress.total_bytes == 10000
        assert task.progress.downloaded_bytes == 5000
        assert task.progress.percent == 50.0
        assert task.progress.speed == 1000.0
        assert task.progress.eta == 5
        callback.assert_called_once_with(task)

    def test_finished_status(self):
        task = DownloadTask()
        callback = MagicMock()
        hook = _make_progress_hook(task, callback)

        hook({
            "status": "finished",
            "filename": "output.mp3",
        })

        assert task.progress.status == DownloadStatus.CONVERTING
        assert task.progress.percent == 100.0
        callback.assert_called_once()

    def test_progress_with_estimate_bytes(self):
        task = DownloadTask()
        hook = _make_progress_hook(task, None)

        hook({
            "status": "downloading",
            "total_bytes": None,
            "total_bytes_estimate": 20000,
            "downloaded_bytes": 10000,
            "speed": 500.0,
            "eta": 20,
        })

        assert task.progress.total_bytes == 20000
        assert task.progress.percent == 50.0

    def test_progress_zero_total(self):
        task = DownloadTask()
        hook = _make_progress_hook(task, None)

        hook({
            "status": "downloading",
            "total_bytes": 0,
            "downloaded_bytes": 1000,
            "speed": 100.0,
            "eta": 0,
        })

        assert task.progress.percent == 0.0

    def test_cancelled_task_raises(self):
        task = DownloadTask()
        task.cancelled = True
        hook = _make_progress_hook(task, None)

        with pytest.raises(Exception, match="cancelled"):
            hook({"status": "downloading"})

    def test_no_callback(self):
        task = DownloadTask()
        hook = _make_progress_hook(task, None)
        # Should not raise
        hook({"status": "downloading", "total_bytes": 100, "downloaded_bytes": 50})
        assert task.progress.status == DownloadStatus.DOWNLOADING


# ---- fetch_media_info tests ----

class TestFetchMediaInfo:
    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_single_video(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
        mock_ydl.extract_info.return_value = {
            "title": "Test Video",
            "uploader": "TestUser",
            "duration": 180,
            "thumbnail": "https://img.example.com/thumb.jpg",
            "view_count": 1000000,
            "formats": [
                {"height": 720, "ext": "mp4", "format_note": "720p"},
                {"height": 1080, "ext": "mp4", "format_note": "1080p"},
            ],
        }

        info = fetch_media_info("https://youtube.com/watch?v=test")

        assert info.title == "Test Video"
        assert info.uploader == "TestUser"
        assert info.duration == 180
        assert info.view_count == 1000000
        assert info.is_playlist is False
        assert len(info.formats) == 2

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_playlist(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
        mock_ydl.extract_info.return_value = {
            "_type": "playlist",
            "title": "My Playlist",
            "entries": [
                {"url": "https://youtube.com/watch?v=1", "title": "Song 1", "duration": 200, "id": "1"},
                {"url": "https://youtube.com/watch?v=2", "title": "Song 2", "duration": 300, "id": "2"},
            ],
        }

        info = fetch_media_info("https://youtube.com/playlist?list=test")

        assert info.is_playlist is True
        assert info.playlist_title == "My Playlist"
        assert info.playlist_count == 2
        assert len(info.playlist_entries) == 2
        assert info.playlist_entries[0]["title"] == "Song 1"

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_playlist_with_entries_key(self, mock_ydl_class):
        """Playlists can also be detected by presence of 'entries' key."""
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
        mock_ydl.extract_info.return_value = {
            "title": "Channel Uploads",
            "entries": [
                {"url": "https://youtube.com/watch?v=a", "title": "Vid A", "id": "a"},
            ],
        }

        info = fetch_media_info("https://youtube.com/channel/test")
        assert info.is_playlist is True
        assert info.playlist_count == 1

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_none_result_raises(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
        mock_ydl.extract_info.return_value = None

        with pytest.raises(ValueError, match="Could not extract"):
            fetch_media_info("https://bad-url.com")

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_playlist_skips_none_entries(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
        mock_ydl.extract_info.return_value = {
            "_type": "playlist",
            "title": "Partial",
            "entries": [
                None,
                {"url": "https://youtube.com/watch?v=ok", "title": "Ok", "id": "ok"},
                None,
            ],
        }

        info = fetch_media_info("https://youtube.com/playlist?list=partial")
        assert info.playlist_count == 3  # raw count
        assert len(info.playlist_entries) == 1  # only valid entries


# ---- execute_download tests ----

class TestExecuteDownload:
    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_successful_audio_download(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
        mock_ydl.download.return_value = 0

        task = DownloadTask(
            url="https://youtube.com/watch?v=test",
            format=DownloadFormat.AUDIO_MP3,
            bitrate="320",
            output_dir="/tmp/test_dl",
        )
        callback = MagicMock()

        with patch("os.makedirs"):
            execute_download(task, callback)

        assert task.progress.status == DownloadStatus.COMPLETED
        assert task.progress.percent == 100.0
        assert callback.call_count >= 2  # fetching_info + completed

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_successful_video_download(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)

        task = DownloadTask(
            url="https://youtube.com/watch?v=test",
            format=DownloadFormat.VIDEO,
            quality="1080",
            output_dir="/tmp/test_dl",
        )
        callback = MagicMock()

        with patch("os.makedirs"):
            execute_download(task, callback)

        assert task.progress.status == DownloadStatus.COMPLETED

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_download_error(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
        mock_ydl.download.side_effect = Exception("Network error")

        task = DownloadTask(
            url="https://youtube.com/watch?v=bad",
            format=DownloadFormat.AUDIO_MP3,
            output_dir="/tmp/test_dl",
        )
        callback = MagicMock()

        with patch("os.makedirs"):
            execute_download(task, callback)

        assert task.progress.status == DownloadStatus.ERROR
        assert "Network error" in task.progress.error_message

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_cancelled_download(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)

        # Simulate cancellation during download
        def fake_download(urls):
            raise Exception("Download cancelled")

        mock_ydl.download.side_effect = fake_download

        task = DownloadTask(
            url="https://youtube.com/watch?v=cancel",
            format=DownloadFormat.AUDIO_MP3,
            output_dir="/tmp/test_dl",
        )
        task.cancelled = True
        callback = MagicMock()

        with patch("os.makedirs"):
            execute_download(task, callback)

        assert task.progress.status == DownloadStatus.CANCELLED

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_creates_output_directory(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)

        task = DownloadTask(
            url="https://youtube.com/watch?v=test",
            output_dir="/tmp/new_dir_123",
        )

        with patch("os.makedirs") as mock_makedirs:
            execute_download(task)
            mock_makedirs.assert_called_once_with("/tmp/new_dir_123", exist_ok=True)

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_fetching_info_status_set_first(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)

        statuses = []

        def track_callback(task):
            statuses.append(task.progress.status)

        task = DownloadTask(
            url="https://youtube.com/watch?v=test",
            output_dir="/tmp/test_dl",
        )

        with patch("os.makedirs"):
            execute_download(task, callback=track_callback)

        assert statuses[0] == DownloadStatus.FETCHING_INFO
        assert statuses[-1] == DownloadStatus.COMPLETED


# ---- start_download_thread tests ----

class TestStartDownloadThread:
    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_returns_thread(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)

        task = DownloadTask(
            url="https://youtube.com/watch?v=test",
            output_dir="/tmp/test_dl",
        )

        with patch("os.makedirs"):
            thread = start_download_thread(task)

        assert isinstance(thread, threading.Thread)
        assert thread.daemon is True
        assert task.thread is thread
        thread.join(timeout=5)

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_thread_completes(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)

        task = DownloadTask(
            url="https://youtube.com/watch?v=test",
            output_dir="/tmp/test_dl",
        )

        with patch("os.makedirs"):
            thread = start_download_thread(task)
            thread.join(timeout=5)

        assert task.progress.status == DownloadStatus.COMPLETED


# ---- Audio format specific download option tests ----

class TestAudioDownloadFormats:
    """Test that each audio format produces correct yt-dlp options."""

    def test_mp3_format_string(self):
        task = DownloadTask(format=DownloadFormat.AUDIO_MP3, output_dir="/tmp")
        opts = _build_download_opts(task, None)
        assert opts["format"] == "bestaudio/best"

    def test_flac_format_string(self):
        task = DownloadTask(format=DownloadFormat.AUDIO_FLAC, output_dir="/tmp")
        opts = _build_download_opts(task, None)
        assert opts["format"] == "bestaudio/best"

    def test_all_audio_formats_use_bestaudio(self):
        for fmt in [
            DownloadFormat.AUDIO_MP3,
            DownloadFormat.AUDIO_FLAC,
            DownloadFormat.AUDIO_WAV,
            DownloadFormat.AUDIO_OGG,
            DownloadFormat.AUDIO_M4A,
        ]:
            task = DownloadTask(format=fmt, output_dir="/tmp")
            opts = _build_download_opts(task, None)
            assert opts["format"] == "bestaudio/best", f"Failed for {fmt}"

    def test_all_audio_formats_have_postprocessor(self):
        for fmt in [
            DownloadFormat.AUDIO_MP3,
            DownloadFormat.AUDIO_FLAC,
            DownloadFormat.AUDIO_WAV,
            DownloadFormat.AUDIO_OGG,
            DownloadFormat.AUDIO_M4A,
        ]:
            task = DownloadTask(format=fmt, output_dir="/tmp")
            opts = _build_download_opts(task, None)
            assert "postprocessors" in opts
            assert opts["postprocessors"][0]["preferredcodec"] == fmt.value

    def test_bitrate_applied_to_audio(self):
        for br in ["128", "192", "256", "320"]:
            task = DownloadTask(
                format=DownloadFormat.AUDIO_MP3,
                bitrate=br,
                output_dir="/tmp",
            )
            opts = _build_download_opts(task, None)
            assert opts["postprocessors"][0]["preferredquality"] == br


# ---- Video quality download option tests ----

class TestVideoDownloadQualities:
    """Test that each video quality produces correct yt-dlp options."""

    def test_best_quality(self):
        task = DownloadTask(format=DownloadFormat.VIDEO, quality="best", output_dir="/tmp")
        opts = _build_download_opts(task, None)
        assert opts["format"] == "bestvideo+bestaudio/best"

    def test_specific_qualities(self):
        for q in ["360", "480", "720", "1080", "1440", "2160"]:
            task = DownloadTask(format=DownloadFormat.VIDEO, quality=q, output_dir="/tmp")
            opts = _build_download_opts(task, None)
            assert q in opts["format"], f"Quality {q} not found in format string"

    def test_video_always_mp4_output(self):
        for q in ["best", "720", "1080"]:
            task = DownloadTask(format=DownloadFormat.VIDEO, quality=q, output_dir="/tmp")
            opts = _build_download_opts(task, None)
            assert opts["merge_output_format"] == "mp4"

    def test_video_has_no_audio_postprocessor(self):
        task = DownloadTask(format=DownloadFormat.VIDEO, quality="best", output_dir="/tmp")
        opts = _build_download_opts(task, None)
        assert "postprocessors" not in opts


# ---- noplaylist flag tests ----

class TestNoPlaylistFlag:
    """Test that the noplaylist flag is correctly applied."""

    def test_noplaylist_default_true(self):
        task = DownloadTask()
        assert task.noplaylist is True

    def test_noplaylist_in_download_opts(self):
        task = DownloadTask(noplaylist=True, output_dir="/tmp")
        opts = _build_download_opts(task, None)
        assert opts["noplaylist"] is True

    def test_noplaylist_false_not_in_opts(self):
        task = DownloadTask(noplaylist=False, output_dir="/tmp")
        opts = _build_download_opts(task, None)
        assert "noplaylist" not in opts

    def test_noplaylist_with_audio(self):
        task = DownloadTask(
            format=DownloadFormat.AUDIO_MP3,
            noplaylist=True,
            output_dir="/tmp",
        )
        opts = _build_download_opts(task, None)
        assert opts["noplaylist"] is True
        assert opts["format"] == "bestaudio/best"

    def test_noplaylist_with_video(self):
        task = DownloadTask(
            format=DownloadFormat.VIDEO,
            quality="720",
            noplaylist=True,
            output_dir="/tmp",
        )
        opts = _build_download_opts(task, None)
        assert opts["noplaylist"] is True
        assert "720" in opts["format"]


class TestFetchMediaInfoForceSingle:
    """Test the force_single parameter of fetch_media_info."""

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_force_single_sets_noplaylist(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
        mock_ydl.extract_info.return_value = {
            "title": "Single Video",
            "uploader": "User",
            "duration": 100,
        }

        fetch_media_info("https://youtube.com/watch?v=test", force_single=True)

        # Check that noplaylist was set in the opts
        call_args = mock_ydl_class.call_args
        opts = call_args[0][0] if call_args[0] else call_args[1].get("params", {})
        assert opts.get("noplaylist") is True

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_force_single_treats_playlist_as_single(self, mock_ydl_class):
        """When force_single=True, even if entries exist, treat as single video."""
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
        # yt-dlp with noplaylist returns the single video, not playlist
        mock_ydl.extract_info.return_value = {
            "title": "Just This Video",
            "uploader": "User",
            "duration": 200,
        }

        info = fetch_media_info("https://youtube.com/watch?v=x&list=PLtest", force_single=True)
        assert info.is_playlist is False
        assert info.title == "Just This Video"

    @patch("src.download_engine.yt_dlp.YoutubeDL")
    def test_no_force_single_allows_playlist(self, mock_ydl_class):
        mock_ydl = MagicMock()
        mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl)
        mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)
        mock_ydl.extract_info.return_value = {
            "_type": "playlist",
            "title": "My Playlist",
            "entries": [
                {"url": "https://youtube.com/watch?v=1", "title": "Song 1", "id": "1"},
            ],
        }

        info = fetch_media_info("https://youtube.com/playlist?list=test", force_single=False)
        assert info.is_playlist is True
