import { TOOLS, TOOL_GROUPS, getTool } from '../../tools/definitions'
import type { ToolDef } from '../../tools/definitions'
import type { ToolContext, ToolId, ToolValues } from '../../types/tools'
import { ToolForm } from './ToolForm'

interface ToolPanelProps {
  selected: ToolId
  imageId: number
  context: ToolContext
  busy: boolean
  onSelect: (tool: ToolId) => void
  onRun: (tool: ToolDef, values: ToolValues) => void
  onValuesChange: (values: ToolValues) => void
}

export function ToolPanel({ selected, imageId, context, busy, onSelect, onRun, onValuesChange }: ToolPanelProps) {
  const tool = getTool(selected)

  return (
    <section className="panel" aria-label="Editing tools">
      <h2 className="panel__title">Tools</h2>

      {TOOL_GROUPS.map((group) => (
        <div key={group.id} className="tool-group">
          <h3 className="tool-group__title">{group.label}</h3>
          <div className="tool-group__chips">
            {TOOLS.filter((candidate) => candidate.group === group.id).map((candidate) => (
              <button
                key={candidate.id}
                type="button"
                className={`chip${candidate.id === selected ? ' chip--active' : ''}`}
                aria-pressed={candidate.id === selected}
                onClick={() => onSelect(candidate.id)}
              >
                <span aria-hidden="true">{candidate.glyph}</span> {candidate.label}
              </button>
            ))}
          </div>
        </div>
      ))}

      <div className="panel__divider" />
      <h3 className="tool-title">
        <span aria-hidden="true">{tool.glyph}</span> {tool.label}
      </h3>
      <ToolForm
        key={`${tool.id}-${imageId}`}
        tool={tool}
        context={context}
        busy={busy}
        onRun={onRun}
        onValuesChange={onValuesChange}
      />
    </section>
  )
}
