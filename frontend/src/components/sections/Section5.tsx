import { useState } from 'react'
import type { HistoryEntry } from '../../hooks/useImageEditor'
import { Dropzone } from '../upload/Dropzone'
import { CompareView } from '../editor/CompareView'

export type Section5Operation = 'cmy' | 'cmyk' | 'hsv'

interface Section5Props {
  maxBytes: number
  error: string | null
  imageUrl: string | null
  imageName: string | null
  busyLabel: string | null
  original: HistoryEntry | null
  current: HistoryEntry | null
  onBrowse: () => void
  onFile: (file: File) => void
  onRunOperation: (operation: Section5Operation) => void
}

export function Section5({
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
}: Section5Props) {
  const [showCompare, setShowCompare] = useState(false)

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
            <h2>Section 5 - Color Space Conversion</h2>
            <p>Choose a color conversion operation from Section 5.</p>

            <div className="section3__buttons">
              <button
                type="button"
                disabled={Boolean(busyLabel)}
                onClick={() => onRunOperation('cmy')}
              >
                {busyLabel === 'Section 5 CMY' ? 'Processing...' : 'Convert to CMY'}
              </button>

              <button
                type="button"
                disabled={Boolean(busyLabel)}
                onClick={() => onRunOperation('cmyk')}
              >
                {busyLabel === 'Section 5 CMYK' ? 'Processing...' : 'Convert to CMYK'}
              </button>

              <button
                type="button"
                disabled={Boolean(busyLabel)}
                onClick={() => onRunOperation('hsv')}
              >
                {busyLabel === 'Section 5 HSV' ? 'Processing...' : 'Convert to HSV'}
              </button>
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
