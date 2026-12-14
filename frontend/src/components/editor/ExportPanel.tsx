import { useState } from 'react'
import { exportImage } from '../../api/pixy'
import type { HistoryEntry } from '../../hooks/useImageEditor'
import type { OutputFormat } from '../../types/api'
import { baseName } from '../../utils/format'
import { ErrorBanner } from '../common/ErrorBanner'
import { Spinner } from '../common/Spinner'

interface ExportPanelProps {
  current: HistoryEntry
  fileName: string
  disabled: boolean
}

function saveBlob(blob: Blob, fileName: string) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = fileName
  document.body.append(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 10_000)
}

export function ExportPanel({ current, fileName, disabled }: ExportPanelProps) {
  const [format, setFormat] = useState<OutputFormat>('png')
  const [quality, setQuality] = useState(92)
  const [working, setWorking] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const download = async () => {
    setWorking(true)
    setError(null)
    try {
      // A PNG that is already PNG is saved untouched (no quality loss, nothing to send).
      const blob =
        format === 'png' && current.blob.type === 'image/png'
          ? current.blob
          : (await exportImage(current.blob, format, quality)).blob
      saveBlob(blob, `${baseName(fileName)}-pixy.${format === 'png' ? 'png' : 'jpg'}`)
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : 'The download failed.')
    } finally {
      setWorking(false)
    }
  }

  return (
    <section className="panel" aria-label="Download">
      <h2 className="panel__title">Download</h2>
      <div className="segmented segmented--wide" role="group" aria-label="File format">
        <button type="button" className={format === 'png' ? 'is-active' : ''} aria-pressed={format === 'png'} onClick={() => setFormat('png')}>
          PNG
        </button>
        <button type="button" className={format === 'jpeg' ? 'is-active' : ''} aria-pressed={format === 'jpeg'} onClick={() => setFormat('jpeg')}>
          JPEG
        </button>
      </div>

      {format === 'jpeg' ? (
        <div className="control">
          <div className="control__row">
            <label htmlFor="export-quality">Quality</label>
            <output htmlFor="export-quality" className="control__value">
              {quality}
            </output>
          </div>
          <input id="export-quality" type="range" min={40} max={100} step={1} value={quality} onChange={(event) => setQuality(Number(event.target.value))} />
          {current.hasAlpha !== false ? <p className="control__hint">JPEG cannot store transparency: transparent areas become white.</p> : null}
        </div>
      ) : (
        <p className="control__hint">PNG keeps full quality and transparency.</p>
      )}

      {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

      <button type="button" className="button button--primary button--block" onClick={download} disabled={disabled || working}>
        {working ? <Spinner label="Preparing…" /> : `Download ${format === 'png' ? 'PNG' : 'JPEG'}`}
      </button>
    </section>
  )
}
