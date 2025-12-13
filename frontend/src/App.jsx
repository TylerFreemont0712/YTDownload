/**
 * Main App Component - YouTube Downloader
 * This is the root component that orchestrates the entire application.
 * It manages state for URL input, video info, download options, and progress tracking.
 */

import { useState } from 'react'
import axios from 'axios'
import { Download, Loader2, Video, Music, List } from 'lucide-react'
import VideoInfo from './components/VideoInfo'
import DownloadOptions from './components/DownloadOptions'
import ProgressBar from './components/ProgressBar'
import PlaylistView from './components/PlaylistView'

function App() {
  // State management for the application
  const [url, setUrl] = useState('')
  const [videoInfo, setVideoInfo] = useState(null)
  const [playlistInfo, setPlaylistInfo] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [downloadFormat, setDownloadFormat] = useState('video')
  const [quality, setQuality] = useState('best')
  const [isDownloading, setIsDownloading] = useState(false)
  const [downloadProgress, setDownloadProgress] = useState(null)
  const [downloadId, setDownloadId] = useState(null)

  /**
   * Fetch video or playlist information from the backend
   * This is called when the user clicks "Get Info"
   */
  const fetchInfo = async () => {
    // Basic validation - make sure we have a URL
    if (!url.trim()) {
      setError('Please enter a YouTube URL')
      return
    }

    setLoading(true)
    setError(null)
    setVideoInfo(null)
    setPlaylistInfo(null)

    try {
      // First, try to get it as a video
      const videoResponse = await axios.post('/api/video-info', { url })

      // Check if it's actually a playlist
      if (videoResponse.data.is_playlist) {
        // It's a playlist, fetch playlist info instead
        const playlistResponse = await axios.post('/api/playlist-info', { url })
        setPlaylistInfo(playlistResponse.data)
      } else {
        // It's a regular video
        setVideoInfo(videoResponse.data)
      }
    } catch (err) {
      // If video info fails, try as playlist
      try {
        const playlistResponse = await axios.post('/api/playlist-info', { url })
        setPlaylistInfo(playlistResponse.data)
      } catch (playlistErr) {
        setError(err.response?.data?.error || 'Failed to fetch video information')
      }
    } finally {
      setLoading(false)
    }
  }

  /**
   * Start downloading the video with selected options
   */
  const startDownload = async () => {
    setIsDownloading(true)
    setError(null)
    setDownloadProgress({ status: 'starting', percent: 0 })

    try {
      const response = await axios.post('/api/download', {
        url,
        format: downloadFormat,
        quality,
      })

      const id = response.data.download_id
      setDownloadId(id)

      // Start polling for progress updates
      pollProgress(id)
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to start download')
      setIsDownloading(false)
    }
  }

  /**
   * Download entire playlist
   */
  const startPlaylistDownload = async () => {
    setIsDownloading(true)
    setError(null)
    setDownloadProgress({ status: 'starting', percent: 0 })

    try {
      const response = await axios.post('/api/download-playlist', {
        url,
        format: downloadFormat,
        quality,
      })

      const id = response.data.download_id
      setDownloadId(id)
      pollProgress(id)
    } catch (err) {
      setError(err.response?.data?.error || 'Failed to start playlist download')
      setIsDownloading(false)
    }
  }

  /**
   * Poll the backend for download progress updates
   * This runs every 500ms to keep the UI updated
   */
  const pollProgress = (id) => {
    const interval = setInterval(async () => {
      try {
        const response = await axios.get(`/api/progress/${id}`)
        setDownloadProgress(response.data)

        // Stop polling if download is complete or errored
        if (response.data.status === 'completed' || response.data.status === 'error') {
          clearInterval(interval)
          setIsDownloading(false)

          if (response.data.status === 'completed') {
            // Show success message
            setTimeout(() => {
              setDownloadProgress(null)
              setDownloadId(null)
            }, 3000)
          }
        }
      } catch (err) {
        clearInterval(interval)
        setError('Failed to get download progress')
        setIsDownloading(false)
      }
    }, 500)
  }

  /**
   * Reset the app to initial state
   */
  const resetApp = () => {
    setUrl('')
    setVideoInfo(null)
    setPlaylistInfo(null)
    setError(null)
    setDownloadProgress(null)
    setDownloadId(null)
  }

  return (
    <div className="min-h-screen py-8 px-4">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-5xl font-bold mb-4 bg-gradient-to-r from-blue-400 to-purple-500 bg-clip-text text-transparent">
            YouTube Downloader
          </h1>
          <p className="text-gray-400 text-lg">
            Download your favorite videos and playlists in high quality
          </p>
        </div>

        {/* Main Card */}
        <div className="card mb-6">
          {/* URL Input Section */}
          <div className="mb-6">
            <label htmlFor="url" className="block text-sm font-medium text-gray-300 mb-2">
              YouTube URL
            </label>
            <div className="flex gap-3">
              <input
                id="url"
                type="text"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && fetchInfo()}
                placeholder="https://www.youtube.com/watch?v=..."
                className="input-field flex-1"
                disabled={isDownloading}
              />
              <button
                onClick={fetchInfo}
                disabled={loading || isDownloading}
                className="btn-primary whitespace-nowrap"
              >
                {loading ? (
                  <>
                    <Loader2 className="inline-block w-5 h-5 mr-2 animate-spin" />
                    Loading...
                  </>
                ) : (
                  <>
                    <Video className="inline-block w-5 h-5 mr-2" />
                    Get Info
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Error Display */}
          {error && (
            <div className="bg-red-500 bg-opacity-20 border border-red-500 rounded-lg p-4 mb-6">
              <p className="text-red-300">{error}</p>
            </div>
          )}

          {/* Video Information Display */}
          {videoInfo && !playlistInfo && (
            <>
              <VideoInfo info={videoInfo} />

              <DownloadOptions
                format={downloadFormat}
                setFormat={setDownloadFormat}
                quality={quality}
                setQuality={setQuality}
                availableQualities={['best', '1080p', '720p', '480p', '360p']}
              />

              <button
                onClick={startDownload}
                disabled={isDownloading}
                className="btn-primary w-full"
              >
                {isDownloading ? (
                  <>
                    <Loader2 className="inline-block w-5 h-5 mr-2 animate-spin" />
                    Downloading...
                  </>
                ) : (
                  <>
                    <Download className="inline-block w-5 h-5 mr-2" />
                    Download {downloadFormat === 'audio' ? 'Audio' : 'Video'}
                  </>
                )}
              </button>
            </>
          )}

          {/* Playlist Information Display */}
          {playlistInfo && (
            <>
              <PlaylistView playlist={playlistInfo} />

              <DownloadOptions
                format={downloadFormat}
                setFormat={setDownloadFormat}
                quality={quality}
                setQuality={setQuality}
                availableQualities={['best', '1080p', '720p', '480p', '360p']}
              />

              <button
                onClick={startPlaylistDownload}
                disabled={isDownloading}
                className="btn-primary w-full"
              >
                {isDownloading ? (
                  <>
                    <Loader2 className="inline-block w-5 h-5 mr-2 animate-spin" />
                    Downloading Playlist...
                  </>
                ) : (
                  <>
                    <List className="inline-block w-5 h-5 mr-2" />
                    Download Entire Playlist ({playlistInfo.video_count} videos)
                  </>
                )}
              </button>
            </>
          )}

          {/* Download Progress */}
          {downloadProgress && (
            <div className="mt-6">
              <ProgressBar progress={downloadProgress} />
            </div>
          )}

          {/* Reset Button */}
          {(videoInfo || playlistInfo) && !isDownloading && (
            <button
              onClick={resetApp}
              className="btn-secondary w-full mt-4"
            >
              Start New Download
            </button>
          )}
        </div>

        {/* Footer */}
        <div className="text-center text-gray-500 text-sm">
          <p>Made with ❤️ for downloading your favorite content</p>
          <p className="mt-2">Please respect copyright and only download content you have permission to use.</p>
        </div>
      </div>
    </div>
  )
}

export default App
