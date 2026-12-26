import { API, expect, logInNewUser, newEmail, PASSWORD, test } from './support.ts'

test('signing up, then changing the profile and the address', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'Log in' }).click()
  await page.getByRole('link', { name: 'Create an account' }).click()

  await page.getByLabel('Name', { exact: false }).first().fill('Asha Rao')
  await page.getByLabel('Email').fill(newEmail())
  await page.getByRole('textbox', { name: 'Password' }).fill('password')
  await page.getByRole('combobox', { name: 'Delivery city' }).click()
  await page.getByRole('option', { name: 'Bengaluru' }).click()
  await page.getByRole('radio', { name: 'Vegetarian' }).first().check()
  await page.getByRole('button', { name: 'peanut' }).click()
  await page.getByLabel('Budget per order').fill('600')
  const create = page.getByRole('button', { name: 'Create account' })
  await create.click()

  // The server refuses the password, and the form says so at the field.
  const password = page.getByRole('textbox', { name: 'Password' })
  await expect(password).toHaveAttribute('aria-invalid', 'true')
  await password.fill(PASSWORD)
  await create.click()
  await expect(page.getByRole('heading', { name: 'Order food by just asking.' })).toBeVisible()

  await page.getByRole('button', { name: 'Account', exact: true }).click()
  await page.getByRole('menuitem', { name: 'Profile' }).click()
  await expect(page.getByRole('button', { name: 'peanut' })).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByLabel('Budget per order')).toHaveValue('600')
  await page.getByRole('radio', { name: 'Jain' }).check()
  await page.getByLabel('Other allergies').fill('milk')
  await page.getByRole('button', { name: 'Save profile' }).click()
  await expect(page.getByText('Profile saved')).toBeVisible()
  // The server knows that milk means dairy.
  await expect(page.getByRole('button', { name: 'dairy' })).toHaveAttribute('aria-pressed', 'true')

  await page.getByRole('link', { name: 'Change address' }).click()
  await page.getByLabel('House, street').fill('12 Lake Road')
  await page.getByLabel('PIN code').fill('12')
  await page.getByRole('button', { name: 'Save address' }).click()
  await expect(page.getByLabel('PIN code')).toHaveAttribute('aria-invalid', 'true')
  await page.getByLabel('PIN code').fill('560001')
  await page.getByRole('button', { name: 'Save address' }).click()
  await expect(page.getByText('12 Lake Road, Bengaluru, 560001')).toBeVisible()

  await page.reload()
  await expect(page.getByRole('radio', { name: 'Jain' })).toBeChecked()
  await expect(page.getByText('12 Lake Road, Bengaluru, 560001')).toBeVisible()
})

test('a delivery pin can move from GPS to the map and keeps the corrected address', async ({
  page,
  context,
}) => {
  const shopper = await logInNewUser(page)
  await context.grantPermissions(['geolocation'])
  await context.setGeolocation({ latitude: 12.975, longitude: 77.605 })
  // Keep browser runs independent of external map services while using real Leaflet clicks.
  await page.route('https://tile.openstreetmap.org/**', (route) =>
    route.fulfill({
      contentType: 'image/svg+xml',
      body: '<svg xmlns="http://www.w3.org/2000/svg"/>',
    }),
  )
  const pins: { lat: number; lng: number }[] = []
  await page.route(`${API}/api/profile/address-lookup`, (route) => {
    pins.push(route.request().postDataJSON())
    return route.fulfill({
      json: {
        city: 'Bengaluru',
        line1: pins.length === 1 ? 'Lake Road' : 'Park Road',
        line2: 'Central',
        pincode: '560001',
      },
    })
  })
  await page.goto('/profile/address')
  await page.getByRole('button', { name: 'Use my location' }).click()
  const street = page.getByLabel('House, street')
  await expect(street).toHaveValue('Lake Road')
  expect(pins[0]).toEqual({ lat: 12.975, lng: 77.605 })
  await page.getByRole('button', { name: 'Pick on map' }).click()
  await page.locator('.leaflet-container').click({ position: { x: 110, y: 110 } })
  await expect(street).toHaveValue('Park Road')
  expect(pins[1]).not.toEqual(pins[0])
  await street.fill('Flat 4, Park Road')
  await page.getByRole('button', { name: 'Save address' }).click()
  await expect(page.getByText('Flat 4, Park Road, Central, Bengaluru, 560001')).toBeVisible()
  const saved = await shopper.get('/api/profile')
  expect(saved.delivery_address).toMatchObject({ ...pins[1], line1: 'Flat 4, Park Road' })
})

test('logging in returns to the page that asked for it, and logging out ends the token', async ({
  page,
}) => {
  const { email, token } = await logInNewUser(page)
  await page.evaluate(() => localStorage.clear())
  await page.goto('/orders')
  await expect(page.getByRole('heading', { name: 'Log in' })).toBeVisible()

  const main = page.getByRole('main')
  await main.getByLabel('Email').fill(email)
  await main.getByRole('textbox', { name: 'Password' }).fill('not my password')
  await main.getByRole('button', { name: 'Log in' }).click()
  await expect(main.getByRole('alert')).toBeVisible()
  await expect(page).toHaveURL('/login')

  await main.getByRole('textbox', { name: 'Password' }).fill(PASSWORD)
  await main.getByRole('button', { name: 'Log in' }).click()
  await expect(page.getByText('No orders yet')).toBeVisible()
  await expect(page).toHaveURL('/orders')

  await page.getByRole('button', { name: 'Account', exact: true }).click()
  await page.getByRole('menuitem', { name: 'Log out' }).click()
  await expect(page.getByText('You are logged out')).toBeVisible()
  await page.goto('/orders')
  await expect(page.getByRole('heading', { name: 'Log in' })).toBeVisible()

  // Every token of this user is worthless now, also the one from before.
  const answer = await page.request.get(`${API}/api/cart`, {
    headers: { Authorization: `Bearer ${token}` },
  })
  expect(answer.status()).toBe(401)
})

test('a login that ended on another device is explained', async ({ page }) => {
  const shopper = await logInNewUser(page)
  await page.goto('/cart')
  await expect(page.getByRole('region', { name: 'Nothing here yet' })).toBeVisible()
  await shopper.post('/api/auth/logout')

  await page.reload()
  await expect(page.getByText('Your session has ended. Log in again to carry on.')).toBeVisible()
})
