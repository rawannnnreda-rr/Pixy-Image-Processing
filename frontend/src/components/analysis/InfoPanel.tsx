import type { HistoryEntry, SourceFile } from '../../hooks/useImageEditor'
import type { ImageInfo } from '../../types/api'
import { formatBytes } from '../../utils/format'
import { Spinner } from '../common/Spinner'

interface InfoPanelProps {
  current: HistoryEntry
  source: SourceFile | null
  info: ImageInfo | null
  loading: boolean
  error: string | null
}

export function InfoPanel({ current, source, info, loading, error }: InfoPanelProps) {
  return (
    <section className="panel" aria-label="Image information">
      <h2 className="panel__title">Image information</h2>
      <dl className="facts">
        {source ? (
          <>
            <dt>File</dt>
            <dd title={source.name}>{source.name}</dd>
          </>
        ) : null}
        <dt>Size</dt>
        <dd>
          {current.width} × {current.height} px
        </dd>
        <dt>Working copy</dt>
        <dd>{formatBytes(current.blob.size)}</dd>
        {info ? (
          <>
            <dt>Megapixels</dt>
            <dd>{info.megapixels}</dd>
            <dt>Aspect ratio</dt>
            <dd>{info.aspect_ratio}</dd>
            <dt>Transparency</dt>
            <dd>{!info.has_alpha ? 'None' : info.has_transparent_pixels ? 'Has transparent areas' : 'Alpha channel (fully opaque)'}</dd>
            <dt>Average colour</dt>
            <dd>
              <span className="swatch" style={{ background: info.average_color.hex }} aria-hidden="true" />
              {info.average_color.hex.toUpperCase()}
            </dd>
            <dt>Brightness</dt>
            <dd>{Math.round((info.mean_brightness / 255) * 100)}%</dd>
          </>
        ) : null}
      </dl>
      {loading ? <Spinner label="Analysing…" /> : null}
      {error ? <p className="field-error">Analysis unavailable: {error}</p> : null}
    </section>
  )
}
