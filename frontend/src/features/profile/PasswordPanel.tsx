import Alert from '@mui/material/Alert'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { type FormEvent, useState } from 'react'

import { useAuth } from '../../context/auth'
import { useNotify } from '../../context/notifications'
import { useSubmit } from '../../hooks/useSubmit'
import { errorMessage } from '../../utils/errors'

export default function PasswordPanel() {
  const { changePassword } = useAuth()
  const notify = useNotify()
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const { busy, error, submit } = useSubmit(async () => {
    await changePassword({ current_password: currentPassword, new_password: newPassword })
    setCurrentPassword('')
    setNewPassword('')
    setConfirmation('')
    notify('Password changed. Other signed-in devices were logged out.')
  })

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (newPassword !== confirmation) return
    void submit()
  }

  const mismatch = confirmation.length > 0 && newPassword !== confirmation
  const canSubmit =
    currentPassword.length > 0 &&
    newPassword.length >= 8 &&
    newPassword.length <= 128 &&
    confirmation.length > 0 &&
    !mismatch

  return (
    <Box
      component="section"
      aria-label="Password settings"
      sx={{ p: 2.5, borderRadius: 3, bgcolor: 'sunken' }}
    >
      <Typography variant="h3" component="h2">
        Change password
      </Typography>
      <Typography color="textSecondary" sx={{ mt: 0.5, mb: 1.5 }}>
        Changing it signs you out on your other devices. This device stays signed in.
      </Typography>
      <Stack component="form" spacing={1.5} onSubmit={onSubmit} sx={{ maxWidth: 440 }}>
        <TextField
          required
          type="password"
          label="Current password"
          autoComplete="current-password"
          value={currentPassword}
          onChange={(event) => setCurrentPassword(event.target.value)}
        />
        <TextField
          required
          type="password"
          label="New password"
          autoComplete="new-password"
          value={newPassword}
          onChange={(event) => setNewPassword(event.target.value)}
          slotProps={{ htmlInput: { minLength: 8, maxLength: 128 } }}
          helperText="Use 8–128 characters. Avoid common passwords and your email address."
        />
        <TextField
          required
          type="password"
          label="Confirm new password"
          autoComplete="new-password"
          value={confirmation}
          onChange={(event) => setConfirmation(event.target.value)}
          error={mismatch}
          helperText={mismatch ? 'The passwords do not match.' : undefined}
        />
        {error ? <Alert severity="error">{errorMessage(error)}</Alert> : null}
        <Button
          type="submit"
          variant="contained"
          loading={busy}
          disabled={!canSubmit}
          sx={{ alignSelf: 'flex-start' }}
        >
          Update password
        </Button>
      </Stack>
    </Box>
  )
}
