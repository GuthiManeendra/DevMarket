import { useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import {
  FaTachometerAlt,
  FaBox,
  FaShoppingCart,
  FaUsers,
  FaChartBar,
  FaCog,
  FaSignOutAlt,
  FaBars,
  FaTimes,
} from 'react-icons/fa'
import useMarketplace from '../../context/useMarketplace'

const adminNavItems = [
  { path: '/admin', icon: FaTachometerAlt, label: 'Dashboard', exact: true },
  { path: '/admin/products', icon: FaBox, label: 'Products' },
  { path: '/admin/orders', icon: FaShoppingCart, label: 'Orders' },
  { path: '/admin/users', icon: FaUsers, label: 'Users' },
  { path: '/admin/analytics', icon: FaChartBar, label: 'Analytics' },
  { path: '/admin/settings', icon: FaCog, label: 'Settings' },
]

function AdminLayout({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const location = useLocation()
  const { user, logout } = useMarketplace()

  const isActive = (path, exact = false) => {
    if (exact) {
      return location.pathname === path
    }
    return location.pathname.startsWith(path)
  }

  const handleLogout = async () => {
    await logout()
    window.location.href = '/'
  }

  return (
    <div className="admin-layout">
      {/* Sidebar */}
      <aside className={`admin-sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="admin-sidebar__header">
          <Link to="/admin" className="admin-logo">
            <div className="admin-logo__icon">R</div>
            <span className="admin-logo__text">Repohaus Admin</span>
          </Link>
          <button
            className="admin-sidebar__close"
            onClick={() => setSidebarOpen(false)}
            type="button"
          >
            <FaTimes />
          </button>
        </div>

        <nav className="admin-nav">
          {adminNavItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`admin-nav__item ${isActive(item.path, item.exact) ? 'active' : ''}`}
              onClick={() => setSidebarOpen(false)}
            >
              <item.icon className="admin-nav__icon" />
              <span className="admin-nav__label">{item.label}</span>
            </Link>
          ))}
        </nav>

        <div className="admin-sidebar__footer">
          <div className="admin-user-info">
            <div className="admin-user-avatar">
              {user?.email?.[0]?.toUpperCase() || 'A'}
            </div>
            <div className="admin-user-details">
              <div className="admin-user-name">{user?.email || 'Admin'}</div>
              <div className="admin-user-role">Administrator</div>
            </div>
          </div>
          <button
            className="admin-logout-btn"
            onClick={handleLogout}
            type="button"
          >
            <FaSignOutAlt /> Logout
          </button>
        </div>
      </aside>

      {/* Main content */}
      <div className="admin-main">
        {/* Top bar */}
        <header className="admin-topbar">
          <button
            className="admin-topbar__menu"
            onClick={() => setSidebarOpen(true)}
            type="button"
          >
            <FaBars />
          </button>
          <div className="admin-topbar__title">
            {adminNavItems.find(item => isActive(item.path, item.exact))?.label || 'Admin Panel'}
          </div>
          <div className="admin-topbar__actions">
            <Link to="/" className="admin-view-site">
              View Site
            </Link>
          </div>
        </header>

        {/* Page content */}
        <main className="admin-content">
          {children}
        </main>
      </div>

      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          className="admin-overlay"
          onClick={() => setSidebarOpen(false)}
        />
      )}
    </div>
  )
}

export default AdminLayout
