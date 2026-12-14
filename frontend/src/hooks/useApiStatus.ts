import { useCallback, useEffect, useState } from 'react'
import { getHealth, getLimits } from '../api/pixy'
import { FALLBACK_LIMITS } from '../config'
import type { Health, Limits } from '../types/api'

export type ConnectionState = 'checking' | 'online' | 'offline'

// Asks the backend whether it is running and what its limits are.
export function useApiStatus() {
  const [state, setState] = useState<ConnectionState>('checking')
  const [health, setHealth] = useState<Health | null>(null)
  const [limits, setLimits] = useState<Limits>(FALLBACK_LIMITS)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    setState('checking')
    Promise.all([getHealth(controller.signal), getLimits(controller.signal)])
      .then(([healthResult, limitsResult]) => {
        setHealth(healthResult)
        setLimits(limitsResult)
        setState('online')
      })
      .catch(() => {
        if (!controller.signal.aborted) setState('offline')
      })
    return () => controller.abort()
  }, [attempt])

  const retry = useCallback(() => setAttempt((value) => value + 1), [])
  return { state, health, limits, retry }
}
