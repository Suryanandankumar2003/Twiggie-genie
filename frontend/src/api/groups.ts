import type { OrderPreview } from '../types/order'
import { apiRequest } from './client'

export interface GroupLine {
  dish_id: string
  dish_name: string
  added_by_user_id: string
  quantity: number
  unit_price: number
}
export interface Group {
  id: string
  owner_id: string
  is_owner: boolean
  status: 'open' | 'prepared'
  restaurant_id: string | null
  expires_at: string
  budget: number
  total: number
  members: string[]
  lines: GroupLine[]
}
export interface CreatedGroup extends Group {
  invite_url: string
}
export interface PreparedGroup {
  group: Group
  preview: OrderPreview
}

const path = (id: string) => `/api/groups/${encodeURIComponent(id)}`
export const createGroup = (maxTotal: number) =>
  apiRequest<CreatedGroup>('/api/groups', { method: 'POST', body: { max_total: maxTotal } })
export const viewGroup = (id: string) => apiRequest<Group>(path(id))
export const joinGroup = (id: string, inviteToken: string) =>
  apiRequest<Group>(`${path(id)}/join`, { method: 'POST', body: { invite_token: inviteToken } })
export const addGroupItem = (id: string, dishId: string, quantity: number) =>
  apiRequest<Group>(`${path(id)}/items`, { method: 'POST', body: { dish_id: dishId, quantity } })
export const prepareGroup = (id: string) =>
  apiRequest<PreparedGroup>(`${path(id)}/prepare`, { method: 'POST' })
