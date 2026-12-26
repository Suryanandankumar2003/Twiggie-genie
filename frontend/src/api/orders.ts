import type { Order, OrderList, OrderPreview } from '../types/order'
import { ApiError, apiRequest, openRequest, queryString } from './client'
import { readSse } from './sse'

export function previewOrder(): Promise<OrderPreview> {
  return apiRequest('/api/orders/preview', { method: 'POST', body: {} })
}

/** The second approval, above ₹2,000. It must repeat the exact amount. */
export function confirmHighValue(confirmationId: string, total: number): Promise<unknown> {
  return apiRequest('/api/orders/confirm-high-value', {
    method: 'POST',
    body: { confirmation_id: confirmationId, total },
  })
}

export function placeOrder(confirmationId: string, key: string): Promise<Order> {
  return apiRequest('/api/orders', {
    method: 'POST',
    body: { confirmation_id: confirmationId },
    idempotencyKey: key,
  })
}

export function fetchOrders(
  page: { limit: number; offset: number },
  signal?: AbortSignal,
): Promise<OrderList> {
  return apiRequest(`/api/orders${queryString(page)}`, { signal })
}

export function fetchOrder(reference: string, signal?: AbortSignal): Promise<Order> {
  return apiRequest(`/api/orders/${encodeURIComponent(reference)}`, { signal })
}

/** Reconnect with the last timeline position; old statuses are never announced twice. */
export async function followOrder(
  reference: string,
  signal: AbortSignal,
  onStatus: (order: Order) => void,
): Promise<void> {
  let cursor = 0
  let delay = 1000
  while (!signal.aborted) {
    try {
      const response = await openRequest(`/api/orders/${encodeURIComponent(reference)}/events`, {
        signal,
        lastEventId: cursor,
      })
      if (!response.body) throw new Error('Order stream unavailable')
      for await (const event of readSse(response.body, 20_000, signal)) {
        if (signal.aborted) return
        if (event.event !== 'order_status') continue
        const order = JSON.parse(event.data) as Order
        if (order.timeline.length <= cursor) continue
        cursor = order.timeline.length
        onStatus(order)
        if (order.is_terminal) return
      }
      delay = 1000
    } catch (error) {
      if (signal.aborted) return
      if (error instanceof ApiError && [401, 403, 404].includes(error.status)) return
    }
    await new Promise<void>((resolve) => {
      const timer = setTimeout(resolve, delay)
      signal.addEventListener(
        'abort',
        () => {
          clearTimeout(timer)
          resolve()
        },
        { once: true },
      )
    })
    delay = Math.min(delay * 2, 15_000)
  }
}

export function cancelOrder(
  reference: string,
  reason: string | undefined,
  key: string,
): Promise<Order> {
  return apiRequest(`/api/orders/${encodeURIComponent(reference)}/cancel`, {
    method: 'POST',
    body: reason ? { reason } : {},
    idempotencyKey: key,
  })
}
