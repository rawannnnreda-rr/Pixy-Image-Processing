import { useEffect, useRef, useState } from 'react'
import type { PointerEvent } from 'react'
import type { HistoryEntry } from '../../hooks/useImageEditor'
import { Dropzone } from '../upload/Dropzone'
import { CompareView } from '../editor/CompareView'

export type Section4Operation = 'crop' | 'resize' | 'rescale' | 'quantize'

interface Selection {
  x: number
  y: number
  width: number
  height: number
}

interface Section4Props {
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
    operation: Section4Operation,
    values?: {
      x?: number
      y?: number
      width?: number
      height?: number
      scale?: number
      levels?: number
    },
  ) => void
}

export function Section4({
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
}: Section4Props) {
  const imageRef = useRef<HTMLImageElement>(null)
  const dragStartRef = useRef<{ x: number; y: number } | null>(null)

  const [showCompare, setShowCompare] = useState(false)
  const [scale, setScale] = useState(0.5)
  const [levels, setLevels] = useState(16)
  const [width, setWidth] = useState(500)
  const [height, setHeight] = useState(500)
  const [selection, setSelection] = useState<Selection | null>(null)
  const [isDragging, setIsDragging] = useState(false)

  useEffect(() => {
    setSelection(null)
    setIsDragging(false)
    dragStartRef.current = null
  }, [imageUrl])

  const getPosition = (event: PointerEvent<HTMLDivElement>) => {
    const image = imageRef.current
    if (!image) return null

    const rect = image.getBoundingClientRect()

    return {
      x: Math.max(0, Math.min(event.clientX - rect.left, rect.width)),
      y: Math.max(0, Math.min(event.clientY - rect.top, rect.height)),
    }
  }

  const handlePointerDown = (event: PointerEvent<HTMLDivElement>) => {
    if (!imageRef.current || busyLabel || !imageUrl) return

    event.preventDefault()
    event.currentTarget.setPointerCapture(event.pointerId)

    const position = getPosition(event)
    if (!position) return

    dragStartRef.current = position
    setIsDragging(true)

    setSelection({
      x: position.x,
      y: position.y,
      width: 0,
      height: 0,
    })
  }

  const handlePointerMove = (event: PointerEvent<HTMLDivElement>) => {
    const start = dragStartRef.current
    if (!start || !isDragging) return

    const position = getPosition(event)
    if (!position) return

    setSelection({
      x: Math.min(start.x, position.x),
      y: Math.min(start.y, position.y),
      width: Math.abs(position.x - start.x),
      height: Math.abs(position.y - start.y),
    })
  }

  const handlePointerUp = (event: PointerEvent<HTMLDivElement>) => {
    const start = dragStartRef.current
    if (!start) return

    const position = getPosition(event)

    if (position) {
      setSelection({
        x: Math.min(start.x, position.x),
        y: Math.min(start.y, position.y),
        width: Math.abs(position.x - start.x),
        height: Math.abs(position.y - start.y),
      })
    }

    dragStartRef.current = null
    setIsDragging(false)
  }

  const handlePointerCancel = () => {
    dragStartRef.current = null
    setIsDragging(false)
  }

  const applyCrop = () => {
    const image = imageRef.current

    if (!image || !selection || !image.naturalWidth || !image.naturalHeight) {
      return
    }

    const rect = image.getBoundingClientRect()

    if (!rect.width || !rect.height) return

    const scaleX = image.naturalWidth / rect.width
    const scaleY = image.naturalHeight / rect.height

    const x = Math.round(selection.x * scaleX)
    const y = Math.round(selection.y * scaleY)
    const cropWidth = Math.round(selection.width * scaleX)
    const cropHeight = Math.round(selection.height * scaleY)

    if (cropWidth < 1 || cropHeight < 1) return

    onRunOperation('crop', {
      x,
      y,
      width: cropWidth,
      height: cropHeight,
    })
  }

  const imageRect = imageRef.current?.getBoundingClientRect()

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
                    onClick={() => setShowCompare(value => !value)}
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
              <div
                style={{
                  position: 'relative',
                  display: 'inline-block',
                  maxWidth: '100%',
                  cursor: busyLabel ? 'default' : 'crosshair',
                  touchAction: 'none',
                  lineHeight: 0,
                  userSelect: 'none',
                }}
                onPointerDown={handlePointerDown}
                onPointerMove={handlePointerMove}
                onPointerUp={handlePointerUp}
                onPointerCancel={handlePointerCancel}
                onLostPointerCapture={handlePointerCancel}
              >
                <img
                  ref={imageRef}
                  src={imageUrl}
                  alt="Image for Section 4"
                  draggable={false}
                  style={{
                    display: 'block',
                    maxWidth: '100%',
                    height: 'auto',
                    pointerEvents: 'none',
                    userSelect: 'none',
                  }}
                />

                {selection && imageRect && (
                  <div
                    style={{
                      position: 'absolute',
                      left: `${(selection.x / imageRect.width) * 100}%`,
                      top: `${(selection.y / imageRect.height) * 100}%`,
                      width: `${(selection.width / imageRect.width) * 100}%`,
                      height: `${(selection.height / imageRect.height) * 100}%`,
                      border: '2px solid #00aaff',
                      background: 'rgba(0, 170, 255, 0.2)',
                      pointerEvents: 'none',
                      boxSizing: 'border-box',
                    }}
                  />
                )}
              </div>
            )}
          </div>

          <div className="section3__operations">
            <h2>Section 4 - Image Processing</h2>

            <h3>1. Crop Image</h3>
            <p>Drag your mouse over the image to select the area to crop.</p>

            <div className="section3__buttons">
              <button
                type="button"
                disabled={
                  Boolean(busyLabel) ||
                  !selection ||
                  selection.width < 1 ||
                  selection.height < 1
                }
                onClick={applyCrop}
              >
                {busyLabel === 'Section 4 Crop' ? 'Processing...' : 'Apply Crop'}
              </button>

              <button
                type="button"
                disabled={Boolean(busyLabel)}
                onClick={() => setSelection(null)}
              >
                Clear Selection
              </button>
            </div>

            <h3>2. Resize Image</h3>

            <div className="section3__resize-settings">
              <label>
                Width:
                <input
                  type="number"
                  min="1"
                  max="8000"
                  value={width}
                  onChange={event => setWidth(Number(event.target.value))}
                />
              </label>

              <label>
                Height:
                <input
                  type="number"
                  min="1"
                  max="8000"
                  value={height}
                  onChange={event => setHeight(Number(event.target.value))}
                />
              </label>

              <div className="section3__buttons">
                <button
                  type="button"
                  disabled={Boolean(busyLabel) || width < 1 || height < 1}
                  onClick={() => onRunOperation('resize', { width, height })}
                >
                  {busyLabel === 'Section 4 Resize'
                    ? 'Processing...'
                    : 'Apply Resize'}
                </button>
              </div>
            </div>

            <h3>3. Rescale Image</h3>

            <label>
              Scale:
              <select
                value={scale}
                disabled={Boolean(busyLabel)}
                onChange={event => setScale(Number(event.target.value))}
              >
                <option value={0.25}>25%</option>
                <option value={0.5}>50%</option>
                <option value={0.75}>75%</option>
              </select>
            </label>

            <div className="section3__buttons">
              <button
                type="button"
                disabled={Boolean(busyLabel)}
                onClick={() => onRunOperation('rescale', { scale })}
              >
                {busyLabel === 'Section 4 Rescale'
                  ? 'Processing...'
                  : 'Apply Rescale'}
              </button>
            </div>

            <h3>4. Quantization</h3>

            <label>
              Color Levels:
              <select
                value={levels}
                disabled={Boolean(busyLabel)}
                onChange={event => setLevels(Number(event.target.value))}
              >
                <option value={32}>32 Levels</option>
                <option value={16}>16 Levels</option>
                <option value={8}>8 Levels</option>
                <option value={4}>4 Levels</option>
              </select>
            </label>

            <div className="section3__buttons">
              <button
                type="button"
                disabled={Boolean(busyLabel)}
                onClick={() => onRunOperation('quantize', { levels })}
              >
                {busyLabel === 'Section 4 Quantization'
                  ? 'Processing...'
                  : 'Apply Quantization'}
              </button>
            </div>
          </div>

          {error && (
            <p className="field-error" role="alert">
              {error}
            </p>
          )}
        </>
      )}
    </section>
  )
}