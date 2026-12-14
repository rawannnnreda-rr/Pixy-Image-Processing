import type { HistoryEntry } from '../../hooks/useImageEditor'

interface HistoryPanelProps {
  entries: HistoryEntry[]
  index: number
  disabled: boolean
  onJump: (index: number) => void
}

export function HistoryPanel({ entries, index, disabled, onJump }: HistoryPanelProps) {
  return (
    <section className="history" aria-label="Processing history">
      <h2 className="history__title">History</h2>
      <ol className="history__list">
        {entries.map((entry, position) => (
          <li key={entry.id}>
            <button
              type="button"
              className={`history__item${position === index ? ' history__item--current' : ''}${position > index ? ' history__item--undone' : ''}`}
              aria-current={position === index ? 'step' : undefined}
              disabled={disabled}
              onClick={() => onJump(position)}
              title={position > index ? 'Undone step: click to redo up to here' : 'Go to this step'}
            >
              <img src={entry.url} alt="" className="history__thumb" />
              <span className="history__text">
                <span className="history__step">{position === 0 ? 'Start' : `Step ${position}`}</span>
                <span className="history__label">{entry.label}</span>
              </span>
            </button>
          </li>
        ))}
      </ol>
    </section>
  )
}
