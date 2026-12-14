import { ACCEPTED_MIME_TYPES } from '../config'
import type { Limits } from '../types/api'
import { formatBytes } from './format'

// Reads the pixel size of an image file or blob inside the browser.
export async function readImageSize(blob: Blob): Promise<{ width: number; height: number }> {
  const bitmap = await createImageBitmap(blob)
  const size = { width: bitmap.width, height: bitmap.height }
  bitmap.close()
  return size
}

function guessMimeType(file: File): string {
  if (file.type) return file.type.toLowerCase()
  const extension = file.name.toLowerCase().split('.').pop()
  if (extension === 'png') return 'image/png'
  if (extension === 'jpg' || extension === 'jpeg') return 'image/jpeg'
  if (extension === 'webp') return 'image/webp'
  return ''
}

// Returns a friendly message when the file cannot be used, or null when it is fine.
export function validateFile(file: File, limits: Limits): string | null {
  if (file.size === 0) return 'This file is empty.'
  if (!ACCEPTED_MIME_TYPES.includes(guessMimeType(file))) {
    return 'Unsupported file type. Please choose a PNG, JPEG or WebP image.'
  }
  if (file.size > limits.max_upload_bytes) {
    return `This file is ${formatBytes(file.size)}. The limit is ${formatBytes(limits.max_upload_bytes)}.`
  }
  return null
}
