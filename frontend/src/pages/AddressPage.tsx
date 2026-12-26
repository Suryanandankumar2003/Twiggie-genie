import MyLocationIcon from '@mui/icons-material/MyLocation'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Link from '@mui/material/Link'
import Skeleton from '@mui/material/Skeleton'
import Stack from '@mui/material/Stack'
import TextField from '@mui/material/TextField'
import Typography from '@mui/material/Typography'
import { type FormEvent, useState } from 'react'
import { Link as RouterLink, useNavigate } from 'react-router'

import ErrorState from '../components/ErrorState'
import FormError from '../components/FormError'
import PageHeader from '../components/PageHeader'
import { useCart } from '../context/cart'
import { useNotify } from '../context/notifications'
import { useProfile } from '../context/profile'
import { fetchCities } from '../api/catalog'
import CitySelect from '../features/profile/CitySelect'
import { useSubmit } from '../hooks/useSubmit'
import type { Address, AddressInput, Profile } from '../types/account'
import { fieldErrors } from '../utils/errors'

// The label the backend gives to "somewhere in this city", when the user never
// entered a street. Such an address must not be offered for editing.
const NO_STREET_LABEL = 'City reference point'
const MAX_CITY_DISTANCE_KM = 40

export default function AddressPage() {
  const { profile, error, reload } = useProfile()
  return (
    <Box sx={{ maxWidth: 640, mx: 'auto' }}>
      <PageHeader title="Delivery address">
        Restaurants deliver within their own city, and delivery times are measured from here.
      </PageHeader>
      {profile ? <AddressForm profile={profile} /> : null}
      {!profile && error ? <ErrorState error={error} onRetry={reload} /> : null}
      {!profile && !error ? <Skeleton variant="rounded" height={420} /> : null}
    </Box>
  )
}

function AddressForm({ profile }: { profile: Profile }) {
  const { save } = useProfile()
  const { refresh } = useCart()
  const notify = useNotify()
  const navigate = useNavigate()
  const street = streetAddress(profile)
  const [city, setCity] = useState(profile.city ?? '')
  const [lines, setLines] = useState({
    label: street?.label ?? 'Home',
    line1: street?.line1 ?? '',
    line2: street?.line2 ?? '',
    pincode: street?.pincode ?? '',
  })
  const [position, setPosition] = useState(
    street?.location_source === 'user_provided' ? { lat: street.lat, lng: street.lng } : null,
  )
  const locate = useSubmit(async () => {
    if (!navigator.geolocation) throw new Error('Device location is not available in this browser.')
    const { coords } = await currentPosition()
    const nearbyCity = await closestServedCity(coords.latitude, coords.longitude)
    setCity(nearbyCity)
    setPosition({ lat: coords.latitude, lng: coords.longitude })
    setLines({
      label: 'Current location',
      line1: 'Device location',
      line2: '',
      pincode: '',
    })
  })

  // The city and the address always travel together, so they can never disagree.
  const { busy, error, submit } = useSubmit(async (address: AddressInput | null) => {
    await save({ city, address })
    notify('Delivery address saved')
    void refresh() // another city or distance changes the cart
    await navigate('/profile')
  })
  const errors = fieldErrors(error)

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    void submit({
      label: lines.label.trim() || undefined,
      line1: lines.line1.trim(),
      line2: lines.line2.trim() || null,
      pincode: lines.pincode.trim() || null,
      ...position,
    })
  }

  function line(name: keyof typeof lines) {
    const problem = errors[`address.${name}`]
    return {
      name,
      value: lines[name],
      onChange: (event: { target: { value: string } }) =>
        setLines({ ...lines, [name]: event.target.value }),
      error: problem !== undefined,
      helperText: problem,
    }
  }

  return (
    <Stack component="form" spacing={2.5} onSubmit={onSubmit}>
      <CitySelect required value={city} onChange={setCity} error={errors.city} />
      <TextField required label="House, street" autoComplete="address-line1" {...line('line1')} />
      <TextField label="Area, landmark" autoComplete="address-line2" {...line('line2')} />
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2.5}>
        <TextField label="PIN code" autoComplete="postal-code" {...line('pincode')} />
        <TextField label="Name of this address" {...line('label')} />
      </Stack>

      <Box sx={{ p: 2, borderRadius: 3, bgcolor: 'sunken' }}>
        <Typography role="status">
          {position
            ? `Selected ${city} and your exact device location. Add a street address if you want more delivery detail.`
            : `Delivery times are measured from the centre of ${city || 'your city'}.`}
        </Typography>
        {locate.error ? (
          <Typography color="error" variant="body2" sx={{ mt: 0.5 }}>
            {locationProblem(locate.error)}
          </Typography>
        ) : null}
        <Stack direction="row" useFlexGap spacing={1} sx={{ mt: 1.5, flexWrap: 'wrap' }}>
          <Button
            variant="outlined"
            startIcon={<MyLocationIcon />}
            loading={locate.busy}
            loadingPosition="start"
            onClick={() => void locate.submit()}
          >
            Use my location
          </Button>
          {position ? <Button onClick={() => setPosition(null)}>Use the city centre</Button> : null}
        </Stack>
      </Box>

      <FormError
        error={error}
        fields={['city', ...Object.keys(lines).map((name) => `address.${name}`)]}
      />
      <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
        <Button type="submit" size="large" variant="contained" loading={busy}>
          Save address
        </Button>
        <Button size="large" component={RouterLink} to="/profile">
          Cancel
        </Button>
      </Stack>
      <Typography variant="body2" color="textSecondary">
        Rather not give a street?{' '}
        <Link
          component="button"
          type="button"
          variant="body2"
          disabled={busy || !city}
          onClick={() => void submit(null)}
        >
          Save only the city
        </Link>
      </Typography>
    </Stack>
  )
}

function streetAddress({ delivery_address: address }: Profile): Address | null {
  return address && address.label !== NO_STREET_LABEL ? address : null
}

function currentPosition(): Promise<GeolocationPosition> {
  return new Promise((resolve, reject) => {
    navigator.geolocation.getCurrentPosition(resolve, reject, { timeout: 15_000 })
  })
}

async function closestServedCity(lat: number, lng: number): Promise<string> {
  const { items } = await fetchCities()
  const nearby = items
    .filter((city) => city.reference_point)
    .map((city) => ({
      name: city.name,
      distance: distanceKm(lat, lng, city.reference_point!.lat, city.reference_point!.lng),
    }))
    .sort((a, b) => a.distance - b.distance)[0]

  if (!nearby || nearby.distance > MAX_CITY_DISTANCE_KM) {
    throw new Error('Your location is outside Twiggy’s supported cities. Choose a city manually.')
  }
  return nearby.name
}

function distanceKm(lat1: number, lng1: number, lat2: number, lng2: number): number {
  const radians = (degrees: number) => (degrees * Math.PI) / 180
  const dLat = radians(lat2 - lat1)
  const dLng = radians(lng2 - lng1)
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(radians(lat1)) * Math.cos(radians(lat2)) * Math.sin(dLng / 2) ** 2
  return 6371.0088 * 2 * Math.asin(Math.sqrt(a))
}

function locationProblem(error: unknown): string {
  const denied = 1 // GeolocationPositionError.PERMISSION_DENIED
  if ((error as Partial<GeolocationPositionError>).code === denied) {
    return 'Your browser blocked the location. Allow it for this site, or save the address without it.'
  }
  if (error instanceof Error && error.message) return error.message
  return 'Your location could not be found. You can save the address without it.'
}
