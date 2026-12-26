import Alert from '@mui/material/Alert'
import { useEffect, useState } from 'react'
import { Link as RouterLink } from 'react-router'

import { followOrder } from '../../api/orders'
import type { Order } from '../../types/order'

/** A live status beside the order card, fed by the authenticated SSE stream. */
export default function LiveOrder({ reference }: { reference: string }) {
  const [order, setOrder] = useState<Order | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    void followOrder(reference, controller.signal, setOrder)
    return () => controller.abort()
  }, [reference])
  if (!order) return null
  return (
    <Alert severity="info" role="status">
      Order {reference}: {order.status_label}.{' '}
      <RouterLink to={`/orders/${reference}`}>See live timeline</RouterLink>
    </Alert>
  )
}
