/**
 * PlaylistView Component
 * Displays playlist information including title, video count, and video list
 */

import { List, Video, Clock } from 'lucide-react'
import { useState } from 'react'

function PlaylistView({ playlist }) {
  // State to control whether to show all videos or just a preview
  const [showAll, setShowAll] = useState(false)

  /**
   * Convert seconds to readable duration
   */
  const formatDuration = (seconds) => {
    if (!seconds) return '0:00'
    const minutes = Math.floor(seconds / 60)
    const secs = seconds % 60
    return `${minutes}:${secs.toString().padStart(2, '0')}`
  }

  // Show first 5 videos by default, or all if user clicks "Show All"
  const displayedVideos = showAll ? playlist.videos : playlist.videos.slice(0, 5)

  return (
    <div className="mb-6">
      {/* Playlist Header */}
      <div className="flex items-start gap-3 mb-4 pb-4 border-b border-gray-700">
        <div className="bg-purple-500 bg-opacity-20 p-3 rounded-lg">
          <List className="w-8 h-8 text-purple-400" />
        </div>
        <div className="flex-1">
          <h2 className="text-2xl font-bold text-white mb-1">
            {playlist.title}
          </h2>
          <div className="flex items-center gap-4 text-gray-400 text-sm">
            <span>{playlist.uploader}</span>
            <span>•</span>
            <span>{playlist.video_count} videos</span>
          </div>
        </div>
      </div>

      {/* Video List */}
      <div className="space-y-2 mb-4">
        <h3 className="text-sm font-semibold text-gray-400 mb-3">
          Videos in this playlist:
        </h3>
        <div className="space-y-2 max-h-96 overflow-y-auto custom-scrollbar">
          {displayedVideos.map((video, index) => (
            <div
              key={video.id}
              className="flex items-center gap-3 p-3 bg-gray-800 bg-opacity-40 rounded-lg hover:bg-opacity-60 transition-all duration-200"
            >
              {/* Video Index */}
              <div className="flex-shrink-0 w-8 h-8 bg-gray-700 rounded-full flex items-center justify-center text-sm font-semibold text-gray-300">
                {index + 1}
              </div>

              {/* Video Icon */}
              <Video className="w-4 h-4 text-gray-400 flex-shrink-0" />

              {/* Video Title */}
              <div className="flex-1 min-w-0">
                <p className="text-sm text-white truncate">
                  {video.title}
                </p>
              </div>

              {/* Video Duration */}
              <div className="flex items-center gap-1 text-xs text-gray-400 flex-shrink-0">
                <Clock className="w-3 h-3" />
                {formatDuration(video.duration)}
              </div>
            </div>
          ))}
        </div>

        {/* Show More/Less Button */}
        {playlist.videos.length > 5 && (
          <button
            onClick={() => setShowAll(!showAll)}
            className="text-blue-400 hover:text-blue-300 text-sm font-medium mt-2 transition-colors"
          >
            {showAll
              ? `Show Less`
              : `Show All ${playlist.videos.length} Videos`
            }
          </button>
        )}
      </div>

      {/* Custom scrollbar styling */}
      <style>{`
        .custom-scrollbar::-webkit-scrollbar {
          width: 8px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: rgba(55, 65, 81, 0.3);
          border-radius: 4px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: rgba(107, 114, 128, 0.5);
          border-radius: 4px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: rgba(107, 114, 128, 0.7);
        }
      `}</style>
    </div>
  )
}

export default PlaylistView
