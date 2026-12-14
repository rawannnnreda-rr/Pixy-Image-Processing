// Every editing tool is described ONCE here. The tool panel builds its controls from these
// descriptions, and each tool's `run` calls the matching backend endpoint.
import * as api from '../api/pixy'
import type { ProcessedImage } from '../types/api'
import type { ToolContext, ToolGroup, ToolId, ToolValues } from '../types/tools'
import { clamp, signed } from '../utils/format'

interface BaseParam {
  key: string
  label: string
  hint?: string
  visibleWhen?: (values: ToolValues) => boolean
}

export interface RangeParam extends BaseParam {
  kind: 'range'
  min: number
  max: number
  step: number
  default: number
  unit?: string
  showSign?: boolean
}

export interface NumberParam extends BaseParam {
  kind: 'number'
  min: number
  max: (ctx: ToolContext) => number
  default: (ctx: ToolContext) => number
  unit?: string
}

export interface SelectParam extends BaseParam {
  kind: 'select'
  options: { value: string; label: string }[]
  default: string
}

export interface ToggleParam extends BaseParam {
  kind: 'toggle'
  default: boolean
}

export type ParamDef = RangeParam | NumberParam | SelectParam | ToggleParam

export interface QuickAction {
  label: string
  title: string
  values: ToolValues
}

export interface ToolDef {
  id: ToolId
  label: string
  group: ToolGroup
  glyph: string
  summary: string
  params: ParamDef[]
  actionLabel: string
  quickActions?: QuickAction[]
  /** Buttons only (no Apply button), e.g. flip. */
  hideApply?: boolean
  /** Keeps linked fields consistent (crop limits, locked proportions...). */
  onChange?: (key: string, values: ToolValues, ctx: ToolContext) => ToolValues
  /** Returns a message when the values would change nothing or are invalid. */
  validate?: (values: ToolValues, ctx: ToolContext) => string | null
  run: (image: Blob, values: ToolValues, signal: AbortSignal) => Promise<ProcessedImage>
  /** Text shown in the history list. */
  describe: (values: ToolValues) => string
}

const num = (values: ToolValues, key: string): number => Number(values[key])
const str = (values: ToolValues, key: string): string => String(values[key])
const MAX_SIDE = 8000

export const TOOL_GROUPS: { id: ToolGroup; label: string }[] = [
  { id: 'transform', label: 'Transform' },
  { id: 'adjust', label: 'Adjust' },
  { id: 'filters', label: 'Filters' },
]

const adjustSlider = (key: string, label: string, hint: string): RangeParam => ({
  kind: 'range',
  key,
  label,
  hint,
  min: -100,
  max: 100,
  step: 1,
  default: 0,
  showSign: true,
})

const moveSliderFirst = (values: ToolValues, key: string): string | null =>
  num(values, key) === 0 ? 'Move the slider away from 0 first, otherwise nothing would change.' : null

