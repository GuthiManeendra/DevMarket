
import { useEffect, useState } from 'react'
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
} from 'react-router-dom'

import MarketplaceProvider from './context/MarketplaceProvider'
import useMarketplace from './context/useMarketplace'
import AnalyticsTracker from './components/seo/AnalyticsTracker'
import SiteAssistantWidget from './components/ai-agent/SiteAssistantWidget'
import LoadingScreen from './components/common/LoadingScreen'
import BlurredPreviewOverlay from './components/common/BlurredPreviewOverlay'

import { PageTransition, AnimatedRoutes } from './components/animations/PageTransition'

import Home from './pages/Home'
import AboutPage from './pages/AboutPage'
import AuthPages from './pages/AuthPages'
import CartPage from './pages/CartPage'
import CheckoutPage from './pages/CheckoutPage'
import ContactPage from './pages/ContactPage'
import NotFoundPage from './pages/NotFoundPage'
import OffersPage from './pages/OffersPage'
import PortfoliosPage from './pages/PortfoliosPage'
import PortfolioDetailsPage from './pages/PortfolioDetailsPage'
import ProjectDetailsPage from './pages/ProjectDetailsPage'
import ProjectsPage from './pages/ProjectsPage'
import PurchasesPage from './pages/PurchasesPage'
import AdminLayout from './components/admin/AdminLayout'
import AdminDashboard from './pages/admin/AdminDashboard'
import AdminProducts from './pages/admin/AdminProducts'
import AdminOrders from './pages/admin/AdminOrders'
import AdminUsers from './pages/admin/AdminUsers'
import AdminAnalytics from './pages/admin/AdminAnalytics'
import AdminSettings from './pages/admin/AdminSettings'

// Route access model (Repohaus):
//   Public:  /login, /register
//   Protected (7s anonymous browse, then redirect to /login):
//     /, /projects, /projects/:id, /portfolios, /portfolios/:id,
//     /offers, /about, /contact, /cart, /checkout, /purchases, *
//   Note: the soft-gate is intentional for now — catalog pages are
//   publicly browsable briefly; checkout/orders still require auth
//   or a guest token server-side. Do not tighten without UX review.
// Protect marketplace pages.
// Non-logged-in users see blurred preview with professional mode message.
function ProtectedRoute({ children }) {
  const { user, authLoading } = useMarketplace()
  const location = useLocation()

  const [showAuth, setShowAuth] = useState(false)

  useEffect(() => {
    if (authLoading || user?.isLoggedIn) {
      setShowAuth(false)
      return
    }

    const timer = setTimeout(() => {
      setShowAuth(true)
    }, 7000)

    return () => clearTimeout(timer)
  }, [authLoading, user])

  // Disable animations when blurred
  useEffect(() => {
    if (!user?.isLoggedIn && !authLoading) {
      document.body.classList.add('blurred-mode')
    } else {
      document.body.classList.remove('blurred-mode')
    }

    return () => {
      document.body.classList.remove('blurred-mode')
    }
  }, [user, authLoading])

  if (authLoading) {
    return <LoadingScreen />
  }

  // Show blurred preview for non-logged-in users
  if (!user?.isLoggedIn) {
    return (
      <>
        <div className="blurred-content">
          {children}
        </div>
        <BlurredPreviewOverlay />
      </>
    )
  }

  return children
}

// Admin-only route protection
function AdminRoute({ children }) {
  const { user, authLoading } = useMarketplace()
  const location = useLocation()

  if (authLoading) {
    return <LoadingScreen />
  }

  if (!user?.isLoggedIn) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }

  // Check if user is admin (you may need to adjust this based on your user model)
  if (!user?.is_staff && !user?.is_superuser) {
    return <Navigate to="/" replace />
  }

  return <AdminLayout>{children}</AdminLayout>
}

