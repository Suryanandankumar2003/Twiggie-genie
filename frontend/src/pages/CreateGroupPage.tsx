import Alert from '@mui/material/Alert'
import Button from '@mui/material/Button'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { useState } from 'react'
import { Link as RouterLink } from 'react-router'

import { createGroup, type CreatedGroup } from '../api/groups'
import PageHeader from '../components/PageHeader'
import { errorMessage } from '../utils/errors'

export default function CreateGroupPage() {
  const [amount, setAmount] = useState('500')
  const [group, setGroup] = useState<CreatedGroup | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function create() {
    setBusy(true)
    try {
      setGroup(await createGroup(Number(amount)))
      setError('')
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Stack spacing={2} sx={{ maxWidth: 640, mx: 'auto' }}>
      <PageHeader title="Start a group order">
        Invite people with a private link. Everyone adds food that suits their own profile. Only you
        can check out.
      </PageHeader>
      {group ? (
        <>
          <Alert severity="success">Group created. This invitation expires in one hour.</Alert>
          <TextField
            label="Private invite link"
            value={group.invite_url}
            slotProps={{ htmlInput: { readOnly: true } }}
            fullWidth
          />
          <Typography variant="body2">
            Send this link only to the people you invite. They must sign in to join.
          </Typography>
          <Button component={RouterLink} to={`/groups/${group.id}`} variant="contained">
            Open group cart
          </Button>
        </>
      ) : (
        <>
          <TextField
            label="Maximum payable group total (₹)"
            type="number"
            value={amount}
            onChange={(event) => setAmount(event.target.value)}
            slotProps={{ htmlInput: { min: 1, max: 100000, step: '0.01' } }}
          />
          <Button
            variant="contained"
            disabled={busy || !Number.isFinite(Number(amount)) || Number(amount) <= 0}
            onClick={() => void create()}
          >
            Create group
          </Button>
        </>
      )}
      {error ? <Alert severity="error">{error}</Alert> : null}
    </Stack>
  )
}
