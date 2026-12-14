export type ToolId =
  | 'resize'
  | 'rotate'
  | 'flip'
  | 'crop'
  | 'brightness'
  | 'contrast'
  | 'saturation'
  | 'grayscale'
  | 'threshold'
  | 'gaussian-blur'
  | 'median-blur'
  | 'sharpen'
  | 'edges'

export type ToolGroup = 'transform' | 'adjust' | 'filters'

export type ToolValues = Record<string, number | string | boolean>

// Facts about the current image that some tools need (for example crop limits).
export interface ToolContext {
  width: number
  height: number
}
