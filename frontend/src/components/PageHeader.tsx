import Box from '@mui/material/Box'
import Typography from '@mui/material/Typography'
import type { ReactNode } from 'react'

interface PageHeaderProps {
  title: string
  children?: ReactNode
  /** Buttons on the right (below the title on phones). */
  actions?: ReactNode
}

export default function PageHeader({ title, children, actions }: PageHeaderProps) {
  return (
    <Box
      sx={{
        display: 'flex',
        flexWrap: 'wrap',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: 2,
        mb: { xs: 2.5, md: 3.5 },
      }}
    >
      {/* React puts <title> into the document head: the browser tab's name. */}
      <title>{`${title} · Twiggy Genie`}</title>
      <Box sx={{ display: 'flex', alignItems: 'stretch', gap: 1.5, minWidth: 0 }}>
        <Box
          aria-hidden="true"
          sx={{
            width: 5,
            flexShrink: 0,
            borderRadius: 5,
            bgcolor: 'secondary.main',
            boxShadow: '0 0 0 4px rgba(var(--mui-palette-secondary-mainChannel) / 0.12)',
          }}
        />
        <Box sx={{ minWidth: 0 }}>
          <Typography variant="h2" component="h1" sx={{ letterSpacing: '-0.025em' }}>
            {title}
          </Typography>
          {children ? (
            <Typography component="div" color="textSecondary" sx={{ mt: 0.75, maxWidth: '65ch' }}>
              {children}
            </Typography>
          ) : null}
        </Box>
      </Box>
      {actions}
    </Box>
  )
}
