import { useEffect, useRef, useState } from 'react'

import { type AddressSuggestion, lookupAddress } from '../../api/profile'
import type { MapCoordinate } from './MapLocationPicker'

/** A slow GPS fix or address lookup must never overwrite a newer map tap. */
export function useDeliveryPin(onMatch: (pin: MapCoordinate, address: AddressSuggestion) => void) {
  const active = useRef<AbortController | null>(null)
  const [pending, setPending] = useState<'gps' | 'address' | null>(null)
  const [preview, setPreview] = useState<MapCoordinate | null>(null)
  const [problem, setProblem] = useState('')
  useEffect(() => () => active.current?.abort(), [])

  function clear() {
    active.current?.abort()
    setPending(null)
    setPreview(null)
    setProblem('')
  }

  async function pick(point?: MapCoordinate) {
    clear()
    const controller = new AbortController()
    active.current = controller
    const { signal } = controller
    try {
      if (!point) setPending('gps')
      const pin = point ?? (await currentPosition())
      if (signal.aborted) return
      setPending('address')
      setPreview(pin)
      const suggestion = await lookupAddress(pin, signal)
      if (!signal.aborted) onMatch(pin, suggestion)
    } catch (error) {
      if (!signal.aborted) {
        setProblem(error instanceof Error ? error.message : 'Could not find this location.')
      }
    } finally {
      if (!signal.aborted) {
        setPending(null)
        setPreview(null)
      }
    }
  }

  return { pick, clear, pending, preview, problem }
}

function currentPosition(): Promise<MapCoordinate> {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error('Device location is unavailable. Pick a point on the map.'))
      return
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => resolve({ lat: coords.latitude, lng: coords.longitude }),
      ({ code }) =>
        reject(
          new Error(
            code === 1
              ? 'Location access was blocked. Allow it in your browser or pick on the map.'
              : 'Could not find your device. Try again or pick on the map.',
          ),
        ),
      { enableHighAccuracy: true, timeout: 15_000 },
    )
  })
}
