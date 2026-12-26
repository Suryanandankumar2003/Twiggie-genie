import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { useEffect, useState } from 'react'
import { Link as RouterLink } from 'react-router'

import {
  fetchTimeRecommendations,
  fetchWeatherRecommendations,
  type ContextRecommendations,
} from '../../api/recommendations'
import { formatInr } from '../../utils/format'
import DishPhoto from '../catalog/DishPhoto'

export default function ContextSuggestions() {
  const [meal, setMeal] = useState<ContextRecommendations | null>(null)
  const [weather, setWeather] = useState<ContextRecommendations | null>(null)
  const [loading, setLoading] = useState(false)
  useEffect(() => {
    void fetchTimeRecommendations()
      .then(setMeal)
      .catch(() => setMeal(null))
  }, [])
  async function loadWeather() {
    setLoading(true)
    try {
      setWeather(await fetchWeatherRecommendations())
    } catch {
      setWeather({
        context: 'unavailable',
        items: [],
        message: 'Live weather is unavailable right now.',
        observed_at: null,
        source: null,
      })
    } finally {
      setLoading(false)
    }
  }
  return (
    <Stack component="section" aria-label="Suggestions for right now" spacing={1.5}>
      {meal && meal.items.length > 0 ? (
        <SuggestionList title={`For ${meal.context} now`} result={meal} />
      ) : null}
      <Box
        sx={{
          p: { xs: 2, sm: 2.5 },
          border: 1,
          borderColor: 'divider',
          borderRadius: 4,
          bgcolor: 'rgba(var(--mui-palette-background-paperChannel) / 0.75)',
        }}
      >
        <Typography variant="h3" component="h2" sx={{ mb: 0.5 }}>
          Eat with the weather
        </Typography>
        <Typography variant="body2" color="textSecondary" sx={{ mb: 1.5 }}>
          Get a few ideas from the conditions near your delivery address.
        </Typography>
        <Button variant="outlined" disabled={loading} onClick={() => void loadWeather()}>
          {loading ? 'Checking local weatherâ€¦' : 'Suggest for local weather'}
        </Button>
        {weather?.message ? (
          <Typography variant="body2" role="status" sx={{ mt: 1.25 }}>
            {weather.message}
          </Typography>
        ) : null}
        {weather && weather.items.length > 0 ? (
          <SuggestionList title={`For ${weather.context} weather`} result={weather} />
        ) : null}
        {weather?.source ? (
          <Typography variant="caption" color="textSecondary" sx={{ display: 'block', mt: 1.5 }}>
            Weather: {weather.source}, {weather.observed_at} IST. Weather data by Open-Meteo.com (CC
            BY 4.0).
          </Typography>
        ) : null}
      </Box>
    </Stack>
  )
}

function SuggestionList({ title, result }: { title: string; result: ContextRecommendations }) {
  return (
    <Box>
      <Typography variant="h2" component="h2" sx={{ mb: 1.5, letterSpacing: '-0.025em' }}>
        {title}
      </Typography>
      <Stack spacing={1}>
        {result.items.map(({ dish, reason }) => (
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
              <DishPhoto baseName={dish.base_name} alt={dish.name} size={48} />
              <Box>
                <Typography sx={{ fontWeight: 650 }}>
                  {dish.name} · {dish.restaurant.name}
                </Typography>
                <Typography variant="body2">
                  {reason} {formatInr(dish.total_for_one ?? dish.price)} for one, including fees.
                </Typography>
              </Box>
            </Stack>
          </Box>
        ))}
      </Stack>
    </Box>
  )
}
