import { useEffect, useState } from 'react'
import { defaultValues } from '../../tools/definitions'
import type { ToolDef } from '../../tools/definitions'
import type { ToolContext, ToolValues } from '../../types/tools'
import { NumberControl, RangeControl, SelectControl, ToggleControl } from './ParamControls'

interface ToolFormProps {
  tool: ToolDef
  context: ToolContext
  busy: boolean
  onRun: (tool: ToolDef, values: ToolValues) => void
  onValuesChange: (values: ToolValues) => void
}

// The controls of ONE tool. The parent gives it a new `key` for every tool/image,
// so the values always start fresh (and never leak from one image to the next).
export function ToolForm({ tool, context, busy, onRun, onValuesChange }: ToolFormProps) {
  const [values, setValues] = useState<ToolValues>(() => defaultValues(tool, context))
  const [problem, setProblem] = useState<string | null>(null)

  // Tell the editor about the current values (the crop tool uses them to draw its outline).
  useEffect(() => onValuesChange(values), [values, onValuesChange])

  const update = (key: string, value: number | string | boolean) => {
    const changed = { ...values, [key]: value }
    const next = tool.onChange ? tool.onChange(key, changed, context) : changed
    setValues(next)
    setProblem(null)
  }

  const apply = () => {
    const message = tool.validate?.(values, context) ?? null
    setProblem(message)
    if (!message) onRun(tool, values)
  }

  const runQuick = (quickValues: ToolValues) => {
    setProblem(null)
    onRun(tool, { ...defaultValues(tool, context), ...quickValues })
  }

  return (
    <div className="tool-form">
      <p className="tool-form__summary">{tool.summary}</p>

      {tool.params.map((param) => {
        if (param.visibleWhen && !param.visibleWhen(values)) return null
        switch (param.kind) {
          case 'range':
            return (
              <RangeControl key={param.key} param={param} value={Number(values[param.key])} disabled={busy} onChange={(v) => update(param.key, v)} />
            )
          case 'number':
            return (
              <NumberControl
                key={param.key}
                param={param}
                value={Number(values[param.key])}
                max={param.max(context)}
                disabled={busy}
                onChange={(v) => update(param.key, v)}
              />
            )
          case 'select':
            return (
              <SelectControl key={param.key} param={param} value={String(values[param.key])} disabled={busy} onChange={(v) => update(param.key, v)} />
            )
          case 'toggle':
            return (
              <ToggleControl key={param.key} param={param} value={Boolean(values[param.key])} disabled={busy} onChange={(v) => update(param.key, v)} />
            )
        }
      })}

      {tool.quickActions?.length ? (
        <div className="quick-actions" role="group" aria-label={`${tool.label} shortcuts`}>
          {tool.quickActions.map((action) => (
            <button key={action.label} type="button" className="button button--soft" title={action.title} disabled={busy} onClick={() => runQuick(action.values)}>
              {action.label}
            </button>
          ))}
        </div>
      ) : null}

      {problem ? (
        <p className="field-error" role="alert">
          {problem}
        </p>
      ) : null}

      {tool.hideApply ? null : (
        <button type="button" className="button button--primary button--block" disabled={busy} onClick={apply}>
          {tool.actionLabel}
        </button>
      )}
    </div>
  )
}
