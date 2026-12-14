import { useCallback, useState } from 'react'
import { useAnalysis } from '../../hooks/useAnalysis'
import type { HistoryEntry, SourceFile } from '../../hooks/useImageEditor'
import type { ToolDef } from '../../tools/definitions'
import type { ToolContext, ToolId, ToolValues } from '../../types/tools'
import { Histogram } from '../analysis/Histogram'
import { InfoPanel } from '../analysis/InfoPanel'
import { ErrorBanner } from '../common/ErrorBanner'
import { HistoryPanel } from '../history/HistoryPanel'
import { ToolPanel } from '../tools/ToolPanel'
import { ExportPanel } from './ExportPanel'
import { ImageStage } from './ImageStage'
import type { CropRect } from './ImageStage'
import { Toolbar } from './Toolbar'

interface WorkspaceProps {
  entries: HistoryEntry[]
  index: number
  current: HistoryEntry
  original: HistoryEntry
  source: SourceFile | null
  busyLabel: string | null
  error: string | null
  canUndo: boolean
  canRedo: boolean
  selectedTool: ToolId
  compare: boolean
  onSelectTool: (tool: ToolId) => void
  onToggleCompare: () => void
  onRunTool: (tool: ToolDef, values: ToolValues) => void
  onJump: (index: number) => void
  onUndo: () => void
  onRedo: () => void
  onReset: () => void
  onOpenImage: () => void
  onClose: () => void
  onDismissError: () => void
}

export function Workspace(props: WorkspaceProps) {
  const { current, original, entries, index, busyLabel } = props
  const [toolValues, setToolValues] = useState<ToolValues>({})
  const analysis = useAnalysis(current.blob, true)

  const context: ToolContext = { width: current.width, height: current.height }
  const handleValues = useCallback((values: ToolValues) => setToolValues(values), [])

  // The crop tool draws its rectangle on the picture while you type the numbers.
  let crop: CropRect | null = null
  if (props.selectedTool === 'crop' && !props.compare) {
    const { x, y, width, height } = toolValues
    if ([x, y, width, height].every((value) => typeof value === 'number')) {
      crop = { x: Number(x), y: Number(y), width: Number(width), height: Number(height) }
    }
  }

  return (
    <div className="workspace">
      <div className="workspace__main">
        {props.error ? <ErrorBanner message={props.error} onDismiss={props.onDismissError} /> : null}
        <Toolbar
          canUndo={props.canUndo}
          canRedo={props.canRedo}
          canReset={index > 0 && !busyLabel}
          compare={props.compare}
          canCompare={index > 0}
          onUndo={props.onUndo}
          onRedo={props.onRedo}
          onReset={props.onReset}
          onToggleCompare={props.onToggleCompare}
          onOpenImage={props.onOpenImage}
          onClose={props.onClose}
        />
        <ImageStage current={current} original={original} compare={props.compare} crop={crop} busyLabel={busyLabel} />
        <p className="stage__caption">
          {current.width} × {current.height} px
          {current.hasAlpha ? ' · transparent background kept' : ''}
        </p>
        <HistoryPanel entries={entries} index={index} disabled={Boolean(busyLabel)} onJump={props.onJump} />
      </div>

      <div className="workspace__side">
        <ToolPanel
          selected={props.selectedTool}
          imageId={current.id}
          context={context}
          busy={Boolean(busyLabel)}
          onSelect={props.onSelectTool}
          onRun={props.onRunTool}
          onValuesChange={handleValues}
        />
        <InfoPanel current={current} source={props.source} info={analysis.info} loading={analysis.loading} error={analysis.error} />
        <Histogram data={analysis.histogram} loading={analysis.loading} />
        <ExportPanel current={current} fileName={props.source?.name ?? 'image'} disabled={Boolean(busyLabel)} />
      </div>
    </div>
  )
}
