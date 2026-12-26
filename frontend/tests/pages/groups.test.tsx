import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { makeCart, makeOrder, makePreview } from '../fixtures'
import { fakeBackend } from '../helpers'
import { BASICS, renderApp } from '../renderApp'

const group = {
  id: 'group-1',
  owner_id: 'owner-1',
  is_owner: true,
  status: 'open',
  restaurant_id: 'R801',
  expires_at: '2026-12-25T14:00:00+05:30',
  budget: 500,
  total: 235,
  members: ['owner-1'],
  lines: [
    {
      dish_id: 'D8001',
      dish_name: 'Masala Dosa',
      added_by_user_id: 'owner-1',
      quantity: 2,
      unit_price: 100,
    },
  ],
}

describe('group checkout', () => {
  it('shows the share link only after the owner creates a group', async () => {
    const backend = fakeBackend({
      ...BASICS,
      'POST /api/groups': {
        ...group,
        invite_url: 'http://localhost:5173/groups/group-1?invite=secret',
      },
    })
    const { user } = renderApp('/groups/new')
    expect(screen.queryByLabelText('Private invite link')).not.toBeInTheDocument()
    await user.click(await screen.findByRole('button', { name: 'Create group' }))
    expect(await screen.findByLabelText('Private invite link')).toHaveValue(
      'http://localhost:5173/groups/group-1?invite=secret',
    )
    const openGroupCart = screen.getByRole('link', { name: 'Open group cart' })
    expect(openGroupCart).toHaveClass('MuiButton-root')
    expect(backend.sent('POST /api/groups')[0].body).toEqual({ max_total: 500 })
  })

  it('requires an owner preview and an explicit approval before placing', async () => {
    const backend = fakeBackend({
      ...BASICS,
      'GET /api/groups/:id': group,
      'POST /api/groups/:id/prepare': {
        group: { ...group, status: 'prepared' },
        preview: makePreview(makeCart(2)),
      },
      'POST /api/orders': makeOrder('placed'),
      'GET /api/orders/:id': makeOrder('placed'),
    })
    const { user } = renderApp('/groups/group-1')
    expect(await screen.findByText(/Payable total:/)).toBeInTheDocument()
    expect(backend.sent('POST /api/orders')).toHaveLength(0)
    await user.click(screen.getByRole('button', { name: 'Review group checkout' }))
    expect(await screen.findByText('Review before placing')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /Place group order/ })).toBeDisabled()
    expect(backend.sent('POST /api/orders')).toHaveLength(0)
    await user.click(screen.getByRole('checkbox', { name: /I reviewed the group order/ }))
    await user.click(screen.getByRole('button', { name: /Place group order/ }))
    expect(await screen.findByRole('heading', { name: 'Order TG-1A2B3C4D' })).toBeInTheDocument()
    expect(backend.sent('POST /api/orders')).toHaveLength(1)
  })

  it('does not offer checkout to a participant', async () => {
    fakeBackend({ ...BASICS, 'GET /api/groups/:id': { ...group, is_owner: false } })
    renderApp('/groups/group-1')
    expect(await screen.findByText(/Payable total:/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Review group checkout' })).not.toBeInTheDocument()
  })
})
