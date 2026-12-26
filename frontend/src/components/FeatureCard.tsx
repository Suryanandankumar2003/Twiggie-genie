import Card from '@mui/material/Card'
import CardContent from '@mui/material/CardContent'
import Box from '@mui/material/Box'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import type { ReactNode } from 'react'

interface FeatureCardProps {
  icon: ReactNode
  title: string
  children: ReactNode
}

export default function FeatureCard({ icon, title, children }: FeatureCardProps) {
  return (
    <Card
      variant="outlined"
      sx={{
        height: '100%',
        overflow: 'hidden',
        backgroundImage:
          'linear-gradient(145deg, rgba(var(--mui-palette-primary-mainChannel) / 0.055), transparent 62%)',
        '&:hover': {
          borderColor: 'primary.main',
          boxShadow: '0 14px 34px rgba(12, 28, 18, 0.08)',
          transform: 'translateY(-3px)',
        },
      }}
    >
      <CardContent sx={{ p: { xs: 2.5, md: 3 }, '&:last-child': { pb: { xs: 2.5, md: 3 } } }}>
        <Stack spacing={1.5}>
          <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
            <Box
              sx={{
                display: 'grid',
                placeItems: 'center',
                width: 42,
                height: 42,
                borderRadius: 3,
                color: 'primary.main',
                bgcolor: 'primary.light',
                '& svg': { fontSize: 22 },
              }}
            >
              {icon}
            </Box>
            <Typography variant="h4" component="h2" color="textPrimary">
              {title}
            </Typography>
          </Stack>
          <Typography variant="body2" color="textSecondary">
            {children}
          </Typography>
        </Stack>
      </CardContent>
    </Card>
  )
}
