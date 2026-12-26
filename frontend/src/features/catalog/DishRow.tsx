import Box from '@mui/material/Box'
import Link from '@mui/material/Link'
import Stack from '@mui/material/Stack'
import Typography from '@mui/material/Typography'
import { Link as RouterLink } from 'react-router'

import RatingTag from '../../components/RatingTag'
import SpiceMeter from '../../components/SpiceMeter'
import VegMark from '../../components/VegMark'
import type { Dish, RestaurantBrief } from '../../types/catalog'
import { reasonText } from '../../utils/food'
import { formatInr } from '../../utils/format'
import AddToCart from '../cart/AddToCart'
import { allergenText, availabilityText } from './text'
import DishPhoto from './DishPhoto'

interface DishRowProps {
  dish: Dish
  restaurant: RestaurantBrief
  /** Name the restaurant too (in search results, not on its own menu). */
  showRestaurant?: boolean
}

export default function DishRow({ dish, restaurant, showRestaurant = false }: DishRowProps) {
  const unsuitable = dish.matches === false
  return (
    <Box
      component="li"
      sx={{
        display: 'grid',
        gridTemplateColumns: { xs: '56px minmax(0, 1fr) auto', sm: '64px minmax(0, 1fr) auto' },
        columnGap: 2,
        alignItems: 'center',
        py: 2,
        borderBottom: 1,
        borderColor: 'divider',
        '&:last-child': { borderBottom: 0 },
      }}
    >
      <Link
        component={RouterLink}
        to={`/restaurants/${restaurant.id}?q=${encodeURIComponent(dish.name)}`}
        aria-label={`View ${dish.name} details at ${restaurant.name}`}
        sx={{ opacity: unsuitable ? 0.45 : 1, width: 56, height: 56, borderRadius: 2.5 }}
      >
        <DishPhoto baseName={dish.base_name} alt="" size={56} />
      </Link>
      <Stack spacing={0.5} sx={{ minWidth: 0 }}>
        <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
          <VegMark type={dish.veg_type} />
          {/* On a menu page the dishes stand below the heading "Menu". */}
          <Typography variant="h4" component={showRestaurant ? 'h2' : 'h3'}>
            <Link
              component={RouterLink}
              to={`/restaurants/${restaurant.id}?q=${encodeURIComponent(dish.name)}`}
              color="inherit"
              underline="hover"
            >
              {dish.name}
            </Link>
          </Typography>
        </Stack>
        {showRestaurant ? (
          <Typography variant="body2" color="textSecondary">
            <Link component={RouterLink} to={`/restaurants/${restaurant.id}`}>
              {restaurant.name}
            </Link>
            {' · '}
            {availabilityText(restaurant.availability)}
          </Typography>
        ) : null}
        <Stack
          direction="row"
          useFlexGap
          spacing={1.5}
          sx={{ flexWrap: 'wrap', alignItems: 'center', typography: 'body2' }}
        >
          <Box component="span" className="numbers" sx={{ fontWeight: 680 }}>
            {formatInr(dish.price)}
          </Box>
          {dish.total_for_one !== null ? (
            <Box component="span" className="numbers" sx={{ color: 'text.secondary' }}>
              {formatInr(dish.total_for_one)} delivered
            </Box>
          ) : null}
          <RatingTag rating={dish.rating} />
          <SpiceMeter level={dish.spice_level} />
          {dish.eta_minutes !== null ? <span>{dish.eta_minutes} min</span> : null}
        </Stack>
        <Typography variant="body2" color="textSecondary">
          {allergenText(dish.allergens)}
          {dish.jain_friendly ? ' · Jain-friendly' : ''}
        </Typography>
        {unsuitable && dish.reasons ? (
          <Typography variant="body2" color="error">
            {dish.reasons.map(reasonText).join(' · ')}
          </Typography>
        ) : null}
      </Stack>
      <Box sx={{ justifySelf: 'end', textAlign: 'right' }}>
        <AddToCart dish={dish} restaurant={restaurant} />
      </Box>
    </Box>
  )
}
