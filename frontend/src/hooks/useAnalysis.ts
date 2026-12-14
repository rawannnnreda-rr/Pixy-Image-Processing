import { useEffect, useState } from 'react'
import { isAbortError } from '../api/client'
import { getHistogram, getInfo } from '../api/pixy'
import type { Histogram, ImageInfo } from '../types/api'

interface AnalysisState {
  forBlob: Blob | null
  info: ImageInfo | null
  histogram: Histogram | null
  error: string | null
}

const EMPTY: AnalysisState = { forBlob: null, info: null, histogram: null, error: null }

// Fetches the info and the histogram of the image that is currently shown.
export function useAnalysis(blob: Blob | null, enabled: boolean) {
  const [state, setState] = useState<AnalysisState>(EMPTY)

  useEffect(() => {
    if (!blob || !enabled) return
    const controller = new AbortController()
    const timer = window.setTimeout(() => {
      Promise.all([getInfo(blob, controller.signal), getHistogram(blob, controller.signal)])
        .then(([info, histogram]) => setState({ forBlob: blob, info, histogram, error: null }))
        .catch((error: unknown) => {
          if (isAbortError(error)) return
          setState({ forBlob: blob, info: null, histogram: null, error: error instanceof Error ? error.message : 'Analysis failed.' })
        })
    }, 150) // wait a moment so quick undo/redo clicks do not send a request each
    return () => {
      window.clearTimeout(timer)
      controller.abort()
    }
  }, [blob, enabled])

  const fresh = state.forBlob === blob // the stored result belongs to the image on screen
  return {
    info: fresh ? state.info : null,
    histogram: fresh ? state.histogram : null,
    error: fresh ? state.error : null,
    loading: Boolean(blob) && enabled && !fresh,
  }
}
