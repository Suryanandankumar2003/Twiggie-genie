import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { type FormEvent, useState } from 'react'

import MoneyField from '../../components/MoneyField'
import type { BudgetRequest } from '../../types/agent'
import { roundUp } from '../../utils/budget'
import { formatInr } from '../../utils/format'

interface BudgetCardProps {
  request: BudgetRequest
  busy: boolean
  onAllow: (maxTotal: number) => void
  onKeep: () => void
}

/**
 * One order would cost more than the budget. The genie cannot allow that, and
 * neither can the page: it takes an amount that the user approves here.
 */
export default function BudgetCard({ request, busy, onAllow, onKeep }: BudgetCardProps) {
  const [amount, setAmount] = useState(() => String(roundUp(request.total)))
  const value = Number(amount)
  const enough = value >= request.total && value <= 100_000

  function submit(event: FormEvent) {
    event.preventDefault()
    if (enough && !busy) onAllow(value)
  }

  return (
    <Box
      component="section"
      aria-labelledby="budget-question"
      sx={{
        p: 2.5,
        borderRadius: 3,
        border: 2,
        borderColor: 'secondary.main',
        bgcolor: 'background.paper',
      }}
    >
      <form onSubmit={submit} noValidate>
        <Typography id="budget-question" variant="h3" component="h2">
          This goes above your budget
        </Typography>
        <Typography color="textSecondary" sx={{ mt: 0.5, mb: 2.5 }}>
          {formatInr(request.total)} with GST and delivery. Your budget is{' '}
          {formatInr(request.limit)}.
        </Typography>
        <MoneyField
          label="Highest total for this order"
          value={amount}
          onChange={setAmount}
          error={!enough}
          helperText={
            enough
              ? 'Counts for this order only. You still confirm the order itself.'
              : `This order needs at least ${formatInr(request.total)}.`
          }
        />
        <Stack direction="row" useFlexGap spacing={1.5} sx={{ mt: 2, flexWrap: 'wrap' }}>
          <Button
            type="submit"
            size="large"
            variant="contained"
            color="secondary"
            disabled={!enough}
            loading={busy}
          >
            {enough ? `Allow up to ${formatInr(value)}` : 'Allow'}
          </Button>
          <Button size="large" disabled={busy} onClick={onKeep}>
            Keep my budget
          </Button>
        </Stack>
      </form>
    </Box>
  )
}
