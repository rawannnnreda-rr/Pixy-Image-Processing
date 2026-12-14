import { API_BASE_URL, API_PREFIX } from '../config'
import type { ProcessedImage } from '../types/api'
import { readImageSize } from '../utils/image'

export class ApiError extends Error {
  status: number
  code: string

  constructor(message: string, status: number, code: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

export function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError'
}

type Params = Record<string, string | number | boolean | undefined>

interface RequestOptions {
  method?: 'GET' | 'POST'
  params?: Params
  file?: Blob
  fileName?: string
  signal?: AbortSignal
  legacy?: boolean
}

function buildUrl(path: string, params?: Params, legacy = false): string {
  const url = new URL(`${API_BASE_URL}${legacy ? '' : API_PREFIX}${path}`)
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value !== undefined) url.searchParams.set(key, String(value))
  }
  return url.toString()
}

async function toApiError(response: Response): Promise<ApiError> {
  let message = `The server answered with an error (${response.status}).`
  let code = 'http_error'
  try {
    const body: unknown = await response.json()
    if (body && typeof body === 'object') {
      const { detail, code: bodyCode } = body as { detail?: unknown; code?: unknown }
      if (typeof detail === 'string' && detail) message = detail
      if (typeof bodyCode === 'string') code = bodyCode
    }
  } catch {
    if (response.status === 413) {
      message = 'The upload is too large for the server.'
      code = 'file_too_large'
    }
  }
  return new ApiError(message, response.status, code)
}

async function send(path: string, options: RequestOptions): Promise<Response> {
  const { method = 'GET', params, file, fileName = 'image.png', signal, legacy } = options
  let body: FormData | undefined

  if (file) {
    body = new FormData()
    body.append('file', file, fileName)
  }

  let response: Response
  try {
    response = await fetch(buildUrl(path, params, legacy), { method, body, signal })
  } catch (error) {
    if (isAbortError(error)) throw error
    throw new ApiError(
      `Cannot reach the Pixy server at ${API_BASE_URL}. Is the backend running? (uvicorn main:app --reload)`,
      0,
      'network_error',
    )
  }

  if (!response.ok) throw await toApiError(response)
  return response
}

export async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await send(path, { signal })
  return (await response.json()) as T
}

export async function postForJson<T>(path: string, file: Blob, signal?: AbortSignal): Promise<T> {
  const response = await send(path, { method: 'POST', file, signal })
  return (await response.json()) as T
}

async function readProcessedImage(response: Response): Promise<ProcessedImage> {
  const blob = await response.blob()

  let width = Number(response.headers.get('x-image-width'))
  let height = Number(response.headers.get('x-image-height'))

  if (!Number.isFinite(width) || !Number.isFinite(height) || width < 1 || height < 1) {
    ;({ width, height } = await readImageSize(blob))
  }

  return {
    blob,
    width,
    height,
    hasAlpha: response.headers.get('x-image-has-alpha') === 'true',
  }
}

export async function postForImage(
  path: string,
  file: Blob,
  params: Params,
  signal?: AbortSignal,
): Promise<ProcessedImage> {
  const response = await send(path, { method: 'POST', file, params, signal })
  return readProcessedImage(response)
}

export async function postForLegacyImage(
  path: string,
  file: Blob,
  signal?: AbortSignal,
): Promise<ProcessedImage> {
  const response = await send(path, { method: 'POST', file, signal, legacy: true })
  return readProcessedImage(response)
}