export const TOOLS: ToolDef[] = [
  {
    id: 'resize',
    label: 'Resize',
    group: 'transform',
    glyph: '⤢',
    summary: 'Change the width and height in pixels.',
    actionLabel: 'Apply resize',
    params: [
      { kind: 'number', key: 'width', label: 'Width', min: 1, max: () => MAX_SIDE, default: (c) => c.width, unit: 'px' },
      { kind: 'number', key: 'height', label: 'Height', min: 1, max: () => MAX_SIDE, default: (c) => c.height, unit: 'px' },
      { kind: 'toggle', key: 'lock', label: 'Lock proportions', default: true, hint: 'Keeps the picture from being squashed.' },
    ],
    onChange: (key, values, ctx) => {
      if (!values.lock || (key !== 'width' && key !== 'height')) return values
      const ratio = ctx.width / ctx.height
      if (key === 'width') return { ...values, height: clamp(Math.round(num(values, 'width') / ratio), 1, MAX_SIDE) }
      return { ...values, width: clamp(Math.round(num(values, 'height') * ratio), 1, MAX_SIDE) }
    },
    validate: (values, ctx) =>
      num(values, 'width') === ctx.width && num(values, 'height') === ctx.height
        ? 'Choose a new size first.'
        : null,
    run: (image, v, signal) => api.resize(image, num(v, 'width'), num(v, 'height'), signal),
    describe: (v) => `Resize ${num(v, 'width')}×${num(v, 'height')}`,
  },
  {
    id: 'rotate',
    label: 'Rotate',
    group: 'transform',
    glyph: '↻',
    summary: 'Turn the picture clockwise by any angle.',
    actionLabel: 'Apply rotation',
    params: [
      { kind: 'range', key: 'angle', label: 'Angle', min: -180, max: 180, step: 1, default: 0, unit: '°', showSign: true, hint: 'Positive = clockwise.' },
      { kind: 'toggle', key: 'expand', label: 'Expand canvas', default: true, hint: 'Keeps the whole picture visible. Empty corners become transparent.' },
    ],
    quickActions: [
      { label: '⟲ 90°', title: 'Rotate 90° counterclockwise', values: { angle: -90, expand: true } },
      { label: '⟳ 90°', title: 'Rotate 90° clockwise', values: { angle: 90, expand: true } },
      { label: '180°', title: 'Rotate 180°', values: { angle: 180, expand: true } },
    ],
    validate: (v) => moveSliderFirst(v, 'angle'),
    run: (image, v, signal) => api.rotate(image, num(v, 'angle'), Boolean(v.expand), signal),
    describe: (v) => `Rotate ${signed(num(v, 'angle'))}°`,
  },
  {
    id: 'flip',
    label: 'Flip',
    group: 'transform',
    glyph: '⇋',
    summary: 'Mirror the picture.',
    actionLabel: 'Flip',
    hideApply: true,
    params: [],
    quickActions: [
      { label: '⇆ Horizontal', title: 'Mirror left to right', values: { direction: 'horizontal' } },
      { label: '⇅ Vertical', title: 'Mirror top to bottom', values: { direction: 'vertical' } },
    ],
    run: (image, v, signal) => api.flip(image, str(v, 'direction') as 'horizontal' | 'vertical' | 'both', signal),
    describe: (v) => `Flip ${str(v, 'direction')}`,
  },
  {
    id: 'crop',
    label: 'Crop',
    group: 'transform',
    glyph: '⛶',
    summary: 'Keep only a rectangle of the picture.',
    actionLabel: 'Apply crop',
    params: [
      { kind: 'number', key: 'x', label: 'Left (x)', min: 0, max: (c) => c.width - 1, default: () => 0, unit: 'px' },
      { kind: 'number', key: 'y', label: 'Top (y)', min: 0, max: (c) => c.height - 1, default: () => 0, unit: 'px' },
      { kind: 'number', key: 'width', label: 'Width', min: 1, max: (c) => c.width, default: (c) => c.width, unit: 'px' },
      { kind: 'number', key: 'height', label: 'Height', min: 1, max: (c) => c.height, default: (c) => c.height, unit: 'px' },
    ],
    onChange: (_key, values, ctx) => {
      const x = clamp(Math.round(num(values, 'x')), 0, ctx.width - 1)
      const y = clamp(Math.round(num(values, 'y')), 0, ctx.height - 1)
      return {
        x,
        y,
        width: clamp(Math.round(num(values, 'width')), 1, ctx.width - x),
        height: clamp(Math.round(num(values, 'height')), 1, ctx.height - y),
      }
    },
    validate: (v, ctx) =>
      num(v, 'x') === 0 && num(v, 'y') === 0 && num(v, 'width') === ctx.width && num(v, 'height') === ctx.height
        ? 'Choose a smaller area first (the dashed rectangle on the picture shows it).'
        : null,
    run: (image, v, signal) => api.crop(image, num(v, 'x'), num(v, 'y'), num(v, 'width'), num(v, 'height'), signal),
    describe: (v) => `Crop ${num(v, 'width')}×${num(v, 'height')}`,
  },
  {
    id: 'brightness',
    label: 'Brightness',
    group: 'adjust',
    glyph: '◐',
    summary: 'Make the picture lighter or darker.',
    actionLabel: 'Apply brightness',
    params: [adjustSlider('value', 'Brightness', '-100 = black, +100 = white')],
    validate: (v) => moveSliderFirst(v, 'value'),
    run: (image, v, signal) => api.brightness(image, num(v, 'value'), signal),
    describe: (v) => `Brightness ${signed(num(v, 'value'))}`,
  },
  {
    id: 'contrast',
    label: 'Contrast',
    group: 'adjust',
    glyph: '◑',
    summary: 'Increase or reduce the difference between light and dark.',
    actionLabel: 'Apply contrast',
    params: [adjustSlider('value', 'Contrast', '-100 = flat grey, +100 = strong contrast')],
    validate: (v) => moveSliderFirst(v, 'value'),
    run: (image, v, signal) => api.contrast(image, num(v, 'value'), signal),
    describe: (v) => `Contrast ${signed(num(v, 'value'))}`,
  },
  {
    id: 'saturation',
    label: 'Saturation',
    group: 'adjust',
    glyph: '◍',
    summary: 'Make colours weaker or stronger.',
    actionLabel: 'Apply saturation',
    params: [adjustSlider('value', 'Saturation', '-100 = black & white, +100 = very colourful')],
    validate: (v) => moveSliderFirst(v, 'value'),
    run: (image, v, signal) => api.saturation(image, num(v, 'value'), signal),
    describe: (v) => `Saturation ${signed(num(v, 'value'))}`,
  },
  {
    id: 'grayscale',
    label: 'Grayscale',
    group: 'adjust',
    glyph: '▦',
    summary: 'Convert the picture to shades of grey.',
    actionLabel: 'Convert to grayscale',
    params: [],
    run: (image, _v, signal) => api.grayscale(image, signal),
    describe: () => 'Grayscale',
  },
  {
    id: 'threshold',
    label: 'Threshold',
    group: 'filters',
    glyph: '◧',
    summary: 'Pure black and white: pixels brighter than the value become white.',
    actionLabel: 'Apply threshold',
    params: [{ kind: 'range', key: 'value', label: 'Threshold', min: 0, max: 255, step: 1, default: 128 }],
    run: (image, v, signal) => api.threshold(image, num(v, 'value'), signal),
    describe: (v) => `Threshold ${num(v, 'value')}`,
  },
  {
    id: 'gaussian-blur',
    label: 'Gaussian blur',
    group: 'filters',
    glyph: '◌',
    summary: 'A smooth, soft blur.',
    actionLabel: 'Apply blur',
    params: [{ kind: 'range', key: 'kernel', label: 'Blur size', min: 1, max: 99, step: 2, default: 5, hint: 'Odd numbers only. Bigger = blurrier.' }],
    validate: (v) => (num(v, 'kernel') === 1 ? 'Blur size 1 changes nothing. Pick a bigger size.' : null),
    run: (image, v, signal) => api.gaussianBlur(image, num(v, 'kernel'), signal),
    describe: (v) => `Gaussian blur ${num(v, 'kernel')}`,
  },
  {
    id: 'median-blur',
    label: 'Median blur',
    group: 'filters',
    glyph: '◎',
    summary: 'Removes speckle noise while keeping edges sharp.',
    actionLabel: 'Apply median blur',
    params: [{ kind: 'range', key: 'kernel', label: 'Filter size', min: 3, max: 31, step: 2, default: 5, hint: 'Odd numbers only.' }],
    run: (image, v, signal) => api.medianBlur(image, num(v, 'kernel'), signal),
    describe: (v) => `Median blur ${num(v, 'kernel')}`,
  },
  {
    id: 'sharpen',
    label: 'Sharpen',
    group: 'filters',
    glyph: '✦',
    summary: 'Brings out fine details.',
    actionLabel: 'Apply sharpen',
    params: [
      { kind: 'range', key: 'amount', label: 'Amount', min: 0, max: 5, step: 0.1, default: 1 },
      { kind: 'range', key: 'radius', label: 'Radius', min: 0.5, max: 10, step: 0.5, default: 1, hint: 'How wide an area counts as a detail.' },
    ],
    validate: (v) => (num(v, 'amount') === 0 ? 'Amount 0 changes nothing. Increase it first.' : null),
    run: (image, v, signal) => api.sharpen(image, num(v, 'amount'), num(v, 'radius'), signal),
    describe: (v) => `Sharpen ${num(v, 'amount')}`,
  },
  {
    id: 'edges',
    label: 'Edge detection',
    group: 'filters',
    glyph: '◇',
    summary: 'Draws the outlines of the picture as white lines on black.',
    actionLabel: 'Detect edges',
    params: [
      {
        kind: 'select',
        key: 'method',
        label: 'Method',
        default: 'canny',
        options: [
          { value: 'canny', label: 'Canny (thin, clean lines)' },
          { value: 'sobel', label: 'Sobel (gradient strength)' },
          { value: 'laplacian', label: 'Laplacian (fine detail)' },
        ],
      },
      { kind: 'range', key: 'low', label: 'Lower threshold', min: 0, max: 500, step: 5, default: 100, visibleWhen: (v) => v.method === 'canny' },
      { kind: 'range', key: 'high', label: 'Upper threshold', min: 0, max: 500, step: 5, default: 200, visibleWhen: (v) => v.method === 'canny' },
    ],
    validate: (v) =>
      v.method === 'canny' && num(v, 'low') >= num(v, 'high') ? 'The lower threshold must be smaller than the upper one.' : null,
    run: (image, v, signal) =>
      api.edges(image, str(v, 'method') as 'canny' | 'sobel' | 'laplacian', num(v, 'low'), num(v, 'high'), signal),
    describe: (v) => `Edges (${str(v, 'method')})`,
  },
]

export const getTool = (id: ToolId): ToolDef => {
  const tool = TOOLS.find((candidate) => candidate.id === id)
  if (!tool) throw new Error(`Unknown tool: ${id}`)
  return tool
}

export function defaultValues(tool: ToolDef, ctx: ToolContext): ToolValues {
  const values: ToolValues = {}
  for (const param of tool.params) {
    values[param.key] = param.kind === 'number' ? param.default(ctx) : param.default
  }
  return values
}
