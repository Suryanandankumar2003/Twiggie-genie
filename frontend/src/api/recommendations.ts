import type { DishResult } from '../types/catalog'
import { apiRequest } from './client'

export interface Favourite {
  name: string
  times_ordered: number
}
export interface Memory {
  enabled: boolean
  dishes: Favourite[]
  cuisines: Favourite[]
}
export interface Recommendation {
  dish: DishResult
  reason: string
}
export interface Recommendations {
  items: Recommendation[]
  message: string | null
}
export interface ContextRecommendations extends Recommendations {
  context: string
  observed_at: string | null
  source: string | null
}

export const fetchMemory = () => apiRequest<Memory>('/api/preferences/memory')
export const setMemory = (enabled: boolean) =>
  apiRequest<Memory>('/api/preferences/memory', { method: 'PATCH', body: { enabled } })
export const clearMemory = () => apiRequest<Memory>('/api/preferences/memory', { method: 'DELETE' })
export const fetchRecommendations = () => apiRequest<Recommendations>('/api/recommendations')
export const fetchTimeRecommendations = () =>
  apiRequest<ContextRecommendations>('/api/recommendations/time')
export const fetchWeatherRecommendations = () =>
  apiRequest<ContextRecommendations>('/api/recommendations/weather')
