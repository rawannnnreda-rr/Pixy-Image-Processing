import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, isAbortError } from '../api/client'
import { MAX_HISTORY_ENTRIES } from '../config'
import type { ProcessedImage } from '../types/api'
import { readImageSize } from '../utils/image'

export interface HistoryEntry {
  id: number
  label: string
  blob: Blob
  url: string
  width: number
  height: number
  hasAlpha: boolean | null // null = not known yet
}

export interface SourceFile {
  name: string
  type: string
  size: number
}

type Operation = (image: Blob, signal: AbortSignal) => Promise<ProcessedImage>

// Frees the browser memory used by the previews of removed history steps.
function release(list: HistoryEntry[]): void {
  list.forEach((entry) => URL.revokeObjectURL(entry.url))
}

function describeError(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong.'
}

// Keeps the editing history: the original image plus every step, with undo / redo.
export function useImageEditor() {
  const [entries, setEntries] = useState<HistoryEntry[]>([])
  const [index, setIndex] = useState(0)
  const [busyLabel, setBusyLabel] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [errorCode, setErrorCode] = useState<string | null>(null)
  const [source, setSource] = useState<SourceFile | null>(null)

  // Refs always hold the latest values, so async code never works with stale state.
  const entriesRef = useRef<HistoryEntry[]>([])
  const indexRef = useRef(0)
  const busyRef = useRef(false)
  const jobRef = useRef(0)
  const abortRef = useRef<AbortController | null>(null)
  const nextId = useRef(1)

  const commit = useCallback((nextEntries: HistoryEntry[], nextIndex: number) => {
    entriesRef.current = nextEntries
    indexRef.current = nextIndex
    setEntries(nextEntries)
    setIndex(nextIndex)
  }, [])

  const makeEntry = useCallback((label: string, blob: Blob, width: number, height: number, hasAlpha: boolean | null) => {
    const entry: HistoryEntry = { id: nextId.current++, label, blob, url: URL.createObjectURL(blob), width, height, hasAlpha }
    return entry
  }, [])

  const cancelRunningJob = useCallback(() => {
    jobRef.current += 1
    abortRef.current?.abort()
    abortRef.current = null
    busyRef.current = false
    setBusyLabel(null)
  }, [])

  const loadFile = useCallback(
    async (file: File): Promise<boolean> => {
      cancelRunningJob()
      setError(null)
      try {
        const { width, height } = await readImageSize(file)
        release(entriesRef.current)
        setSource({ name: file.name, type: file.type, size: file.size })
        commit([makeEntry('Original', file, width, height, null)], 0)
        return true
      } catch {
        setError('This file could not be opened as an image. It may be damaged.')
        return false
      }
    },
    [cancelRunningJob, commit, makeEntry],
  )

  // Runs one editing step on the current image and adds the result to the history.
  const runOperation = useCallback(
    async (label: string, operation: Operation): Promise<boolean> => {
      const current = entriesRef.current[indexRef.current]
      if (!current || busyRef.current) return false

      const job = ++jobRef.current
      const controller = new AbortController()
      abortRef.current = controller
      busyRef.current = true
      setBusyLabel(label)
      setError(null)
      setErrorCode(null)

      try {
        const result = await operation(current.blob, controller.signal)
        if (job !== jobRef.current) return false // a newer image was loaded meanwhile

        const entry = makeEntry(label, result.blob, result.width, result.height, result.hasAlpha)
        release(entriesRef.current.slice(indexRef.current + 1)) // the "redo" branch is discarded
        const next = [...entriesRef.current.slice(0, indexRef.current + 1), entry]
        if (next.length > MAX_HISTORY_ENTRIES) {
          release(next.splice(1, 1)) // forget the oldest step, but never the original
        }
        commit(next, next.length - 1)
        return true
      } catch (caught) {
        if (!isAbortError(caught) && job === jobRef.current) {
          setError(describeError(caught))
          setErrorCode(caught instanceof ApiError ? caught.code : null)
        }
        return false
      } finally {
        if (job === jobRef.current) {
          busyRef.current = false
          setBusyLabel(null)
        }
      }
    },
    [commit, makeEntry],
  )

  const jumpTo = useCallback(
    (target: number) => {
      if (busyRef.current || target < 0 || target >= entriesRef.current.length) return
      setError(null)
      commit(entriesRef.current, target)
    },
    [commit],
  )

  const undo = useCallback(() => jumpTo(indexRef.current - 1), [jumpTo])
  const redo = useCallback(() => jumpTo(indexRef.current + 1), [jumpTo])
  const reset = useCallback(() => jumpTo(0), [jumpTo])

  const clear = useCallback(() => {
    cancelRunningJob()
    release(entriesRef.current)
    setSource(null)
    setError(null)
    commit([], 0)
  }, [cancelRunningJob, commit])

  const dismissError = useCallback(() => setError(null), [])
  const reportError = useCallback((message: string) => setError(message), [])

  useEffect(
    () => () => {
      abortRef.current?.abort()
      release(entriesRef.current)
    },
    [],
  )

  const current = entries[index] ?? null
  return {
    entries,
    index,
    current,
    original: entries[0] ?? null,
    source,
    busyLabel,
    error,
    errorCode,
    canUndo: index > 0 && !busyLabel,
    canRedo: index < entries.length - 1 && !busyLabel,
    loadFile,
    runOperation,
    jumpTo,
    undo,
    redo,
    reset,
    clear,
    dismissError,
    reportError,
  }
}
