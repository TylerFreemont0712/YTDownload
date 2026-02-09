"""Core download engine wrapping yt-dlp for audio and video downloads."""

import os
import uuid
import threading
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Callable

import yt_dlp


class DownloadFormat(Enum):
    AUDIO_MP3 = "mp3"
    AUDIO_FLAC = "flac"
    AUDIO_WAV = "wav"
    AUDIO_OGG = "ogg"
    AUDIO_M4A = "m4a"
    VIDEO = "video"


class DownloadStatus(Enum):
    QUEUED = "queued"
    FETCHING_INFO = "fetching_info"
    DOWNLOADING = "downloading"
    CONVERTING = "converting"
    COMPLETED = "completed"
    ERROR = "error"
    CANCELLED = "cancelled"


class VideoQuality(Enum):
    BEST = "best"
    Q2160P = "2160"
    Q1440P = "1440"
    Q1080P = "1080"
    Q720P = "720"
    Q480P = "480"
    Q360P = "360"

    @property
    def label(self):
        labels = {
            "best": "Best Available",
            "2160": "4K (2160p)",
            "1440": "QHD (1440p)",
            "1080": "Full HD (1080p)",
            "720": "HD (720p)",
            "480": "SD (480p)",
            "360": "Low (360p)",
        }
        return labels[self.value]


AUDIO_BITRATES = {
    "320": "320 kbps (Best)",
    "256": "256 kbps (High)",
    "192": "192 kbps (Standard)",
    "128": "128 kbps (Low)",
}


@dataclass
class DownloadProgress:
    status: DownloadStatus = DownloadStatus.QUEUED
    percent: float = 0.0
    downloaded_bytes: int = 0
    total_bytes: int = 0
    speed: float = 0.0
    eta: int = 0
    filename: str = ""
    error_message: str = ""


@dataclass
class MediaInfo:
    url: str = ""
    title: str = ""
    uploader: str = ""
    duration: int = 0
    thumbnail: str = ""
    view_count: int = 0
    formats: list = field(default_factory=list)
    is_playlist: bool = False
    playlist_title: str = ""
    playlist_count: int = 0
    playlist_entries: list = field(default_factory=list)


@dataclass
class DownloadTask:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    url: str = ""
    title: str = ""
    format: DownloadFormat = DownloadFormat.AUDIO_MP3
    quality: str = "best"
    bitrate: str = "192"
    output_dir: str = ""
    noplaylist: bool = True
    progress: DownloadProgress = field(default_factory=DownloadProgress)
    thread: Optional[threading.Thread] = None
    cancelled: bool = False


def _build_yt_dlp_opts():
    """Build base yt-dlp options with anti-blocking measures."""
    return {
        "quiet": True,
        "no_warnings": True,
        "extractor_args": {
            "youtube": {
                "player_client": ["android_vr"],
            }
        },
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        },
    }


def fetch_media_info(url: str, force_single: bool = False) -> MediaInfo:
    """Fetch metadata for a URL (single video or playlist).

    Args:
        url: The media URL to fetch info for.
        force_single: If True, use noplaylist to force treating
                      playlist URLs as single videos.
    """
    opts = _build_yt_dlp_opts()
    opts["extract_flat"] = "in_playlist"

    if force_single:
        opts["noplaylist"] = True

    info = MediaInfo(url=url)

    with yt_dlp.YoutubeDL(opts) as ydl:
        data = ydl.extract_info(url, download=False)
        if data is None:
            raise ValueError("Could not extract info from URL")

        if not force_single and (data.get("_type") == "playlist" or "entries" in data):
            info.is_playlist = True
            info.playlist_title = data.get("title", "Unknown Playlist")
            entries = list(data.get("entries", []))
            info.playlist_count = len(entries)
            info.playlist_entries = []
            for entry in entries:
                if entry:
                    info.playlist_entries.append({
                        "url": entry.get("url", entry.get("webpage_url", "")),
                        "title": entry.get("title", "Unknown"),
                        "duration": entry.get("duration", 0),
                        "id": entry.get("id", ""),
                    })
        else:
            info.title = data.get("title", "Unknown")
            info.uploader = data.get("uploader", "Unknown")
            info.duration = data.get("duration", 0)
            info.thumbnail = data.get("thumbnail", "")
            info.view_count = data.get("view_count", 0)
            info.formats = _extract_format_list(data)

    return info


