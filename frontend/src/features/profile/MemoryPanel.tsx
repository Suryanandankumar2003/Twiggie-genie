import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Stack from '@mui/material/Stack'
import Switch from '@mui/material/Switch'
import Typography from '@mui/material/Typography'
import { useEffect, useState } from 'react'

import { clearMemory, fetchMemory, setMemory, type Memory } from '../../api/recommendations'

export default function MemoryPanel() {
  const [memory, setState] = useState<Memory | null>(null)
  const [error, setError] = useState('')
  useEffect(() => {
    void fetchMemory()
      .then(setState)
      .catch(() => setError('Could not load order memory.'))
  }, [])
  async function change(enabled: boolean) {
    try {
      setState(await setMemory(enabled))
      setError('')
    } catch {
      setError('Could not change memory settings.')
    }
  }
  async function clear() {
    try {
      setState(await clearMemory())
      setError('')
    } catch {
      setError('Could not clear memory.')
    }
  }
  return (
    <Box
      component="section"
      aria-label="Order memory"
      sx={{ p: 2.5, borderRadius: 3, bgcolor: 'sunken' }}
    >
      <Typography variant="h3" component="h2">
        Order memory
      </Typography>
      <Typography color="textSecondary">
        Suggestions use your actual past orders and always check your current food rules.
      </Typography>
      <Stack direction="row" sx={{ alignItems: 'center' }} spacing={1}>
        <Switch
          checked={memory?.enabled ?? false}
          disabled={!memory}
          onChange={(event) => void change(event.target.checked)}
          slotProps={{ input: { 'aria-label': 'Use order memory' } }}
        />
        <Typography>Use my order history</Typography>
      </Stack>
      {memory?.enabled && memory.dishes.length ? (
        <Typography>Often ordered: {memory.dishes.map((item) => item.name).join(', ')}</Typography>
      ) : null}
      <Button
        disabled={!memory || (!memory.dishes.length && !memory.cuisines.length)}
        onClick={() => void clear()}
      >
        Clear remembered orders
      </Button>
      {error ? (
        <Typography color="error" role="alert">
          {error}
        </Typography>
      ) : null}
    </Box>
  )
}
