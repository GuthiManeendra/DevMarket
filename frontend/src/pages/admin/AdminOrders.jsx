import { useEffect, useState } from 'react'
import { FaEye, FaCheck, FaTimes, FaSearch } from 'react-icons/fa'
import api from '../../services/api'

function AdminOrders() {
  const [orders, setOrders] = useState([])
  const [loading, setLoading] = useState(true)
  const [searchTerm, setSearchTerm] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')

  useEffect(() => {
    const fetchOrders = async () => {
      try {
        const response = await api.get('/orders/')
        setOrders(response.data.results || response.data || [])
      } catch (error) {
        console.error('Failed to fetch orders:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchOrders()
  }, [])

  const filteredOrders = orders.filter(order => {
    const matchesSearch = (order.id?.toString() || '')
      .includes(searchTerm) ||
      (order.customer_email || order.user?.email || '')
        .toLowerCase()
        .includes(searchTerm.toLowerCase())
    
    const matchesStatus = statusFilter === 'all' || 
      order.status === statusFilter
    
    return matchesSearch && matchesStatus
  })

  const handleStatusUpdate = async (orderId, newStatus) => {
    try {
      await api.patch(`/orders/${orderId}/`, { status: newStatus })
      setOrders(orders.map(order => 
        order.id === orderId ? { ...order, status: newStatus } : order
      ))
    } catch (error) {
      console.error('Failed to update order status:', error)
      alert('Failed to update order status')
    }
  }

  const getStatusBadge = (status) => {
    const statusMap = {
      pending: 'warning',
      processing: 'info',
      completed: 'success',
      cancelled: 'danger',
      refunded: 'secondary',
    }
    return statusMap[status] || 'secondary'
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
    <div className="admin-orders">
      {/* Header */}
      <div className="admin-page-header">
        <div>
          <h1>Orders Management</h1>
          <p>Track and manage customer orders</p>
        </div>
      </div>

      {/* Filters */}
      <div className="admin-filters">
        <div className="admin-search">
          <FaSearch className="admin-search__icon" />
          <input
            type="text"
            placeholder="Search orders..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="admin-search__input"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="admin-filter-select"
        >
          <option value="all">All Status</option>
          <option value="pending">Pending</option>
          <option value="processing">Processing</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
          <option value="refunded">Refunded</option>
        </select>
      </div>

      {/* Orders Table */}
      <div className="admin-card">
        <div className="admin-table-wrapper">
          <table className="admin-table">
            <thead>
              <tr>
                <th>Order ID</th>
                <th>Customer</th>
                <th>Items</th>
                <th>Amount</th>
                <th>Status</th>
                <th>Date</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredOrders.length > 0 ? (
                filteredOrders.map((order) => (
                  <tr key={order.id}>
                    <td>#{order.id}</td>
                    <td>
                      <div className="admin-customer-info">
                        <div className="admin-customer-email">
                          {order.customer_email || order.user?.email || 'Guest'}
                        </div>
                        {order.customer_name && (
                          <div className="admin-customer-name">{order.customer_name}</div>
                        )}
                      </div>
                    </td>
                    <td>{order.items_count || order.items?.length || 0}</td>
                    <td>₹{(order.total_amount || order.total || 0).toLocaleString('en-IN')}</td>
                    <td>
                      <span className={`admin-badge admin-badge--${getStatusBadge(order.status)}`}>
                        {order.status || 'Pending'}
                      </span>
                    </td>
                    <td>{new Date(order.created_at || order.created).toLocaleDateString()}</td>
                    <td>
                      <div className="admin-actions">
                        <button
                          className="admin-action-btn"
                          title="View Details"
                        >
                          <FaEye />
                        </button>
                        {order.status === 'pending' && (
                          <>
                            <button
                              onClick={() => handleStatusUpdate(order.id, 'processing')}
                              className="admin-action-btn admin-action-btn--success"
                              title="Mark as Processing"
                            >
                              <FaCheck />
                            </button>
                            <button
                              onClick={() => handleStatusUpdate(order.id, 'cancelled')}
                              className="admin-action-btn admin-action-btn--danger"
                              title="Cancel Order"
                            >
                              <FaTimes />
                            </button>
                          </>
                        )}
                        {order.status === 'processing' && (
                          <button
                            onClick={() => handleStatusUpdate(order.id, 'completed')}
                            className="admin-action-btn admin-action-btn--success"
                            title="Mark as Completed"
                          >
                            <FaCheck />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan="7" className="admin-empty">
                    <div className="admin-empty-state">
                      <p>No orders found</p>
                    </div>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Pagination */}
      {filteredOrders.length > 0 && (
        <div className="admin-pagination">
          <div className="admin-pagination__info">
            Showing {filteredOrders.length} of {orders.length} orders
          </div>
          <div className="admin-pagination__controls">
            <button className="admin-pagination__btn" disabled>
              Previous
            </button>
            <button className="admin-pagination__btn" disabled>
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}

export default AdminOrders
