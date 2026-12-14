import type { HistoryEntry } from '../../hooks/useImageEditor'

interface CompareViewProps {
  original: HistoryEntry
  current: HistoryEntry
}

export function CompareView({ original, current }: CompareViewProps) {
  return (
    <div className="compare compare--split">
      <figure>
        <img
          src={original.url}
          alt="Original image"
          className="stage__image"
        />
        <figcaption>
          <strong>Before</strong>
          <span>{original.width} × {original.height}</span>
        </figcaption>
      </figure>

      <figure>
        <img
          src={current.url}
          alt="Edited image"
          className="stage__image"
        />
        <figcaption>
          <strong>After</strong>
          <span>{current.width} × {current.height}</span>
        </figcaption>
      </figure>
    </div>
  )
}