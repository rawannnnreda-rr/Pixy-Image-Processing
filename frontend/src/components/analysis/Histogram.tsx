import { useEffect, useRef, useState } from 'react'
import type { Histogram as HistogramData } from '../../types/api'
import { Spinner } from '../common/Spinner'

type Mode = 'rgb' | 'luminance'

const COLORS = { red: '#d1495b', green: '#3f8f6b', blue: '#3d6fb4', luminance: '#71364e' }

function draw(canvas: HTMLCanvasElement, data: HistogramData, mode: Mode) {
  const ratio = window.devicePixelRatio || 1
  const width = canvas.clientWidth
  const height = canvas.clientHeight
  if (width === 0 || height === 0) return
  canvas.width = Math.round(width * ratio)
  canvas.height = Math.round(height * ratio)
  const context = canvas.getContext('2d')
  if (!context) return
  context.scale(ratio, ratio)
  context.clearRect(0, 0, width, height)

  const series: [string, number[]][] =
    mode === 'rgb'
      ? [
          [COLORS.red, data.channels.red],
          [COLORS.green, data.channels.green],
          [COLORS.blue, data.channels.blue],
        ]
      : [[COLORS.luminance, data.channels.luminance]]

  const peak = Math.max(1, ...series.flatMap(([, values]) => values))

  context.strokeStyle = '#eee5e9'
  context.lineWidth = 1
  for (let line = 1; line < 4; line++) {
    const x = Math.round((width / 4) * line) + 0.5
    context.beginPath()
    context.moveTo(x, 0)
    context.lineTo(x, height)
    context.stroke()
  }

  for (const [color, values] of series) {
    context.beginPath()
    context.moveTo(0, height)
    values.forEach((count, bin) => {
      const x = (bin / (values.length - 1)) * width
      const y = height - Math.sqrt(count / peak) * (height - 4) // square-root scale keeps small values visible
      context.lineTo(x, y)
    })
    context.lineTo(width, height)
    context.closePath()
    context.globalAlpha = mode === 'rgb' ? 0.35 : 0.5
    context.fillStyle = color
    context.fill()
    context.globalAlpha = 1
    context.strokeStyle = color
    context.lineWidth = 1.2
    context.stroke()
  }
}

interface HistogramProps {
  data: HistogramData | null
  loading: boolean
}

export function Histogram({ data, loading }: HistogramProps) {
  const [mode, setMode] = useState<Mode>('rgb')
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas || !data) return
    const render = () => draw(canvas, data, mode)
    render()
    const observer = new ResizeObserver(render)
    observer.observe(canvas)
    return () => observer.disconnect()
  }, [data, mode])

  return (
    <section className="panel" aria-label="Histogram">
      <div className="panel__head">
        <h2 className="panel__title">Histogram</h2>
        <div className="segmented" role="group" aria-label="Histogram channels">
          <button type="button" className={mode === 'rgb' ? 'is-active' : ''} aria-pressed={mode === 'rgb'} onClick={() => setMode('rgb')}>
            RGB
          </button>
          <button type="button" className={mode === 'luminance' ? 'is-active' : ''} aria-pressed={mode === 'luminance'} onClick={() => setMode('luminance')}>
            Brightness
          </button>
        </div>
      </div>
      <div className="histogram">
        <canvas ref={canvasRef} className="histogram__canvas" role="img" aria-label="Histogram of the pixel values from dark (left) to bright (right)" />
        {loading && !data ? (
          <div className="histogram__overlay">
            <Spinner label="Analysing…" />
          </div>
        ) : null}
      </div>
      <div className="histogram__axis" aria-hidden="true">
        <span>Dark</span>
        <span>Bright</span>
      </div>
      {data ? <p className="control__hint">{data.pixel_count.toLocaleString()} visible pixels. Heights use a square-root scale so small values stay visible.</p> : null}
    </section>
  )
}
