# YouTube Downloader

A modern, full-stack web application for downloading YouTube videos and playlists. Built with Python Flask backend and React frontend, featuring a sleek UI and comprehensive download options.

![YouTube Downloader](https://img.shields.io/badge/status-active-success.svg)
![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![React](https://img.shields.io/badge/react-18.2+-blue.svg)

## Features

### Core Functionality
- **Video Download**: Download individual YouTube videos in various qualities
- **Playlist Download**: Download entire playlists with a single click
- **Audio Extraction**: Extract audio-only files in MP3 format
- **Quality Selection**: Choose from multiple quality options (360p to 1080p+)
- **Format Options**: Download as video (MP4) or audio (MP3)

### User Experience
- **Thumbnail Preview**: See video thumbnail before downloading
- **Real-time Progress**: Live progress tracking with download speed and ETA
- **Video Metadata**: Display title, uploader, duration, and view count
- **Playlist Preview**: View all videos in a playlist before downloading
- **Responsive Design**: Beautiful, modern UI that works on all devices
- **Error Handling**: Clear error messages and validation

## Tech Stack

### Backend
- **Flask**: Lightweight Python web framework
- **yt-dlp**: Powerful YouTube download library
- **Flask-CORS**: Handle cross-origin requests
- **Python-dotenv**: Environment variable management

### Frontend
- **React 18**: Modern UI library
- **Vite**: Fast build tool and dev server
- **Tailwind CSS**: Utility-first CSS framework
- **Axios**: HTTP client for API requests
- **Lucide React**: Beautiful icon set

## Project Structure

```
YTDownload/
├── backend/
│   ├── app.py              # Flask application with API endpoints
│   ├── requirements.txt    # Python dependencies
│   ├── .env.example       # Environment variables template
│   └── downloads/         # Downloaded files directory (auto-created)
├── frontend/
│   ├── src/
│   │   ├── components/    # React components
│   │   │   ├── VideoInfo.jsx
│   │   │   ├── DownloadOptions.jsx
│   │   │   ├── ProgressBar.jsx
│   │   │   └── PlaylistView.jsx
│   │   ├── App.jsx        # Main application component
│   │   ├── main.jsx       # React entry point
│   │   └── index.css      # Global styles with Tailwind
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
└── README.md
```

## Installation & Setup

### Prerequisites
- Python 3.8 or higher
- Node.js 16 or higher
- npm or yarn

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment:
```bash
python -m venv venv
```

3. Activate the virtual environment:
- **Windows**: `venv\Scripts\activate`
- **macOS/Linux**: `source venv/bin/activate`

4. Install Python dependencies:
```bash
pip install -r requirements.txt
```

5. Create a `.env` file (optional):
```bash
cp .env.example .env
```

6. Start the Flask server:
```bash
python app.py
```

The backend will run on `http://localhost:5000`

### Frontend Setup

1. Open a new terminal and navigate to the frontend directory:
```bash
cd frontend
```

2. Install Node dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will run on `http://localhost:3000`

## Usage

1. Open your browser and go to `http://localhost:3000`
2. Paste a YouTube video or playlist URL in the input field
3. Click "Get Info" to fetch video/playlist information
4. Review the thumbnail and metadata
5. Select your preferred format (Video or Audio) and quality
6. Click "Download" to start the download
7. Monitor real-time progress
8. Find your downloaded files in the `backend/downloads/` directory

## API Endpoints

### GET /api/health
Health check endpoint to verify API is running

### POST /api/video-info
Get information about a YouTube video
```json
Request: { "url": "https://youtube.com/watch?v=..." }
Response: { "title", "duration", "thumbnail", "uploader", "view_count", "formats" }
```

### POST /api/playlist-info
Get information about a YouTube playlist
```json
Request: { "url": "https://youtube.com/playlist?list=..." }
Response: { "title", "uploader", "video_count", "videos": [...] }
```

### POST /api/download
Download a single video
```json
Request: {
  "url": "https://youtube.com/watch?v=...",
  "format": "video" | "audio",
  "quality": "best" | "1080p" | "720p" | "480p" | "360p"
}
Response: { "download_id", "message" }
```

### POST /api/download-playlist
Download entire playlist
```json
Request: {
  "url": "https://youtube.com/playlist?list=...",
  "format": "video" | "audio",
  "quality": "best" | "1080p" | "720p" | "480p" | "360p"
}
Response: { "download_id", "message" }
```

### GET /api/progress/:download_id
Get current progress of a download
```json
Response: {
  "status": "downloading" | "completed" | "error",
  "percent": 0-100,
  "downloaded": bytes,
  "total": bytes,
  "speed": bytes_per_sec,
  "filename": "path/to/file"
}
```

## Development

### Running in Development Mode

Both servers support hot-reload for development:

**Backend**: Changes to Python files will restart the Flask server automatically
**Frontend**: Changes to React components will update instantly in the browser

### Building for Production

1. Build the frontend:
```bash
cd frontend
npm run build
```

2. For production deployment, use a proper WSGI server like Gunicorn:
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Features Showcase

### Video Download
- Paste any YouTube video URL
- Preview thumbnail and metadata
- Choose quality (360p - 1080p+)
- Download as video or extract audio only
- Real-time progress with speed and ETA

### Playlist Download
- Support for full playlist downloads
- Preview all videos in the playlist
- Bulk download with single click
- Organized in separate playlist folder
- Individual progress tracking

### Progress Tracking
- Real-time download progress bar
- Current speed and time remaining
- Downloaded vs total file size
- Visual feedback with animations
- Success/error notifications

## Notes

- Downloads are saved to `backend/downloads/` directory
- Playlist downloads are organized in subfolders by playlist name
- Audio downloads are automatically converted to MP3 format
- Large playlists may take significant time to download
- Please respect copyright and only download content you have permission to use

## Troubleshooting

### Backend Issues
- **Port already in use**: Change the port in `app.py`
- **Module not found**: Make sure virtual environment is activated and dependencies are installed
- **Download fails**: Check internet connection and YouTube URL validity

### Frontend Issues
- **Page won't load**: Ensure backend is running on port 5000
- **CORS errors**: Check that Flask-CORS is properly installed
- **Build fails**: Delete `node_modules` and run `npm install` again

## Future Enhancements

- [ ] User authentication and download history
- [ ] Video preview/playback before download
- [ ] Subtitle download support
- [ ] Batch URL processing
- [ ] Download queue management
- [ ] Custom output directory selection
- [ ] Advanced format options (WebM, MKV, etc.)
- [ ] Integration with cloud storage

## License

This project is provided for educational purposes. Please respect YouTube's Terms of Service and copyright laws.

## Contributing

Contributions are welcome! Feel free to submit issues and pull requests.

## Author

Created as a portfolio project demonstrating full-stack development skills with Python and React.

---

**Disclaimer**: This tool is for personal use only. Users are responsible for ensuring they have the right to download and use any content.