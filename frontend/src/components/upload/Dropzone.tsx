import { useState } from 'react'
import type { DragEvent, KeyboardEvent } from 'react'
import { formatBytes } from '../../utils/format'

interface DropzoneProps {
  maxBytes: number
  error: string | null
  compact?: boolean
  onBrowse: () => void
  onFile: (file: File) => void
}

export function Dropzone({ maxBytes, error, compact = false, onBrowse, onFile }: DropzoneProps) {
  const [dragging, setDragging] = useState(false)

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    setDragging(false)
    const file = event.dataTransfer.files?.[0]
    if (file) onFile(file)
  }

  const handleKey = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      onBrowse()
    }
  }

  return (
    <div>
      <div
        className={`dropzone${dragging ? ' dropzone--active' : ''}${compact ? ' dropzone--compact' : ''}`}
        role="button"
        tabIndex={0}
        aria-label="Upload an image: click to browse or drop a file here"
        onClick={onBrowse}
        onKeyDown={handleKey}
        onDragOver={(event) => {
          event.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <span className="dropzone__icon" aria-hidden="true">
          ↑
        </span>
        <h3 className="dropzone__title">{dragging ? 'Drop it here' : 'Upload your image'}</h3>
        <p className="dropzone__text">Drag & drop a file here, or click to browse</p>
        <span className="dropzone__hint">PNG, JPEG or WebP · up to {formatBytes(maxBytes)}</span>
      </div>
      {error ? (
        <p className="field-error" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  )
}
