import { useState } from 'react'
import type { HistoryEntry } from '../../hooks/useImageEditor'
import { Dropzone } from '../upload/Dropzone'
import { CompareView } from '../editor/CompareView'

interface Section6Props {
  maxBytes: number
  error: string | null
  imageUrl: string | null
  imageName: string | null
  busyLabel: string | null
  original: HistoryEntry | null
  current: HistoryEntry | null
  onBrowse: () => void
  onFile: (file: File) => void
  onRunOperation: () => void
}

export function Section6({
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
}: Section6Props) {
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
              <img src={imageUrl} alt="DCT transformed image" />
            )}
          </div>

          <div className="section3__operations">
            <h2>Section 6 - DCT Transformation</h2>
            <p>
              Apply Discrete Cosine Transform using 8x8 blocks and coefficient
              thresholding.
            </p>

            <div className="section3__buttons">
              <button
                type="button"
                disabled={Boolean(busyLabel)}
                onClick={onRunOperation}
              >
                {busyLabel === 'Section 6 DCT'
                  ? 'Processing...'
                  : 'Apply DCT Transformation'}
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
