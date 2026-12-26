import GenieIcon from '@mui/icons-material/AutoAwesomeOutlined'
import OrdersIcon from '@mui/icons-material/ReceiptLongOutlined'
import RestaurantsIcon from '@mui/icons-material/RestaurantMenuOutlined'
import CartIcon from '@mui/icons-material/ShoppingBagOutlined'
import AppBar from '@mui/material/AppBar'
import Alert from '@mui/material/Alert'
import Badge from '@mui/material/Badge'
import BottomNavigation from '@mui/material/BottomNavigation'
import BottomNavigationAction from '@mui/material/BottomNavigationAction'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Container from '@mui/material/Container'
import LinearProgress from '@mui/material/LinearProgress'
import Link from '@mui/material/Link'
import Snackbar from '@mui/material/Snackbar'
import Toolbar from '@mui/material/Toolbar'
import Typography from '@mui/material/Typography'
import type { ReactNode } from 'react'
import {
  Link as RouterLink,
  NavLink,
  Outlet,
  ScrollRestoration,
  useLocation,
  useNavigation,
} from 'react-router'

import ColorModeButton from '../components/ColorModeButton'
import Logo from '../components/Logo'
import { useAuth } from '../context/auth'
import { useCart } from '../context/cart'
import AccountMenu from './AccountMenu'

/** The frame around every page: top bar, page content, footer, bottom bar on phones. */
export default function RootLayout() {
  const { user, welcome, clearWelcome } = useAuth()
  const { pathname } = useLocation()
  const navigation = useNavigation()
  // The chat fills the screen and scrolls inside itself.
  const fullScreen = pathname.startsWith('/genie')

  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        ...(fullScreen ? { height: '100dvh' } : { minHeight: '100dvh' }),
      }}
    >
      <Link
        href="#content"
        sx={{
          position: 'fixed',
          zIndex: 'tooltip',
          top: 8,
          left: 8,
          px: 2,
          py: 1,
          borderRadius: 2,
          bgcolor: 'background.paper',
          transform: 'translateY(-200%)',
          '&:focus': { transform: 'none' },
        }}
      >
        Skip to content
      </Link>
      <AppBar
        position="sticky"
        color="inherit"
        elevation={0}
        sx={{
          borderBottom: 1,
          borderColor: 'divider',
          bgcolor: 'rgba(var(--mui-palette-background-paperChannel) / 0.88)',
          backdropFilter: 'blur(16px)',
          WebkitBackdropFilter: 'blur(16px)',
        }}
      >
        <Toolbar sx={{ minHeight: { xs: 62, sm: 72 }, gap: { xs: 0.5, sm: 1 } }}>
          <Link
            component={RouterLink}
            to="/"
            color="inherit"
            underline="none"
            aria-label="Twiggy Genie, home"
            sx={{ mr: { xs: 1, sm: 2 } }}
          >
            <Logo />
          </Link>
          <Box
            component="nav"
            aria-label="Main"
            sx={{ display: { xs: 'none', md: 'flex' }, gap: 0.75, flexGrow: 1 }}
          >
            <TopLink to="/restaurants">Restaurants</TopLink>
            <TopLink to="/genie">Genie</TopLink>
            {user ? <TopLink to="/orders">Orders</TopLink> : null}
          </Box>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, ml: 'auto' }}>
            <ColorModeButton />
            {user ? (
              <>
                <Button
                  color="inherit"
                  component={NavLink}
                  to="/cart"
                  startIcon={<CartCount />}
                  sx={{ display: { xs: 'none', md: 'inline-flex' }, ...ACTIVE }}
                >
                  Cart
                </Button>
                <AccountMenu user={user} />
              </>
            ) : (
              <>
                <Button color="inherit" component={RouterLink} to="/login">
                  Log in
                </Button>
                <Button
                  variant="contained"
                  component={RouterLink}
                  to="/register"
                  sx={{ display: { xs: 'none', sm: 'inline-flex' } }}
                >
                  Sign up
                </Button>
              </>
            )}
          </Box>
        </Toolbar>
        {navigation.state === 'loading' ? (
          <LinearProgress
            aria-label="Loading the page"
            sx={{ position: 'absolute', bottom: 0, left: 0, right: 0, height: 2 }}
          />
        ) : null}
      </AppBar>

      <Container
        id="content"
        component="main"
        tabIndex={-1}
        maxWidth={fullScreen ? false : 'lg'}
        disableGutters={fullScreen}
        sx={{
          flexGrow: 1,
          outline: 'none',
          ...(fullScreen
            ? { minHeight: 0, display: 'flex', flexDirection: 'column' }
            : { py: { xs: 3, md: 5 } }),
        }}
      >
        <Outlet />
      </Container>

      {fullScreen ? null : (
        <Box
          component="footer"
          sx={{
            py: 2.5,
            px: 2,
            textAlign: 'center',
            borderTop: 1,
            borderColor: 'divider',
            bgcolor: 'rgba(var(--mui-palette-background-paperChannel) / 0.48)',
          }}
        >
          <Typography variant="body2" color="textSecondary">
            Twiggy Genie is a simulated platform. No real payments are taken and no real food is
            ordered.
          </Typography>
          <Link href="/images/dishes/credits.md" target="_blank" rel="noreferrer" variant="body2">
            Food photo credits and licenses
          </Link>
        </Box>
      )}
      <PhoneNavigation pathname={pathname} />
      <Snackbar
        open={welcome !== null}
        autoHideDuration={5000}
        onClose={clearWelcome}
        anchorOrigin={{ vertical: 'top', horizontal: 'center' }}
      >
        <Alert severity="success" variant="filled" onClose={clearWelcome}>
          {welcome?.kind === 'new' ? 'Welcome' : 'Welcome back'}
          {welcome?.name ? `, ${welcome.name}` : ''}!
        </Alert>
      </Snackbar>
      <ScrollRestoration
        // Every full page load has the key "default". Without the path, a page
        // would open at the scroll position of the one before it.
        getKey={({ key, pathname }) => (key === 'default' ? pathname : key)}
      />
    </Box>
  )
}

