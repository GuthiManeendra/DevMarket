import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  FaBox,
  FaShoppingCart,
  FaUsers,
  FaDollarSign,
  FaArrowUp,
  FaArrowDown,
  FaEye,
} from 'react-icons/fa'
import api from '../../services/api'

function AdminDashboard() {
  const [stats, setStats] = useState({
    totalProducts: 0,
    totalOrders: 0,
    totalUsers: 0,
    totalRevenue: 0,
    recentOrders: [],
    topProducts: [],
  })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchStats = async () => {
      try {
        // Fetch dashboard stats from API
        const [productsRes, ordersRes, usersRes] = await Promise.all([
          api.get('/projects/').catch(() => ({ data: { results: [] } })),
          api.get('/orders/').catch(() => ({ data: { results: [] } })),
          api.get('/auth/users/').catch(() => ({ data: { results: [] } })),
        ])

        const products = productsRes.data.results || productsRes.data || []
        const orders = ordersRes.data.results || ordersRes.data || []
        const users = usersRes.data.results || usersRes.data || []

        const totalRevenue = orders.reduce((sum, order) => {
          return sum + (order.total_amount || order.total || 0)
        }, 0)

        setStats({
          totalProducts: products.length,
          totalOrders: orders.length,
          totalUsers: users.length,
          totalRevenue,
          recentOrders: orders.slice(0, 5),
          topProducts: products.slice(0, 5),
        })
      } catch (error) {
        console.error('Failed to fetch dashboard stats:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchStats()
  }, [])

  const statCards = [
    {
      title: 'Total Products',
      value: stats.totalProducts,
      icon: FaBox,
      color: '#34e0a1',
      change: '+12%',
      changeType: 'up',
      link: '/admin/products',
    },
    {
      title: 'Total Orders',
      value: stats.totalOrders,
      icon: FaShoppingCart,
      color: '#8b7cff',
      change: '+8%',
      changeType: 'up',
      link: '/admin/orders',
    },
    {
      title: 'Total Users',
      value: stats.totalUsers,
      icon: FaUsers,
      color: '#22d3ee',
      change: '+15%',
      changeType: 'up',
      link: '/admin/users',
    },
    {
      title: 'Total Revenue',
      value: `₹${stats.totalRevenue.toLocaleString('en-IN')}`,
      icon: FaDollarSign,
      color: '#fbbf24',
      change: '+23%',
      changeType: 'up',
      link: '/admin/analytics',
    },
  ]

  if (loading) {
    return (
      <div className="admin-loading">
        <div className="spinner-border text-primary" role="status">
          <span className="visually-hidden">Loading...</span>
        </div>
      </div>
    )
  }

  return (
    <div className="admin-dashboard">
      {/* Stats Grid */}
      <div className="admin-stats-grid">
        {statCards.map((stat) => (
          <Link key={stat.title} to={stat.link} className="admin-stat-card">
            <div className="admin-stat-card__icon" style={{ background: `${stat.color}20`, color: stat.color }}>
              <stat.icon />
            </div>
            <div className="admin-stat-card__content">
              <div className="admin-stat-card__value">{stat.value}</div>
              <div className="admin-stat-card__title">{stat.title}</div>
              <div className={`admin-stat-card__change ${stat.changeType}`}>
                {stat.changeType === 'up' ? <FaArrowUp /> : <FaArrowDown />}
                {stat.change} from last month
              </div>
            </div>
          </Link>
        ))}
      </div>

      {/* Recent Activity */}
      <div className="admin-grid">
        {/* Recent Orders */}
        <div className="admin-card">
          <div className="admin-card__header">
            <h3>Recent Orders</h3>
            <Link to="/admin/orders" className="admin-card__link">
              View All <FaEye />
            </Link>
          </div>
          <div className="admin-card__body">
            {stats.recentOrders.length > 0 ? (
              <div className="admin-table">
                <table>
                  <thead>
                    <tr>
                      <th>Order ID</th>
                      <th>Customer</th>
                      <th>Amount</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.recentOrders.map((order) => (
                      <tr key={order.id}>
                        <td>#{order.id}</td>
                        <td>{order.customer_email || order.user?.email || 'Guest'}</td>
                        <td>₹{(order.total_amount || order.total || 0).toLocaleString('en-IN')}</td>
                        <td>
                          <span className={`admin-badge admin-badge--${order.status || 'pending'}`}>
                            {order.status || 'Pending'}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="admin-empty">
                <p>No recent orders</p>
              </div>
            )}
          </div>
        </div>

        {/* Top Products */}
        <div className="admin-card">
          <div className="admin-card__header">
            <h3>Top Products</h3>
            <Link to="/admin/products" className="admin-card__link">
              View All <FaEye />
            </Link>
          </div>
          <div className="admin-card__body">
            {stats.topProducts.length > 0 ? (
              <div className="admin-table">
                <table>
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th>Price</th>
                      <th>Sales</th>
                    </tr>
                  </thead>
                  <tbody>
                    {stats.topProducts.map((product) => (
                      <tr key={product.id}>
                        <td>{product.title || product.name}</td>
                        <td>₹{(product.price || 0).toLocaleString('en-IN')}</td>
                        <td>{product.sales_count || 0}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="admin-empty">
                <p>No products available</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}

export default AdminDashboard
