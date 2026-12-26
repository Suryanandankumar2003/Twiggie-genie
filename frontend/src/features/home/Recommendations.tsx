import Box from '@mui/material/Box'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useEffect, useState } from 'react'
import { Link as RouterLink } from 'react-router'

import { fetchRecommendations, type Recommendation } from '../../api/recommendations'
import DishPhoto from '../catalog/DishPhoto'
import { formatInr } from '../../utils/format'

export default function Recommendations() {
  const [items, setItems] = useState<Recommendation[]>([])
  useEffect(() => {
    void fetchRecommendations()
      .then((result) => setItems(result.items))
      .catch(() => setItems([]))
  }, [])
  if (!items.length) return null
  return (
    <Box component="section" aria-label="Recommended from your orders">
      <Typography variant="h2" sx={{ mb: 0.5, letterSpacing: '-0.025em' }}>
        From your past orders
      </Typography>
      <Typography variant="body2" color="textSecondary" sx={{ mb: 2 }}>
        Familiar favourites, checked against your current food preferences.
      </Typography>
      <Stack spacing={1.25}>
        {items.map(({ dish, reason }) => (
          <Box
            key={dish.id}
            component={RouterLink}
            to={`/restaurants/${dish.restaurant_id}?q=${encodeURIComponent(dish.name)}`}
            sx={{
              p: 1.75,
              border: 1,
              borderColor: 'divider',
              borderRadius: 3,
              bgcolor: 'background.paper',
              color: 'inherit',
              textDecoration: 'none',
              transition: 'transform 150ms ease, border-color 150ms ease, box-shadow 150ms ease',
              '&:hover, &:focus-visible': {
                borderColor: 'primary.main',
                transform: 'translateY(-2px)',
                boxShadow: '0 10px 26px rgba(12, 28, 18, 0.08)',
              },
            }}
          >
            <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
              <DishPhoto baseName={dish.base_name} alt={dish.name} size={52} />
              <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                <Typography sx={{ fontWeight: 700 }}>{dish.name}</Typography>
                <Typography variant="body2" color="textSecondary">
                  {dish.restaurant.name} · {reason}
                </Typography>
              </Box>
              <Typography className="numbers" sx={{ fontWeight: 700, whiteSpace: 'nowrap' }}>
                {formatInr(dish.total_for_one ?? dish.price)}
              </Typography>
            </Stack>
          </Box>
        ))}
      </Stack>
    </Box>
  )
}
