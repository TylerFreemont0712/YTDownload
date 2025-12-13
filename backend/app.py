"""
YouTube Downloader API - Main Application
This Flask application provides endpoints for downloading YouTube videos and playlists
with support for different formats, qualities, and real-time progress tracking.
"""

import os
import json
import uuid
from pathlib import Path
from flask import Flask, request, jsonify, send_file, Response
from flask_cors import CORS
from dotenv import load_dotenv
import yt_dlp
from typing import Dict, Any, Optional
import queue
import threading

# Load environment variables from .env file
load_dotenv()

# Initialize Flask app with CORS support for frontend communication
app = Flask(__name__)
CORS(app)

# Configure download directory - this is where all downloaded files will be stored
DOWNLOAD_FOLDER = Path(os.getenv('DOWNLOAD_FOLDER', './downloads'))
DOWNLOAD_FOLDER.mkdir(exist_ok=True)

# Store active download progress for real-time updates
# Key: download_id, Value: progress info dictionary
active_downloads: Dict[str, Dict[str, Any]] = {}
progress_queues: Dict[str, queue.Queue] = {}


def get_video_info(url: str) -> Dict[str, Any]:
    """
    Fetch metadata for a YouTube video without downloading it.
    This gives us thumbnail, title, duration, available formats, etc.

    Args:
        url: YouTube video URL

    Returns:
        Dictionary containing video metadata
    """
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,  # We want full info, not just basic metadata
        # Add user agent to avoid YouTube blocking our requests
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        # Use extractor args to help with age-restricted or problematic videos
        'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

        # Extract available formats and organize them by quality
        formats = []
        seen_qualities = set()

        if 'formats' in info:
            for fmt in info['formats']:
                # We only care about formats that have both video and audio, or just audio
                if fmt.get('vcodec') != 'none' or fmt.get('acodec') != 'none':
                    quality_label = fmt.get('format_note', 'unknown')

                    # Avoid duplicate quality entries
                    if quality_label not in seen_qualities:
                        formats.append({
                            'format_id': fmt.get('format_id'),
                            'quality': quality_label,
                            'ext': fmt.get('ext'),
                            'filesize': fmt.get('filesize'),
                            'has_video': fmt.get('vcodec') != 'none',
                            'has_audio': fmt.get('acodec') != 'none',
                        })
                        seen_qualities.add(quality_label)

        # Return organized metadata that the frontend can easily consume
        return {
            'title': info.get('title', 'Unknown'),
            'duration': info.get('duration', 0),
            'thumbnail': info.get('thumbnail', ''),
            'uploader': info.get('uploader', 'Unknown'),
            'view_count': info.get('view_count', 0),
            'formats': formats,
            'is_playlist': 'entries' in info,
        }


def get_playlist_info(url: str) -> Dict[str, Any]:
    """
    Fetch metadata for a YouTube playlist including all video entries.

    Args:
        url: YouTube playlist URL

    Returns:
        Dictionary containing playlist metadata and video list
    """
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': True,  # Just get basic info for each video, faster than full extraction
        # Add user agent to avoid YouTube blocking our requests
        'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

        if 'entries' not in info:
            raise ValueError("URL is not a playlist")

        # Build list of videos in the playlist
        videos = []
        for entry in info['entries']:
            if entry:  # Sometimes entries can be None if video is unavailable
                videos.append({
                    'id': entry.get('id'),
                    'title': entry.get('title', 'Unknown'),
                    'duration': entry.get('duration', 0),
                    'url': f"https://www.youtube.com/watch?v={entry.get('id')}",
                })

        return {
            'title': info.get('title', 'Unknown Playlist'),
            'uploader': info.get('uploader', 'Unknown'),
            'video_count': len(videos),
            'videos': videos,
        }


def progress_hook(download_id: str):
    """
    Creates a progress callback function for yt-dlp to track download progress.
    This allows us to send real-time updates to the frontend.

    Args:
        download_id: Unique identifier for this download session

    Returns:
        Callback function that yt-dlp will call with progress updates
    """
    def hook(d):
        status = d.get('status')

        if status == 'downloading':
            # Calculate download progress percentage
            total = d.get('total_bytes') or d.get('total_bytes_estimate', 0)
            downloaded = d.get('downloaded_bytes', 0)

            progress_info = {
                'status': 'downloading',
                'percent': (downloaded / total * 100) if total > 0 else 0,
                'downloaded': downloaded,
                'total': total,
                'speed': d.get('speed', 0),
                'eta': d.get('eta', 0),
                'filename': d.get('filename', ''),
            }
        elif status == 'finished':
            progress_info = {
                'status': 'finished',
                'percent': 100,
                'filename': d.get('filename', ''),
            }
        else:
            progress_info = {
                'status': status,
            }

        # Update the progress for this download
        active_downloads[download_id] = progress_info

        # Also queue it for SSE if there's a listener
        if download_id in progress_queues:
            progress_queues[download_id].put(progress_info)

    return hook


@app.route('/api/health', methods=['GET'])
def health_check():
    """Simple health check endpoint to verify the API is running."""
    return jsonify({'status': 'healthy', 'message': 'YouTube Downloader API is running'})


