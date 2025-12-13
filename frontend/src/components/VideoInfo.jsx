/**
 * VideoInfo Component
 * Displays video thumbnail, title, and metadata in an attractive card layout
 */

import { Eye, Clock, User } from 'lucide-react'

function VideoInfo({ info }) {
  /**
   * Format large numbers to be more readable (e.g., 1000000 -> 1M)
   */
  const formatNumber = (num) => {
    if (num >= 1000000) {
      return (num / 1000000).toFixed(1) + 'M'
    } else if (num >= 1000) {
      return (num / 1000).toFixed(1) + 'K'
    }
    return num?.toString() || '0'
  }

  /**
   * Convert seconds to human-readable duration (e.g., 125 -> 2:05)
   */
  const formatDuration = (seconds) => {
    if (!seconds) return '0:00'
    const minutes = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${minutes}:${secs.toString().padStart(2, '0')}`
  }

  return (
    <div className="mb-6">
      {/* Video Thumbnail */}
      <div className="relative rounded-lg overflow-hidden mb-4 shadow-2xl">
        <img
          src={info.thumbnail}
          alt={info.title}
          className="w-full h-auto object-cover"
        />
        {/* Duration overlay on thumbnail */}
        <div className="absolute bottom-2 right-2 bg-black bg-opacity-80 px-2 py-1 rounded text-sm font-semibold">
          {formatDuration(info.duration)}
        </div>
      </div>

      {/* Video Metadata */}
      <div className="space-y-3">
        <h2 className="text-2xl font-bold text-white leading-tight">
          {info.title}
        </h2>

        <div className="flex flex-wrap gap-4 text-gray-300">
          {/* Uploader */}
          <div className="flex items-center gap-2">
            <User className="w-4 h-4" />
            <span className="text-sm">{info.uploader}</span>
          </div>

          {/* View Count */}
          <div className="flex items-center gap-2">
            <Eye className="w-4 h-4" />
            <span className="text-sm">{formatNumber(info.view_count)} views</span>
          </div>

          {/* Duration */}
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4" />
            <span className="text-sm">{formatDuration(info.duration)}</span>
          </div>
        </div>
      </div>
    </div>
  )
}

export default VideoInfo
