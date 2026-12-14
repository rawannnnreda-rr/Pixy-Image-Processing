// Shapes of the answers sent by the Pixy backend (see backend/app/schemas.py).

export interface Limits {
  max_upload_bytes: number
  max_pixels: number
  max_output_side: number
  input_formats: string[]
  output_formats: string[]
}

export interface Health {
  status: string
  version: string
  environment: string
}

export interface ImageInfo {
  width: number
  height: number
  megapixels: number
  aspect_ratio: number
  format: string | null
  original_mode: string | null
  file_size_bytes: number | null
  has_alpha: boolean
  has_transparent_pixels: boolean
  average_color: { r: number; g: number; b: number; hex: string }
  mean_brightness: number
}

export interface Histogram {
  bins: number
  pixel_count: number
  channels: { red: number[]; green: number[]; blue: number[]; luminance: number[] }
}

export interface ProcessedImage {
  blob: Blob
  width: number
  height: number
  hasAlpha: boolean
}

export type OutputFormat = 'png' | 'jpeg'