// Login and registration routes.
function PublicAuthRoute() {
  const { user, authLoading } = useMarketplace()
  const location = useLocation()

  if (authLoading) {
    return <LoadingScreen />
  }

  if (user?.isLoggedIn) {
    const destination = location.state?.from

    const redirectPath = destination
      ? `${destination.pathname || '/'}${destination.search || ''}${destination.hash || ''}`
      : '/'

    return <Navigate to={redirectPath} replace />
  }

  return <AuthPages />
}

// Application routes with page transitions.
function AppRoutes() {
  return (
    <Routes>
      {/* Public authentication pages */}
      <Route path="/login" element={<PublicAuthRoute />} />
      <Route path="/register" element={<PublicAuthRoute />} />

      {/* Protected marketplace pages */}
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <PageTransition><Home /></PageTransition>
          </ProtectedRoute>
        }
      />

      <Route
        path="/projects"
        element={
          <ProtectedRoute>
            <PageTransition><ProjectsPage /></PageTransition>
          </ProtectedRoute>
        }
      />

      <Route
        path="/projects/:id"
        element={
          <ProtectedRoute>
            <PageTransition><ProjectDetailsPage /></PageTransition>
          </ProtectedRoute>
        }
      />

      <Route
        path="/portfolios"
        element={
          <ProtectedRoute>
            <PageTransition><PortfoliosPage /></PageTransition>
          </ProtectedRoute>
        }
      />

      <Route
        path="/portfolios/:id"
        element={
          <ProtectedRoute>
            <PageTransition><PortfolioDetailsPage /></PageTransition>
          </ProtectedRoute>
        }
      />

      <Route
        path="/offers"
        element={
          <ProtectedRoute>
            <PageTransition><OffersPage /></PageTransition>
          </ProtectedRoute>
        }
      />

      <Route
        path="/about"
        element={
          <ProtectedRoute>
            <PageTransition><AboutPage /></PageTransition>
          </ProtectedRoute>
        }
      />

      <Route
        path="/contact"
        element={
          <ProtectedRoute>
            <PageTransition><ContactPage /></PageTransition>
          </ProtectedRoute>
        }
      />

      <Route
        path="/cart"
        element={
          <ProtectedRoute>
            <PageTransition><CartPage /></PageTransition>
          </ProtectedRoute>
        }
      />

      <Route
        path="/checkout"
        element={
          <ProtectedRoute>
            <PageTransition><CheckoutPage /></PageTransition>
          </ProtectedRoute>
        }
      />

      <Route
        path="/purchases"
        element={
          <ProtectedRoute>
            <PageTransition><PurchasesPage /></PageTransition>
          </ProtectedRoute>
        }
      />

      {/* Admin routes */}
      <Route
        path="/admin"
        element={
          <AdminRoute>
            <PageTransition><AdminDashboard /></PageTransition>
          </AdminRoute>
        }
      />
      <Route
        path="/admin/products"
        element={
          <AdminRoute>
            <PageTransition><AdminProducts /></PageTransition>
          </AdminRoute>
        }
      />
      <Route
        path="/admin/orders"
        element={
          <AdminRoute>
            <PageTransition><AdminOrders /></PageTransition>
          </AdminRoute>
        }
      />
      <Route
        path="/admin/users"
        element={
          <AdminRoute>
            <PageTransition><AdminUsers /></PageTransition>
          </AdminRoute>
        }
      />
      <Route
        path="/admin/analytics"
        element={
          <AdminRoute>
            <PageTransition><AdminAnalytics /></PageTransition>
          </AdminRoute>
        }
      />
      <Route
        path="/admin/settings"
        element={
          <AdminRoute>
            <PageTransition><AdminSettings /></PageTransition>
          </AdminRoute>
        }
      />

      <Route
        path="*"
        element={
          <ProtectedRoute>
            <PageTransition><NotFoundPage /></PageTransition>
          </ProtectedRoute>
        }
      />
    </Routes>
  )
}

function App() {
  return (
    <MarketplaceProvider>
      <BrowserRouter>
        <AnalyticsTracker />
        <AnimatedRoutes>
          <AppRoutes />
        </AnimatedRoutes>
        <SiteAssistantWidget />
      </BrowserRouter>
    </MarketplaceProvider>
  )
}

export default App
