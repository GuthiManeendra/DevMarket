import { useEffect, useState } from 'react'
import { FaChartLine, FaChartBar, FaChartPie, FaDownload } from 'react-icons/fa'
import api from '../../services/api'

function AdminAnalytics() {
  const [analytics, setAnalytics] = useState({
    revenue: [],
    orders: [],
    users: [],
    products: [],
  })
  const [loading, setLoading] = useState(true)
  const [timeRange, setTimeRange] = useState('30d')

  useEffect(() => {
    const fetchAnalytics = async () => {
      try {
        // Fetch analytics data from API
        const response = await api.get(`/analytics/?range=${timeRange}`)
        setAnalytics(response.data)
      } catch (error) {
        console.error('Failed to fetch analytics:', error)
        // Use mock data for demo
        setAnalytics({
          revenue: [
            { month: 'Jan', revenue: 45000 },
            { month: 'Feb', revenue: 52000 },
            { month: 'Mar', revenue: 48000 },
            { month: 'Apr', revenue: 61000 },
            { month: 'May', revenue: 58000 },
            { month: 'Jun', revenue: 72000 },
          ],
          orders: [
            { month: 'Jan', orders: 45 },
            { month: 'Feb', orders: 52 },
            { month: 'Mar', orders: 48 },
            { month: 'Apr', orders: 61 },
            { month: 'May', orders: 58 },
            { month: 'Jun', orders: 72 },
          ],
          users: [
            { month: 'Jan', users: 120 },
            { month: 'Feb', users: 145 },
            { month: 'Mar', users: 132 },
            { month: 'Apr', users: 168 },
            { month: 'May', users: 155 },
            { month: 'Jun', users: 189 },
          ],
          products: [
            { name: 'React Templates', sales: 45 },
            { name: 'Vue Templates', sales: 32 },
            { name: 'Portfolio Themes', sales: 28 },
            { name: 'Admin Dashboards', sales: 19 },
          ],
        })
      } finally {
        setLoading(false)
      }
    }

    fetchAnalytics()
  }, [timeRange])

  const exportData = () => {
    // Implement export functionality
    const data = JSON.stringify(analytics, null, 2)
    const blob = new Blob([data], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `analytics-${timeRange}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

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
    <div className="admin-analytics">
      {/* Header */}
      <div className="admin-page-header">
        <div>
          <h1>Analytics & Reports</h1>
          <p>Track your marketplace performance</p>
        </div>
        <div className="admin-analytics__actions">
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value)}
            className="admin-filter-select"
          >
            <option value="7d">Last 7 days</option>
            <option value="30d">Last 30 days</option>
            <option value="90d">Last 90 days</option>
            <option value="1y">Last year</option>
          </select>
          <button onClick={exportData} className="admin-btn admin-btn--secondary">
            <FaDownload /> Export
          </button>
        </div>
      </div>

      {/* Analytics Grid */}
      <div className="admin-analytics-grid">
        {/* Revenue Chart */}
        <div className="admin-card admin-analytics-card">
          <div className="admin-card__header">
            <h3><FaChartLine /> Revenue Overview</h3>
          </div>
          <div className="admin-card__body">
            <div className="admin-chart-placeholder">
              <div className="admin-chart-bars">
                {analytics.revenue.map((item, index) => (
                  <div key={index} className="admin-chart-bar">
                    <div
                      className="admin-chart-bar__fill"
                      style={{ height: `${(item.revenue / Math.max(...analytics.revenue.map(r => r.revenue))) * 100}%` }}
                    />
                    <div className="admin-chart-bar__label">{item.month}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Orders Chart */}
        <div className="admin-card admin-analytics-card">
          <div className="admin-card__header">
            <h3><FaChartBar /> Orders Overview</h3>
          </div>
          <div className="admin-card__body">
            <div className="admin-chart-placeholder">
              <div className="admin-chart-bars">
                {analytics.orders.map((item, index) => (
                  <div key={index} className="admin-chart-bar">
                    <div
                      className="admin-chart-bar__fill admin-chart-bar__fill--purple"
                      style={{ height: `${(item.orders / Math.max(...analytics.orders.map(o => o.orders))) * 100}%` }}
                    />
                    <div className="admin-chart-bar__label">{item.month}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Users Chart */}
        <div className="admin-card admin-analytics-card">
          <div className="admin-card__header">
            <h3><FaChartPie /> User Growth</h3>
          </div>
          <div className="admin-card__body">
            <div className="admin-chart-placeholder">
              <div className="admin-chart-bars">
                {analytics.users.map((item, index) => (
                  <div key={index} className="admin-chart-bar">
                    <div
                      className="admin-chart-bar__fill admin-chart-bar__fill--cyan"
                      style={{ height: `${(item.users / Math.max(...analytics.users.map(u => u.users))) * 100}%` }}
                    />
                    <div className="admin-chart-bar__label">{item.month}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Top Products */}
        <div className="admin-card admin-analytics-card">
          <div className="admin-card__header">
            <h3>Top Selling Products</h3>
          </div>
          <div className="admin-card__body">
            <div className="admin-top-products">
              {analytics.products.map((product, index) => (
                <div key={index} className="admin-top-product">
                  <div className="admin-top-product__rank">#{index + 1}</div>
                  <div className="admin-top-product__name">{product.name}</div>
                  <div className="admin-top-product__sales">{product.sales} sales</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default AdminAnalytics