@app.route('/api/video-info', methods=['POST'])
def video_info():
    """
    Get detailed information about a YouTube video.
    Endpoint: POST /api/video-info
    Body: { "url": "youtube_video_url" }
    """
    try:
        data = request.get_json()
        url = data.get('url')

        if not url:
            return jsonify({'error': 'URL is required'}), 400

        # Log the request for debugging
        print(f"Fetching info for URL: {url}")

        info = get_video_info(url)
        return jsonify(info)

    except Exception as e:
        # Log the full error for debugging
        import traceback
        print(f"Error fetching video info: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': f'Failed to fetch video info: {str(e)}'}), 500


@app.route('/api/playlist-info', methods=['POST'])
def playlist_info():
    """
    Get detailed information about a YouTube playlist.
    Endpoint: POST /api/playlist-info
    Body: { "url": "youtube_playlist_url" }
    """
    try:
        data = request.get_json()
        url = data.get('url')

        if not url:
            return jsonify({'error': 'URL is required'}), 400

        # Log the request for debugging
        print(f"Fetching playlist info for URL: {url}")

        info = get_playlist_info(url)
        return jsonify(info)

    except Exception as e:
        # Log the full error for debugging
        import traceback
        print(f"Error fetching playlist info: {str(e)}")
        print(traceback.format_exc())
        return jsonify({'error': f'Failed to fetch playlist info: {str(e)}'}), 500


@app.route('/api/download', methods=['POST'])
def download_video():
    """
    Download a YouTube video with specified quality and format.
    Endpoint: POST /api/download
    Body: {
        "url": "youtube_video_url",
        "format": "video" or "audio",
        "quality": "best" or specific quality like "720p"
    }
    """
    try:
        data = request.get_json()
        url = data.get('url')
        format_type = data.get('format', 'video')  # 'video' or 'audio'
        quality = data.get('quality', 'best')

        if not url:
            return jsonify({'error': 'URL is required'}), 400

        # Generate unique download ID for progress tracking
        download_id = str(uuid.uuid4())

        # Configure download options based on user preferences
        ydl_opts = {
            'outtmpl': str(DOWNLOAD_FOLDER / '%(title)s.%(ext)s'),
            'progress_hooks': [progress_hook(download_id)],
            'quiet': True,
            'no_warnings': True,
            # Add headers to avoid YouTube blocking
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
        }

        # Set format based on what user wants
        if format_type == 'audio':
            # Audio-only download, convert to MP3
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        else:
            # Video download with specified quality
            if quality == 'best':
                ydl_opts['format'] = 'bestvideo+bestaudio/best'
            else:
                # Try to get the specific quality, fallback to best
                ydl_opts['format'] = f'bestvideo[height<={quality.replace("p", "")}]+bestaudio/best'

        # Start download in a background thread so we don't block the request
        def download_thread():
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)
                    filename = ydl.prepare_filename(info)

                    # If audio format, the extension will change to .mp3
                    if format_type == 'audio':
                        filename = Path(filename).with_suffix('.mp3')

                    active_downloads[download_id]['filename'] = str(filename)
                    active_downloads[download_id]['status'] = 'completed'
            except Exception as e:
                active_downloads[download_id]['status'] = 'error'
                active_downloads[download_id]['error'] = str(e)

        thread = threading.Thread(target=download_thread)
        thread.start()

        return jsonify({
            'download_id': download_id,
            'message': 'Download started'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/download-playlist', methods=['POST'])
def download_playlist():
    """
    Download all videos from a YouTube playlist.
    Endpoint: POST /api/download-playlist
    Body: {
        "url": "youtube_playlist_url",
        "format": "video" or "audio",
        "quality": "best" or specific quality
    }
    """
    try:
        data = request.get_json()
        url = data.get('url')
        format_type = data.get('format', 'video')
        quality = data.get('quality', 'best')

        if not url:
            return jsonify({'error': 'URL is required'}), 400

        download_id = str(uuid.uuid4())

        # Configure options for playlist download
        ydl_opts = {
            'outtmpl': str(DOWNLOAD_FOLDER / '%(playlist)s/%(title)s.%(ext)s'),
            'progress_hooks': [progress_hook(download_id)],
            'quiet': True,
            'no_warnings': True,
            'ignoreerrors': True,  # Continue even if some videos fail
            # Add headers to avoid YouTube blocking
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
        }

        if format_type == 'audio':
            ydl_opts['format'] = 'bestaudio/best'
            ydl_opts['postprocessors'] = [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }]
        else:
            if quality == 'best':
                ydl_opts['format'] = 'bestvideo+bestaudio/best'
            else:
                ydl_opts['format'] = f'bestvideo[height<={quality.replace("p", "")}]+bestaudio/best'

        def download_thread():
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                    active_downloads[download_id]['status'] = 'completed'
            except Exception as e:
                active_downloads[download_id]['status'] = 'error'
                active_downloads[download_id]['error'] = str(e)

        thread = threading.Thread(target=download_thread)
        thread.start()

        return jsonify({
            'download_id': download_id,
            'message': 'Playlist download started'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/progress/<download_id>', methods=['GET'])
def get_progress(download_id: str):
    """
    Get current progress of a download.
    Endpoint: GET /api/progress/<download_id>
    """
    if download_id not in active_downloads:
        return jsonify({'error': 'Download ID not found'}), 404

    return jsonify(active_downloads[download_id])


@app.route('/api/progress-stream/<download_id>')
def progress_stream(download_id: str):
    """
    Server-Sent Events endpoint for real-time progress updates.
    The frontend can listen to this stream to get live download progress.
    """
    def event_stream():
        # Create a queue for this specific download stream
        q = queue.Queue()
        progress_queues[download_id] = q

        try:
            while True:
                # Wait for progress updates
                progress = q.get()

                # Send as Server-Sent Event
                yield f"data: {json.dumps(progress)}\n\n"

                # If download is finished or errored, close the stream
                if progress.get('status') in ['completed', 'error']:
                    break
        finally:
            # Clean up the queue when stream closes
            if download_id in progress_queues:
                del progress_queues[download_id]

    return Response(event_stream(), mimetype='text/event-stream')


if __name__ == '__main__':
    # Run the Flask development server
    # In production, you'd use a proper WSGI server like Gunicorn
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=os.getenv('FLASK_DEBUG', 'False') == 'True'
    )
