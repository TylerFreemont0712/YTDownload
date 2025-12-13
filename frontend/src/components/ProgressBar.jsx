/**
 * ProgressBar Component
 * Displays real-time download progress with visual feedback
 */

import { CheckCircle, Download, XCircle } from 'lucide-react'

function ProgressBar({ progress }) {
  /**
   * Format bytes to human-readable size (e.g., 1024 -> 1 KB)
   */
  const formatBytes = (bytes) => {
    if (!bytes || bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
  }

  /**
   * Format download speed for display
   */
  const formatSpeed = (bytesPerSec) => {
    if (!bytesPerSec) return '0 KB/s'
    return formatBytes(bytesPerSec) + '/s'
  }

  /**
   * Get color based on progress status
   */
  const getStatusColor = () => {
    switch (progress.status) {
      case 'completed':
        return 'bg-green-500'
      case 'error':
        return 'bg-red-500'
      case 'downloading':
        return 'bg-blue-500'
      default:
        return 'bg-gray-500'
    }
  }

  const percent = Math.round(progress.percent || 0)

  return (
    <div className="bg-gray-800 bg-opacity-50 rounded-lg p-5 border border-gray-700">
      {/* Status Header */}
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          {progress.status === 'completed' ? (
            <CheckCircle className="w-5 h-5 text-green-400" />
          ) : progress.status === 'error' ? (
            <XCircle className="w-5 h-5 text-red-400" />
          ) : (
            <Download className="w-5 h-5 text-blue-400 animate-bounce" />
          )}
          <span className="font-semibold capitalize">
            {progress.status === 'downloading' ? 'Downloading' : progress.status}
          </span>
        </div>
        <span className="text-2xl font-bold">{percent}%</span>
      </div>

      {/* Progress Bar */}
      <div className="w-full bg-gray-700 rounded-full h-3 mb-3 overflow-hidden">
        <div
          className={`h-full ${getStatusColor()} transition-all duration-300 ease-out rounded-full`}
          style={{ width: `${percent}%` }}
        >
          {/* Animated shimmer effect while downloading */}
          {progress.status === 'downloading' && (
            <div className="w-full h-full loading-shimmer"></div>
          )}
        </div>
      </div>

      {/* Download Statistics */}
      {progress.status === 'downloading' && (
        <div className="grid grid-cols-2 gap-4 text-sm text-gray-400">
          <div>
            <span className="block text-xs text-gray-500">Downloaded</span>
            <span className="font-medium text-white">
              {formatBytes(progress.downloaded)} / {formatBytes(progress.total)}
            </span>
          </div>
          <div>
            <span className="block text-xs text-gray-500">Speed</span>
            <span className="font-medium text-white">
              {formatSpeed(progress.speed)}
            </span>
          </div>
        </div>
      )}

      {/* Success Message */}
      {progress.status === 'completed' && (
        <p className="text-green-400 text-sm">
          Download completed successfully! Check your downloads folder.
        </p>
      )}

      {/* Error Message */}
      {progress.status === 'error' && (
        <p className="text-red-400 text-sm">
          {progress.error || 'Download failed. Please try again.'}
        </p>
      )}
    </div>
  )
}

export default ProgressBar
