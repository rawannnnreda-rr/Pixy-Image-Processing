import { useState } from 'react'
import type { HistoryEntry } from '../../hooks/useImageEditor'
import { Dropzone } from '../upload/Dropzone'
import { CompareView } from '../editor/CompareView'

export type Section3Operation =
  | 'open-cv2'
  | 'bgr-to-rgb'
  | 'open-pil'
  | 'resize'
  | 'rotate'
  | 'grayscale'
  | 'binary'

interface Section3Props {
  maxBytes: number
  error: string | null
  imageUrl: string | null
  imageName: string | null
  busyLabel: string | null
  original: HistoryEntry | null
  current: HistoryEntry | null
  onBrowse: () => void
  onFile: (file: File) => void
  onRunOperation: (
    operation: Section3Operation,
    width?: number,
    height?: number,
  ) => void
}

const OPERATIONS: { id: Section3Operation; label: string }[] = [
  { id: 'open-cv2', label: 'Open Image using cv2' },
  { id: 'bgr-to-rgb', label: 'Convert BGR to RGB' },
  { id: 'open-pil', label: 'Open Image using PIL' },
  { id: 'resize', label: 'Resize Image' },
  { id: 'rotate', label: 'Rotate 90° Counterclockwise' },
  { id: 'grayscale', label: 'Convert to Grayscale' },
  { id: 'binary', label: 'Convert to Binary' },
]

export function Section3({
  maxBytes,
  error,
  imageUrl,
  imageName,
  busyLabel,
  original,
  current,
  onBrowse,
  onFile,
  onRunOperation,
}: Section3Props) {
  const [showCompare, setShowCompare] = useState(false)
  const [width, setWidth] = useState(340)
  const [height, setHeight] = useState(200)

  return (
    <section className="section3">
      {!imageUrl ? (
        <Dropzone
          maxBytes={maxBytes}
          error={error}
          onBrowse={onBrowse}
          onFile={onFile}
        />
      ) : (
        <>
          <div className="section3__image">
            <div className="section3__image-header">
              <h2>{imageName ?? 'Uploaded Image'}</h2>

              <div className="section3__image-actions">
                {original && current ? (
                  <button
                    type="button"
                    onClick={() => setShowCompare((value) => !value)}
                  >
                    {showCompare ? 'Show Image' : 'Before & After'}
                  </button>
                ) : null}

                <button type="button" onClick={onBrowse}>
                  Choose another image
                </button>
              </div>
            </div>

            {showCompare && original && current ? (
              <CompareView original={original} current={current} />
            ) : (
              <img src={imageUrl} alt="Uploaded image preview" />
            )}
          </div>

          <div className="section3__operations">
            <h2>Image Processing Operations</h2>
            <p>Choose an operation from Section 3.</p>

            <div className="section3__buttons">
              {OPERATIONS.map((operation) => (
                <button
                  key={operation.id}
                  type="button"
                  disabled={Boolean(busyLabel)}
                  onClick={() =>
                    operation.id === 'resize'
                      ? onRunOperation(operation.id, width, height)
                      : onRunOperation(operation.id)
                  }
                >
                  {busyLabel === operation.id ? 'Processing...' : operation.label}
                </button>
              ))}
            </div>

            <div className="section3__resize-settings">
              <label>
                Width:
                <input
                  type="number"
                  min="1"
                  value={width}
                  onChange={(event) => setWidth(Number(event.target.value))}
                />
              </label>

              <label>
                Height:
                <input
                  type="number"
                  min="1"
                  value={height}
                  onChange={(event) => setHeight(Number(event.target.value))}
                />
              </label>
            </div>
          </div>

          {error ? (
            <p className="field-error" role="alert">
              {error}
            </p>
          ) : null}
        </>
      )}
    </section>
  )
}