/** React Router marks the current page's link with the class "active". */
const ACTIVE = {
  borderRadius: 999,
  '&.active': { bgcolor: 'primary.light', color: 'primary.dark' },
  '&:hover': { bgcolor: 'action.hover' },
  '&.active:hover': { bgcolor: 'primary.light' },
}

function TopLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <Button color="inherit" component={NavLink} to={to} sx={ACTIVE}>
      {children}
    </Button>
  )
}

function CartCount() {
  const { cart } = useCart()
  return (
    <Badge badgeContent={cart?.item_count ?? 0} color="secondary">
      <CartIcon />
    </Badge>
  )
}

const PHONE_LINKS = [
  { to: '/restaurants', label: 'Restaurants', icon: <RestaurantsIcon /> },
  { to: '/genie', label: 'Genie', icon: <GenieIcon /> },
  { to: '/cart', label: 'Cart', icon: <CartCount /> },
  { to: '/orders', label: 'Orders', icon: <OrdersIcon /> },
]

/** Within reach of the thumb. Its height is part of the page, so it covers nothing. */
function PhoneNavigation({ pathname }: { pathname: string }) {
  const current = PHONE_LINKS.find((link) => pathname.startsWith(link.to))?.to ?? false
  return (
    <BottomNavigation
      component="nav"
      aria-label="Main"
      showLabels
      value={current}
      sx={{
        display: { xs: 'flex', md: 'none' },
        position: 'sticky',
        bottom: 0,
        flexShrink: 0,
        zIndex: 'appBar',
        borderTop: 1,
        borderColor: 'divider',
        bgcolor: 'rgba(var(--mui-palette-background-paperChannel) / 0.96)',
        backdropFilter: 'blur(16px)',
        WebkitBackdropFilter: 'blur(16px)',
        boxShadow: '0 -8px 30px rgba(12, 28, 18, 0.08)',
        height: 'calc(64px + env(safe-area-inset-bottom))',
        pb: 'env(safe-area-inset-bottom)',
      }}
    >
      {PHONE_LINKS.map((link) => (
        <BottomNavigationAction
          key={link.to}
          component={RouterLink}
          to={link.to}
          value={link.to}
          label={link.label}
          icon={link.icon}
          aria-current={current === link.to ? 'page' : undefined}
        />
      ))}
    </BottomNavigation>
  )
}
