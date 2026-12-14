import { useEffect, useState } from 'react'
import { clamp, signed } from '../../utils/format'
import type { NumberParam, RangeParam, SelectParam, ToggleParam } from '../../tools/definitions'

interface CommonProps {
  disabled: boolean
}

export function RangeControl({
  param,
  value,
  disabled,
  onChange,
}: CommonProps & { param: RangeParam; value: number; onChange: (value: number) => void }) {
  const shown = param.showSign ? signed(value) : String(value)
  const id = `param-${param.key}`
  return (
    <div className="control">
      <div className="control__row">
        <label htmlFor={id}>{param.label}</label>
        <output htmlFor={id} className="control__value">
          {shown}
          {param.unit ?? ''}
        </output>
      </div>
      <input
        id={id}
        type="range"
        min={param.min}
        max={param.max}
        step={param.step}
        value={value}
        disabled={disabled}
        onChange={(event) => onChange(Number(event.target.value))}
      />
      {param.hint ? <p className="control__hint">{param.hint}</p> : null}
    </div>
  )
}

export function NumberControl({
  param,
  value,
  max,
  disabled,
  onChange,
}: CommonProps & { param: NumberParam; value: number; max: number; onChange: (value: number) => void }) {
  const [text, setText] = useState(String(value))

  useEffect(() => setText(String(value)), [value]) // follow changes made by linked fields

  const id = `param-${param.key}`
  const commit = (raw: string) => {
    const parsed = Math.round(Number(raw))
    if (raw.trim() === '' || !Number.isFinite(parsed)) {
      setText(String(value))
      return
    }
    const fixed = clamp(parsed, param.min, max)
    setText(String(fixed))
    onChange(fixed)
  }

  return (
    <div className="control control--number">
      <label htmlFor={id}>{param.label}</label>
      <div className="number-field">
        <input
          id={id}
          type="number"
          inputMode="numeric"
          min={param.min}
          max={max}
          value={text}
          disabled={disabled}
          onChange={(event) => {
            setText(event.target.value)
            const parsed = Number(event.target.value)
            if (event.target.value.trim() !== '' && Number.isFinite(parsed) && parsed >= param.min && parsed <= max) {
              onChange(Math.round(parsed))
            }
          }}
          onBlur={(event) => commit(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter') commit(event.currentTarget.value)
          }}
        />
        {param.unit ? <span className="number-field__unit">{param.unit}</span> : null}
      </div>
    </div>
  )
}

export function SelectControl({
  param,
  value,
  disabled,
  onChange,
}: CommonProps & { param: SelectParam; value: string; onChange: (value: string) => void }) {
  const id = `param-${param.key}`
  return (
    <div className="control">
      <label htmlFor={id}>{param.label}</label>
      <select id={id} value={value} disabled={disabled} onChange={(event) => onChange(event.target.value)}>
        {param.options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </div>
  )
}

export function ToggleControl({
  param,
  value,
  disabled,
  onChange,
}: CommonProps & { param: ToggleParam; value: boolean; onChange: (value: boolean) => void }) {
  const id = `param-${param.key}`
  return (
    <div className="control control--toggle">
      <label className="switch" htmlFor={id}>
        <input id={id} type="checkbox" checked={value} disabled={disabled} onChange={(event) => onChange(event.target.checked)} />
        <span className="switch__track" aria-hidden="true" />
        <span>{param.label}</span>
      </label>
      {param.hint ? <p className="control__hint">{param.hint}</p> : null}
    </div>
  )
}
