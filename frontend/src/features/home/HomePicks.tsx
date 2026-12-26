import Box from '@mui/material/Box'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { Link as RouterLink } from 'react-router'

import { searchDishes, searchRestaurants } from '../../api/catalog'
import RatingTag from '../../components/RatingTag'
import { useProfile } from '../../context/profile'
import { useResource } from '../../hooks/useResource'
import { formatInr } from '../../utils/format'
import DishPhoto from '../catalog/DishPhoto'

const cardSx = {
  display: 'flex',
  alignItems: 'center',
  gap: 1.5,
  minWidth: 0,
  p: 1.5,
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
}

/** Live catalog picks: the whole photo card opens its restaurant details. */
export default function HomePicks() {
  const { profile } = useProfile()
  const city = profile?.city ?? undefined
  const key = `${city ?? ''}:${profile?.updated_at ?? ''}`
  const restaurants = useResource(`home-restaurants:${key}`, (signal) =>
    searchRestaurants({ city, sort: 'rating', limit: 3 }, signal),
  )
  const dishes = useResource(`home-dishes:${key}`, (signal) =>
    searchDishes({ city, sort: 'rating', limit: 4 }, signal),
  )
  const restaurantItems = restaurants.data?.items ?? []
  const dishItems = dishes.data?.items ?? []
  if (restaurantItems.length === 0 && dishItems.length === 0) return null

  return (
    <Box component="section" aria-label="Popular restaurants and dishes">
      <Typography variant="h2" sx={{ mb: 2, letterSpacing: '-0.025em' }}>
        Popular restaurants and dishes
      </Typography>
      <Box
        sx={{
          display: 'grid',
          gap: { xs: 3, lg: 4 },
          gridTemplateColumns: { xs: 'minmax(0, 1fr)', lg: 'repeat(2, minmax(0, 1fr))' },
        }}
      >
        <Box component="section" aria-labelledby="home-restaurants-title">
          <Typography id="home-restaurants-title" variant="h3" component="h3" sx={{ mb: 1.25 }}>
            Restaurants to try
          </Typography>
          <Stack spacing={1}>
            {restaurantItems.map((restaurant) => {
              const representativeDish = restaurant.matching_dishes[0]
              return (
                <Box
                  key={restaurant.id}
                  component={RouterLink}
                  to={`/restaurants/${restaurant.id}`}
                  sx={cardSx}
                >
                  <DishPhoto
                    baseName={representativeDish?.base_name ?? restaurant.cuisine}
                    alt=""
                    size={72}
                  />
                  <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                    <Typography sx={{ fontWeight: 700 }}>{restaurant.name}</Typography>
                    <Typography variant="body2" color="textSecondary">
                      {restaurant.cuisine} · {restaurant.city}
                    </Typography>
                  </Box>
                  <RatingTag rating={restaurant.rating} />
                </Box>
              )
            })}
          </Stack>
        </Box>

        <Box component="section" aria-labelledby="home-dishes-title">
          <Typography id="home-dishes-title" variant="h3" component="h3" sx={{ mb: 1.25 }}>
            Dishes to try
          </Typography>
          <Stack spacing={1}>
            {dishItems.map((dish) => (
              <Box
                key={dish.id}
                component={RouterLink}
                to={`/restaurants/${dish.restaurant_id}?q=${encodeURIComponent(dish.name)}`}
                sx={cardSx}
              >
                <DishPhoto baseName={dish.base_name} alt="" size={72} />
                <Box sx={{ flexGrow: 1, minWidth: 0 }}>
                  <Typography sx={{ fontWeight: 700 }}>{dish.name}</Typography>
                  <Typography variant="body2" color="textSecondary">
                    {dish.restaurant.name} · {dish.restaurant.cuisine}
                  </Typography>
                </Box>
                <Box sx={{ textAlign: 'right' }}>
                  <RatingTag rating={dish.rating} />
                  <Typography variant="body2" className="numbers" sx={{ mt: 0.25 }}>
                    {formatInr(dish.total_for_one ?? dish.price)}
                  </Typography>
                </Box>
              </Box>
            ))}
          </Stack>
        </Box>
      </Box>
    </Box>
  )
}
