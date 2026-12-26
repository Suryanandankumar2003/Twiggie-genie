import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Checkbox from '@mui/material/Checkbox'
import FormControlLabel from '@mui/material/FormControlLabel'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useEffect, useState, type FormEvent } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router'

import { searchDishes } from '../api/catalog'
import { addGroupItem, joinGroup, prepareGroup, viewGroup, type Group } from '../api/groups'
import { confirmHighValue, placeOrder } from '../api/orders'
import PageHeader from '../components/PageHeader'
import SecondApproval from '../features/orders/SecondApproval'
import type { DishResult } from '../types/catalog'
import type { OrderPreview } from '../types/order'
import { errorMessage } from '../utils/errors'
import { formatInr } from '../utils/format'

export default function GroupPage() {
  const { groupId = '' } = useParams()
  const location = useLocation()
  const navigate = useNavigate()
  const [group, setGroup] = useState<Group | null>(null)
  const [preview, setPreview] = useState<OrderPreview | null>(null)
  const [query, setQuery] = useState('')
  const [dishes, setDishes] = useState<DishResult[]>([])
  const [quantity, setQuantity] = useState(1)
  const [approved, setApproved] = useState(false)
  const [secondStep, setSecondStep] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [orderKey, setOrderKey] = useState(() => crypto.randomUUID())

  useEffect(() => {
    let active = true
    const token = new URLSearchParams(location.search).get('invite')
    const request = token ? joinGroup(groupId, token) : viewGroup(groupId)
    void request
      .then((result) => {
        if (!active) return
        setGroup(result)
        if (token) void navigate(`/groups/${groupId}`, { replace: true })
      })
      .catch((cause) => {
        if (active) setError(errorMessage(cause))
      })
    return () => {
      active = false
    }
  }, [groupId, location.search, navigate])

  async function search(event: FormEvent) {
    event.preventDefault()
    try {
      const page = await searchDishes({ q: query.trim() || undefined, limit: 20 })
      setDishes(
        page.items.filter(
          (dish) => !group?.restaurant_id || dish.restaurant_id === group.restaurant_id,
        ),
      )
      setError('')
    } catch (cause) {
      setError(errorMessage(cause))
    }
  }
  async function add(dishId: string) {
    setBusy(true)
    try {
      setGroup(await addGroupItem(groupId, dishId, quantity))
      setError('')
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusy(false)
    }
  }
  async function review() {
    setBusy(true)
    try {
      const result = await prepareGroup(groupId)
      setGroup(result.group)
      setPreview(result.preview)
      setOrderKey(crypto.randomUUID())
      setApproved(false)
      setSecondStep(false)
      setError('')
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusy(false)
    }
  }
  async function place() {
    if (!preview || !approved) return
    setBusy(true)
    try {
      if (preview.requires_high_value_confirmation)
        await confirmHighValue(preview.confirmation_id, preview.cart.pricing.total)
      const order = await placeOrder(preview.confirmation_id, orderKey)
      await navigate(`/orders/${order.reference}`, { replace: true })
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusy(false)
    }
  }

  return (
    <Stack spacing={3} sx={{ maxWidth: 800, mx: 'auto' }}>
      <PageHeader title="Group order">
        Only the owner can review and confirm checkout. Each person's food rules are checked again
        then.
      </PageHeader>
      {error ? <Alert severity="error">{error}</Alert> : null}
      {group ? (
        <>
          <Typography>
            Owner: {group.owner_id} {group.is_owner ? '(you)' : ''} · {group.members.length}{' '}
            participant(s)
          </Typography>
          <Typography>
            Payable total: {formatInr(group.total)} of {formatInr(group.budget)} group limit.
          </Typography>
          <Typography>
            Invitation expires{' '}
            {new Date(group.expires_at).toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })} IST.
          </Typography>
          <Button
            variant="text"
            onClick={() =>
              void viewGroup(groupId)
                .then(setGroup)
                .catch((cause) => setError(errorMessage(cause)))
            }
          >
            Refresh group
          </Button>
          <Stack component="ul" spacing={0.5}>
            {group.lines.map((line, index) => (
              <Typography component="li" key={`${line.added_by_user_id}-${line.dish_id}-${index}`}>
                {line.quantity} × {line.dish_name} · {formatInr(line.unit_price)} each · added by{' '}
                {line.added_by_user_id === group.owner_id ? 'owner' : 'participant'}
              </Typography>
            ))}
          </Stack>
          {group.status === 'open' ? (
            <>
              <Stack
                component="form"
                onSubmit={(event) => void search(event)}
                direction="row"
                spacing={1}
              >
                <TextField
                  label="Find a dish for the group"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  fullWidth
                />
                <Button type="submit" variant="outlined">
                  Search
                </Button>
              </Stack>
              <TextField
                label="Portions to add"
                type="number"
                value={quantity}
                onChange={(event) =>
                  setQuantity(Math.max(1, Math.min(50, Number(event.target.value) || 1)))
                }
                slotProps={{ htmlInput: { min: 1, max: 50 } }}
                sx={{ maxWidth: 150 }}
              />
              <Stack spacing={1}>
                {dishes.map((dish) => (
                  <Box
                    key={dish.id}
                    sx={{ p: 1.5, border: 1, borderColor: 'divider', borderRadius: 2 }}
                  >
                    <Typography>
                      {dish.name} · {dish.restaurant.name} ·{' '}
                      {formatInr(dish.total_for_one ?? dish.price)} for one with fees
                    </Typography>
                    <Button disabled={busy} onClick={() => void add(dish.id)}>
                      Add to group
                    </Button>
                  </Box>
                ))}
              </Stack>
            </>
          ) : null}
          {group.is_owner ? (
            <Button
              variant="contained"
              disabled={busy || !group.lines.length}
              onClick={() => void review()}
            >
              {group.status === 'prepared' ? 'Refresh group preview' : 'Review group checkout'}
            </Button>
          ) : null}
          {preview ? (
            <Box
              component="section"
              aria-label="Group order preview"
              sx={{ p: 2, border: 1, borderColor: 'divider', borderRadius: 2 }}
            >
              <Typography variant="h3">Review before placing</Typography>
              <Typography>
                {preview.cart.restaurant?.name} · Deliver to {preview.delivery_address.text}
              </Typography>
              {preview.cart.items.map((item) => (
                <Typography key={item.id}>
                  {item.quantity} × {item.name} · {formatInr(item.line_total)}
                </Typography>
              ))}
              <Typography sx={{ fontWeight: 700 }}>
                Total payable: {formatInr(preview.cart.pricing.total)}
              </Typography>
              <FormControlLabel
                control={
                  <Checkbox
                    checked={approved}
                    onChange={(event) => setApproved(event.target.checked)}
                  />
                }
                label="I reviewed the group order and approve its total"
              />
              {preview.requires_high_value_confirmation && secondStep ? (
                <SecondApproval
                  total={preview.cart.pricing.total}
                  busy={busy}
                  onConfirm={() => void place()}
                />
              ) : (
                <Button
                  variant="contained"
                  disabled={!approved || busy}
                  onClick={() =>
                    preview.requires_high_value_confirmation ? setSecondStep(true) : void place()
                  }
                >
                  {preview.requires_high_value_confirmation
                    ? 'Continue to extra approval'
                    : `Place group order for ${formatInr(preview.cart.pricing.total)}`}
                </Button>
              )}
            </Box>
          ) : null}
        </>
      ) : null}
    </Stack>
  )
}
