import Box from '@mui/material/Box'
import { Link as RouterLink } from 'react-router'

import { fetchCuisines } from '../../api/catalog'
import { useProfile } from '../../context/profile'
import { useResource } from '../../hooks/useResource'
import { dishPhotoFor } from '../catalog/dishPhotos'

const PLATE_DISH: Readonly<Record<string, string>> = {
  Biryani: 'Hyderabadi Chicken Biryani',
  Chinese: 'Veg Hakka Noodles',
  Desserts: 'Assorted Indian Sweets',
  Healthy: 'Quinoa Salad',
  'North Indian': 'Paneer Butter Masala',
  Seafood: 'Prawn Curry',
  'South Indian': 'Masala Dosa',
  'Street Food': 'Pani Puri',
}

/** A large thali with one photo-filled, clickable plate for each city cuisine. */
export default function CuisineThali() {
  const { profile } = useProfile()
  const city = profile?.city ?? undefined
  const { data } = useResource(`cuisines:${city ?? ''}`, (signal) => fetchCuisines(city, signal), {
    keepPrevious: true,
  })
  const cuisines = data?.items.slice(0, 8) ?? []
  const plate = Math.min(25, 180 / Math.max(cuisines.length, 1))

  return (
    <Box
      component="nav"
      aria-label="Cuisines"
      sx={{
        position: 'relative',
        width: '100%',
        maxWidth: 460,
        aspectRatio: '1',
        mx: 'auto',
        borderRadius: '50%',
        p: '3.5%',
        background:
          'conic-gradient(from 215deg, #f6f9f7, #a9b4ad, #eef3f0, #94a099, #dfe6e2, #a9b4ad, #f6f9f7)',
        boxShadow: '0 18px 40px -18px rgba(8, 24, 15, 0.55)',
      }}
    >
      <Box
        aria-hidden="true"
        sx={{
          height: '100%',
          borderRadius: '50%',
          background: 'radial-gradient(circle at 38% 30%, #eef3f0, #cdd6d1 62%, #b4c0b9)',
          boxShadow: 'inset 0 3px 12px rgba(8, 24, 15, 0.35)',
        }}
      />
      <Box
        aria-hidden="true"
        sx={{
          position: 'absolute',
          left: '50%',
          top: '50%',
          width: '30%',
          aspectRatio: '1',
          p: '2.5%',
          transform: 'translate(-50%, -50%)',
          borderRadius: '50%',
          background:
            'conic-gradient(from 215deg, #f6f9f7, #a9b4ad, #eef3f0, #94a099, #dfe6e2, #a9b4ad, #f6f9f7)',
          boxShadow: '0 3px 9px rgba(8, 24, 15, 0.32)',
        }}
      >
        <Box
          component="img"
          src="/images/dishes/mixed-platter.jpg"
          alt=""
          loading="lazy"
          sx={{
            display: 'block',
            width: '100%',
            height: '100%',
            borderRadius: '50%',
            objectFit: 'cover',
            border: '1px solid #7d8a83',
          }}
        />
      </Box>
      {cuisines.map(({ name }, index) => {
        const angle = (index / cuisines.length) * 2 * Math.PI - Math.PI / 2
        const photo = dishPhotoFor(PLATE_DISH[name] ?? '')
        return (
          <Box
            key={name}
            component={RouterLink}
            to={`/restaurants?cuisine=${encodeURIComponent(name)}`}
            sx={{
              position: 'absolute',
              left: `${50 + 32.5 * Math.cos(angle)}%`,
              top: `${50 + 32.5 * Math.sin(angle)}%`,
              width: `${plate}%`,
              transform: 'translate(-50%, -50%)',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              borderRadius: 3,
              textDecoration: 'none',
              transition: 'transform 140ms',
              '&:hover': { transform: 'translate(-50%, -50%) scale(1.07)' },
              '&:focus-visible': { outline: '3px solid #124c31', outlineOffset: 3 },
            }}
          >
            <Box
              sx={{
                width: '100%',
                aspectRatio: '1',
                p: '3%',
                borderRadius: '50%',
                background:
                  'conic-gradient(from 215deg, #f6f9f7, #a9b4ad, #eef3f0, #94a099, #dfe6e2, #a9b4ad, #f6f9f7)',
                boxShadow: '0 2px 7px rgba(10, 25, 17, 0.32)',
              }}
            >
              {photo ? (
                <Box
                  component="img"
                  src={photo}
                  alt=""
                  loading="lazy"
                  sx={{
                    display: 'block',
                    width: '100%',
                    height: '100%',
                    borderRadius: '50%',
                    objectFit: 'cover',
                    border: '1px solid #7d8a83',
                  }}
                />
              ) : null}
            </Box>
            <Box
              component="span"
              sx={{
                mt: '-14%',
                px: 1,
                borderRadius: 5,
                bgcolor: '#14211a',
                color: '#ffffff',
                fontSize: { xs: '0.75rem', sm: '0.8125rem' },
                fontWeight: 620,
                lineHeight: 1.75,
                whiteSpace: 'nowrap',
              }}
            >
              {name}
            </Box>
          </Box>
        )
      })}
    </Box>
  )
}
