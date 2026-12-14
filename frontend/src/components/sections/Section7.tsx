import { useState } from 'react'
import type { HistoryEntry } from '../../hooks/useImageEditor'
import { Dropzone } from '../upload/Dropzone'
import { CompareView } from '../editor/CompareView'

export type Section7Operation = 'dwt' | 'multilevel'

interface Section7Props {
  maxBytes: number
  error: string | null
  imageUrl: string | null
  imageName: string | null
  busyLabel: string | null
  original: HistoryEntry | null
  current: HistoryEntry | null
  onBrowse: () => void
  onFile: (file: File) => void
  onRunOperation: (operation: Section7Operation) => void
}

export function Section7({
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
}: Section7Props) {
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
              <img src={imageUrl} alt="Wavelet transformed image" />
            )}
          </div>

          <div className="section3__operations">
            <h2>Section 7 - Wavelet Transform</h2>

            <p>
              Apply 2D Discrete Wavelet Transform using db5, or
              Multi-Level 2D Wavelet Decomposition at level 3.
            </p>

            <div className="section3__buttons">
              <button
                type="button"
                disabled={Boolean(busyLabel)}
                onClick={() => onRunOperation('dwt')}
              >
                {busyLabel === 'Section 7 DWT'
                  ? 'Processing...'
                  : 'Apply DWT'}
              </button>

              <button
                type="button"
                disabled={Boolean(busyLabel)}
                onClick={() => onRunOperation('multilevel')}
              >
                {busyLabel === 'Section 7 Multi-Level DWT'
                  ? 'Processing...'
                  : 'Apply Multi-Level DWT'}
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
