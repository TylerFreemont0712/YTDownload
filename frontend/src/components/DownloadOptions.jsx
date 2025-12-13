/**
 * DownloadOptions Component
 * Allows users to select download format (video/audio) and quality
 */

import { Video, Music, Settings } from 'lucide-react'

function DownloadOptions({ format, setFormat, quality, setQuality, availableQualities }) {
  return (
    <div className="mb-6 space-y-4">
      <div className="flex items-center gap-2 mb-3">
        <Settings className="w-5 h-5 text-gray-400" />
        <h3 className="text-lg font-semibold">Download Options</h3>
      </div>

      {/* Format Selection - Video or Audio */}
      <div>
        <label className="block text-sm font-medium text-gray-300 mb-2">
          Format
        </label>
        <div className="grid grid-cols-2 gap-3">
          <button
            onClick={() => setFormat('video')}
            className={`
              flex items-center justify-center gap-2 py-3 px-4 rounded-lg font-medium
              transition-all duration-200 border-2
              ${format === 'video'
                ? 'bg-blue-500 border-blue-500 text-white shadow-lg shadow-blue-500/50'
                : 'bg-gray-700 border-gray-600 text-gray-300 hover:bg-gray-600'
              }
            `}
          >
            <Video className="w-5 h-5" />
            Video
          </button>

          <button
            onClick={() => setFormat('audio')}
            className={`
              flex items-center justify-center gap-2 py-3 px-4 rounded-lg font-medium
              transition-all duration-200 border-2
              ${format === 'audio'
                ? 'bg-purple-500 border-purple-500 text-white shadow-lg shadow-purple-500/50'
                : 'bg-gray-700 border-gray-600 text-gray-300 hover:bg-gray-600'
              }
            `}
          >
            <Music className="w-5 h-5" />
            Audio Only
          </button>
        </div>
      </div>

      {/* Quality Selection */}
      <div>
        <label htmlFor="quality" className="block text-sm font-medium text-gray-300 mb-2">
          Quality
        </label>
        <select
          id="quality"
          value={quality}
          onChange={(e) => setQuality(e.target.value)}
          className="input-field cursor-pointer"
        >
          {availableQualities.map((qual) => (
            <option key={qual} value={qual}>
              {qual === 'best' ? 'Best Available' : qual}
            </option>
          ))}
        </select>
        <p className="text-xs text-gray-400 mt-1">
          Higher quality means larger file size
        </p>
      </div>
    </div>
  )
}

export default DownloadOptions
