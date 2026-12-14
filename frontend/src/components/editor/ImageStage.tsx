import type { HistoryEntry } from '../../hooks/useImageEditor'
import { Spinner } from '../common/Spinner'
import { CompareView } from './CompareView'

export interface CropRect {
  x: number
  y: number
  width: number
  height: number
}

interface ImageStageProps {
  current: HistoryEntry
  original: HistoryEntry
  compare: boolean
  crop: CropRect | null
  busyLabel: string | null
}

export function ImageStage({ current, original, compare, crop, busyLabel }: ImageStageProps) {
  const showCompare = compare && current.id !== original.id

  return (
    <div className="stage" aria-busy={busyLabel ? true : undefined}>
      {showCompare ? (
        <CompareView original={original} current={current} />
      ) : (
        <div className="stage__frame">
          <img src={current.url} alt="Your image" className="stage__image" draggable={false} />
          {crop ? (
            <span
              className="crop-outline"
              aria-hidden="true"
              style={{
                left: `${(crop.x / current.width) * 100}%`,
                top: `${(crop.y / current.height) * 100}%`,
                width: `${(crop.width / current.width) * 100}%`,
                height: `${(crop.height / current.height) * 100}%`,
              }}
            />
          ) : null}
        </div>
      )}
      {busyLabel ? (
        <div className="stage__busy">
          <Spinner label={`${busyLabel}…`} />
        </div>
      ) : null}
    </div>
  )
}
