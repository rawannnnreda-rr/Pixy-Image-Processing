// Where the Pixy backend lives. Change it with a .env file:  VITE_API_URL=http://127.0.0.1:8000
const configuredUrl = import.meta.env?.VITE_API_URL

export const API_BASE_URL: string = (
  typeof configuredUrl === 'string' && configuredUrl.trim() ? configuredUrl.trim() : 'http://127.0.0.1:8000'
).replace(/\/+$/, '')

export const API_PREFIX = '/api/v1'

// How many editing steps are kept for undo (the original image is always kept).
export const MAX_HISTORY_ENTRIES = 25

// Used until the server tells us its real limits (GET /api/v1/limits).
export const FALLBACK_LIMITS = {
  max_upload_bytes: 100 * 1024 * 1024,
  max_pixels: 40_000_000,
  max_output_side: 8000,
  input_formats: ['png', 'jpeg', 'webp'],
  output_formats: ['png', 'jpeg'],
}

export const ACCEPTED_MIME_TYPES = ['image/png', 'image/jpeg', 'image/webp']
export const ACCEPT_ATTRIBUTE = 'image/png,image/jpeg,image/webp,.png,.jpg,.jpeg,.webp'