def _extract_format_list(data: dict) -> list:
    """Extract available format/quality options from yt-dlp data."""
    formats = []
    seen_heights = set()
    for f in data.get("formats", []):
        height = f.get("height")
        if height and height not in seen_heights:
            seen_heights.add(height)
            formats.append({
                "height": height,
                "ext": f.get("ext", ""),
                "format_note": f.get("format_note", ""),
            })
    formats.sort(key=lambda x: x["height"], reverse=True)
    return formats


def _make_progress_hook(task: DownloadTask, callback: Optional[Callable]):
    """Create a yt-dlp progress hook bound to a DownloadTask."""
    def hook(d):
        if task.cancelled:
            raise Exception("Download cancelled")

        status = d.get("status", "")
        if status == "downloading":
            task.progress.status = DownloadStatus.DOWNLOADING
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)
            task.progress.total_bytes = total
            task.progress.downloaded_bytes = downloaded
            if total > 0:
                task.progress.percent = (downloaded / total) * 100
            task.progress.speed = d.get("speed") or 0.0
            task.progress.eta = d.get("eta") or 0
            task.progress.filename = d.get("filename", "")
        elif status == "finished":
            task.progress.status = DownloadStatus.CONVERTING
            task.progress.percent = 100.0
            task.progress.filename = d.get("filename", "")

        if callback:
            callback(task)

    return hook


def _build_download_opts(task: DownloadTask, callback: Optional[Callable]) -> dict:
    """Build yt-dlp options for a download task."""
    opts = _build_yt_dlp_opts()
    opts["progress_hooks"] = [_make_progress_hook(task, callback)]

    output_template = os.path.join(task.output_dir, "%(title)s.%(ext)s")
    opts["outtmpl"] = output_template

    if task.noplaylist:
        opts["noplaylist"] = True

    if task.format == DownloadFormat.VIDEO:
        quality = task.quality
        if quality == "best":
            opts["format"] = "bestvideo+bestaudio/best"
        else:
            opts["format"] = (
                f"bestvideo[height<={quality}]+bestaudio/best[height<={quality}]/best"
            )
        opts["merge_output_format"] = "mp4"
    else:
        opts["format"] = "bestaudio/best"
        audio_ext = task.format.value
        opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": audio_ext,
            "preferredquality": task.bitrate,
        }]

    return opts


def execute_download(task: DownloadTask, callback: Optional[Callable] = None):
    """Execute a single download task (blocking). Runs in caller's thread."""
    try:
        task.progress.status = DownloadStatus.FETCHING_INFO
        if callback:
            callback(task)

        os.makedirs(task.output_dir, exist_ok=True)
        opts = _build_download_opts(task, callback)

        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([task.url])

        if not task.cancelled:
            task.progress.status = DownloadStatus.COMPLETED
            task.progress.percent = 100.0
            if callback:
                callback(task)
    except Exception as e:
        if task.cancelled:
            task.progress.status = DownloadStatus.CANCELLED
        else:
            task.progress.status = DownloadStatus.ERROR
            task.progress.error_message = str(e)
        if callback:
            callback(task)


def start_download_thread(task: DownloadTask, callback: Optional[Callable] = None):
    """Start download in a background thread. Returns the thread."""
    thread = threading.Thread(
        target=execute_download,
        args=(task, callback),
        daemon=True,
    )
    task.thread = thread
    thread.start()
    return thread
